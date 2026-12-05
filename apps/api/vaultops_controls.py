"""Tenant-owned VaultOps dispatch stop state and append-only control audit."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import Column, Integer, PrimaryKeyConstraint, String, Table

from packages.core.database import PilotDatabase, metadata


write_controls = Table(
    "vaultops_write_controls",
    metadata,
    Column("tenant_id", String, primary_key=True),
    Column("disabled", Integer, nullable=False),
    Column("updated_at", String, nullable=False),
    Column("updated_by", String, nullable=False),
    Column("reason", String(512), nullable=False),
)

write_control_events = Table(
    "vaultops_write_control_events",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("event_id", String(32), nullable=False),
    Column("disabled", Integer, nullable=False),
    Column("created_at", String, nullable=False),
    Column("actor", String, nullable=False),
    Column("reason", String(512), nullable=False),
    PrimaryKeyConstraint("tenant_id", "event_id"),
)


class VaultOpsWriteControls:
    """Read and update a tenant's write stop control through the shared database."""

    def __init__(self, url: str):
        self.database = PilotDatabase(url)

    def is_disabled(self, tenant_id: str) -> bool:
        state = self.get(tenant_id, event_limit=0)
        return bool(state["disabled"])

    def get(self, tenant_id: str, *, event_limit: int = 100) -> dict:
        with self.database.connect(tenant_id) as connection:
            row = connection.execute(
                "SELECT disabled, updated_at, updated_by, reason "
                "FROM vaultops_write_controls WHERE tenant_id = ?",
                (tenant_id,),
            ).fetchone()
            events = connection.execute(
                "SELECT event_id, disabled, created_at, actor, reason "
                "FROM vaultops_write_control_events WHERE tenant_id = ? "
                "ORDER BY created_at DESC LIMIT ?",
                (tenant_id, max(0, min(event_limit, 100))),
            ).fetchall()
        return {
            "disabled": bool(row["disabled"]) if row else False,
            "updated_at": row["updated_at"] if row else None,
            "updated_by": row["updated_by"] if row else None,
            "reason": row["reason"] if row else None,
            "in_flight_requests_may_finish": True,
            "events": [
                {
                    "event_id": event["event_id"],
                    "disabled": bool(event["disabled"]),
                    "created_at": event["created_at"],
                    "actor": event["actor"],
                    "reason": event["reason"],
                }
                for event in events
            ],
        }

    def set(self, tenant_id: str, *, disabled: bool, actor: str, reason: str) -> dict:
        created_at = datetime.now(timezone.utc).isoformat()
        event_id = uuid4().hex
        with self.database.connect(tenant_id) as connection:
            connection.execute(
                "INSERT INTO vaultops_write_controls "
                "(tenant_id, disabled, updated_at, updated_by, reason) "
                "VALUES (?, ?, ?, ?, ?) ON CONFLICT (tenant_id) DO UPDATE SET "
                "disabled = excluded.disabled, updated_at = excluded.updated_at, "
                "updated_by = excluded.updated_by, reason = excluded.reason",
                (tenant_id, int(disabled), created_at, actor, reason),
            )
            connection.execute(
                "INSERT INTO vaultops_write_control_events "
                "(tenant_id, event_id, disabled, created_at, actor, reason) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (tenant_id, event_id, int(disabled), created_at, actor, reason),
            )
        return self.get(tenant_id)
