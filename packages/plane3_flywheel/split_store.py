"""Tenant-scoped persistence for frozen, explicitly unverified split artifacts."""

from datetime import datetime, timezone
from hashlib import sha256
import json

from sqlalchemy import JSON, Column, MetaData, String, Table, insert, select, update
from sqlalchemy.exc import IntegrityError

from packages.core.database import (
    Conflict,
    set_tenant_context,
    source_family_registrations,
    source_family_withdrawals,
)
from .artifact_tombstones import tombstone_digest
from .split_registry import GroupedSplit, grouped_split_manifest_checksum
from .trajectory_store import (
    trajectory_manifests,
    trajectory_revocations,
    trajectory_manifest_checksum,
)


metadata = MetaData()
trajectory_splits = Table(
    "trajectory_splits",
    metadata,
    Column("tenant_id", String, primary_key=True),
    Column("split_id", String, primary_key=True),
    Column("manifest_sha256", String(64), nullable=False),
    Column("split_json", JSON, nullable=False),
    Column("created_at", String, nullable=False),
    Column("purged_at", String, nullable=True),
)


class SplitStore:
    def __init__(self, engine):
        self.engine = engine

    async def put(self, tenant_id: str, split: GroupedSplit) -> dict:
        if split.tenant_id != tenant_id:
            raise PermissionError("split tenant must match authenticated tenant")
        if grouped_split_manifest_checksum(split) != split.manifest_sha256:
            raise Conflict("split manifest digest does not match its assignments")
        payload = split.model_dump(mode="json")
        async with self.engine.begin() as connection:
            await set_tenant_context(connection, tenant_id)
            existing_tombstone = await connection.execute(
                select(trajectory_splits.c.purged_at).where(
                    trajectory_splits.c.tenant_id == tenant_id,
                    trajectory_splits.c.split_id == split.split_id,
                    trajectory_splits.c.purged_at.is_not(None),
                )
            )
            if existing_tombstone.scalar_one_or_none() is not None:
                raise Conflict("expired split IDs are tombstoned and cannot be reused")
            train_ids = set(split.train_trajectory_ids)
            holdout_ids = set(split.holdout_trajectory_ids)
            trajectory_ids = sorted(train_ids | holdout_ids)
            families = sorted(
                set(split.train_source_families) | set(split.holdout_source_families)
            )
            for family_id in families:
                registration = await connection.execute(
                    select(source_family_registrations.c.registration_sha256)
                    .where(
                        source_family_registrations.c.tenant_id == tenant_id,
                        source_family_registrations.c.source_family_id == family_id,
                    )
                    .with_for_update()
                )
                if registration.scalar_one_or_none() is None:
                    raise Conflict("split source family is not registered")
            withdrawn = await connection.execute(
                select(source_family_withdrawals.c.source_family_id).where(
                    source_family_withdrawals.c.tenant_id == tenant_id,
                    source_family_withdrawals.c.source_family_id.in_(families),
                )
            )
            if withdrawn.first() is not None:
                raise Conflict("withdrawn source families cannot enter a split")
            stored_rows = (
                await connection.execute(
                    select(
                        trajectory_manifests.c.trajectory_id,
                        trajectory_manifests.c.manifest_sha256,
                        trajectory_manifests.c.manifest_json,
                        trajectory_manifests.c.purged_at,
                    ).where(
                        trajectory_manifests.c.tenant_id == tenant_id,
                        trajectory_manifests.c.trajectory_id.in_(trajectory_ids),
                    ).with_for_update()
                )
            ).all()
            stored_by_id = {row.trajectory_id: row for row in stored_rows}
            if set(stored_by_id) != set(trajectory_ids):
                raise Conflict("split trajectories are not all persisted")
            revoked_ids = set((await connection.execute(
                select(trajectory_revocations.c.trajectory_id).where(
                    trajectory_revocations.c.tenant_id == tenant_id,
                    trajectory_revocations.c.trajectory_id.in_(trajectory_ids),
                )
            )).scalars().all())
            if revoked_ids:
                raise Conflict("revoked trajectories cannot enter a split")
            actual_train_families = set()
            actual_holdout_families = set()
            for trajectory_id, row in stored_by_id.items():
                document = row.manifest_json
                if (
                    row.purged_at is not None
                    or not isinstance(document, dict)
                    or trajectory_manifest_checksum(document) != row.manifest_sha256
                    or document.get("tenant_id") != tenant_id
                    or document.get("trajectory_id") != trajectory_id
                    or split.trajectory_manifest_sha256.get(trajectory_id)
                    != row.manifest_sha256
                ):
                    raise Conflict("split trajectory lineage failed digest validation")
                family_id = document.get("source_family_id")
                if not isinstance(family_id, str) or not family_id:
                    raise Conflict("split trajectory is missing source-family lineage")
                if trajectory_id in train_ids:
                    actual_train_families.add(family_id)
                else:
                    actual_holdout_families.add(family_id)
            if (
                actual_train_families != set(split.train_source_families)
                or actual_holdout_families != set(split.holdout_source_families)
            ):
                raise Conflict("split source-family assignments do not match trajectories")
            result = await connection.execute(
                select(
                    trajectory_splits.c.manifest_sha256,
                    trajectory_splits.c.split_json,
                    trajectory_splits.c.purged_at,
                ).where(
                    trajectory_splits.c.tenant_id == tenant_id,
                    trajectory_splits.c.split_id == split.split_id,
                )
            )
            row = result.one_or_none()
            if row is not None:
                if row.purged_at is not None:
                    raise Conflict("expired split IDs are tombstoned and cannot be reused")
                try:
                    stored = GroupedSplit.model_validate(row.split_json)
                except (TypeError, ValueError) as exc:
                    raise Conflict("stored split failed digest validation") from exc
                if (
                    stored.tenant_id != tenant_id
                    or stored.split_id != split.split_id
                    or stored.manifest_sha256 != row.manifest_sha256
                    or grouped_split_manifest_checksum(stored) != row.manifest_sha256
                ):
                    raise Conflict("stored split failed digest validation")
                if row.manifest_sha256 != split.manifest_sha256:
                    raise Conflict("split ID already has different frozen assignments")
                return row.split_json
            try:
                await connection.execute(
                    insert(trajectory_splits).values(
                        tenant_id=tenant_id,
                        split_id=split.split_id,
                        manifest_sha256=split.manifest_sha256,
                        split_json=payload,
                        created_at=datetime.now(timezone.utc).isoformat(),
                        purged_at=None,
                    )
                )
            except IntegrityError as exc:
                raise Conflict("split ID already exists") from exc
        return payload

    async def get(self, tenant_id: str, split_id: str) -> dict | None:
        async with self.engine.connect() as connection:
            await set_tenant_context(connection, tenant_id)
            result = await connection.execute(
                select(
                    trajectory_splits.c.manifest_sha256,
                    trajectory_splits.c.split_json,
                    trajectory_splits.c.purged_at,
                ).where(
                    trajectory_splits.c.tenant_id == tenant_id,
                    trajectory_splits.c.split_id == split_id,
                )
            )
            row = result.one_or_none()
            if row is None or row.purged_at is not None:
                return None
            document = row.split_json
            if not isinstance(document, dict):
                return None
            try:
                split = GroupedSplit.model_validate(document)
            except (TypeError, ValueError):
                return None
            if (
                split.tenant_id != tenant_id
                or split.split_id != split_id
                or split.manifest_sha256 != row.manifest_sha256
                or grouped_split_manifest_checksum(split) != row.manifest_sha256
            ):
                return None
            families = set(split.train_source_families) | set(split.holdout_source_families)
            if not families:
                return None
            registered = set((await connection.execute(
                select(source_family_registrations.c.source_family_id).where(
                    source_family_registrations.c.tenant_id == tenant_id,
                    source_family_registrations.c.source_family_id.in_(families),
                )
            )).scalars().all())
            withdrawn = set((await connection.execute(
                select(source_family_withdrawals.c.source_family_id).where(
                    source_family_withdrawals.c.tenant_id == tenant_id,
                    source_family_withdrawals.c.source_family_id.in_(families),
                )
            )).scalars().all())
            return document if registered == families else None

    async def purge_source_family(self, tenant_id: str, source_family_id: str) -> dict:
        """Scrub frozen split payloads that contain a withdrawn family."""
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
                raise ValueError("split purge requires a withdrawn source family")
            rows = (
                await connection.execute(
                    select(
                        trajectory_splits.c.split_id,
                        trajectory_splits.c.manifest_sha256,
                        trajectory_splits.c.split_json,
                        trajectory_splits.c.purged_at,
                    ).where(trajectory_splits.c.tenant_id == tenant_id)
                )
            ).mappings().all()
        candidates = []
        review_ids = []
        for row in rows:
            document = row["split_json"]
            if row["purged_at"] is not None:
                if document != {}:
                    review_ids.append(row["split_id"])
                continue
            if not isinstance(document, dict):
                review_ids.append(row["split_id"])
                continue
            train_families = document.get("train_source_families")
            holdout_families = document.get("holdout_source_families")
            if not isinstance(train_families, list) or not isinstance(holdout_families, list):
                review_ids.append(row["split_id"])
            elif source_family_id in train_families or source_family_id in holdout_families:
                candidates.append(row)
        purged_ids = []
        changed = 0
        for row in candidates:
            async with self.engine.begin() as connection:
                await set_tenant_context(connection, tenant_id)
                result = await connection.execute(
                    update(trajectory_splits)
                    .where(
                        trajectory_splits.c.tenant_id == tenant_id,
                        trajectory_splits.c.split_id == row["split_id"],
                        trajectory_splits.c.manifest_sha256 == row["manifest_sha256"],
                        trajectory_splits.c.purged_at.is_(None),
                    )
                    .values(
                        split_json={},
                        manifest_sha256=tombstone_digest(
                            "split", tenant_id, row["split_id"], purged_at
                        ),
                        purged_at=purged_at,
                    )
                    .returning(trajectory_splits.c.split_id)
                )
                if result.scalar_one_or_none() is not None:
                    purged_ids.append(row["split_id"])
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
