"""Tenant-scoped SLO transition notifications with a durable retry outbox."""

import asyncio
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
import logging
from uuid import uuid4

import httpx
from sqlalchemy import (
    Column,
    Index,
    Integer,
    JSON,
    String,
    Table,
    delete,
    or_,
    select,
    update,
)
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from packages.core.database import metadata, set_tenant_context
from .service_telemetry import evaluate_slo

logger = logging.getLogger(__name__)


slo_alert_state = Table(
    "service_slo_alert_state",
    metadata,
    Column("tenant_id", String, primary_key=True),
    Column("state", String(16), nullable=False),
    Column("updated_at", String(40), nullable=False),
)

slo_alert_outbox = Table(
    "service_slo_alert_outbox",
    metadata,
    Column("event_id", String(32), primary_key=True),
    Column("tenant_id", String, nullable=False),
    Column("state", String(16), nullable=False),
    Column("payload", JSON, nullable=False),
    Column("created_at", String(40), nullable=False),
    Column("attempt_count", Integer, nullable=False, default=0),
    Column("next_attempt_at", String(40), nullable=False),
    Column("lease_until", String(40), nullable=True),
    Column("delivered_at", String(40), nullable=True),
    Column("last_error_code", String(64), nullable=True),
)
Index(
    "ix_service_slo_alert_outbox_delivery",
    slo_alert_outbox.c.tenant_id,
    slo_alert_outbox.c.delivered_at,
    slo_alert_outbox.c.next_attempt_at,
)


