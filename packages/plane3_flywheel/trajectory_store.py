"""Tenant-scoped durable storage for proposed trajectory manifests."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

from sqlalchemy import JSON, Column, ForeignKeyConstraint, MetaData, String, Table, insert, select
from sqlalchemy.exc import IntegrityError

from packages.core.database import set_tenant_context, Conflict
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


class TrajectoryStore:
    """Store claims as proposals; this store does not establish their truth."""

    def __init__(self, engine):
        self.engine = engine

    async def put(self, tenant_id: str, manifest: TrajectoryManifest) -> dict:
        if manifest.tenant_id != tenant_id:
            raise PermissionError("trajectory tenant must match authenticated tenant")
        payload = manifest.model_dump(mode="json")
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        checksum = hashlib.sha256(canonical.encode()).hexdigest()
        async with self.engine.begin() as connection:
            await set_tenant_context(connection, tenant_id)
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
                    trajectory_manifests.c.manifest_json,
                    trajectory_manifests.c.purged_at,
                ).where(
                    trajectory_manifests.c.tenant_id == tenant_id,
                    trajectory_manifests.c.trajectory_id == trajectory_id,
                )
            )
            row = result.one_or_none()
            return (
                row.manifest_json
                if row is not None and row.purged_at is None
                else None
            )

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
                    )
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
