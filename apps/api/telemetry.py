"""Durable, low-cardinality, tenant-scoped pilot telemetry."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256

from sqlalchemy import Column, ForeignKeyConstraint, Integer, String, Table, delete, select
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from packages.core.database import metadata, records, set_tenant_context


study_telemetry_legacy = Table(
    "study_telemetry_legacy",
    metadata,
    Column("tenant_id", String, primary_key=True),
    Column("event", String, primary_key=True),
    Column("count", Integer, nullable=False, default=0),
    Column("migrated_at", String, nullable=True),
)

study_telemetry = Table(
    "study_telemetry",
    metadata,
    Column("tenant_id", String, primary_key=True),
    Column("study_key", String, primary_key=True),
    Column("event", String, primary_key=True),
    Column("count", Integer, nullable=False, default=0),
    ForeignKeyConstraint(
        ["tenant_id", "study_key"],
        ["run_journal.tenant", "run_journal.id"],
        ondelete="CASCADE",
    ),
)


class PilotTelemetry:
    """Persist aggregate counters so restarts and multiple workers agree."""

    def __init__(self, engine):
        self.engine = engine

    async def increment(self, event, tenant, study_id):
        if event not in {
            "enrollment", "evidence", "judgment", "seal", "export", "rejection"
        }:
            raise ValueError("Unknown pilot telemetry event")
        async with self.engine.begin() as connection:
            await set_tenant_context(connection, tenant)
            study_key = "blind-study-" + study_id
            if not await connection.scalar(
                select(records.c.id).where(
                    records.c.tenant == tenant, records.c.id == study_key
                )
            ):
                raise ValueError("Cannot record telemetry for a missing study")
            dialect = connection.dialect.name
            if dialect == "postgresql":
                statement = postgres_insert(study_telemetry)
            elif dialect == "sqlite":
                statement = sqlite_insert(study_telemetry)
            else:
                raise RuntimeError("Unsupported telemetry database dialect")
            statement = statement.values(
                tenant_id=tenant,
                study_key=study_key,
                event=event,
                count=1,
            )
            statement = statement.on_conflict_do_update(
                index_elements=[
                    study_telemetry.c.tenant_id,
                    study_telemetry.c.study_key,
                    study_telemetry.c.event,
                ],
                set_={"count": study_telemetry.c.count + 1},
            )
            await connection.execute(statement)

    async def snapshot(self, tenant, study_id):
        async with self.engine.connect() as connection:
            await set_tenant_context(connection, tenant)
            rows = (
                await connection.execute(
                    select(study_telemetry.c.event, study_telemetry.c.count).where(
                        study_telemetry.c.tenant_id == tenant,
                        study_telemetry.c.study_key == "blind-study-" + study_id,
                    )
                )
            ).all()
        counts = {event: count for event, count in rows}
        return {
            "enrollments": counts.get("enrollment", 0),
            "evidence_opened": counts.get("evidence", 0),
            "judgments_recorded": counts.get("judgment", 0),
            "seals": counts.get("seal", 0),
            "exports": counts.get("export", 0),
            "rejections": counts.get("rejection", 0),
        }


async def purge_legacy_study_telemetry(
    engine, tenant, *, retention_days, now=None, apply=False
):
    """Purge unbound counters after an owner-approved migration-age horizon."""
    async with engine.connect() as connection:
        await set_tenant_context(connection, tenant)
        rows = (
            await connection.execute(
                select(
                    study_telemetry_legacy.c.event,
                    study_telemetry_legacy.c.migrated_at,
                ).where(study_telemetry_legacy.c.tenant_id == tenant)
            )
        ).all()

    if retention_days is None:
        return {
            "status": "complete" if not rows else "not_configured",
            "mode": "apply" if apply else "dry_run",
            "retention_days": None,
            "candidate_count": 0,
            "candidate_event_ids_sha256": sha256(b"").hexdigest(),
            "deleted": 0,
            "deleted_event_ids_sha256": sha256(b"").hexdigest(),
            "invalid_or_missing_migrated_at": 0,
        }
    if type(retention_days) is not int or not 1 <= retention_days <= 36500:
        return {"status": "review_required", "error": "invalid_retention_days"}
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        raise ValueError("purge time must include a timezone")
    cutoff = current.astimezone(timezone.utc) - timedelta(days=retention_days)

    candidates = []
    invalid = 0
    for event, migrated_at in rows:
        try:
            adopted = migrated_at
            if isinstance(adopted, str):
                adopted = datetime.fromisoformat(adopted.replace("Z", "+00:00"))
            if adopted.tzinfo is None or adopted.utcoffset() is None:
                raise ValueError("migration timestamp lacks timezone")
        except (AttributeError, TypeError, ValueError):
            invalid += 1
            continue
        if adopted.astimezone(timezone.utc) <= cutoff:
            candidates.append((event, migrated_at))

    deleted_events = []
    if apply and candidates:
        async with engine.begin() as connection:
            await set_tenant_context(connection, tenant)
            for event, migrated_at in candidates:
                result = await connection.execute(
                    delete(study_telemetry_legacy).where(
                        study_telemetry_legacy.c.tenant_id == tenant,
                        study_telemetry_legacy.c.event == event,
                        study_telemetry_legacy.c.migrated_at == migrated_at,
                    )
                )
                if result.rowcount == 1:
                    deleted_events.append(event)

    digest = sha256("\n".join(sorted(event for event, _ in candidates)).encode()).hexdigest()
    return {
        "status": "review_required" if invalid else "complete",
        "mode": "apply" if apply else "dry_run",
        "retention_days": retention_days,
        "cutoff": cutoff.isoformat(),
        "candidate_count": len(candidates),
        "candidate_event_ids_sha256": digest,
        "deleted": len(deleted_events),
        "deleted_event_ids_sha256": sha256("\n".join(sorted(deleted_events)).encode()).hexdigest(),
        "invalid_or_missing_migrated_at": invalid,
    }
