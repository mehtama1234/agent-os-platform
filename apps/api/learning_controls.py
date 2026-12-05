"""Tenant-scoped durable stop control for model and learning publication."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import Column, Integer, PrimaryKeyConstraint, String, Table

from packages.core.database import PilotDatabase, metadata


learning_controls = Table(
    "learning_controls",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("disabled", Integer, nullable=False),
    Column("updated_at", String, nullable=False),
    Column("updated_by", String, nullable=False),
    Column("reason", String(512), nullable=False),
    PrimaryKeyConstraint("tenant_id"),
)
learning_control_events = Table(
    "learning_control_events",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("event_id", String(32), nullable=False),
    Column("disabled", Integer, nullable=False),
    Column("created_at", String, nullable=False),
    Column("actor", String, nullable=False),
    Column("reason", String(512), nullable=False),
    PrimaryKeyConstraint("tenant_id", "event_id"),
)


class LearningControls:
    def __init__(self, url: str):
        self.database = PilotDatabase(url)

    def get(self, tenant_id: str, event_limit: int = 50) -> dict:
        with self.database.connect(tenant_id) as connection:
            state = connection.execute(
                "SELECT disabled, updated_at, updated_by, reason "
                "FROM learning_controls WHERE tenant_id = ?", (tenant_id,)
            ).fetchone()
            events = connection.execute(
                "SELECT event_id, disabled, created_at, actor, reason "
                "FROM learning_control_events WHERE tenant_id = ? "
                "ORDER BY created_at DESC LIMIT ?", (tenant_id, max(0, min(event_limit, 100)))
            ).fetchall()
        return {
            "disabled": bool(state["disabled"]) if state else False,
            "updated_at": state["updated_at"] if state else None,
            "updated_by": state["updated_by"] if state else None,
            "reason": state["reason"] if state else None,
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

    def is_disabled(self, tenant_id: str) -> bool:
        return self.get(tenant_id, 0)["disabled"]

    def set(self, tenant_id: str, disabled: bool, actor: str, reason: str) -> dict:
        now = datetime.now(timezone.utc).isoformat()
        with self.database.connect(tenant_id) as connection:
            connection.execute(
                "INSERT INTO learning_controls "
                "(tenant_id, disabled, updated_at, updated_by, reason) VALUES (?, ?, ?, ?, ?) "
                "ON CONFLICT (tenant_id) DO UPDATE SET disabled=excluded.disabled, "
                "updated_at=excluded.updated_at, updated_by=excluded.updated_by, reason=excluded.reason",
                (tenant_id, int(disabled), now, actor, reason),
            )
            connection.execute(
                "INSERT INTO learning_control_events "
                "(tenant_id, event_id, disabled, created_at, actor, reason) VALUES (?, ?, ?, ?, ?, ?)",
                (tenant_id, uuid4().hex, int(disabled), now, actor, reason),
            )
        return self.get(tenant_id)