class ServiceSloAlertDispatcher:
    """Observe alert state changes and deliver minimal signed webhook events."""

    def __init__(self, engine, telemetry, thresholds: dict, webhooks: dict):
        self.engine = engine
        self.telemetry = telemetry
        self.thresholds = thresholds
        self.webhooks = webhooks
        self._client: httpx.AsyncClient | None = None

    async def observe(self, tenant: str) -> dict:
        snapshot = await self.telemetry.snapshot(tenant)
        evaluation = evaluate_slo(snapshot, self.thresholds[tenant])
        state = evaluation["state"]
        now = _now()
        async with self.engine.begin() as connection:
            await set_tenant_context(connection, tenant)
            dialect = connection.dialect.name
            insert = (
                postgres_insert(slo_alert_state)
                if dialect == "postgresql"
                else sqlite_insert(slo_alert_state)
            )
            await connection.execute(
                insert.values(tenant_id=tenant, state="ok", updated_at=now)
                .on_conflict_do_nothing(index_elements=[slo_alert_state.c.tenant_id])
            )
            current = (
                await connection.execute(
                    select(slo_alert_state.c.state)
                    .where(slo_alert_state.c.tenant_id == tenant)
                    .with_for_update()
                )
            ).scalar_one()
            previous = current
            if current != state:
                await connection.execute(
                    update(slo_alert_state)
                    .where(slo_alert_state.c.tenant_id == tenant)
                    .values(state=state, updated_at=now)
                )
                if current == "firing" or state == "firing":
                    event_state = "firing" if state == "firing" else "resolved"
                    payload = {
                        "schema": "service-slo-alert/v1",
                        "event_id": uuid4().hex,
                        "tenant_id": tenant,
                        "state": event_state,
                        "observed_at": now,
                        "violations": evaluation["violations"] if state == "firing" else [],
                    }
                    await connection.execute(
                        slo_alert_outbox.insert().values(
                            event_id=payload["event_id"],
                            tenant_id=tenant,
                            state=event_state,
                            payload=payload,
                            created_at=now,
                            attempt_count=0,
                            next_attempt_at=now,
                        )
                    )
        return {"previous_state": previous, "state": state, "violations": evaluation["violations"]}

    async def run_once(self) -> None:
        for tenant in sorted(set(self.thresholds) & set(self.webhooks)):
            try:
                await self.observe(tenant)
                await self._deliver_ready(tenant)
                await self.purge_expired_events(tenant)
            except Exception as exc:
                logger.warning("SLO alert cycle failed (%s)", type(exc).__name__)

    async def run_worker(self, interval_seconds: int = 60) -> None:
        async with httpx.AsyncClient(timeout=httpx.Timeout(5.0, connect=2.0)) as client:
            self._client = client
            try:
                while True:
                    await self.run_once()
                    await asyncio.sleep(interval_seconds)
            finally:
                self._client = None

    async def delivery_status(self, tenant: str) -> dict:
        async with self.engine.connect() as connection:
            await set_tenant_context(connection, tenant)
            state = (
                await connection.execute(
                    select(slo_alert_state.c.state).where(
                        slo_alert_state.c.tenant_id == tenant
                    )
                )
            ).scalar_one_or_none()
            rows = (
                await connection.execute(
                    select(
                        slo_alert_outbox.c.delivered_at,
                        slo_alert_outbox.c.last_error_code,
                    )
                    .where(slo_alert_outbox.c.tenant_id == tenant)
                    .order_by(slo_alert_outbox.c.created_at.desc())
                    .limit(1)
                )
            ).first()
            pending = (
                await connection.execute(
                    select(slo_alert_outbox.c.event_id).where(
                        slo_alert_outbox.c.tenant_id == tenant,
                        slo_alert_outbox.c.delivered_at.is_(None),
                    )
                )
            ).all()
        return {
            "configured": tenant in self.webhooks,
            "state": state or "unknown",
            "pending_events": len(pending),
            "last_delivery": "delivered" if rows and rows.delivered_at else "pending" if rows else "none",
            "last_error_code": rows.last_error_code if rows else None,
        }

    async def purge_expired_events(self, tenant: str, *, before: str | None = None) -> int:
        if before is None:
            before = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
        async with self.engine.begin() as connection:
            await set_tenant_context(connection, tenant)
            result = await connection.execute(
                delete(slo_alert_outbox).where(
                    slo_alert_outbox.c.tenant_id == tenant,
                    slo_alert_outbox.c.delivered_at.is_not(None),
                    slo_alert_outbox.c.created_at < before,
                )
            )
        return result.rowcount or 0

    async def _deliver_ready(self, tenant: str) -> None:
        while True:
            event = await self._claim_next(tenant)
            if event is None:
                return
            await self._deliver(tenant, event)

    async def _claim_next(self, tenant: str):
        now_dt = datetime.now(timezone.utc)
        now = now_dt.isoformat()
        lease_until = (now_dt + timedelta(seconds=30)).isoformat()
        async with self.engine.begin() as connection:
            await set_tenant_context(connection, tenant)
            event = (
                await connection.execute(
                    select(
                        slo_alert_outbox.c.event_id,
                        slo_alert_outbox.c.payload,
                        slo_alert_outbox.c.attempt_count,
                    )
                    .where(
                        slo_alert_outbox.c.tenant_id == tenant,
                        slo_alert_outbox.c.delivered_at.is_(None),
                        slo_alert_outbox.c.next_attempt_at <= now,
                        or_(
                            slo_alert_outbox.c.lease_until.is_(None),
                            slo_alert_outbox.c.lease_until <= now,
                        ),
                    )
                    .order_by(slo_alert_outbox.c.created_at)
                    .limit(1)
                    .with_for_update(skip_locked=True)
                )
            ).first()
            if event is None:
                return None
            claimed = await connection.execute(
                update(slo_alert_outbox)
                .where(
                    slo_alert_outbox.c.event_id == event.event_id,
                    slo_alert_outbox.c.delivered_at.is_(None),
                    or_(
                        slo_alert_outbox.c.lease_until.is_(None),
                        slo_alert_outbox.c.lease_until <= now,
                    ),
                )
                .values(
                    lease_until=lease_until,
                    attempt_count=slo_alert_outbox.c.attempt_count + 1,
                )
            )
            if claimed.rowcount != 1:
                return None
        return {
            "event_id": event.event_id,
            "payload": event.payload,
            "attempt_count": event.attempt_count + 1,
        }

    async def _deliver(self, tenant: str, event: dict) -> None:
        config = self.webhooks[tenant]
        body = json.dumps(event["payload"], sort_keys=True, separators=(",", ":")).encode()
        signature = hmac.new(config["secret"].encode(), body, hashlib.sha256).hexdigest()
        code = None
        try:
            if self._client is None:
                raise RuntimeError("alert HTTP client is unavailable")
            response = await self._client.post(
                config["url"],
                content=body,
                headers={
                    "Content-Type": "application/json",
                    "Idempotency-Key": event["event_id"],
                    "X-AgentOS-Signature": f"sha256={signature}",
                },
            )
            if not response.is_success:
                code = f"http_{response.status_code}"
                delivered_at = None
            else:
                delivered_at = _now()
        except Exception as exc:
            code = type(exc).__name__[:64]
            delivered_at = None
        now = datetime.now(timezone.utc)
        next_attempt_at = None
        if delivered_at is None:
            delay = min(3600, 15 * (2 ** min(event["attempt_count"] - 1, 8)))
            next_attempt_at = (now + timedelta(seconds=delay)).isoformat()
        async with self.engine.begin() as connection:
            await set_tenant_context(connection, tenant)
            await connection.execute(
                update(slo_alert_outbox)
                .where(slo_alert_outbox.c.event_id == event["event_id"])
                .values(
                    delivered_at=delivered_at,
                    lease_until=None,
                    next_attempt_at=next_attempt_at or _now(),
                    last_error_code=code,
                )
            )


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()
