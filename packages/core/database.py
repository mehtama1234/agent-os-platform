"""Tenant-filtered journal. Compare-and-swap commits state and its events together."""

from contextlib import contextmanager
import asyncio
import re
from pathlib import Path
from typing import Any

from sqlalchemy import (
    JSON,
    Column,
    CheckConstraint,
    Integer,
    MetaData,
    PrimaryKeyConstraint,
    String,
    Text,
    Float,
    ForeignKeyConstraint,
    Index,
    Table,
    UniqueConstraint,
    delete,
    insert,
    select,
    update,
)
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.ext.asyncio import create_async_engine


async def set_tenant_context(connection, tenant_id: str) -> None:
    """Set PostgreSQL RLS identity for this transaction; a no-op for SQLite."""
    if connection.dialect.name == "postgresql":
        await connection.execute(
            text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
            {"tenant_id": tenant_id},
        )


def _upgrade_schema(url: str) -> None:
    from alembic import command
    from alembic.config import Config

    config = Config(str(Path(__file__).resolve().parents[2] / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", sync_database_url(url).replace("%", "%%"))
    command.upgrade(config, "head")


SCHEMA_REVISION = "6a31d8f4c2b0"

metadata = MetaData()
records = Table(
    "run_journal",
    metadata,
    Column("tenant", String, primary_key=True),
    Column("id", String, primary_key=True),
    Column("revision", Integer, nullable=False),
    Column("document", JSON, nullable=False),
)

vaultops_case_exposures = Table(
    "vaultops_case_exposures",
    metadata,
    Column("tenant", String, nullable=False),
    Column("family", String, nullable=False),
    Column("created_at", String(40)),
    PrimaryKeyConstraint("tenant", "family"),
)

closed_loop_cycles = Table(
    "closed_loop_cycles",
    metadata,
    Column("cycle_id", String, nullable=False),
    Column("tenant_id", String, nullable=False, index=True),
    Column("source_family_id", String(256)),
    Column("charge_id", String, nullable=False),
    Column("as_of", String, nullable=False),
    Column("policy_doc_id", String, nullable=False),
    Column("policy_sha256", String(64), nullable=False),
    Column("cap_cents", Integer, nullable=False),
    Column("final_status", String, nullable=False),
    Column("total_refunded_cents", Integer, nullable=False),
    Column("kv_cache_hit_ratio", Float, nullable=False),
    Column("holdout_mcc", Float, nullable=False),
    Column("payload_json", Text, nullable=False),
    Column("created_at", String, nullable=False),
    Column("retention_until", String(40)),
    PrimaryKeyConstraint("tenant_id", "cycle_id"),
)

closed_loop_execution_intents = Table(
    "closed_loop_execution_intents",
    metadata,
    Column("tenant_id", String(256), nullable=False),
    Column("cycle_id", String(64), nullable=False),
    Column("request_sha256", String(64), nullable=False),
    Column("source_family_id", String(256)),
    Column("source_bindings_json", Text, nullable=False),
    Column("grant_bindings_json", Text, nullable=False),
    Column("vaultops_idempotency_key", String(128)),
    Column("status", String(32), nullable=False),
    Column("created_at", String(40), nullable=False),
    Column("updated_at", String(40), nullable=False),
    PrimaryKeyConstraint("tenant_id", "cycle_id"),
    UniqueConstraint("tenant_id", "request_sha256"),
)

closed_loop_intent_outcome_events = Table(
    "closed_loop_intent_outcome_events",
    metadata,
    Column("tenant_id", String(256), nullable=False),
    Column("event_id", String(64), nullable=False),
    Column("event_type", String(24), nullable=False),
    Column("cycle_id", String(64)),
    Column("submission_id", String(64)),
    Column("outcome", String(32)),
    Column("evidence_sha256", String(64)),
    Column("actor_id", String(256), nullable=False),
    Column("reason_code", String(64), nullable=False),
    Column("recorded_at", String(40), nullable=False),
    CheckConstraint(
        "event_type IN ('submitted', 'review_accepted', 'review_rejected')",
        name="ck_closed_loop_outcome_event_type",
    ),
    CheckConstraint(
        "(event_type = 'submitted' AND cycle_id IS NOT NULL AND submission_id IS NULL "
        "AND outcome IS NOT NULL "
        "AND outcome IN ('provider_succeeded', 'provider_absent', 'provider_failed', 'indeterminate') "
        "AND evidence_sha256 IS NOT NULL AND length(evidence_sha256) = 64) OR "
        "(event_type IN ('review_accepted', 'review_rejected') AND cycle_id IS NULL "
        "AND submission_id IS NOT NULL AND outcome IS NULL AND evidence_sha256 IS NULL)",
        name="ck_closed_loop_outcome_event_shape",
    ),
    PrimaryKeyConstraint("tenant_id", "event_id"),
    ForeignKeyConstraint(
        ["tenant_id", "submission_id"],
        ["closed_loop_intent_outcome_events.tenant_id", "closed_loop_intent_outcome_events.event_id"],
    ),
    ForeignKeyConstraint(
        ["tenant_id", "cycle_id"],
        ["closed_loop_execution_intents.tenant_id", "closed_loop_execution_intents.cycle_id"],
    ),
    UniqueConstraint("tenant_id", "submission_id", name="uq_closed_loop_outcome_review"),
    Index("ix_closed_loop_outcome_events_tenant_cycle", "tenant_id", "cycle_id"),
)

closed_loop_intent_outcome_event_tombstones = Table(
    "closed_loop_intent_outcome_event_tombstones",
    metadata,
    Column("tenant_id", String(256), nullable=False),
    Column("event_id", String(64), nullable=False),
    Column("payload_sha256", String(64), nullable=False),
    Column("purge_reason", String(32), nullable=False),
    Column("retention_days", Integer),
    Column("purged_at", String(40), nullable=False),
    CheckConstraint(
        "purge_reason IN ('retention_expired', 'grant_revoked')",
        name="ck_closed_loop_outcome_tombstone_reason",
    ),
    CheckConstraint(
        "length(payload_sha256) = 64 AND "
        "((purge_reason = 'retention_expired' AND retention_days BETWEEN 1 AND 36500) OR "
        "(purge_reason = 'grant_revoked' AND retention_days IS NULL))",
        name="ck_closed_loop_outcome_tombstone_shape",
    ),
    PrimaryKeyConstraint("tenant_id", "event_id"),
)

forgeproof_bundles = Table(
    "forgeproof_bundles",
    metadata,
    Column("bundle_id", String, nullable=False),
    Column("tenant_id", String, nullable=False, index=True),
    Column("task_id", String, nullable=False),
    Column("verified", Integer, nullable=False),
    Column("proof_sha256", String(64), nullable=False),
    Column("created_at", String, nullable=False),
    Column("retention_until", String(40)),
    Column("payload_json", Text, nullable=False),
    PrimaryKeyConstraint("tenant_id", "bundle_id"),
)

forgeproof_bundle_tombstones = Table(
    "forgeproof_bundle_tombstones",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("bundle_id", String, nullable=False),
    Column("proof_sha256", String(64), nullable=False),
    Column("source_family_id", String(256)),
    Column("purge_reason", String(40), nullable=False, server_default="retention_expired"),
    Column("purged_at", String(40), nullable=False),
    PrimaryKeyConstraint("tenant_id", "bundle_id"),
)

citedesk_evidence = Table(
    "citedesk_evidence",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("evidence_id", String(32), nullable=False),
    Column("schema_version", String(64), nullable=False),
    Column("source_ref", String(256), nullable=False),
    Column("source_family_id", String(256), nullable=False),
    Column("source_sha256", String(64), nullable=False),
    Column("authorization_sha256", String(64)),
    Column("receipt_sha256", String(64), nullable=False),
    Column("evaluation_grant_id", String(32), nullable=False),
    Column("retention_grant_id", String(32), nullable=False),
    Column("payload_ciphertext", Text),
    Column("created_at", String, nullable=False),
    Column("retention_until", String, nullable=False),
    Column("purged_at", String),
    Column("purged_reason", String(64)),
    ForeignKeyConstraint(
        ["tenant_id", "evaluation_grant_id"],
        ["purpose_consent_grants.tenant_id", "purpose_consent_grants.grant_id"],
    ),
    ForeignKeyConstraint(
        ["tenant_id", "retention_grant_id"],
        ["purpose_consent_grants.tenant_id", "purpose_consent_grants.grant_id"],
    ),
    PrimaryKeyConstraint("tenant_id", "evidence_id"),
)

# Immutable snapshots produced by the server-side four-product verifier.
trajectory_integrity_receipts = Table(
    "trajectory_integrity_receipts",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("trajectory_id", String, nullable=False),
    Column("receipt_id", String(32), nullable=False),
    Column("manifest_sha256", String(64), nullable=False),
    Column("receipt_sha256", String(64), nullable=False),
    Column("schema_version", String(64), nullable=False),
    Column("verifier_version", String(128), nullable=False),
    Column("checked_at", String, nullable=False),
    Column("retention_until", String(40)),
    Column("receipt_json", JSON, nullable=False),
    PrimaryKeyConstraint("tenant_id", "trajectory_id", "receipt_id"),
)
Index(
    "ix_trajectory_integrity_receipts_retention",
    trajectory_integrity_receipts.c.tenant_id,
    trajectory_integrity_receipts.c.retention_until,
)

trajectory_integrity_receipt_tombstones = Table(
    "trajectory_integrity_receipt_tombstones",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("receipt_id", String(32), nullable=False),
    Column("receipt_sha256", String(64), nullable=False),
    Column("purged_at", String(40), nullable=False),
    PrimaryKeyConstraint("tenant_id", "receipt_id"),
)

source_family_registrations = Table(
    "source_family_registrations",
    metadata,
    Column("tenant_id", String(256), nullable=False),
    Column("source_family_id", String(256), nullable=False),
    Column("authority_ref", String(512), nullable=False),
    Column("authority_sha256", String(64), nullable=False),
    Column("registered_by", String(256), nullable=False),
    Column("registered_at", String(40), nullable=False),
    Column("registration_sha256", String(64), nullable=False),
    CheckConstraint(
        "length(authority_sha256) = 64", name="ck_source_family_authority_digest_length"
    ),
    CheckConstraint(
        "length(registration_sha256) = 64", name="ck_source_family_registration_digest_length"
    ),
    PrimaryKeyConstraint("tenant_id", "source_family_id"),
)

source_family_members = Table(
    "source_family_members",
    metadata,
    Column("tenant_id", String(256), nullable=False),
    Column("source_family_id", String(256), nullable=False),
    Column("product", String(32), nullable=False),
    Column("record_id", String(256), nullable=False),
    Column("record_digest", String(64), nullable=False),
    Column("record_version", String(128), nullable=False),
    Column("source_ref", String(256)),
    Column("source_sha256", String(64)),
    CheckConstraint(
        "product IN ('forgeproof', 'vaultops', 'citedesk', 'scottystudio')",
        name="ck_source_family_member_product",
    ),
    CheckConstraint(
        "length(record_digest) = 64", name="ck_source_family_member_digest_length"
    ),
    CheckConstraint(
        "(source_ref IS NULL AND source_sha256 IS NULL) OR "
        "(source_ref IS NOT NULL AND source_sha256 IS NOT NULL AND length(source_sha256) = 64)",
        name="ck_source_family_member_source_binding_pair",
    ),
    ForeignKeyConstraint(
        ["tenant_id", "source_family_id"],
        ["source_family_registrations.tenant_id", "source_family_registrations.source_family_id"],
    ),
    PrimaryKeyConstraint("tenant_id", "source_family_id", "product", "record_id"),
    UniqueConstraint("tenant_id", "product", "record_id"),
)

source_family_withdrawals = Table(
    "source_family_withdrawals",
    metadata,
    Column("tenant_id", String(256), nullable=False),
    Column("source_family_id", String(256), nullable=False),
    Column("withdrawn_by", String(256), nullable=False),
    Column("withdrawn_at", String(40), nullable=False),
    Column("reason", String(1024), nullable=False),
    Column("withdrawal_sha256", String(64), nullable=False),
    CheckConstraint(
        "length(withdrawal_sha256) = 64", name="ck_source_family_withdrawal_digest_length"
    ),
    ForeignKeyConstraint(
        ["tenant_id", "source_family_id"],
        ["source_family_registrations.tenant_id", "source_family_registrations.source_family_id"],
    ),
    PrimaryKeyConstraint("tenant_id", "source_family_id"),
)

scottystudio_run_tombstones = Table(
    "scottystudio_run_tombstones",
    metadata,
    Column("tenant_id", String(256), nullable=False),
    Column("run_id", String(256), nullable=False),
    Column("source_family_id", String(256), nullable=False),
    Column("record_sha256", String(64), nullable=False),
    Column("record_version", String(128), nullable=False),
    Column("purge_reason", String(32), nullable=False),
    Column("purged_at", String(40), nullable=False),
    CheckConstraint("length(record_sha256) = 64", name="ck_scottystudio_tombstone_digest"),
    PrimaryKeyConstraint("tenant_id", "run_id"),
)

fast_loop_patches = Table(
    "fast_loop_patches",
    metadata,
    Column("tenant_id", String, primary_key=True),
    Column("patch_id", String, primary_key=True),
    Column("proposal_id", String, nullable=False),
    Column("product", String, nullable=False),
    Column("failure_family", String, nullable=False),
    Column("base_model", String, nullable=False),
    Column("skill_rule", Text, nullable=False),
    Column("baseline_pass_rate", Float, nullable=False),
    Column("candidate_pass_rate", Float, nullable=False),
    Column("baseline_mcc", Float, nullable=False),
    Column("candidate_mcc", Float, nullable=False),
    Column("regressions", Integer, nullable=False),
    Column("status", String, nullable=False),
    Column("pruned_on_model", String),
    Column("last_marginal_lift", Float),
    Column("created_at", String, nullable=False),
    Column("updated_at", String, nullable=False),
    Column("retention_until", String(40)),
)

product_artifact_tombstones = Table(
    "product_artifact_tombstones",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("artifact_kind", String(32), nullable=False),
    Column("artifact_id", String, nullable=False),
    Column("payload_sha256", String(64), nullable=False),
    Column("purged_at", String(40), nullable=False),
    PrimaryKeyConstraint("tenant_id", "artifact_kind", "artifact_id"),
)

vaultops_intents = Table(
    "vaultops_intents",
    metadata,
    Column("intent_id", String, nullable=False),
    Column("tenant_id", String, nullable=False, index=True),
    Column("idempotency_key", String, nullable=False),
    Column("claim_key", String, nullable=False),
    Column("payload_json", Text, nullable=False),
    PrimaryKeyConstraint("tenant_id", "intent_id"),
    UniqueConstraint("tenant_id", "idempotency_key"),
    UniqueConstraint("tenant_id", "claim_key"),
)

vaultops_charge_caps = Table(
    "vaultops_charge_caps",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("merchant_id", String, nullable=False),
    Column("charge_id", String, nullable=False),
    Column("cap_cents", Integer, nullable=False),
    Column("baseline_cents", Integer, nullable=False),
    Column("reserved_cents", Integer, nullable=False),
    PrimaryKeyConstraint("tenant_id", "merchant_id", "charge_id"),
)

vaultops_recovery_attempts = Table(
    "vaultops_recovery_attempts",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("intent_id", String, nullable=False),
    Column("worker_id", String, nullable=False),
    Column("lease_expires_at", Float, nullable=False),
    Column("attempt_count", Integer, nullable=False),
    Column("lease_started_at", String, nullable=False),
    Column("last_attempt_started_at", String),
    Column("last_attempt_finished_at", String),
    Column("last_outcome", String),
    Column("last_error_class", String),
    PrimaryKeyConstraint("tenant_id", "intent_id"),
)

vaultops_intent_tombstones = Table(
    "vaultops_intent_tombstones",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("intent_id", String, nullable=False),
    Column("idempotency_key", String, nullable=False),
    Column("claim_key", String, nullable=False),
    Column("payload_sha256", String(64), nullable=False),
    Column("purged_at", String(40), nullable=False),
    PrimaryKeyConstraint("tenant_id", "intent_id"),
    UniqueConstraint("tenant_id", "idempotency_key"),
    UniqueConstraint("tenant_id", "claim_key"),
)

tito_turns = Table(
    "tito_turns",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("run_id", String, nullable=False),
    Column("turn_index", Integer, nullable=False),
    Column("payload", JSON, nullable=False),
    Column("captured_at", String, nullable=False),
    Column("purged_at", String),
    PrimaryKeyConstraint("tenant_id", "run_id", "turn_index"),
)

tito_requests = Table(
    "tito_completion_requests",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("run_id", String, nullable=False),
    Column("turn_index", Integer, nullable=False),
    Column("request_hash", String(64), nullable=False),
    Column("upstream_request_id", String(40), nullable=False),
    Column("purpose_grant_bindings", JSON),
    Column("status", String, nullable=False),
    Column("created_at", String, nullable=False),
    Column("updated_at", String, nullable=False),
    Column("purged_at", String),
    PrimaryKeyConstraint("tenant_id", "run_id", "turn_index"),
)
Index(
    "ix_tito_completion_pending",
    tito_requests.c.tenant_id,
    tito_requests.c.status,
    tito_requests.c.purged_at,
)

tito_provider_calls = Table(
    "tito_provider_calls",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("request_id", String(40), nullable=False),
    Column("input_hash", String(64), nullable=False),
    Column("status", String, nullable=False),
    Column("response_payload", JSON),
    Column("resolution_operator", String),
    Column("resolution_reason", String),
    Column("resolved_at", String),
    Column("review_operator", String),
    Column("review_evidence_sha256", String(64)),
    Column("review_disposition", String(40)),
    Column("reviewed_at", String),
    Column("created_at", String, nullable=False),
    Column("updated_at", String, nullable=False),
    PrimaryKeyConstraint("tenant_id", "request_id"),
)


class _Row:
    """Compatibility row for the pilot stores while they move off sqlite3."""

    def __init__(self, row):
        self._row = row
        self._mapping = row._mapping

    def __getitem__(self, key):
        if isinstance(key, str):
            return self._mapping[key]
        return self._row[key]

    def __iter__(self):
        return iter(self._row)


class _Result:
    def __init__(self, result):
        self._result = result

    def fetchone(self):
        row = self._result.fetchone()
        return _Row(row) if row is not None else None

    def fetchall(self):
        return [_Row(row) for row in self._result.fetchall()]

    @property
    def rowcount(self):
        return self._result.rowcount


class _CompatConnection:
    def __init__(self, connection: Connection):
        self._connection = connection

    def execute(self, statement: str, params: Any = ()):
        if not params:
            return _Result(self._connection.exec_driver_sql(statement))
        if isinstance(params, dict):
            return _Result(self._connection.execute(text(statement), params))
        index = 0

        def bind(_):
            nonlocal index
            key = f"p{index}"
            index += 1
            return f":{key}"

        sql = re.sub(r"\?", bind, statement)
        return _Result(
            self._connection.execute(
                text(sql), {f"p{i}": value for i, value in enumerate(params)}
            )
        )


_sync_engines: dict[str, Engine] = {}


def sync_database_url(url: str | Path) -> str:
    """Map the application's async DATABASE_URL to its shared sync adapter URL."""
    value = str(url)
    if value.startswith("sqlite+aiosqlite:///"):
        return value.replace("sqlite+aiosqlite:///", "sqlite:///", 1)
    if value.startswith("postgresql+asyncpg://"):
        return value.replace("postgresql+asyncpg://", "postgresql+psycopg://", 1)
    if value.startswith("postgresql+psycopg://"):
        return value
    if value.startswith("postgresql://"):
        return value.replace("postgresql://", "postgresql+psycopg://", 1)
    if value.startswith("postgres://"):
        return value.replace("postgres://", "postgresql+psycopg://", 1)
    if value.startswith("sqlite:///") or value == "sqlite://":
        return value
    if "://" not in value:
        return f"sqlite:///{value}"
    raise ValueError("Unsupported DATABASE_URL scheme for synchronous pilot stores")


class PilotDatabase:
    """Shared synchronous SQLAlchemy access for legacy synchronous pilot components.

    Each operation owns a transaction. PostgreSQL tenant context is transaction-local
    so pooled connections cannot retain the identity of a prior request.
    """

    def __init__(self, url: str | Path):
        self.url = sync_database_url(url)
        engine = _sync_engines.get(self.url)
        if engine is None:
            options = {"connect_args": {"check_same_thread": False}} if self.url.startswith("sqlite:") else {}
            engine = create_engine(self.url, **options)
            _sync_engines[self.url] = engine
        self.engine = engine

    @contextmanager
    def connect(self, tenant_id: str | None = None):
        with self.engine.begin() as connection:
            if self.engine.dialect.name == "sqlite":
                connection.exec_driver_sql("PRAGMA busy_timeout=30000")
            elif tenant_id:
                connection.execute(
                    text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
                    {"tenant_id": tenant_id},
                )
            yield _CompatConnection(connection)


class Conflict(Exception):
    pass


class Journal:
    def __init__(self, url):
        self.url = url
        options = {"connect_args": {"timeout": 30}} if url.startswith("sqlite+") else {}
        self.engine = create_async_engine(url, **options)

    async def open(self):
        async with self.engine.connect() as connection:
            if self.engine.dialect.name == "sqlite":
                await connection.exec_driver_sql("PRAGMA journal_mode=WAL")
                await connection.commit()
                await asyncio.to_thread(_upgrade_schema, self.url)
            else:
                result = await connection.execute(
                    text("SELECT version_num FROM alembic_version")
                )
                revisions = set(result.scalars().all())
                if SCHEMA_REVISION not in revisions:
                    raise RuntimeError(
                        "Database schema is not at the expected Alembic revision; "
                        "run python -m scripts.db_migrate with MIGRATION_DATABASE_URL before serving"
                    )

    async def create(self, tenant, key, document):
        async with self.engine.begin() as connection:
            await set_tenant_context(connection, tenant)
            await connection.execute(
                insert(records).values(
                    tenant=tenant, id=key, revision=0, document=document
                )
            )

    async def load(self, tenant, key):
        async with self.engine.connect() as connection:
            await set_tenant_context(connection, tenant)
            result = await connection.execute(
                select(records.c.revision, records.c.document).where(
                    records.c.tenant == tenant, records.c.id == key
                )
            )
            return result.one_or_none()

    async def save(self, tenant, key, revision, document):
        async with self.engine.begin() as connection:
            await set_tenant_context(connection, tenant)
            result = await connection.execute(
                update(records)
                .where(
                    records.c.tenant == tenant,
                    records.c.id == key,
                    records.c.revision == revision,
                )
                .values(document=document, revision=revision + 1)
            )
            if result.rowcount != 1:
                raise Conflict()

    async def delete(self, tenant, key, revision):
        """Delete one tenant journal record only if its observed revision is current."""
        async with self.engine.begin() as connection:
            await set_tenant_context(connection, tenant)
            result = await connection.execute(
                delete(records).where(
                    records.c.tenant == tenant,
                    records.c.id == key,
                    records.c.revision == revision,
                )
            )
            if result.rowcount == 1 and key.startswith("blind-study-"):
                await connection.execute(
                    text(
                        "DELETE FROM study_telemetry "
                        "WHERE tenant_id = :tenant AND study_key = :study_key"
                    ),
                    {"tenant": tenant, "study_key": key},
                )
            return result.rowcount == 1
