"""Durable, low-cardinality, tenant-scoped pilot telemetry."""

from sqlalchemy import Column, ForeignKeyConstraint, Integer, String, Table, select
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from packages.core.database import metadata, records, set_tenant_context


study_telemetry_legacy = Table(
    "study_telemetry_legacy",
    metadata,
    Column("tenant_id", String, primary_key=True),
    Column("event", String, primary_key=True),
    Column("count", Integer, nullable=False, default=0),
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
