"""Tenant-scoped, source-bound purpose grants and immutable withdrawals."""

from __future__ import annotations

import base64
import binascii
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import re
from typing import Literal
from uuid import uuid4

from pydantic import AwareDatetime, BaseModel, Field
from sqlalchemy import (
    Column,
    ForeignKeyConstraint,
    Index,
    PrimaryKeyConstraint,
    String,
    Table,
)

from packages.core.database import (
    PilotDatabase,
    SCHEMA_REVISION,
    metadata,
    purpose_withdrawal_cleanup_attempts,
    tito_training_job_bindings,
)
from packages.plane3_flywheel.source_family_registry import source_family_source_authorized
from packages.plane3_flywheel.withdrawal_cleanup import (
    WITHDRAWAL_CLEANUP_SCHEMA_REVISIONS,
    cleanup_component_lists_valid,
    cleanup_event_timestamps_valid,
    insert_start_event,
)


ConsentPurpose = Literal[
    "inference", "evaluation", "training", "retention", "provider_processing"
]

PURPOSE_GRANT_ID_PATTERN = re.compile(r"^[a-f0-9]{32}$")
PURPOSE_USE_OPERATION_PURPOSES = {
    "citedesk.query": frozenset({"evaluation"}),
    "citedesk.policy.resolve": frozenset({"evaluation"}),
    "citedesk.verify": frozenset({"evaluation"}),
    "citedesk.evidence.persist": frozenset({"evaluation", "retention"}),
    "vaultops_study_enrollment": frozenset({"evaluation", "retention"}),
    "supervised_run": frozenset({"evaluation", "retention"}),
    "training.tito_manifest": frozenset(
        {"training", "retention", "inference", "provider_processing"}
    ),
}
MAX_CLEANUP_HISTORY_PAGE_SIZE = 100
MAX_CLEANUP_HISTORY_CURSOR_CHARS = 2048


def _cursor_unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("cleanup-history cursor contains duplicate keys")
        result[key] = value
    return result


def _cleanup_history_scope(tenant: str, target_type: str, target_id: str) -> str:
    raw = f"{tenant}\0{target_type}\0{target_id}".encode("utf-8")
    return sha256(raw).hexdigest()


def _encode_cleanup_history_cursor(payload: dict) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _decode_cleanup_history_cursor(
    token: str, *, tenant: str, target_type: str, target_id: str
) -> dict:
    if (
        not isinstance(token, str)
        or not token
        or len(token) > MAX_CLEANUP_HISTORY_CURSOR_CHARS
        or re.fullmatch(r"[A-Za-z0-9_-]+", token) is None
    ):
        raise InvalidGrant("cleanup-history cursor is invalid")
    try:
        raw = base64.b64decode(
            token + "=" * (-len(token) % 4), altchars=b"-_", validate=True
        )
        payload = json.loads(raw, object_pairs_hook=_cursor_unique_object)
    except (binascii.Error, UnicodeDecodeError, json.JSONDecodeError, RecursionError, ValueError):
        raise InvalidGrant("cleanup-history cursor is invalid") from None
    if not isinstance(payload, dict) or set(payload) != {
        "version", "scope_sha256", "before_started_at", "before_attempt_id",
        "snapshot_started_at", "snapshot_attempt_id", "snapshot_count",
        "snapshot_purged_count", "snapshot_purged_attempt_ids_sha256",
    }:
        raise InvalidGrant("cleanup-history cursor is invalid")
    if (
        type(payload["version"]) is not int
        or payload["version"] != 1
        or payload["scope_sha256"] != _cleanup_history_scope(tenant, target_type, target_id)
        or any(
            not isinstance(payload[field], str) or not 1 <= len(payload[field]) <= 40
            for field in ("before_started_at", "snapshot_started_at")
        )
        or any(
            not isinstance(payload[field], str)
            or re.fullmatch(r"[a-f0-9]{32}", payload[field]) is None
            for field in ("before_attempt_id", "snapshot_attempt_id")
        )
        or type(payload["snapshot_count"]) is not int
        or not 1 <= payload["snapshot_count"] <= 1_000_000_000
        or type(payload["snapshot_purged_count"]) is not int
        or not 0 <= payload["snapshot_purged_count"] <= 1_000_000_000
        or not isinstance(payload["snapshot_purged_attempt_ids_sha256"], str)
        or re.fullmatch(r"[a-f0-9]{64}", payload["snapshot_purged_attempt_ids_sha256"]) is None
    ):
        raise InvalidGrant("cleanup-history cursor is invalid")
    canonical = _encode_cleanup_history_cursor(payload)
    if canonical != token:
        raise InvalidGrant("cleanup-history cursor is invalid")
    return payload


def purpose_use_operation_allowed(operation: object, purpose: object) -> bool:
    """Return whether a receipt operation may be backed by this grant purpose."""
    return (
        isinstance(operation, str)
        and isinstance(purpose, str)
        and purpose in PURPOSE_USE_OPERATION_PURPOSES.get(operation, frozenset())
    )


def purpose_grant_id_is_valid(grant_id: object) -> bool:
    return (
        isinstance(grant_id, str)
        and PURPOSE_GRANT_ID_PATTERN.fullmatch(grant_id) is not None
    )


class GrantConflict(ValueError):
    pass


class InvalidGrant(ValueError):
    pass


class CleanupHistoryChanged(RuntimeError):
    """Raised when an immutable-history snapshot changes between page requests."""


class PurposeGrantInput(BaseModel):
    grant_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    purpose: ConsentPurpose
    source_ref: str = Field(
        min_length=1,
        max_length=256,
        description="Opaque source identifier; do not include customer content or personal data",
    )
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    agreement_ref: str = Field(
        min_length=1,
        max_length=256,
        description="External agreement locator only; never copy agreement text here",
    )
    expires_at: AwareDatetime


class PurposeGrantWithdrawal(BaseModel):
    reason: str = Field(min_length=1, max_length=512)


class PurposeGrantWithdrawalRecord(BaseModel):
    withdrawn_at: str
    withdrawn_by: str
    reason: str


class PurposeGrantRecord(BaseModel):
    tenant_id: str
    grant_id: str
    purpose: str
    source_ref: str
    source_sha256: str
    agreement_ref: str
    granted_by: str
    granted_at: str
    expires_at: str
    status: Literal["active", "expired", "withdrawn", "invalid"]
    withdrawal: PurposeGrantWithdrawalRecord | None


class WithdrawalCleanupAttemptRecord(BaseModel):
    tenant_id: str
    attempt_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    target_type: Literal["purpose_grant", "source_family"]
    target_id: str
    schema_revision: str
    status: Literal[
        "complete", "review_required", "failed", "interrupted", "integrity_invalid"
    ]
    started_at: str
    completed_at: str | None
    completed_components: list[str]
    failed_components: list[str]
    result_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")


class WithdrawalCleanupAttemptHistory(BaseModel):
    attempts: list[WithdrawalCleanupAttemptRecord]
    history_truncated: bool
    next_cursor: str | None
    snapshot_count: int
    purged_attempt_count: int
    purged_attempt_ids_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")


class PurposeGrantList(BaseModel):
    grants: list[PurposeGrantRecord]


purpose_consent_grants = Table(
    "purpose_consent_grants",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("grant_id", String(32), nullable=False),
    Column("purpose", String(40), nullable=False),
    Column("source_ref", String(256), nullable=False),
    Column("source_sha256", String(64), nullable=False),
    Column("agreement_ref", String(256), nullable=False),
    Column("granted_by", String(128), nullable=False),
    Column("granted_at", String, nullable=False),
    Column("expires_at", String, nullable=False),
    Column("intent_sha256", String(64), nullable=False),
    PrimaryKeyConstraint("tenant_id", "grant_id"),
)
Index(
    "ix_purpose_consent_source",
    purpose_consent_grants.c.tenant_id,
    purpose_consent_grants.c.purpose,
    purpose_consent_grants.c.source_ref,
    purpose_consent_grants.c.source_sha256,
)

