"""Tenant-scoped durable storage for proposed trajectory manifests."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from hashlib import sha256
import json

from sqlalchemy import (
    JSON,
    Column,
    ForeignKeyConstraint,
    MetaData,
    String,
    Table,
    insert,
    select,
    update,
)
from sqlalchemy.exc import IntegrityError

from packages.core.database import (
    Conflict,
    set_tenant_context,
    source_family_registrations,
    source_family_withdrawals,
)
from .artifact_tombstones import tombstone_digest
from .trajectory_manifest import TrajectoryManifest


metadata = MetaData()
trajectory_manifests = Table(
    "trajectory_manifests",
    metadata,
    Column("tenant_id", String, primary_key=True),
    Column("trajectory_id", String, primary_key=True),
    Column("manifest_sha256", String(64), nullable=False),
    Column("manifest_json", JSON, nullable=False),
    Column("created_at", String, nullable=False),
    Column("purged_at", String, nullable=True),
)
trajectory_revocations = Table(
    "trajectory_revocations",
    metadata,
    Column("tenant_id", String, primary_key=True),
    Column("trajectory_id", String, primary_key=True),
    Column("revoked_at", String, nullable=False),
    Column("reason", String, nullable=False),
    Column("revoked_by", String, nullable=False),
    ForeignKeyConstraint(
        ["tenant_id", "trajectory_id"],
        ["trajectory_manifests.tenant_id", "trajectory_manifests.trajectory_id"],
    ),
)


def trajectory_manifest_checksum(payload: dict) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


class TrajectoryStore:
    """Store claims as proposals; this store does not establish their truth."""

    def __init__(self, engine):
        self.engine = engine

    async def put(self, tenant_id: str, manifest: TrajectoryManifest) -> dict:
        if manifest.tenant_id != tenant_id:
            raise PermissionError("trajectory tenant must match authenticated tenant")
        payload = manifest.model_dump(mode="json")
        checksum = trajectory_manifest_checksum(payload)
        async with self.engine.begin() as connection:
            await set_tenant_context(connection, tenant_id)
            registration = await connection.execute(
                select(source_family_registrations.c.registration_sha256)
                .where(
                    source_family_registrations.c.tenant_id == tenant_id,
                    source_family_registrations.c.source_family_id
                    == manifest.source_family_id,
                )
                .with_for_update()
            )
            if registration.scalar_one_or_none() is None:
                raise Conflict("trajectory source family is not registered")
            withdrawn_family = await connection.execute(
                select(source_family_withdrawals.c.source_family_id).where(
                    source_family_withdrawals.c.tenant_id == tenant_id,
                    source_family_withdrawals.c.source_family_id
                    == manifest.source_family_id,
                )
            )
            if withdrawn_family.scalar_one_or_none() is not None:
                raise Conflict("trajectory source family has been withdrawn")
            revoked = await connection.execute(
                select(trajectory_revocations.c.trajectory_id).where(
                    trajectory_revocations.c.tenant_id == tenant_id,
                    trajectory_revocations.c.trajectory_id == manifest.trajectory_id,
                )
            )
            if revoked.one_or_none() is not None:
                raise Conflict("revoked trajectory IDs cannot be reused")
            existing = await connection.execute(
                select(
                    trajectory_manifests.c.manifest_sha256,
                    trajectory_manifests.c.manifest_json,
                    trajectory_manifests.c.purged_at,
                ).where(
                    trajectory_manifests.c.tenant_id == tenant_id,
                    trajectory_manifests.c.trajectory_id == manifest.trajectory_id,
                )
            )
            row = existing.one_or_none()
            if row is not None:
                if row.purged_at is not None:
                    raise Conflict("expired trajectory IDs are tombstoned and cannot be reused")
                if (
                    not isinstance(row.manifest_json, dict)
                    or trajectory_manifest_checksum(row.manifest_json) != row.manifest_sha256
                ):
                    raise Conflict("stored trajectory failed digest validation")
                if row.manifest_sha256 != checksum:
                    raise Conflict("trajectory ID already has different submitted content")
                return row.manifest_json
            try:
                await connection.execute(
                    insert(trajectory_manifests).values(
                        tenant_id=tenant_id,
                        trajectory_id=manifest.trajectory_id,
                        manifest_sha256=checksum,
                        manifest_json=payload,
                        created_at=datetime.now(timezone.utc).isoformat(),
                        purged_at=None,
                    )
                )
            except IntegrityError as exc:
                raise Conflict("trajectory already exists") from exc
        return payload

    async def get(self, tenant_id: str, trajectory_id: str) -> dict | None:
        async with self.engine.connect() as connection:
            await set_tenant_context(connection, tenant_id)
            result = await connection.execute(
                select(
                    trajectory_manifests.c.manifest_sha256,
                    trajectory_manifests.c.manifest_json,
                    trajectory_manifests.c.purged_at,
                ).where(
                    trajectory_manifests.c.tenant_id == tenant_id,
                    trajectory_manifests.c.trajectory_id == trajectory_id,
                )
            )
            row = result.one_or_none()
            if row is None or row.purged_at is not None:
                return None
            if not isinstance(row.manifest_json, dict):
                return None
            if trajectory_manifest_checksum(row.manifest_json) != row.manifest_sha256:
                return None
            family_id = row.manifest_json.get("source_family_id")
            if not isinstance(family_id, str) or not family_id:
                return None
            active = await connection.execute(
                select(source_family_registrations.c.source_family_id)
                .where(
                    source_family_registrations.c.tenant_id == tenant_id,
                    source_family_registrations.c.source_family_id == family_id,
                )
            )
            withdrawn = await connection.execute(
                select(source_family_withdrawals.c.source_family_id).where(
                    source_family_withdrawals.c.tenant_id == tenant_id,
                    source_family_withdrawals.c.source_family_id == family_id,
                )
            )
            return (
                row.manifest_json
                if active.scalar_one_or_none()
                and withdrawn.scalar_one_or_none() is None
                else None
            )

    async def get_many(self, tenant_id: str, trajectory_ids: list[str]) -> dict[str, dict]:
        """Read active manifests for one tenant without returning tombstoned payloads."""
        if not trajectory_ids:
            return {}
        async with self.engine.connect() as connection:
            await set_tenant_context(connection, tenant_id)
            rows = (
                await connection.execute(
                    select(
                        trajectory_manifests.c.trajectory_id,
                        trajectory_manifests.c.manifest_sha256,
                        trajectory_manifests.c.manifest_json,
                    ).where(
                        trajectory_manifests.c.tenant_id == tenant_id,
                        trajectory_manifests.c.trajectory_id.in_(trajectory_ids),
                        trajectory_manifests.c.purged_at.is_(None),
                    )
                )
            ).all()
            families = {
                row.manifest_json.get("source_family_id")
                for row in rows
                if isinstance(row.manifest_json, dict)
                and isinstance(row.manifest_json.get("source_family_id"), str)
            }
            active = (
                set((await connection.execute(
                    select(source_family_registrations.c.source_family_id).where(
                        source_family_registrations.c.tenant_id == tenant_id,
                        source_family_registrations.c.source_family_id.in_(families),
                    )
                )).scalars().all())
                if families else set()
            )
            withdrawn = (
                set((await connection.execute(
                    select(source_family_withdrawals.c.source_family_id).where(
                        source_family_withdrawals.c.tenant_id == tenant_id,
                        source_family_withdrawals.c.source_family_id.in_(families),
                    )
                )).scalars().all())
                if families else set()
            )
        return {
            row.trajectory_id: row.manifest_json for row in rows
            if isinstance(row.manifest_json, dict)
            and trajectory_manifest_checksum(row.manifest_json) == row.manifest_sha256
            and row.manifest_json.get("source_family_id") in active - withdrawn
        }

    async def get_withdrawal_tombstone(
        self, tenant_id: str, trajectory_id: str
    ) -> dict | None:
        """Return minimized withdrawal metadata after the manifest has been scrubbed."""
        async with self.engine.connect() as connection:
            await set_tenant_context(connection, tenant_id)
            result = await connection.execute(
                select(trajectory_manifests.c.manifest_json).where(
                    trajectory_manifests.c.tenant_id == tenant_id,
                    trajectory_manifests.c.trajectory_id == trajectory_id,
                    trajectory_manifests.c.purged_at.is_not(None),
                )
            )
            document = result.scalar_one_or_none()
            if (
                isinstance(document, dict)
                and document.get("format") == "trajectory-withdrawal-tombstone/v1"
                and isinstance(document.get("source_family_id"), str)
            ):
                return document
            return None

    async def revoke(
        self, tenant_id: str, trajectory_id: str, reason: str, revoked_by: str
    ) -> dict | None:
        payload = {
            "tenant_id": tenant_id,
            "trajectory_id": trajectory_id,
            "revoked_at": datetime.now(timezone.utc).isoformat(),
            "reason": reason,
            "revoked_by": revoked_by,
        }
        try:
            async with self.engine.begin() as connection:
                await set_tenant_context(connection, tenant_id)
                exists = await connection.execute(
                    select(trajectory_manifests.c.trajectory_id).where(
                        trajectory_manifests.c.tenant_id == tenant_id,
                        trajectory_manifests.c.trajectory_id == trajectory_id,
                        trajectory_manifests.c.purged_at.is_(None),
                    ).with_for_update()
                )
                if exists.one_or_none() is None:
                    return None
                current = await connection.execute(
                    select(trajectory_revocations).where(
                        trajectory_revocations.c.tenant_id == tenant_id,
                        trajectory_revocations.c.trajectory_id == trajectory_id,
                    )
                )
                row = current.mappings().one_or_none()
                if row is not None:
                    return dict(row)
                await connection.execute(insert(trajectory_revocations).values(**payload))
            return payload
        except IntegrityError as exc:
            # Concurrent revocations converge on the first durable audit event.
            existing = await self.get_revocation(tenant_id, trajectory_id)
            if existing is not None:
                return existing
            raise Conflict("trajectory revocation could not be recorded") from exc

    async def get_revocation(self, tenant_id: str, trajectory_id: str) -> dict | None:
        async with self.engine.connect() as connection:
            await set_tenant_context(connection, tenant_id)
            result = await connection.execute(
                select(trajectory_revocations).where(
                    trajectory_revocations.c.tenant_id == tenant_id,
                    trajectory_revocations.c.trajectory_id == trajectory_id,
                )
            )
            row = result.mappings().one_or_none()
            return dict(row) if row is not None else None

    async def list_revoked(self, tenant_id: str, trajectory_ids: list[str]) -> set[str]:
        if not trajectory_ids:
            return set()
        async with self.engine.connect() as connection:
            await set_tenant_context(connection, tenant_id)
            result = await connection.execute(
                select(trajectory_revocations.c.trajectory_id).where(
                    trajectory_revocations.c.tenant_id == tenant_id,
                    trajectory_revocations.c.trajectory_id.in_(trajectory_ids),
                )
            )
            return set(result.scalars().all())

    async def purge_source_family(self, tenant_id: str, source_family_id: str) -> dict:
        """Scrub manifests for a withdrawn family while preserving no-reuse markers."""
        purged_at = datetime.now(timezone.utc).isoformat()
        async with self.engine.connect() as connection:
            await set_tenant_context(connection, tenant_id)
            withdrawn = await connection.execute(
                select(source_family_withdrawals.c.source_family_id).where(
                    source_family_withdrawals.c.tenant_id == tenant_id,
                    source_family_withdrawals.c.source_family_id == source_family_id,
                )
            )
            if withdrawn.scalar_one_or_none() is None:
                raise ValueError("trajectory purge requires a withdrawn source family")
            rows = (
                await connection.execute(
                    select(
                        trajectory_manifests.c.trajectory_id,
                        trajectory_manifests.c.manifest_sha256,
                        trajectory_manifests.c.manifest_json,
                        trajectory_manifests.c.purged_at,
                    ).where(trajectory_manifests.c.tenant_id == tenant_id)
                )
            ).mappings().all()
        candidates = []
        review_ids = []
        for row in rows:
            document = row["manifest_json"]
            if row["purged_at"] is not None:
                if document != {}:
                    review_ids.append(row["trajectory_id"])
                continue
            if not isinstance(document, dict) or not isinstance(
                document.get("source_family_id"), str
            ):
                review_ids.append(row["trajectory_id"])
            elif document["source_family_id"] == source_family_id:
                candidates.append(row)
        purged_ids = []
        changed = 0
        for row in candidates:
            async with self.engine.begin() as connection:
                await set_tenant_context(connection, tenant_id)
                result = await connection.execute(
                    update(trajectory_manifests)
                    .where(
                        trajectory_manifests.c.tenant_id == tenant_id,
                        trajectory_manifests.c.trajectory_id == row["trajectory_id"],
                        trajectory_manifests.c.manifest_sha256 == row["manifest_sha256"],
                        trajectory_manifests.c.purged_at.is_(None),
                    )
                    .values(
                        manifest_json={
                            "format": "trajectory-withdrawal-tombstone/v1",
                            "source_family_id": source_family_id,
                        },
                        manifest_sha256=tombstone_digest(
                            "trajectory", tenant_id, row["trajectory_id"], purged_at
                        ),
                        purged_at=purged_at,
                    )
                    .returning(trajectory_manifests.c.trajectory_id)
                )
                if result.scalar_one_or_none() is not None:
                    purged_ids.append(row["trajectory_id"])
                else:
                    changed += 1
        return {
            "status": "review_required" if review_ids or changed else "complete",
            "purged": len(purged_ids),
            "lineage_review_candidate_count": len(review_ids),
            "lineage_review_candidate_ids_sha256": sha256(
                json.dumps(sorted(review_ids), separators=(",", ":")).encode()
            ).hexdigest(),
            "changed_during_purge": changed,
        }

    async def list_source_family_ids(
        self, tenant_id: str, source_family_id: str
    ) -> list[str]:
        """Return active trajectory IDs for job revocation before payload scrubbing."""
        async with self.engine.connect() as connection:
            await set_tenant_context(connection, tenant_id)
            withdrawn = await connection.execute(
                select(source_family_withdrawals.c.source_family_id).where(
                    source_family_withdrawals.c.tenant_id == tenant_id,
                    source_family_withdrawals.c.source_family_id == source_family_id,
                )
            )
            if withdrawn.scalar_one_or_none() is None:
                raise ValueError("trajectory lineage lookup requires a withdrawn source family")
            rows = (
                await connection.execute(
                    select(
                        trajectory_manifests.c.trajectory_id,
                        trajectory_manifests.c.manifest_json,
                        trajectory_manifests.c.purged_at,
                    ).where(trajectory_manifests.c.tenant_id == tenant_id)
                )
            ).mappings().all()
        return sorted(
            row["trajectory_id"]
            for row in rows
            if row["purged_at"] is None
            and isinstance(row["manifest_json"], dict)
            and row["manifest_json"].get("source_family_id") == source_family_id
        )
