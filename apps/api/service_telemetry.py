"""Tenant-scoped durable request metrics for pilot SLO review."""

import asyncio
from datetime import datetime, timezone
import logging

from sqlalchemy import Column, Integer, String, Table, delete, func, select
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from packages.core.database import metadata, set_tenant_context

logger = logging.getLogger(__name__)


def evaluate_slo(snapshot: dict, thresholds: dict) -> dict:
    """Evaluate explicitly configured service thresholds without inventing defaults."""
    if not thresholds:
        return {"state": "unconfigured", "violations": []}

    violations = []
    max_error_rate = thresholds.get("max_server_error_rate")
    if max_error_rate is not None and snapshot["server_error_rate"] > max_error_rate:
        violations.append(
            {
                "metric": "server_error_rate",
                "observed": snapshot["server_error_rate"],
                "threshold": max_error_rate,
            }
        )
    max_mean_duration = thresholds.get("max_mean_duration_ms")
    if max_mean_duration is not None and snapshot["mean_duration_ms"] > max_mean_duration:
        violations.append(
            {
                "metric": "mean_duration_ms",
                "observed": snapshot["mean_duration_ms"],
                "threshold": max_mean_duration,
            }
        )
    max_age = thresholds.get("max_metric_age_minutes")
    if max_age is not None:
        last = snapshot["last_observed_minute"]
        current = int(datetime.now(timezone.utc).timestamp() // 60)
        age = current - last if last is not None else None
        if age is None or age > max_age:
            violations.append(
                {
                    "metric": "telemetry_age_minutes",
                    "observed": age,
                    "threshold": max_age,
                }
            )
    for metric, threshold_key in (
        ("import_age_seconds", "max_import_age_seconds"),
        ("review_queue_depth", "max_review_queue_depth"),
        ("oldest_review_age_seconds", "max_oldest_review_age_seconds"),
    ):
        threshold = thresholds.get(threshold_key)
        observed = snapshot.get(metric)
        if threshold is not None and (observed is None or observed > threshold):
            violations.append(
                {"metric": metric, "observed": observed, "threshold": threshold}
            )
    return {"state": "firing" if violations else "ok", "violations": violations}


service_request_telemetry = Table(
    "service_request_telemetry",
    metadata,
    Column("tenant_id", String, primary_key=True),
    Column("route", String(256), primary_key=True),
    Column("minute_bucket", Integer, primary_key=True),
    Column("request_count", Integer, nullable=False, default=0),
    Column("error_count", Integer, nullable=False, default=0),
    Column("duration_ms_total", Integer, nullable=False, default=0),
    Column("duration_ms_max", Integer, nullable=False, default=0),
)

vaultops_operational_health = Table(
    "vaultops_operational_health",
    metadata,
    Column("tenant_id", String, primary_key=True),
    Column("tickets_exported_at", String(40), nullable=False),
    Column("billing_exported_at", String(40), nullable=False),
    Column("pending_review_count", Integer, nullable=False),
    Column("oldest_review_updated_at", String(40), nullable=True),
    Column("recorded_at", String(40), nullable=False),
)


class ServiceTelemetry:
    """Aggregate bounded route metrics without storing request or response data."""

    def __init__(self, engine):
        self.engine = engine

    async def record_import_queue_snapshot(
        self, tenant: str, snapshots, cases: list[dict]
    ) -> dict:
        """Persist low-cardinality freshness and review-queue signals for one import."""
        now = datetime.now(timezone.utc)
        pending = [case for case in cases if case.get("queue_state") == "review"]
        opened = [
            row.updated_at
            for case in pending
            for row in [*case.get("tickets", []), *case.get("refunds", [])]
        ]
        oldest = min(opened).astimezone(timezone.utc) if opened else None
        tickets_at = snapshots.tickets.exported_at.astimezone(timezone.utc)
        billing_at = snapshots.billing.exported_at.astimezone(timezone.utc)
        payload = {
            "tenant_id": tenant,
            "tickets_exported_at": tickets_at.isoformat(),
            "billing_exported_at": billing_at.isoformat(),
            "pending_review_count": len(pending),
            "oldest_review_updated_at": oldest.isoformat() if oldest else None,
            "recorded_at": now.isoformat(),
        }
        dialect = self.engine.dialect.name
        constructor = postgres_insert if dialect == "postgresql" else sqlite_insert
        async with self.engine.begin() as connection:
            await set_tenant_context(connection, tenant)
            statement = constructor(vaultops_operational_health).values(**payload)
            await connection.execute(
                statement.on_conflict_do_update(
                    index_elements=[vaultops_operational_health.c.tenant_id],
                    set_={key: value for key, value in payload.items() if key != "tenant_id"},
                )
            )
        return _operational_metrics(payload, now)

    async def record(self, tenant: str, route: str, status_code: int, duration_ms: int):
        route = route[:256] or "/unmatched"
        minute = int(datetime.now(timezone.utc).timestamp() // 60)
        async with self.engine.begin() as connection:
            await set_tenant_context(connection, tenant)
            dialect = connection.dialect.name
            if dialect == "postgresql":
                statement = postgres_insert(service_request_telemetry)
                maximum = func.greatest(
                    service_request_telemetry.c.duration_ms_max,
                    max(0, int(duration_ms)),
                )
            elif dialect == "sqlite":
                statement = sqlite_insert(service_request_telemetry)
                maximum = func.max(
                    service_request_telemetry.c.duration_ms_max,
                    max(0, int(duration_ms)),
                )
            else:
                raise RuntimeError("Unsupported service telemetry database dialect")
            statement = statement.values(
                tenant_id=tenant,
                route=route,
                minute_bucket=minute,
                request_count=1,
                error_count=int(status_code >= 500),
                duration_ms_total=max(0, int(duration_ms)),
                duration_ms_max=max(0, int(duration_ms)),
            )
            statement = statement.on_conflict_do_update(
                index_elements=[
                    service_request_telemetry.c.tenant_id,
                    service_request_telemetry.c.route,
                    service_request_telemetry.c.minute_bucket,
                ],
                set_={
                    "request_count": service_request_telemetry.c.request_count + 1,
                    "error_count": service_request_telemetry.c.error_count
                    + int(status_code >= 500),
                    "duration_ms_total": service_request_telemetry.c.duration_ms_total
                    + max(0, int(duration_ms)),
                    "duration_ms_max": maximum,
                },
            )
            await connection.execute(statement)

    async def purge_expired(self, tenant: str, *, now_minute: int | None = None) -> int:
        if now_minute is None:
            now_minute = int(datetime.now(timezone.utc).timestamp() // 60)
        cutoff = now_minute - 30 * 1440
        cutoff_time = (
            datetime.fromtimestamp(cutoff * 60, timezone.utc).isoformat()
        )
        async with self.engine.begin() as connection:
            await set_tenant_context(connection, tenant)
            result = await connection.execute(
                delete(service_request_telemetry).where(
                    service_request_telemetry.c.tenant_id == tenant,
                    service_request_telemetry.c.minute_bucket < cutoff,
                )
            )
            operational = await connection.execute(
                delete(vaultops_operational_health).where(
                    vaultops_operational_health.c.tenant_id == tenant,
                    vaultops_operational_health.c.recorded_at < cutoff_time,
                )
            )
        return (result.rowcount or 0) + (operational.rowcount or 0)

    async def run_retention_worker(self, tenants: list[str]):
        while True:
            for tenant in tenants:
                try:
                    await self.purge_expired(tenant)
                except Exception:
                    logger.exception("Failed to expire tenant service telemetry")
            await asyncio.sleep(3600)

    async def snapshot(self, tenant: str, *, window_minutes: int = 60):
        now_minute = int(datetime.now(timezone.utc).timestamp() // 60)
        first_minute = now_minute - window_minutes + 1
        async with self.engine.connect() as connection:
            await set_tenant_context(connection, tenant)
            row = (
                await connection.execute(
                    select(
                        func.coalesce(func.sum(service_request_telemetry.c.request_count), 0),
                        func.coalesce(func.sum(service_request_telemetry.c.error_count), 0),
                        func.coalesce(func.sum(service_request_telemetry.c.duration_ms_total), 0),
                        func.coalesce(func.max(service_request_telemetry.c.duration_ms_max), 0),
                        func.max(service_request_telemetry.c.minute_bucket),
                    ).where(
                        service_request_telemetry.c.tenant_id == tenant,
                        service_request_telemetry.c.minute_bucket >= first_minute,
                        service_request_telemetry.c.minute_bucket <= now_minute,
                    )
                )
            ).one()
        requests, errors, duration_total, duration_max, last_minute = row
        return {
            "window_minutes": window_minutes,
            "request_count": int(requests),
            "server_error_count": int(errors),
            "server_error_rate": float(errors / requests) if requests else 0.0,
            "mean_duration_ms": float(duration_total / requests) if requests else 0.0,
            "max_duration_ms": int(duration_max),
            "last_observed_minute": int(last_minute) if last_minute is not None else None,
            **await self.operational_snapshot(tenant),
        }

    async def operational_snapshot(self, tenant: str) -> dict:
        async with self.engine.connect() as connection:
            await set_tenant_context(connection, tenant)
            row = (
                await connection.execute(
                    select(vaultops_operational_health).where(
                        vaultops_operational_health.c.tenant_id == tenant
                    )
                )
            ).mappings().first()
        if row is None:
            return {
                "tickets_import_age_seconds": None,
                "billing_import_age_seconds": None,
                "import_age_seconds": None,
                "review_queue_depth": None,
                "oldest_review_age_seconds": None,
                "operational_snapshot_at": None,
            }
        return _operational_metrics(row, datetime.now(timezone.utc))


def _operational_metrics(payload, now: datetime) -> dict:
    tickets_at = datetime.fromisoformat(payload["tickets_exported_at"])
    billing_at = datetime.fromisoformat(payload["billing_exported_at"])
    tickets_age = max(0, int((now - tickets_at).total_seconds()))
    billing_age = max(0, int((now - billing_at).total_seconds()))
    oldest = payload["oldest_review_updated_at"]
    oldest_age = (
        max(0, int((now - datetime.fromisoformat(oldest)).total_seconds()))
        if oldest
        else 0
    )
    return {
        "tickets_import_age_seconds": tickets_age,
        "billing_import_age_seconds": billing_age,
        "import_age_seconds": max(tickets_age, billing_age),
        "review_queue_depth": int(payload["pending_review_count"]),
        "oldest_review_age_seconds": oldest_age,
        "operational_snapshot_at": payload["recorded_at"],
    }
