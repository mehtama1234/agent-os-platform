"""Tenant-scoped persistence for frozen, explicitly unverified split artifacts."""

from datetime import datetime, timezone

from sqlalchemy import JSON, Column, MetaData, String, Table, insert, select
from sqlalchemy.exc import IntegrityError

from packages.core.database import Conflict, set_tenant_context
from .split_registry import GroupedSplit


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
        payload = split.model_dump(mode="json")
        async with self.engine.begin() as connection:
            await set_tenant_context(connection, tenant_id)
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
                    trajectory_splits.c.split_json,
                    trajectory_splits.c.purged_at,
                ).where(
                    trajectory_splits.c.tenant_id == tenant_id,
                    trajectory_splits.c.split_id == split_id,
                )
            )
            row = result.one_or_none()
            return (
                row.split_json if row is not None and row.purged_at is None else None
            )