purpose_consent_withdrawals = Table(
    "purpose_consent_withdrawals",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("grant_id", String(32), nullable=False),
    Column("withdrawn_at", String, nullable=False),
    Column("withdrawn_by", String(128), nullable=False),
    Column("reason", String(512), nullable=False),
    ForeignKeyConstraint(
        ["tenant_id", "grant_id"],
        ["purpose_consent_grants.tenant_id", "purpose_consent_grants.grant_id"],
    ),
    PrimaryKeyConstraint("tenant_id", "grant_id"),
)

# Minimal record that an exact grant was used to authorize a CiteDesk query.
# The request itself and its content are intentionally not retained here.
purpose_consent_uses = Table(
    "purpose_consent_uses",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("use_id", String(32), nullable=False),
    Column("grant_id", String(32), nullable=False),
    Column("source_family_id", String(256)),
    Column("operation", String(64), nullable=False),
    Column("snapshot_sha256", String(64), nullable=False),
    Column("authorized_at", String, nullable=False),
    Column("retention_until", String(40), nullable=False),
    ForeignKeyConstraint(
        ["tenant_id", "grant_id"],
        ["purpose_consent_grants.tenant_id", "purpose_consent_grants.grant_id"],
    ),
    PrimaryKeyConstraint("tenant_id", "use_id"),
)
Index(
    "ix_purpose_consent_uses_grant",
    purpose_consent_uses.c.tenant_id,
    purpose_consent_uses.c.grant_id,
)
Index(
    "ix_purpose_consent_uses_family",
    purpose_consent_uses.c.tenant_id,
    purpose_consent_uses.c.source_family_id,
)
purpose_consent_use_tombstones = Table(
    "purpose_consent_use_tombstones",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("use_id", String(32), nullable=False),
    Column("snapshot_sha256", String(64), nullable=False),
    Column("purged_at", String(40), nullable=False),
    PrimaryKeyConstraint("tenant_id", "use_id"),
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def utc_stamp(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat()


def purpose_intent_sha256(intent: dict) -> str | None:
    try:
        return sha256(
            json.dumps(intent, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
    except (TypeError, ValueError, UnicodeError):
        return None


def purpose_grant_intent_matches(row) -> bool:
    """Validate tenant/ID-bound intents and backward-compatible legacy digests."""
    try:
        grant_id = row["grant_id"]
    except (KeyError, TypeError, IndexError):
        # Some internal validation queries deliberately select only intent
        # fields; those callers already validate their typed binding ID.
        grant_id = None
    else:
        if not purpose_grant_id_is_valid(grant_id):
            return False
    try:
        tenant_id = row["tenant_id"]
    except (KeyError, TypeError, IndexError):
        tenant_id = None
    else:
        if (
            not isinstance(tenant_id, str)
            or not tenant_id
            or tenant_id != tenant_id.strip()
            or len(tenant_id) > 256
        ):
            return False
    fields = (
        "purpose",
        "source_ref",
        "source_sha256",
        "agreement_ref",
        "granted_by",
        "expires_at",
        "intent_sha256",
    )
    try:
        values = {field: row[field] for field in fields}
    except (KeyError, TypeError, IndexError):
        return False
    if any(not isinstance(values[field], str) for field in fields):
        return False
    intent = {field: values[field] for field in fields if field != "intent_sha256"}
    legacy_digest = purpose_intent_sha256(intent)
    if values["intent_sha256"] == legacy_digest:
        return True
    if grant_id is None:
        return False
    id_bound_digest = purpose_intent_sha256({**intent, "grant_id": grant_id})
    if values["intent_sha256"] == id_bound_digest:
        return True
    if tenant_id is None:
        return False
    tenant_bound_digest = purpose_intent_sha256(
        {**intent, "tenant_id": tenant_id, "grant_id": grant_id}
    )
    return values["intent_sha256"] == tenant_bound_digest


class PurposeConsentLedger:
    """Stores grant attestations without storing agreement text or source records."""

    def __init__(self, url: str, retention_days: dict[str, int] | None = None, cleanup_retention_days: dict[str, int] | None = None):
        self.database = PilotDatabase(url)
        self.retention_days = dict(retention_days or {})
        self.cleanup_retention_days = dict(cleanup_retention_days or {})

    def begin_cleanup_attempt(
        self, tenant: str, *, target_type: str, target_id: str
    ) -> dict:
        if (
            not isinstance(tenant, str)
            or not tenant.strip()
            or tenant != tenant.strip()
            or len(tenant) > 256
            or target_type not in {"purpose_grant", "source_family"}
            or not isinstance(target_id, str)
            or not target_id
            or len(target_id) > 256
        ):
            raise InvalidGrant("cleanup attempt identity is invalid")
        with self.database.connect(tenant) as conn:
            retention_until = None
            days = self.cleanup_retention_days.get(tenant)
            if type(days) is int and 1 <= days <= 36500:
                retention_until = utc_stamp(utc_now() + timedelta(days=days))
            scope_sha256 = sha256(f"{target_type}\0{target_id}".encode("utf-8")).hexdigest()
            return insert_start_event(
                conn, tenant, target_type, target_id,
                retention_until=retention_until, target_scope_sha256=scope_sha256,
            )

    def record_cleanup_attempt(
        self,
        tenant: str,
        *,
        attempt_id: str,
        target_type: str,
        target_id: str,
        status: str,
        started_at: str,
        completed_components: list[str],
        failed_components: list[str],
    ) -> dict:
        if (
            not isinstance(tenant, str)
            or not tenant.strip()
            or tenant != tenant.strip()
            or len(tenant) > 256
            or target_type not in {"purpose_grant", "source_family"}
            or not isinstance(target_id, str)
            or not target_id
            or len(target_id) > 256
            or status not in {"complete", "review_required", "failed"}
            or not isinstance(attempt_id, str)
            or not re.fullmatch(r"[a-f0-9]{32}", attempt_id)
        ):
            raise InvalidGrant("cleanup attempt identity or status is invalid")
        if not isinstance(completed_components, list) or not isinstance(failed_components, list):
            raise InvalidGrant("cleanup attempt component list is invalid")
        if any(
            not isinstance(item, str) or not item or len(item) > 64
            for item in completed_components + failed_components
        ):
            raise InvalidGrant("cleanup attempt component list is invalid")
        completed = sorted(set(completed_components))
        failed = sorted(set(failed_components))
        started = datetime.fromisoformat(started_at)
        if started.tzinfo is None or started.utcoffset() is None:
            raise InvalidGrant("cleanup attempt timestamp must include a timezone")
        completed_at = utc_stamp(utc_now())
        report = {
            "tenant_id": tenant,
            "attempt_id": attempt_id,
            "event_type": "finished",
            "target_type": target_type,
            "target_id": target_id,
            "schema_revision": SCHEMA_REVISION,
            "status": status,
            "started_at": utc_stamp(started),
            "completed_at": completed_at,
            "completed_components": completed,
            "failed_components": failed,
        }
        result_sha256 = sha256(
            json.dumps(report, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        with self.database.connect(tenant) as conn:
            lock = " FOR UPDATE" if self.database.engine.dialect.name == "postgresql" else ""
            started_row = conn.execute(
                "SELECT target_type, target_id, schema_revision, started_at, status, retention_until, target_scope_sha256 "
                "FROM purpose_withdrawal_cleanup_attempts "
                "WHERE tenant_id = ? AND attempt_id = ? AND event_type = 'started'" + lock,
                (tenant, attempt_id),
            ).fetchone()
            if (
                started_row is None
                or started_row["target_type"] != target_type
                or started_row["target_id"] != target_id
                or started_row["schema_revision"] not in WITHDRAWAL_CLEANUP_SCHEMA_REVISIONS
                or started_row["started_at"] != report["started_at"]
                or started_row["status"] != "running"
            ):
                raise InvalidGrant("cleanup attempt start is unavailable or inconsistent")
            conn.execute(
                "INSERT INTO purpose_withdrawal_cleanup_attempts "
                "(tenant_id, attempt_id, event_type, target_type, target_id, schema_revision, status, started_at, "
                "completed_at, completed_components_json, failed_components_json, result_sha256, retention_until, target_scope_sha256) "
                "VALUES (?, ?, 'finished', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    tenant,
                    attempt_id,
                    target_type,
                    target_id,
                    SCHEMA_REVISION,
                    status,
                    report["started_at"],
                    completed_at,
                    json.dumps(completed, separators=(",", ":")),
                    json.dumps(failed, separators=(",", ":")),
                    result_sha256,
                    started_row["retention_until"],
                    started_row["target_scope_sha256"],
                ),
            )
        return {**report, "result_sha256": result_sha256}

    def page_cleanup_attempts(
        self,
        tenant: str,
        *,
        target_type: str,
        target_id: str,
        limit: int = 20,
        cursor: str | None = None,
    ) -> dict:
        if (
            not isinstance(tenant, str)
            or not tenant.strip()
            or tenant != tenant.strip()
            or len(tenant) > 256
            or target_type not in {"purpose_grant", "source_family"}
            or not isinstance(target_id, str)
            or not target_id
            or len(target_id) > 256
            or not isinstance(limit, int)
            or isinstance(limit, bool)
            or not 1 <= limit <= MAX_CLEANUP_HISTORY_PAGE_SIZE
            or (cursor is not None and not isinstance(cursor, str))
        ):
            raise InvalidGrant("cleanup attempt query is invalid")
        decoded_cursor = (
            _decode_cleanup_history_cursor(
                cursor, tenant=tenant, target_type=target_type, target_id=target_id
            )
            if cursor is not None
            else None
        )
        snapshot_filter = ""
        page_filter = ""
        query_params: list[object] = [tenant, target_type, target_id]
        if decoded_cursor is not None:
            snapshot_filter = (
                " WHERE (started_at < ? OR "
                "(started_at = ? AND attempt_id <= ?))"
            )
            query_params.extend(
                [
                    decoded_cursor["snapshot_started_at"],
                    decoded_cursor["snapshot_started_at"],
                    decoded_cursor["snapshot_attempt_id"],
                ]
            )
            page_filter = (
                " WHERE (started_at < ? OR "
                "(started_at = ? AND attempt_id < ?))"
            )
            query_params.extend(
                [
                    decoded_cursor["before_started_at"],
                    decoded_cursor["before_started_at"],
                    decoded_cursor["before_attempt_id"],
                ]
            )
        query_params.append(limit + 1)
        page_query = (
            "WITH attempt_keys AS ("
            "SELECT attempt_id, MAX(started_at) AS started_at "
            "FROM purpose_withdrawal_cleanup_attempts "
            "WHERE tenant_id = ? AND target_type = ? AND target_id = ? "
            "GROUP BY attempt_id), snapshot_keys AS ("
            "SELECT attempt_id, started_at, COUNT(*) OVER() AS snapshot_count "
            "FROM attempt_keys" + snapshot_filter + "), page_keys AS ("
            "SELECT attempt_id, started_at, snapshot_count FROM snapshot_keys"
            + page_filter
            + " ORDER BY started_at DESC, attempt_id DESC LIMIT ? ) "
            "SELECT attempt_id, started_at, snapshot_count FROM page_keys "
            "ORDER BY started_at DESC, attempt_id DESC"
        )
        with self.database.connect(
            tenant,
            isolation_level=(
                "REPEATABLE READ"
                if self.database.engine.dialect.name == "postgresql"
                else None
            ),
        ) as conn:
            target_scope_sha256 = sha256(f"{target_type}\0{target_id}".encode("utf-8")).hexdigest()
            purged_ids = [
                row["attempt_id"] for row in conn.execute(
                    "SELECT attempt_id FROM purpose_withdrawal_cleanup_attempt_tombstones "
                    "WHERE tenant_id = ? AND target_type = ? AND target_scope_sha256 = ? "
                    "ORDER BY attempt_id",
                    (tenant, target_type, target_scope_sha256),
                ).fetchall()
            ]
            purged_attempt_count = len(purged_ids)
            purged_attempt_ids_sha256 = sha256("\n".join(purged_ids).encode("utf-8")).hexdigest()
            page_rows = conn.execute(page_query, tuple(query_params)).fetchall()
            attempt_rows = page_rows[:limit]
            has_more = len(page_rows) > limit
            snapshot_count = int(page_rows[0]["snapshot_count"]) if page_rows else 0
            if decoded_cursor is not None and (
                not page_rows or snapshot_count != decoded_cursor["snapshot_count"]
                or purged_attempt_count != decoded_cursor["snapshot_purged_count"]
                or purged_attempt_ids_sha256 != decoded_cursor["snapshot_purged_attempt_ids_sha256"]
            ):
                raise CleanupHistoryChanged(
                    "cleanup history changed during paginated review"
                )
            rows = []
            for attempt_row in attempt_rows:
                rows.extend(conn.execute(
                    "SELECT * FROM purpose_withdrawal_cleanup_attempts "
                    "WHERE tenant_id = ? AND attempt_id = ? ORDER BY event_type",
                    (tenant, attempt_row["attempt_id"]),
                ).fetchall())
        attempts = {}
        for row in rows:
            try:
                completed = json.loads(row["completed_components_json"])
                failed = json.loads(row["failed_components_json"])
                valid_lists = cleanup_component_lists_valid(completed, failed)
                event_report = {
                    "tenant_id": row["tenant_id"],
                    "attempt_id": row["attempt_id"],
                    "target_type": row["target_type"],
                    "target_id": row["target_id"],
                    "schema_revision": row["schema_revision"],
                    "event_type": row["event_type"],
                    "status": row["status"],
                    "started_at": row["started_at"],
                    "completed_at": row["completed_at"],
                    "completed_components": completed,
                    "failed_components": failed,
                }
                actual_digest = sha256(
                    json.dumps(
                        event_report, sort_keys=True, separators=(",", ":")
                    ).encode("utf-8")
                ).hexdigest()
                valid_event = (
                    valid_lists
                    and cleanup_event_timestamps_valid(event_report)
                    and actual_digest == row["result_sha256"]
                    and re.fullmatch(r"[a-f0-9]{32}", row["attempt_id"]) is not None
                    and row["target_type"] in {"purpose_grant", "source_family"}
                    and isinstance(row["target_id"], str)
                    and bool(row["target_id"])
                    and row["schema_revision"] in WITHDRAWAL_CLEANUP_SCHEMA_REVISIONS
                    and (
                        (row["event_type"] == "started"
                         and row["status"] == "running"
                         and row["completed_at"] is None
                         and not completed and not failed)
                        or (row["event_type"] == "finished"
                            and row["status"] in {"complete", "review_required", "failed"}
                            and row["completed_at"] is not None)
                    )
                )
            except (TypeError, ValueError, KeyError):
                valid_event = False
            attempt = attempts.get(row["attempt_id"])
            if attempt is None:
                attempt = {
                    "tenant_id": row["tenant_id"],
                    "attempt_id": row["attempt_id"],
                    "target_type": row["target_type"],
                    "target_id": row["target_id"],
                    "schema_revision": row["schema_revision"],
                    "status": "interrupted",
                    "started_at": row["started_at"],
                    "completed_at": None,
                    "completed_components": [],
                    "failed_components": [],
                    "result_sha256": row["result_sha256"],
                    "_event_types": set(),
                }
                attempts[row["attempt_id"]] = attempt
            elif (
                attempt["target_type"] != row["target_type"]
                or attempt["target_id"] != row["target_id"]
                or attempt["schema_revision"] != row["schema_revision"]
                or attempt["started_at"] != row["started_at"]
            ):
                valid_event = False
            event_type = row["event_type"]
            if event_type not in {"started", "finished"} or event_type in attempt["_event_types"]:
                valid_event = False
            attempt["_event_types"].add(event_type)
            if not valid_event:
                attempt.update(
                    {
                        "status": "integrity_invalid",
                        "completed_at": None,
                        "completed_components": [],
                        "failed_components": ["cleanup_ledger_integrity"],
                        "result_sha256": row["result_sha256"],
                    }
                )
                continue
            if row["event_type"] == "finished":
                attempt.update(
                    {
                        "status": row["status"],
                        "completed_at": row["completed_at"],
                        "completed_components": completed,
                        "failed_components": failed,
                        "result_sha256": row["result_sha256"],
                    }
                )
        result = []
        for attempt in attempts.values():
            if (
                "finished" in attempt["_event_types"]
                and "started" not in attempt["_event_types"]
                and attempt["status"] != "integrity_invalid"
            ):
                attempt.update(
                    {
                        "status": "integrity_invalid",
                        "completed_at": None,
                        "completed_components": [],
                        "failed_components": ["cleanup_ledger_integrity"],
                    }
                )
            attempt.pop("_event_types", None)
            result.append(attempt)
        next_cursor = None
        if has_more and attempt_rows:
            snapshot_row = attempt_rows[0]
            last_row = attempt_rows[-1]
            payload = {
                "version": 1,
                "scope_sha256": _cleanup_history_scope(
                    tenant, target_type, target_id
                ),
                "before_started_at": last_row["started_at"],
                "before_attempt_id": last_row["attempt_id"],
                "snapshot_started_at": (
                    decoded_cursor["snapshot_started_at"]
                    if decoded_cursor
                    else snapshot_row["started_at"]
                ),
                "snapshot_attempt_id": (
                    decoded_cursor["snapshot_attempt_id"]
                    if decoded_cursor
                    else snapshot_row["attempt_id"]
                ),
                "snapshot_count": snapshot_count,
                "snapshot_purged_count": purged_attempt_count,
                "snapshot_purged_attempt_ids_sha256": purged_attempt_ids_sha256,
            }
            next_cursor = _encode_cleanup_history_cursor(payload)
        return {
            "attempts": result,
            "history_truncated": next_cursor is not None,
            "next_cursor": next_cursor,
            "snapshot_count": snapshot_count,
            "purged_attempt_count": purged_attempt_count,
            "purged_attempt_ids_sha256": purged_attempt_ids_sha256,
        }

    def list_cleanup_attempts(
        self, tenant: str, *, target_type: str, target_id: str, limit: int = 20
    ) -> list[dict]:
        return self.page_cleanup_attempts(
            tenant, target_type=target_type, target_id=target_id, limit=limit
        )["attempts"]

    def cleanup_attempt_history_truncated(
        self, tenant: str, *, target_type: str, target_id: str, listed_count: int, limit: int = 20
    ) -> bool:
        """Report whether owner history omitted older attempts from its bounded page."""
        if (
            not isinstance(tenant, str)
            or not tenant.strip()
            or tenant != tenant.strip()
            or len(tenant) > 256
            or target_type not in {"purpose_grant", "source_family"}
            or not isinstance(target_id, str)
            or not target_id
            or len(target_id) > 256
            or not isinstance(listed_count, int)
            or isinstance(listed_count, bool)
            or listed_count < 0
            or not isinstance(limit, int)
            or isinstance(limit, bool)
            or not 1 <= limit <= 100
        ):
            raise InvalidGrant("cleanup attempt query is invalid")
        with self.database.connect(tenant) as conn:
            total = conn.execute(
                "SELECT COUNT(DISTINCT attempt_id) AS attempt_count "
                "FROM purpose_withdrawal_cleanup_attempts "
                "WHERE tenant_id = ? AND target_type = ? AND target_id = ?",
                (tenant, target_type, target_id),
            ).fetchone()["attempt_count"]
        # This also fails closed if a concurrent attempt is inserted between
        # the bounded page read and this count query.
        return total > listed_count

    def purge_expired_cleanup_attempts(
        self, tenant: str, *, now: datetime | None = None, apply: bool = False
    ) -> dict:
        """Purge only expired, digest-valid completed pairs under explicit policy."""
        current = now or utc_now()
        if current.tzinfo is None or current.utcoffset() is None:
            raise ValueError("purge time must include a timezone")
        current = current.astimezone(timezone.utc)
        days = self.cleanup_retention_days.get(tenant)
        if type(days) is not int or not 1 <= days <= 36500:
            return {"tenant_id": tenant, "mode": "apply" if apply else "dry_run", "status": "not_configured", "candidate_count": 0, "purged_count": 0}
        from packages.plane3_flywheel.withdrawal_cleanup import audit_cleanup_attempt_rows

        with self.database.connect(tenant) as conn:
            raw = conn.execute(
                "SELECT * FROM purpose_withdrawal_cleanup_attempts WHERE tenant_id = ? ORDER BY attempt_id, event_type",
                (tenant,),
            ).fetchall()
            groups: dict[str, list] = {}
            for row in raw:
                groups.setdefault(row["attempt_id"], []).append(row)
            candidates = []
            review_count = 0
            unconfigured_count = 0
            for attempt_id, rows in groups.items():
                start = next((r for r in rows if r["event_type"] == "started"), None)
                finish = next((r for r in rows if r["event_type"] == "finished"), None)
                audit = audit_cleanup_attempt_rows(rows)
                if start is None or finish is None or audit["status"] != "clean" or finish["status"] != "complete":
                    review_count += 1
                    continue
                expected_scope = sha256(
                    f"{start['target_type']}\0{start['target_id']}".encode("utf-8")
                ).hexdigest()
                if (
                    start["retention_until"] is None
                    or finish["retention_until"] != start["retention_until"]
                    or start["target_scope_sha256"] != expected_scope
                    or finish["target_scope_sha256"] != expected_scope
                ):
                    unconfigured_count += 1
                    continue
                try:
                    deadline = datetime.fromisoformat(start["retention_until"])
                    if deadline.tzinfo is None or deadline.utcoffset() is None:
                        raise ValueError("deadline lacks timezone")
                except (TypeError, ValueError, OverflowError):
                    review_count += 1
                    continue
                if deadline.astimezone(timezone.utc) <= current:
                    candidates.append((attempt_id, start, finish))
            purged = []
            if apply:
                for attempt_id, start, finish in candidates:
                    conn.execute(
                        "INSERT INTO purpose_withdrawal_cleanup_attempt_tombstones "
                        "(tenant_id, attempt_id, target_type, target_scope_sha256, started_result_sha256, finished_result_sha256, purged_at) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (tenant, attempt_id, start["target_type"], start["target_scope_sha256"], start["result_sha256"], finish["result_sha256"], utc_stamp(current)),
                    )
                    deleted = conn.execute(
                        "DELETE FROM purpose_withdrawal_cleanup_attempts WHERE tenant_id = ? AND attempt_id = ? AND retention_until = ?",
                        (tenant, attempt_id, start["retention_until"]),
                    )
                    if deleted.rowcount != 2:
                        raise CleanupHistoryChanged("cleanup attempt changed during retention purge")
                    purged.append(attempt_id)
        def hash_ids(ids: list[str]) -> str:
            return sha256("\n".join(sorted(ids)).encode("utf-8")).hexdigest()
        return {
            "tenant_id": tenant, "mode": "apply" if apply else "dry_run",
            "status": "review_required" if review_count else "complete",
            "candidate_count": len(candidates), "purged_count": len(purged),
            "review_required_count": review_count, "unconfigured_deadline_count": unconfigured_count,
            "candidate_attempt_ids_sha256": hash_ids([x[0] for x in candidates]),
            "purged_attempt_ids_sha256": hash_ids(purged),
        }

    @staticmethod
    def _record(row, withdrawal=None) -> dict:
        if row is None:
            return None
        withdrawn = withdrawal is not None
        intent_valid = purpose_grant_intent_matches(row)
        try:
            expires = datetime.fromisoformat(row["expires_at"])
        except (TypeError, ValueError):
            expires = None
        valid_expiry = (
            expires is not None
            and expires.tzinfo is not None
            and expires.utcoffset() is not None
        )
        state = (
            "invalid" if not intent_valid or not valid_expiry
            else "withdrawn" if withdrawn
            else "expired" if expires <= utc_now()
            else "active"
        )
        return {
            "tenant_id": row["tenant_id"],
            "grant_id": row["grant_id"],
            "purpose": row["purpose"],
            "source_ref": row["source_ref"],
            "source_sha256": row["source_sha256"],
            "agreement_ref": row["agreement_ref"],
            "granted_by": row["granted_by"],
            "granted_at": row["granted_at"],
            "expires_at": row["expires_at"],
            "status": state,
            "withdrawal": (
                {
                    "withdrawn_at": withdrawal["withdrawn_at"],
                    "withdrawn_by": withdrawal["withdrawn_by"],
                    "reason": withdrawal["reason"],
                }
                if withdrawn
                else None
            ),
        }

    def create(self, tenant: str, actor: str, grant: dict) -> dict:
        if (
            not isinstance(tenant, str)
            or not tenant.strip()
            or tenant != tenant.strip()
            or len(tenant) > 256
        ):
            raise InvalidGrant("tenant is invalid")
        if not isinstance(actor, str) or not actor.strip() or len(actor) > 128:
            raise InvalidGrant("grant actor is invalid")
        if not isinstance(grant, dict) or set(grant) != {
            "grant_id", "purpose", "source_ref", "source_sha256", "agreement_ref", "expires_at"
        }:
            raise InvalidGrant("purpose grant fields are invalid")
        grant_id = grant["grant_id"]
        purpose = grant["purpose"]
        source_ref = grant["source_ref"]
        source_sha256 = grant["source_sha256"]
        agreement_ref = grant["agreement_ref"]
        expires = grant["expires_at"]
        if not purpose_grant_id_is_valid(grant_id):
            raise InvalidGrant("purpose grant ID is invalid")
        if not isinstance(purpose, str) or purpose not in {
            "inference", "evaluation", "training", "retention", "provider_processing"
        }:
            raise InvalidGrant("purpose is unsupported")
        if not isinstance(source_ref, str) or not source_ref.strip() or len(source_ref) > 256:
            raise InvalidGrant("source reference is invalid")
        if not isinstance(source_sha256, str) or not re.fullmatch(r"[a-f0-9]{64}", source_sha256):
            raise InvalidGrant("source digest is invalid")
        if not isinstance(agreement_ref, str) or not agreement_ref.strip() or len(agreement_ref) > 256:
            raise InvalidGrant("agreement reference is invalid")
        if (
            not isinstance(expires, datetime)
            or expires.tzinfo is None
            or expires.utcoffset() is None
        ):
            raise InvalidGrant("grant expiry must include a timezone")
        actor = actor.strip()
        source_ref = source_ref.strip()
        agreement_ref = agreement_ref.strip()
        expires_at = utc_stamp(expires)
        intent = {
            "purpose": purpose,
            "source_ref": source_ref,
            "source_sha256": source_sha256,
            "agreement_ref": agreement_ref,
            "granted_by": actor,
            "expires_at": expires_at,
        }
        legacy_intent_hash = purpose_intent_sha256(intent)
        id_bound_intent_hash = purpose_intent_sha256({**intent, "grant_id": grant_id})
        intent_hash = purpose_intent_sha256(
            {**intent, "tenant_id": tenant, "grant_id": grant_id}
        )
        if (
            legacy_intent_hash is None
            or id_bound_intent_hash is None
            or intent_hash is None
        ):
            raise InvalidGrant("purpose grant intent cannot be encoded")
        with self.database.connect(tenant) as conn:
            prior = conn.execute(
                "SELECT * FROM purpose_consent_grants WHERE tenant_id = ? AND grant_id = ?",
                (tenant, grant_id),
            ).fetchone()
            if prior:
                if (
                    not purpose_grant_intent_matches(prior)
                    or prior["intent_sha256"] not in {
                        intent_hash, id_bound_intent_hash, legacy_intent_hash
                    }
                ):
                    raise GrantConflict("Grant ID is bound to a different intent")
                withdrawal = conn.execute(
                    "SELECT * FROM purpose_consent_withdrawals "
                    "WHERE tenant_id = ? AND grant_id = ?",
                    (tenant, grant_id),
                ).fetchone()
                return self._record(prior, withdrawal)
            if expires <= utc_now():
                raise InvalidGrant("Grant expiry must be in the future")
            conn.execute(
                "INSERT INTO purpose_consent_grants "
                "(tenant_id, grant_id, purpose, source_ref, source_sha256, agreement_ref, "
                "granted_by, granted_at, expires_at, intent_sha256) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?) "
                "ON CONFLICT (tenant_id, grant_id) DO NOTHING",
                (
                    tenant,
                    grant_id,
                    purpose,
                    source_ref,
                    source_sha256,
                    agreement_ref,
                    actor,
                    utc_stamp(utc_now()),
                    expires_at,
                    intent_hash,
                ),
            )
            row = conn.execute(
                "SELECT * FROM purpose_consent_grants WHERE tenant_id = ? AND grant_id = ?",
                (tenant, grant_id),
            ).fetchone()
            if row["intent_sha256"] != intent_hash:
                raise GrantConflict("Grant ID is bound to a different intent")
            withdrawal = conn.execute(
                "SELECT * FROM purpose_consent_withdrawals "
                "WHERE tenant_id = ? AND grant_id = ?",
                (tenant, grant_id),
            ).fetchone()
        return self._record(row, withdrawal)

    def get(self, tenant: str, grant_id: str) -> dict | None:
        with self.database.connect(tenant) as conn:
            row = conn.execute(
                "SELECT * FROM purpose_consent_grants WHERE tenant_id = ? AND grant_id = ?",
                (tenant, grant_id),
            ).fetchone()
            withdrawal = conn.execute(
                "SELECT * FROM purpose_consent_withdrawals WHERE tenant_id = ? AND grant_id = ?",
                (tenant, grant_id),
            ).fetchone()
        return self._record(row, withdrawal)

    def list(self, tenant: str, purpose: str, source_ref: str) -> list[dict]:
        with self.database.connect(tenant) as conn:
            rows = conn.execute(
                "SELECT g.*, w.withdrawn_at, w.withdrawn_by, w.reason AS withdrawal_reason "
                "FROM purpose_consent_grants AS g LEFT JOIN purpose_consent_withdrawals AS w "
                "ON g.tenant_id = w.tenant_id AND g.grant_id = w.grant_id "
                "WHERE g.tenant_id = ? AND g.purpose = ? AND g.source_ref = ? "
                "ORDER BY g.granted_at, g.grant_id",
                (tenant, purpose, source_ref),
            ).fetchall()
        result = []
        for row in rows:
            withdrawal = None
            if row["withdrawn_at"] is not None:
                withdrawal = {
                    "withdrawn_at": row["withdrawn_at"],
                    "withdrawn_by": row["withdrawn_by"],
                    "reason": row["withdrawal_reason"],
                }
            result.append(self._record(row, withdrawal))
        return result

    def has_active_grant(
        self, tenant: str, purpose: str, source_ref: str, source_sha256: str
    ) -> bool:
        return self.active_grant(tenant, purpose, source_ref, source_sha256) is not None

    def active_grant(
        self, tenant: str, purpose: str, source_ref: str, source_sha256: str
    ) -> dict | None:
        """Resolve one exact active grant for an immutable source identity."""
        matches = [
            grant
            for grant in self.list(tenant, purpose, source_ref)
            if grant["source_sha256"] == source_sha256 and grant["status"] == "active"
        ]
        return matches[-1] if matches else None

    def _insert_use_receipts(
        self,
        conn,
        tenant: str,
        bindings: list[dict[str, str]],
        *,
        source_family_id: str | None,
        source_family_member_sha256: str | None,
        product: str | None,
        operation: str,
        snapshot_sha256: str,
        authorized_at: str,
        retention_until: str,
    ) -> int:
        """Recheck authorization in the write statement on SQLite and PostgreSQL."""
        if any(
            not purpose_use_operation_allowed(operation, binding.get("purpose"))
            for binding in bindings
        ):
            return 0
        guards = []
        guard_params: list[str | None] = []
        for binding in bindings:
            guards.append(
                "EXISTS ("
                "SELECT 1 FROM purpose_consent_grants g "
                "LEFT JOIN purpose_consent_withdrawals w "
                "ON w.tenant_id = g.tenant_id AND w.grant_id = g.grant_id "
                "WHERE g.tenant_id = ? AND g.grant_id = ? AND g.purpose = ? "
                "AND g.source_ref = ? AND g.source_sha256 = ? "
                "AND g.expires_at > ? AND w.grant_id IS NULL)"
            )
            guard_params.extend(
                [
                    tenant,
                    binding["grant_id"],
                    binding["purpose"],
                    binding["source_ref"],
                    binding["source_sha256"],
                    authorized_at,
                ]
            )
        if source_family_id is not None:
            if operation.startswith("citedesk.") or operation == "vaultops_study_enrollment":
                guards.append(
                    "EXISTS (SELECT 1 FROM source_family_registrations r "
                    "JOIN source_family_source_authorizations a "
                    "ON a.tenant_id = r.tenant_id AND a.source_family_id = r.source_family_id "
                    "WHERE r.tenant_id = ? AND r.source_family_id = ? "
                    "AND a.source_ref = ? AND a.source_sha256 = ? "
                    "AND (SELECT COUNT(*) FROM source_family_source_authorizations a2 "
                    "WHERE a2.tenant_id = r.tenant_id AND a2.source_family_id = r.source_family_id) >= 1 "
                    "AND NOT EXISTS (SELECT 1 FROM source_family_withdrawals fw "
                    "WHERE fw.tenant_id = r.tenant_id "
                    "AND fw.source_family_id = r.source_family_id))"
                )
                guard_params.extend([
                    tenant, source_family_id, bindings[0]["source_ref"],
                    source_family_member_sha256,
                ])
            else:
                guards.append(
                    "EXISTS (SELECT 1 FROM source_family_registrations r "
                    "WHERE r.tenant_id = ? AND r.source_family_id = ? "
                    "AND NOT EXISTS (SELECT 1 FROM source_family_withdrawals fw "
                    "WHERE fw.tenant_id = r.tenant_id "
                    "AND fw.source_family_id = r.source_family_id) "
                    "AND EXISTS (SELECT 1 FROM source_family_members m "
                    "WHERE m.tenant_id = r.tenant_id "
                    "AND m.source_family_id = r.source_family_id AND m.product = ? "
                    "AND m.source_ref = ? AND m.source_sha256 = ?))"
                )
                guard_params.extend([
                    tenant, source_family_id, product, bindings[0]["source_ref"],
                    source_family_member_sha256,
                ])

        selects = []
        params: list[str | None] = []
        guard_sql = " AND ".join(guards)
        for binding in bindings:
            selects.append(
                "SELECT ?, ?, ?, ?, ?, ?, ?, ? WHERE " + guard_sql
            )
            params.extend(
                [
                    tenant,
                    uuid4().hex,
                    binding["grant_id"],
                    source_family_id,
                    operation,
                    snapshot_sha256,
                    authorized_at,
                    retention_until,
                ]
            )
            params.extend(guard_params)
        result = conn.execute(
            "INSERT INTO purpose_consent_uses "
            "(tenant_id, use_id, grant_id, source_family_id, operation, "
            "snapshot_sha256, authorized_at, retention_until) "
            + " UNION ALL ".join(selects),
            tuple(params),
        )
        return result.rowcount

    def authorize_and_record_use(
        self,
        tenant: str,
        grant_id: str,
        *,
        purpose: str,
        source_ref: str,
        source_sha256: str,
        operation: str,
        snapshot_sha256: str,
        source_family_id: str | None = None,
        source_family_member_sha256: str | None = None,
        product: str | None = None,
    ) -> bool:
        """Authorize and record use under the exact source-family and grant state."""
        if (
            not purpose_grant_id_is_valid(grant_id)
            or not isinstance(purpose, str)
            or purpose not in {
                "inference", "evaluation", "training", "retention", "provider_processing"
            }
            or not isinstance(source_ref, str)
            or not source_ref
            or len(source_ref) > 256
            or not isinstance(source_sha256, str)
            or len(source_sha256) != 64
            or any(char not in "0123456789abcdef" for char in source_sha256)
            or not isinstance(operation, str)
            or not operation
            or len(operation) > 64
            or not isinstance(snapshot_sha256, str)
            or len(snapshot_sha256) != 64
            or any(char not in "0123456789abcdef" for char in snapshot_sha256)
        ):
            return False
        days = self.retention_days.get(tenant)
        if type(days) is not int or not 1 <= days <= 36500:
            return False
        with self.database.connect(tenant) as conn:
            lock = " FOR UPDATE" if self.database.engine.dialect.name == "postgresql" else ""
            if source_family_id is not None:
                if (
                    not isinstance(source_family_id, str)
                    or not source_family_id
                    or len(source_family_id) > 256
                    or not isinstance(product, str)
                    or product not in {
                        "forgeproof", "vaultops", "citedesk", "scottystudio"
                    }
                    or not isinstance(source_family_member_sha256, str)
                    or len(source_family_member_sha256) != 64
                    or any(
                        char not in "0123456789abcdef"
                        for char in source_family_member_sha256
                    )
                ):
                    return False
                registration = conn.execute(
                    "SELECT 1 FROM source_family_registrations "
                    "WHERE tenant_id = ? AND source_family_id = ?" + lock,
                    (tenant, source_family_id),
                ).fetchone()
                family_withdrawal = conn.execute(
                    "SELECT 1 FROM source_family_withdrawals "
                    "WHERE tenant_id = ? AND source_family_id = ?",
                    (tenant, source_family_id),
                ).fetchone()
                source_authorization_required = operation.startswith("citedesk.") or operation == "vaultops_study_enrollment"
                member_current = (
                    source_family_source_authorized(
                        conn, tenant, source_family_id, source_ref,
                        source_family_member_sha256,
                    )
                    if source_authorization_required
                    else conn.execute(
                        "SELECT 1 FROM source_family_members WHERE tenant_id = ? "
                        "AND source_family_id = ? AND product = ? AND source_ref = ? "
                        "AND source_sha256 = ?" + lock,
                        (tenant, source_family_id, product, source_ref, source_family_member_sha256),
                    ).fetchone() is not None
                )
                if (
                    registration is None
                    or family_withdrawal is not None
                    or not member_current
                ):
                    return False
            elif product is not None or source_family_member_sha256 is not None:
                return False
            grant = conn.execute(
                "SELECT * FROM purpose_consent_grants "
                "WHERE tenant_id = ? AND grant_id = ?" + lock,
                (tenant, grant_id),
            ).fetchone()
            withdrawal = conn.execute(
                "SELECT * FROM purpose_consent_withdrawals WHERE tenant_id = ? AND grant_id = ?",
                (tenant, grant_id),
            ).fetchone()
            record = self._record(grant, withdrawal)
            if (
                record is None
                or record["status"] != "active"
                or record["purpose"] != purpose
                or record["source_ref"] != source_ref
                or record["source_sha256"] != source_sha256
            ):
                return False
            authorized_at = utc_stamp(utc_now())
            inserted = self._insert_use_receipts(
                conn,
                tenant,
                [{
                    "grant_id": grant_id,
                    "purpose": purpose,
                    "source_ref": source_ref,
                    "source_sha256": source_sha256,
                }],
                source_family_id=source_family_id,
                source_family_member_sha256=source_family_member_sha256,
                product=product,
                operation=operation,
                snapshot_sha256=snapshot_sha256,
                authorized_at=authorized_at,
                retention_until=utc_stamp(
                    datetime.fromisoformat(authorized_at) + timedelta(days=days)
                ),
            )
            if inserted != 1:
                return False
        return True

    def authorize_and_record_use_bundle(
        self,
        tenant: str,
        bindings: list[dict[str, str]],
        *,
        source_family_id: str,
        product: str,
        operation: str,
        snapshot_sha256: str,
        source_family_member_sha256: str | None = None,
        record_use: bool = True,
    ) -> bool:
        """Atomically validate a grant bundle, optionally recording a use receipt."""
        days = self.retention_days.get(tenant)
        if record_use and (type(days) is not int or not 1 <= days <= 36500):
            return False
        required_purposes = {"evaluation", "retention"}
        if (
            not isinstance(source_family_id, str)
            or not source_family_id
            or len(source_family_id) > 256
            or not isinstance(product, str)
            or product not in {"forgeproof", "vaultops", "citedesk", "scottystudio"}
            or type(record_use) is not bool
            or not isinstance(bindings, list)
            or len(bindings) != 2
            or any(
                not isinstance(binding, dict)
                or set(binding) != {"grant_id", "purpose", "source_ref", "source_sha256"}
                for binding in bindings
            )
        ):
            return False
        if any(
            not isinstance(binding["grant_id"], str)
            or len(binding["grant_id"]) != 32
            or any(char not in "0123456789abcdef" for char in binding["grant_id"])
            or not isinstance(binding["purpose"], str)
            or binding["purpose"] not in required_purposes
            or not isinstance(binding["source_ref"], str)
            or not binding["source_ref"]
            or len(binding["source_ref"]) > 256
            or not isinstance(binding["source_sha256"], str)
            or len(binding["source_sha256"]) != 64
            or any(char not in "0123456789abcdef" for char in binding["source_sha256"])
            for binding in bindings
        ):
            return False
        if (
            {binding["purpose"] for binding in bindings} != required_purposes
            or len({binding["grant_id"] for binding in bindings}) != 2
            or len({(binding["source_ref"], binding["source_sha256"]) for binding in bindings}) != 1
            or (record_use and (
                not isinstance(operation, str)
                or not operation
                or len(operation) > 64
            ))
            or not isinstance(snapshot_sha256, str)
            or len(snapshot_sha256) != 64
            or any(char not in "0123456789abcdef" for char in snapshot_sha256)
        ):
            return False
        family_member_sha256 = (
            bindings[0]["source_sha256"]
            if source_family_member_sha256 is None
            else source_family_member_sha256
        )
        if (
            not isinstance(family_member_sha256, str)
            or len(family_member_sha256) != 64
            or any(char not in "0123456789abcdef" for char in family_member_sha256)
        ):
            return False

        ordered = sorted(bindings, key=lambda binding: binding["grant_id"])
        with self.database.connect(tenant) as conn:
            lock = " FOR UPDATE" if self.database.engine.dialect.name == "postgresql" else ""
            registration = conn.execute(
                "SELECT source_family_id FROM source_family_registrations "
                "WHERE tenant_id = ? AND source_family_id = ?" + lock,
                (tenant, source_family_id),
            ).fetchone()
            withdrawal = conn.execute(
                "SELECT 1 FROM source_family_withdrawals "
                "WHERE tenant_id = ? AND source_family_id = ?",
                (tenant, source_family_id),
            ).fetchone()
            source_authorization_required = operation.startswith("citedesk.") or operation == "vaultops_study_enrollment"
            member_current = (
                source_family_source_authorized(
                    conn,
                    tenant,
                    source_family_id,
                    bindings[0]["source_ref"],
                    family_member_sha256,
                )
                if source_authorization_required
                else conn.execute(
                    "SELECT 1 FROM source_family_members WHERE tenant_id = ? "
                    "AND source_family_id = ? AND product = ? AND source_ref = ? "
                    "AND source_sha256 = ?" + lock,
                    (tenant, source_family_id, product, bindings[0]["source_ref"], family_member_sha256),
                ).fetchone() is not None
            )
            if registration is None or withdrawal is not None or not member_current:
                return False
            for binding in ordered:
                grant = conn.execute(
                    "SELECT * FROM purpose_consent_grants "
                    "WHERE tenant_id = ? AND grant_id = ?"
                    + lock,
                    (tenant, binding["grant_id"]),
                ).fetchone()
                withdrawal = conn.execute(
                    "SELECT * FROM purpose_consent_withdrawals "
                    "WHERE tenant_id = ? AND grant_id = ?",
                    (tenant, binding["grant_id"]),
                ).fetchone()
                record = self._record(grant, withdrawal)
                if (
                    record is None
                    or record["status"] != "active"
                    or record["purpose"] != binding["purpose"]
                    or record["source_ref"] != binding["source_ref"]
                    or record["source_sha256"] != binding["source_sha256"]
                ):
                    return False
            if record_use:
                authorized_at = utc_stamp(utc_now())
                inserted = self._insert_use_receipts(
                    conn,
                    tenant,
                    ordered,
                    source_family_id=source_family_id,
                    source_family_member_sha256=family_member_sha256,
                    product=product,
                    operation=operation,
                    snapshot_sha256=snapshot_sha256,
                    authorized_at=authorized_at,
                    retention_until=utc_stamp(
                        datetime.fromisoformat(authorized_at) + timedelta(days=days)
                    ),
                )
                if inserted != len(ordered):
                    return False
        return True

    def list_uses(self, tenant: str, grant_id: str) -> list[dict]:
        """Return minimized authorization receipts for audit and retention review."""
        with self.database.connect(tenant) as conn:
            rows = conn.execute(
                "SELECT use_id, grant_id, source_family_id, operation, snapshot_sha256, authorized_at, retention_until "
                "FROM purpose_consent_uses WHERE tenant_id = ? AND grant_id = ? "
                "ORDER BY authorized_at, use_id",
                (tenant, grant_id),
            ).fetchall()
        return [dict(row._mapping) for row in rows]

    def list_family_uses(self, tenant: str, source_family_id: str) -> list[dict]:
        """Return minimized, retained use receipts attributed to one source family."""
        with self.database.connect(tenant) as conn:
            rows = conn.execute(
                "SELECT use_id, grant_id, operation, snapshot_sha256, authorized_at, retention_until "
                "FROM purpose_consent_uses WHERE tenant_id = ? AND source_family_id = ? "
                "ORDER BY authorized_at, use_id",
                (tenant, source_family_id),
            ).fetchall()
        return [dict(row._mapping) for row in rows]

    def family_use_summary(self, tenant: str, source_family_id: str) -> dict:
        """Summarize attributed and legacy-unattributed CiteDesk use receipts."""
        from hashlib import sha256

        with self.database.connect(tenant) as conn:
            family_rows = conn.execute(
                "SELECT use_id FROM purpose_consent_uses "
                "WHERE tenant_id = ? AND source_family_id = ? ORDER BY use_id",
                (tenant, source_family_id),
            ).fetchall()
            legacy = conn.execute(
                "SELECT COUNT(*) FROM purpose_consent_uses "
                "WHERE tenant_id = ? AND source_family_id IS NULL "
                "AND operation LIKE 'citedesk.%'",
                (tenant,),
            ).scalar_one()
        use_ids = [row[0] for row in family_rows]
        return {
            "attributed_use_count": len(use_ids),
            "attributed_use_ids_sha256": sha256("\n".join(use_ids).encode()).hexdigest(),
            "legacy_unattributed_citedesk_use_count": int(legacy),
        }

    def purge_expired_uses(self, tenant: str, *, now: datetime | None = None, apply: bool = False) -> dict:
        """Dry-run or purge expired use receipts; DB triggers preserve digest tombstones."""
        from hashlib import sha256
        import json

        current = now or utc_now()
        if current.tzinfo is None or current.utcoffset() is None:
            raise ValueError("purge time must include a timezone")
        current = current.astimezone(timezone.utc)
        cutoff = utc_stamp(current)
        with self.database.connect(tenant) as conn:
            rows = conn.execute(
                "SELECT use_id, snapshot_sha256, retention_until FROM purpose_consent_uses "
                "WHERE tenant_id = ? ORDER BY use_id",
                (tenant,),
            ).fetchall()
            candidates = []
            invalid = 0
            for row in rows:
                try:
                    deadline = datetime.fromisoformat(row["retention_until"])
                    if deadline.tzinfo is None or deadline.utcoffset() is None:
                        raise ValueError("retention deadline lacks timezone")
                except (TypeError, ValueError):
                    invalid += 1
                    continue
                if deadline.astimezone(timezone.utc) <= current:
                    candidates.append(row)
            # Purpose-use receipts can also be lineage inputs for admitted
            # TITO training jobs. Keep those receipts until the coordinated
            # retention sweep has scrubbed the dependent job and its releases.
            # This guard also applies during restore quarantine, where a
            # restored job may still cite a receipt whose deadline has passed.
            candidate_ids = {row["use_id"] for row in candidates}
            dependent_job_ids: set[str] = set()
            malformed_tito_jobs: set[str] = set()
            if candidate_ids:
                from packages.plane3_flywheel.training_tombstones import (
                    valid_training_job_tombstone,
                )

                registered_tito_job_ids = {
                    "job-" + job_id
                    for (job_id,) in conn.execute(
                        "SELECT job_id FROM tito_training_job_bindings "
                        "WHERE tenant_id = ?",
                        (tenant,),
                    ).fetchall()
                }
                job_rows = conn.execute(
                    "SELECT id, document FROM run_journal "
                    "WHERE tenant = ? AND id LIKE 'job-%' ORDER BY id",
                    (tenant,),
                ).fetchall()
                for job_row in job_rows:
                    job_id = job_row["id"]
                    job = job_row["document"]
                    if (
                        isinstance(job, dict)
                        and job.get("payload_purged") is True
                        and valid_training_job_tombstone(
                            job,
                            tenant_id=tenant,
                            job_id=job_id.removeprefix("job-"),
                        )
                    ):
                        continue
                    if not isinstance(job, dict):
                        if job_id in registered_tito_job_ids:
                            malformed_tito_jobs.add(job_id)
                        continue
                    manifest = job.get("source_manifest")
                    tito_context = (
                        job_id in registered_tito_job_ids
                        or "tito_training_use" in job
                        or "tito_training_binding_sha256" in job
                    )
                    if not isinstance(manifest, list):
                        if tito_context or "source_manifest" in job:
                            malformed_tito_jobs.add(job_id)
                        continue
                    has_tito_source = False
                    malformed_manifest = False
                    for source in manifest:
                        if not isinstance(source, dict):
                            malformed_manifest = True
                            continue
                        if source.get("source_kind") != "tito_manifest":
                            continue
                        has_tito_source = True
                        use_ids = source.get("purpose_use_receipt_ids")
                        if (not isinstance(use_ids, list)
                                or any(not isinstance(use_id, str) for use_id in use_ids)):
                            malformed_manifest = True
                            continue
                        if candidate_ids.intersection(use_ids):
                            dependent_job_ids.add(job_id)
                    if tito_context and (malformed_manifest or not has_tito_source):
                        malformed_tito_jobs.add(job_id)
            deleted = []
            changed_during_purge = []
            if apply and not dependent_job_ids and not malformed_tito_jobs:
                for row in candidates:
                    result = conn.execute(
                        "DELETE FROM purpose_consent_uses WHERE tenant_id = ? AND use_id = ? "
                        "AND snapshot_sha256 = ? AND retention_until = ? AND retention_until <= ?",
                        (tenant, row["use_id"], row["snapshot_sha256"], row["retention_until"], cutoff),
                    )
                    if result.rowcount == 1:
                        deleted.append(row["use_id"])
                    else:
                        changed_during_purge.append(row["use_id"])
            tombstones = []
            for offset in range(0, len(deleted), 500):
                chunk = deleted[offset : offset + 500]
                tombstones.extend(
                    conn.execute(
                        "SELECT use_id, snapshot_sha256 FROM purpose_consent_use_tombstones "
                        "WHERE tenant_id = ? AND use_id IN ("
                        + ",".join("?" for _ in chunk)
                        + ")",
                        (tenant, *chunk),
                    ).fetchall()
                )
        tombstone_hashes = {
            row["use_id"]: row["snapshot_sha256"] for row in tombstones
        }
        expected_hashes = {
            row["use_id"]: row["snapshot_sha256"]
            for row in candidates
            if row["use_id"] in deleted
        }
        missing = sum(
            tombstone_hashes.get(use_id) != snapshot_sha256
            for use_id, snapshot_sha256 in expected_hashes.items()
        )
        def digest(ids):
            return sha256(json.dumps(sorted(ids)).encode()).hexdigest()

        return {
            "status": "review_required" if (
                invalid or missing or dependent_job_ids or malformed_tito_jobs
                or changed_during_purge
            ) else "complete",
            "tenant_id": tenant,
            "mode": "apply" if apply else "dry_run",
            "scanned": len(rows),
            "expired_candidates": len(candidates),
            "purged": len(deleted),
            "candidate_use_ids_sha256": digest([row["use_id"] for row in candidates]),
            "purged_use_ids_sha256": digest(deleted),
            "invalid_or_missing_deadline": invalid,
            "missing_tombstones": missing,
            "changed_during_purge": len(changed_during_purge),
            "changed_use_ids_sha256": digest(sorted(changed_during_purge)),
            "blocked_by_dependent_training_jobs": len(dependent_job_ids),
            "dependent_training_job_ids_sha256": digest(sorted(dependent_job_ids)),
            "malformed_training_job_lineage": len(malformed_tito_jobs),
            "malformed_training_job_ids_sha256": digest(sorted(malformed_tito_jobs)),
        }

    def withdraw(
        self,
        tenant: str,
        actor: str,
        grant_id: str,
        reason: str,
        *,
        start_cleanup_attempt: bool = False,
    ) -> dict | None:
        if (
            not isinstance(tenant, str)
            or not tenant.strip()
            or tenant != tenant.strip()
            or len(tenant) > 256
        ):
            raise InvalidGrant("tenant is invalid")
        if not isinstance(actor, str) or not actor.strip() or len(actor) > 128:
            raise InvalidGrant("withdrawal actor is invalid")
        if not purpose_grant_id_is_valid(grant_id):
            raise InvalidGrant("purpose grant ID is invalid")
        if not isinstance(reason, str) or not reason.strip() or len(reason) > 512:
            raise InvalidGrant("purpose grant withdrawal reason is invalid")
        with self.database.connect(tenant) as conn:
            grant_query = (
                "SELECT * FROM purpose_consent_grants WHERE tenant_id = ? AND grant_id = ?"
            )
            if self.database.engine.dialect.name == "postgresql":
                grant_query += " FOR UPDATE"
            grant = conn.execute(
                grant_query,
                (tenant, grant_id),
            ).fetchone()
            if grant is None:
                return None
            withdrawal = conn.execute(
                "SELECT * FROM purpose_consent_withdrawals WHERE tenant_id = ? AND grant_id = ?",
                (tenant, grant_id),
            ).fetchone()
            if withdrawal is None:
                conn.execute(
                    "INSERT INTO purpose_consent_withdrawals "
                    "(tenant_id, grant_id, withdrawn_at, withdrawn_by, reason) "
                    "VALUES (?, ?, ?, ?, ?) ON CONFLICT (tenant_id, grant_id) DO NOTHING",
                    (tenant, grant_id, utc_stamp(utc_now()), actor.strip(), reason.strip()),
                )
                withdrawal = conn.execute(
                    "SELECT * FROM purpose_consent_withdrawals WHERE tenant_id = ? AND grant_id = ?",
                    (tenant, grant_id),
                ).fetchone()
            cleanup_attempt = (
                insert_start_event(conn, tenant, "purpose_grant", grant_id)
                if start_cleanup_attempt
                else None
            )
        result = self._record(grant, withdrawal)
        if cleanup_attempt is not None:
            result["_cleanup_attempt_start"] = cleanup_attempt
        return result
