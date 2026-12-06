"""Durable WriteMandate & IntentLedger for VaultOps supervised write execution (ADR-008)."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import hashlib
import json
from typing import Any
from uuid import uuid4

from packages.core.database import PilotDatabase


ACTIVE_CAP_STATUSES = frozenset(
    {"committed_intent", "confirmed", "pending_reconciliation", "needs_operator_reconciliation"}
)


class IntentPurgedError(RuntimeError):
    """A terminal intent was purged; its claim and idempotency key remain reserved."""


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _iso_now() -> str:
    return _utc_now().isoformat()


@dataclass(frozen=True)
class WriteMandate:
    """Authority mandate binding one claim's refund parameters and safety caps."""

    tenant_id: str
    merchant_id: str
    charge_id: str
    claim_id: str
    amount_cents: int
    currency: str
    cap_cents: int
    expires_at: datetime
    approver: str
    cumulative_prior_refunds_cents: int = 0
    charge_amount_cents: int | None = None

    def __post_init__(self) -> None:
        for field_name in ("tenant_id", "merchant_id", "charge_id", "claim_id", "currency", "approver"):
            val = getattr(self, field_name)
            if not isinstance(val, str) or not val.strip():
                raise ValueError(f"{field_name} must be a non-empty string")
        if self.amount_cents <= 0:
            raise ValueError("amount_cents must be positive")
        if self.cap_cents <= 0:
            raise ValueError("cap_cents must be positive")
        if self.cumulative_prior_refunds_cents < 0:
            raise ValueError("cumulative_prior_refunds_cents cannot be negative")
        if self.charge_amount_cents is not None and self.charge_amount_cents <= 0:
            raise ValueError("charge_amount_cents must be positive when provided")

    def claim_key(self) -> tuple[str, str, str, str]:
        return (self.tenant_id, self.merchant_id, self.charge_id, self.claim_id)

    def charge_key(self) -> tuple[str, str, str]:
        return (self.tenant_id, self.merchant_id, self.charge_id)

    def effective_cap_cents(self) -> int:
        if self.charge_amount_cents is not None:
            return min(self.cap_cents, self.charge_amount_cents)
        return self.cap_cents

    def is_expired(self, now: datetime | None = None) -> bool:
        current = _ensure_utc(now or _utc_now())
        return current >= _ensure_utc(self.expires_at)

    def idempotency_key(self) -> str:
        """Deterministic idempotency key bound to the mandate's core identity and authority."""
        payload = {
            "tenant_id": self.tenant_id,
            "merchant_id": self.merchant_id,
            "charge_id": self.charge_id,
            "claim_id": self.claim_id,
            "amount_cents": self.amount_cents,
            "currency": self.currency.lower(),
            "cap_cents": self.cap_cents,
            "expires_at": _ensure_utc(self.expires_at).isoformat(),
            "approver": self.approver,
        }
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        digest = hashlib.sha256(canonical).hexdigest()[:32]
        return f"vops_{digest}"

    def to_dict(self) -> dict[str, Any]:
        return {
            "tenant_id": self.tenant_id,
            "merchant_id": self.merchant_id,
            "charge_id": self.charge_id,
            "claim_id": self.claim_id,
            "amount_cents": self.amount_cents,
            "currency": self.currency.lower(),
            "cap_cents": self.cap_cents,
            "expires_at": _ensure_utc(self.expires_at).isoformat(),
            "approver": self.approver,
            "cumulative_prior_refunds_cents": self.cumulative_prior_refunds_cents,
            "charge_amount_cents": self.charge_amount_cents,
        }


@dataclass
class IntentRecord:
    """Durable ledger record for a single refund write intent."""

    intent_id: str
    idempotency_key: str
    mandate: WriteMandate
    ticket_ids: list[str]
    status: str
    cumulative_prior_refunds_cents: int = 0
    provider_refund_id: str | None = None
    provider_status: str | None = None
    webhook_status: str | None = None
    reason: str | None = None
    created_at: str = field(default_factory=_iso_now)
    updated_at: str = field(default_factory=_iso_now)
    events: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self, *, duplicate_ticket: bool = False) -> dict[str, Any]:
        return {
            "intent_id": self.intent_id,
            "idempotency_key": self.idempotency_key,
            "tenant_id": self.mandate.tenant_id,
            "merchant_id": self.mandate.merchant_id,
            "charge_id": self.mandate.charge_id,
            "claim_id": self.mandate.claim_id,
            "amount_cents": self.mandate.amount_cents,
            "currency": self.mandate.currency.lower(),
            "cap_cents": self.mandate.cap_cents,
            "expires_at": _ensure_utc(self.mandate.expires_at).isoformat(),
            "approver": self.mandate.approver,
            "ticket_ids": list(self.ticket_ids),
            "status": self.status,
            "cumulative_prior_refunds_cents": self.cumulative_prior_refunds_cents,
            "provider_refund_id": self.provider_refund_id,
            "provider_status": self.provider_status,
            "webhook_status": self.webhook_status,
            "reason": self.reason,
            "duplicate_ticket": duplicate_ticket,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "events": list(self.events),
        }


class IntentLedger:
    """Durable ledger binding each claim to one idempotency key and tracking cumulative refunds."""

    def __init__(self, db_path: str | None = None, db_url: str | None = None) -> None:
        self._database = PilotDatabase(db_url or db_path) if (db_url or db_path) else None
        self._by_id: dict[str, IntentRecord] = {}
        self._by_claim: dict[tuple[str, str, str, str], str] = {}
        self._by_idem: dict[str, str] = {}
        self._loaded_tenants: set[str] = set()
        if self._database is not None:
            if self._database.engine.dialect.name == "sqlite":
                self._init_table()
                self._load_sqlite()

    def _init_table(self) -> None:
        assert self._database is not None
        with self._database.connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS vaultops_intents (
                    tenant_id TEXT NOT NULL,
                    intent_id TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL,
                    claim_key TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    PRIMARY KEY (tenant_id, intent_id),
                    UNIQUE (tenant_id, idempotency_key),
                    UNIQUE (tenant_id, claim_key)
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS vaultops_charge_caps (
                    tenant_id TEXT NOT NULL,
                    merchant_id TEXT NOT NULL,
                    charge_id TEXT NOT NULL,
                    cap_cents INTEGER NOT NULL,
                    baseline_cents INTEGER NOT NULL,
                    reserved_cents INTEGER NOT NULL,
                    PRIMARY KEY (tenant_id, merchant_id, charge_id)
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS vaultops_recovery_attempts (
                    tenant_id TEXT NOT NULL,
                    intent_id TEXT NOT NULL,
                    worker_id TEXT NOT NULL,
                    lease_expires_at REAL NOT NULL,
                    attempt_count INTEGER NOT NULL,
                    lease_started_at TEXT NOT NULL,
                    last_attempt_started_at TEXT,
                    last_attempt_finished_at TEXT,
                    last_outcome TEXT,
                    last_error_class TEXT,
                    PRIMARY KEY (tenant_id, intent_id)
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS vaultops_intent_tombstones (
                    tenant_id TEXT NOT NULL,
                    intent_id TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL,
                    claim_key TEXT NOT NULL,
                    payload_sha256 TEXT NOT NULL,
                    purged_at TEXT NOT NULL,
                    PRIMARY KEY (tenant_id, intent_id),
                    UNIQUE (tenant_id, idempotency_key),
                    UNIQUE (tenant_id, claim_key)
                )
                """
            )

    def claim_recovery_attempt(
        self,
        tenant_id: str,
        intent_id: str,
        worker_id: str,
        *,
        lease_seconds: int = 120,
        now: datetime | None = None,
    ) -> bool:
        """Atomically claim one recovery lease; return False when another worker owns it."""
        if not worker_id or lease_seconds <= 0:
            raise ValueError("worker_id and positive lease_seconds are required")
        if self._database is None:
            return True
        with self._database.connect(tenant_id) as conn:
            if now is None:
                if self._database.engine.dialect.name == "postgresql":
                    now_epoch = float(
                        conn.execute(
                            "SELECT EXTRACT(EPOCH FROM clock_timestamp()) AS now_epoch"
                        ).fetchone()["now_epoch"]
                    )
                else:
                    now_epoch = float(
                        conn.execute(
                            "SELECT CAST(strftime('%s', 'now') AS REAL) AS now_epoch"
                        ).fetchone()["now_epoch"]
                    )
                instant = datetime.fromtimestamp(now_epoch, timezone.utc)
            else:
                instant = now
                now_epoch = instant.timestamp()
            started = instant.astimezone(timezone.utc).isoformat()
            row = conn.execute(
                """
                INSERT INTO vaultops_recovery_attempts
                    (tenant_id, intent_id, worker_id, lease_expires_at, attempt_count,
                     lease_started_at, last_attempt_started_at, last_attempt_finished_at,
                     last_outcome, last_error_class)
                VALUES (?, ?, ?, ?, 0, ?, NULL, NULL, NULL, NULL)
                ON CONFLICT(tenant_id, intent_id) DO UPDATE SET
                    worker_id = excluded.worker_id,
                    lease_expires_at = excluded.lease_expires_at,
                    lease_started_at = excluded.lease_started_at
                WHERE vaultops_recovery_attempts.lease_expires_at <= ?
                RETURNING intent_id
                """,
                (
                    tenant_id,
                    intent_id,
                    worker_id,
                    now_epoch + lease_seconds,
                    started,
                    now_epoch,
                ),
            ).fetchone()
        return row is not None

    def finish_recovery_attempt(
        self,
        tenant_id: str,
        intent_id: str,
        worker_id: str,
        *,
        outcome: str,
        error_class: str | None = None,
        attempted: bool = True,
        now: datetime | None = None,
    ) -> bool:
        """Release a lease and persist status-only recovery telemetry for its owner."""
        if self._database is None:
            return True
        instant = now or datetime.now(timezone.utc)
        finished = instant.astimezone(timezone.utc).isoformat()
        with self._database.connect(tenant_id) as conn:
            result = conn.execute(
                """
                UPDATE vaultops_recovery_attempts
                SET lease_expires_at = 0,
                    attempt_count = attempt_count + ?,
                    last_attempt_started_at = CASE WHEN ? = 1 THEN lease_started_at ELSE last_attempt_started_at END,
                    last_attempt_finished_at = CASE WHEN ? = 1 THEN ? ELSE last_attempt_finished_at END,
                    last_outcome = CASE WHEN ? = 1 THEN ? ELSE last_outcome END,
                    last_error_class = CASE WHEN ? = 1 THEN ? ELSE last_error_class END
                WHERE tenant_id = ? AND intent_id = ? AND worker_id = ?
                """,
                (
                    int(attempted),
                    int(attempted),
                    int(attempted),
                    finished,
                    int(attempted),
                    outcome,
                    int(attempted),
                    error_class,
                    tenant_id,
                    intent_id,
                    worker_id,
                ),
            )
        return result.rowcount == 1

    def get_recovery_telemetry(self, tenant_id: str, intent_id: str) -> dict[str, Any] | None:
        if self._database is None:
            return None
        with self._database.connect(tenant_id) as conn:
            row = conn.execute(
                """
                SELECT attempt_count, lease_started_at, last_attempt_started_at, last_attempt_finished_at,
                       last_outcome, last_error_class, lease_expires_at
                FROM vaultops_recovery_attempts
                WHERE tenant_id = ? AND intent_id = ?
                """,
                (tenant_id, intent_id),
            ).fetchone()
        return dict(row._mapping) if row is not None else None

    def _load_sqlite(self) -> None:
        assert self._database is not None
        with self._database.connect() as conn:
            rows = conn.execute("SELECT payload_json FROM vaultops_intents").fetchall()
        for row in rows:
            self._cache_record(self._decode_record(json.loads(row["payload_json"])))
        self._loaded_tenants.update(record.mandate.tenant_id for record in self._by_id.values())

    @staticmethod
    def _decode_record(data: dict[str, Any]) -> IntentRecord:
        mandate = WriteMandate(
            tenant_id=data["tenant_id"], merchant_id=data["merchant_id"],
            charge_id=data["charge_id"], claim_id=data["claim_id"],
            amount_cents=data["amount_cents"], currency=data["currency"],
            cap_cents=data["cap_cents"], expires_at=datetime.fromisoformat(data["expires_at"]),
            approver=data["approver"],
            cumulative_prior_refunds_cents=data.get("cumulative_prior_refunds_cents", 0),
            charge_amount_cents=data.get("charge_amount_cents"),
        )
        return IntentRecord(
            intent_id=data["intent_id"], idempotency_key=data["idempotency_key"],
            mandate=mandate, ticket_ids=list(data.get("ticket_ids", [])),
            status=data["status"],
            cumulative_prior_refunds_cents=data.get("cumulative_prior_refunds_cents", 0),
            provider_refund_id=data.get("provider_refund_id"),
            provider_status=data.get("provider_status"), webhook_status=data.get("webhook_status"),
            reason=data.get("reason"), created_at=data["created_at"],
            updated_at=data["updated_at"], events=list(data.get("events", [])),
        )

    def _cache_record(self, record: IntentRecord) -> None:
        self._by_id[record.intent_id] = record
        self._by_claim[record.mandate.claim_key()] = record.intent_id
        self._by_idem[record.idempotency_key] = record.intent_id

    def _load_tenant(self, tenant_id: str, *, refresh: bool = False) -> None:
        if tenant_id in self._loaded_tenants and not refresh:
            return
        if self._database is not None:
            if refresh:
                old_ids = [
                    intent_id
                    for intent_id, record in self._by_id.items()
                    if record.mandate.tenant_id == tenant_id
                ]
                for intent_id in old_ids:
                    record = self._by_id.pop(intent_id)
                    self._by_claim.pop(record.mandate.claim_key(), None)
                    self._by_idem.pop(record.idempotency_key, None)
            with self._database.connect(tenant_id) as conn:
                rows = conn.execute(
                    "SELECT payload_json FROM vaultops_intents WHERE tenant_id = ?",
                    (tenant_id,),
                ).fetchall()
            for row in rows:
                self._cache_record(self._decode_record(json.loads(row["payload_json"])))
        self._loaded_tenants.add(tenant_id)

    def _persist(self, record: IntentRecord) -> None:
        if self._database is None:
            return
        with self._database.connect(record.mandate.tenant_id) as conn:
            self._persist_on_connection(conn, record)

    @staticmethod
    def _payload(record: IntentRecord) -> tuple[str, str]:
        payload = record.to_dict()
        payload["charge_amount_cents"] = record.mandate.charge_amount_cents
        claim_str = json.dumps(list(record.mandate.claim_key()))
        return claim_str, json.dumps(payload)

    def _persist_on_connection(self, conn, record: IntentRecord) -> None:
        claim_str, payload_json = self._payload(record)
        try:
            conn.execute(
                """
                INSERT INTO vaultops_intents (intent_id, tenant_id, idempotency_key, claim_key, payload_json)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(tenant_id, intent_id) DO UPDATE SET payload_json = excluded.payload_json
                """,
                (record.intent_id, record.mandate.tenant_id, record.idempotency_key, claim_str, payload_json),
            )
        except Exception as exc:
            self._raise_if_purged_identity(exc)
            raise

    @staticmethod
    def _raise_if_purged_identity(exc: Exception) -> None:
        if "retained no-replay tombstone" in str(exc):
            raise IntentPurgedError(
                "This claim has a retained no-replay tombstone; create a new authorized claim."
            ) from exc

    def _insert_or_load(self, record: IntentRecord) -> tuple[IntentRecord, bool]:
        if self._database is None:
            return record, True
        with self._database.connect(record.mandate.tenant_id) as conn:
            return self._insert_record_on_connection(conn, record)

    def _insert_record_on_connection(self, conn, record: IntentRecord) -> tuple[IntentRecord, bool]:
        claim_str, payload_json = self._payload(record)
        tombstone = conn.execute(
            "SELECT 1 FROM vaultops_intent_tombstones "
            "WHERE tenant_id = ? AND (claim_key = ? OR idempotency_key = ?) LIMIT 1",
            (record.mandate.tenant_id, claim_str, record.idempotency_key),
        ).fetchone()
        if tombstone is not None:
            raise IntentPurgedError(
                "This claim has a retained no-replay tombstone; create a new authorized claim."
            )
        try:
            inserted = conn.execute(
                """
                INSERT INTO vaultops_intents
                    (intent_id, tenant_id, idempotency_key, claim_key, payload_json)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT DO NOTHING
                RETURNING intent_id
                """,
                (
                    record.intent_id,
                    record.mandate.tenant_id,
                    record.idempotency_key,
                    claim_str,
                    payload_json,
                ),
            ).fetchone()
        except Exception as exc:
            self._raise_if_purged_identity(exc)
            raise
        if inserted is not None:
            return record, True
        existing = conn.execute(
            "SELECT payload_json FROM vaultops_intents "
            "WHERE tenant_id = ? AND (claim_key = ? OR idempotency_key = ?)",
            (record.mandate.tenant_id, claim_str, record.idempotency_key),
        ).fetchone()
        if existing is None:
            raise RuntimeError("Intent uniqueness conflict could not be reconciled")
        return self._decode_record(json.loads(existing["payload_json"])), False

    @staticmethod
    def _new_record(
        mandate: WriteMandate,
        ticket_id: str,
        *,
        status: str,
        cumulative_prior_refunds_cents: int,
        reason: str | None = None,
    ) -> IntentRecord:
        now_iso = _iso_now()
        return IntentRecord(
            intent_id=f"int_{uuid4().hex}",
            idempotency_key=mandate.idempotency_key(),
            mandate=mandate,
            ticket_ids=[ticket_id],
            status=status,
            cumulative_prior_refunds_cents=cumulative_prior_refunds_cents,
            reason=reason,
            created_at=now_iso,
            updated_at=now_iso,
            events=[
                {
                    "at": now_iso,
                    "event": "intent_committed",
                    "ticket_id": ticket_id,
                    "status": status,
                    "reason": reason,
                }
            ],
        )

    def get_by_claim(
        self, tenant_id: str, merchant_id: str, charge_id: str, claim_id: str
    ) -> IntentRecord | None:
        self._load_tenant(tenant_id, refresh=True)
        intent_id = self._by_claim.get((tenant_id, merchant_id, charge_id, claim_id))
        return self._by_id.get(intent_id) if intent_id else None

    def get_by_intent_id(self, intent_id: str, tenant_id: str | None = None) -> IntentRecord | None:
        if tenant_id is not None:
            self._load_tenant(tenant_id, refresh=True)
            record = self._by_id.get(intent_id)
            if self._database is not None and self._database.engine.dialect.name == "postgresql":
                return record if record and record.mandate.tenant_id == tenant_id else None
            # SQLite cannot enforce RLS; keep the API's established 403 response
            # by returning the found row for its authenticated-owner check.
            return record
        if self._database is not None and self._database.engine.dialect.name != "sqlite":
            raise ValueError("tenant_id is required for persistent PostgreSQL intent lookups")
        return self._by_id.get(intent_id)

    def get_by_idempotency_key(
        self, idempotency_key: str, tenant_id: str | None = None
    ) -> IntentRecord | None:
        if tenant_id is not None:
            self._load_tenant(tenant_id, refresh=True)
        elif self._database is not None and self._database.engine.dialect.name != "sqlite":
            raise ValueError("tenant_id is required for persistent PostgreSQL intent lookups")
        intent_id = self._by_idem.get(idempotency_key)
        record = self._by_id.get(intent_id) if intent_id else None
        return record if tenant_id is None or (record and record.mandate.tenant_id == tenant_id) else None

    def cumulative_refunded_cents(
        self,
        tenant_id: str,
        merchant_id: str,
        charge_id: str,
        *,
        include_pending: bool = True,
    ) -> int:
        self._load_tenant(tenant_id, refresh=True)
        allowed = ACTIVE_CAP_STATUSES if include_pending else frozenset({"confirmed"})
        total = 0
        for rec in self._by_id.values():
            if (
                rec.mandate.tenant_id == tenant_id
                and rec.mandate.merchant_id == merchant_id
                and rec.mandate.charge_id == charge_id
                and rec.status in allowed
            ):
                total += rec.mandate.amount_cents
        return total

    def commit_intent(
        self,
        mandate: WriteMandate,
        ticket_id: str,
        *,
        status: str = "committed_intent",
        cumulative_prior_refunds_cents: int = 0,
        reason: str | None = None,
    ) -> tuple[IntentRecord, bool]:
        """Durably commit an intent or attach a duplicate ticket to the existing claim intent."""
        self._load_tenant(mandate.tenant_id, refresh=True)
        claim_key = mandate.claim_key()
        existing_id = self._by_claim.get(claim_key)
        if existing_id is not None:
            record = self._by_id[existing_id]
            if ticket_id not in record.ticket_ids:
                record.ticket_ids.append(ticket_id)
            record.updated_at = _iso_now()
            record.events.append(
                {
                    "at": record.updated_at,
                    "event": "duplicate_ticket_attached",
                    "ticket_id": ticket_id,
                    "status": record.status,
                }
            )
            self._persist(record)
            return record, False

        idem_key = mandate.idempotency_key()
        intent_id = f"int_{uuid4().hex}"
        now_iso = _iso_now()
        record = IntentRecord(
            intent_id=intent_id,
            idempotency_key=idem_key,
            mandate=mandate,
            ticket_ids=[ticket_id],
            status=status,
            cumulative_prior_refunds_cents=cumulative_prior_refunds_cents,
            reason=reason,
            created_at=now_iso,
            updated_at=now_iso,
            events=[
                {
                    "at": now_iso,
                    "event": "intent_committed",
                    "ticket_id": ticket_id,
                    "status": status,
                    "reason": reason,
                }
            ],
        )
        persisted, created = self._insert_or_load(record)
        if not created:
            if ticket_id not in persisted.ticket_ids:
                persisted.ticket_ids.append(ticket_id)
                persisted.updated_at = _iso_now()
                persisted.events.append(
                    {
                        "at": persisted.updated_at,
                        "event": "duplicate_ticket_attached",
                        "ticket_id": ticket_id,
                        "status": persisted.status,
                    }
                )
                self._persist(persisted)
        self._cache_record(persisted)
        return persisted, created

    def reserve_and_commit_intent(
        self,
        mandate: WriteMandate,
        ticket_id: str,
        *,
        cap_cents: int,
    ) -> tuple[IntentRecord, bool]:
        """Atomically reserve cumulative charge capacity and commit its intent."""
        if not ticket_id or not ticket_id.strip():
            raise ValueError("ticket_id must be a non-empty string")
        tenant_id = mandate.tenant_id
        claim_str = json.dumps(list(mandate.claim_key()))
        self._load_tenant(tenant_id, refresh=True)

        if self._database is None:
            existing = self.get_by_claim(
                tenant_id, mandate.merchant_id, mandate.charge_id, mandate.claim_id
            )
            if existing is not None:
                return self.commit_intent(mandate, ticket_id)
            prior = max(
                mandate.cumulative_prior_refunds_cents,
                self.cumulative_refunded_cents(
                    tenant_id, mandate.merchant_id, mandate.charge_id
                ),
            )
            accepted = prior + mandate.amount_cents <= cap_cents
            record = self._new_record(
                mandate,
                ticket_id,
                status="committed_intent" if accepted else "blocked_cap_exceeded",
                cumulative_prior_refunds_cents=prior,
                reason=None
                if accepted
                else f"Cumulative refunds ({prior + mandate.amount_cents} cents) would exceed allowed cap ({cap_cents} cents).",
            )
            persisted, created = self._insert_or_load(record)
            self._cache_record(persisted)
            return persisted, created

        with self._database.connect(tenant_id) as conn:
            existing = conn.execute(
                "SELECT payload_json FROM vaultops_intents WHERE tenant_id = ? AND claim_key = ?",
                (tenant_id, claim_str),
            ).fetchone()
            if existing is not None:
                record = self._decode_record(json.loads(existing["payload_json"]))
                self._attach_ticket(record, ticket_id)
                self._persist_on_connection(conn, record)
                created = False
            else:
                active_total = 0
                prior_rows = conn.execute(
                    "SELECT payload_json FROM vaultops_intents WHERE tenant_id = ?",
                    (tenant_id,),
                ).fetchall()
                for prior_row in prior_rows:
                    prior_record = self._decode_record(json.loads(prior_row["payload_json"]))
                    if (
                        prior_record.status in ACTIVE_CAP_STATUSES
                        and prior_record.mandate.merchant_id == mandate.merchant_id
                        and prior_record.mandate.charge_id == mandate.charge_id
                    ):
                        active_total += prior_record.mandate.amount_cents
                baseline = max(
                    0, mandate.cumulative_prior_refunds_cents - active_total
                )
                prior_total = max(mandate.cumulative_prior_refunds_cents, active_total)
                cap_row = conn.execute(
                    "SELECT cap_cents, baseline_cents, reserved_cents "
                    "FROM vaultops_charge_caps WHERE tenant_id = ? AND merchant_id = ? AND charge_id = ?",
                    (tenant_id, mandate.merchant_id, mandate.charge_id),
                ).fetchone()
                if cap_row is None:
                    conn.execute(
                        "INSERT INTO vaultops_charge_caps "
                        "(tenant_id, merchant_id, charge_id, cap_cents, baseline_cents, reserved_cents) "
                        "VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT DO NOTHING",
                        (
                            tenant_id,
                            mandate.merchant_id,
                            mandate.charge_id,
                            cap_cents,
                            baseline,
                            prior_total,
                        ),
                    )

                # This UPDATE obtains the per-charge row lock in PostgreSQL and
                # the SQLite writer lock before reading the serialized totals.
                conn.execute(
                    "UPDATE vaultops_charge_caps SET "
                    "cap_cents = CASE WHEN cap_cents < ? THEN cap_cents ELSE ? END, "
                    "baseline_cents = CASE WHEN baseline_cents > ? THEN baseline_cents ELSE ? END, "
                    "reserved_cents = CASE WHEN reserved_cents > ? THEN reserved_cents ELSE ? END "
                    "WHERE tenant_id = ? AND merchant_id = ? AND charge_id = ?",
                    (
                        cap_cents,
                        cap_cents,
                        baseline,
                        baseline,
                        prior_total,
                        prior_total,
                        tenant_id,
                        mandate.merchant_id,
                        mandate.charge_id,
                    ),
                )
                cap_row = conn.execute(
                    "SELECT cap_cents, baseline_cents, reserved_cents "
                    "FROM vaultops_charge_caps WHERE tenant_id = ? AND merchant_id = ? AND charge_id = ?",
                    (tenant_id, mandate.merchant_id, mandate.charge_id),
                ).fetchone()
                prior = int(cap_row["reserved_cents"])
                accepted = prior + mandate.amount_cents <= int(cap_row["cap_cents"])
                if accepted:
                    conn.execute(
                        "UPDATE vaultops_charge_caps SET reserved_cents = reserved_cents + ? "
                        "WHERE tenant_id = ? AND merchant_id = ? AND charge_id = ? "
                        "AND reserved_cents + ? <= cap_cents",
                        (
                            mandate.amount_cents,
                            tenant_id,
                            mandate.merchant_id,
                            mandate.charge_id,
                            mandate.amount_cents,
                        ),
                    )
                record = self._new_record(
                    mandate,
                    ticket_id,
                    status="committed_intent" if accepted else "blocked_cap_exceeded",
                    cumulative_prior_refunds_cents=prior,
                    reason=None
                    if accepted
                    else f"Cumulative refunds ({prior + mandate.amount_cents} cents) would exceed allowed cap ({int(cap_row['cap_cents'])} cents).",
                )
                record, created = self._insert_record_on_connection(conn, record)
                if not created and accepted:
                    conn.execute(
                        "UPDATE vaultops_charge_caps SET reserved_cents = "
                        "CASE WHEN reserved_cents - ? < baseline_cents THEN baseline_cents "
                        "ELSE reserved_cents - ? END "
                        "WHERE tenant_id = ? AND merchant_id = ? AND charge_id = ?",
                        (
                            mandate.amount_cents,
                            mandate.amount_cents,
                            tenant_id,
                            mandate.merchant_id,
                            mandate.charge_id,
                        ),
                    )
                    self._attach_ticket(record, ticket_id)
                    self._persist_on_connection(conn, record)

        self._cache_record(record)
        return record, created

    @staticmethod
    def _attach_ticket(record: IntentRecord, ticket_id: str) -> None:
        if ticket_id not in record.ticket_ids:
            record.ticket_ids.append(ticket_id)
            record.updated_at = _iso_now()
            record.events.append(
                {
                    "at": record.updated_at,
                    "event": "duplicate_ticket_attached",
                    "ticket_id": ticket_id,
                    "status": record.status,
                }
            )

    def update_status(
        self,
        intent_id: str,
        status: str,
        *,
        provider_refund_id: str | None = None,
        provider_status: str | None = None,
        webhook_status: str | None = None,
        reason: str | None = None,
        tenant_id: str | None = None,
    ) -> IntentRecord:
        if tenant_id is not None:
            self._load_tenant(tenant_id, refresh=True)
        elif self._database is not None and self._database.engine.dialect.name != "sqlite":
            raise ValueError("tenant_id is required for persistent PostgreSQL intent updates")
        record = self._by_id.get(intent_id)
        if tenant_id and record and record.mandate.tenant_id != tenant_id:
            record = None
        if record is None:
            raise KeyError(f"Unknown intent_id: {intent_id}")
        previous_status = record.status
        record.status = status
        if provider_refund_id is not None:
            record.provider_refund_id = provider_refund_id
        if provider_status is not None:
            record.provider_status = provider_status
        if webhook_status is not None:
            record.webhook_status = webhook_status
        if reason is not None:
            record.reason = reason
        record.updated_at = _iso_now()
        record.events.append(
            {
                "at": record.updated_at,
                "event": "status_updated",
                "status": status,
                "provider_status": record.provider_status,
                "webhook_status": record.webhook_status,
                "reason": reason,
            }
        )
        if self._database is not None:
            with self._database.connect(record.mandate.tenant_id) as conn:
                self._persist_on_connection(conn, record)
                if previous_status in ACTIVE_CAP_STATUSES and status not in ACTIVE_CAP_STATUSES:
                    amount = record.mandate.amount_cents
                    conn.execute(
                        "UPDATE vaultops_charge_caps SET reserved_cents = "
                        "CASE WHEN reserved_cents - ? < baseline_cents THEN baseline_cents "
                        "ELSE reserved_cents - ? END "
                        "WHERE tenant_id = ? AND merchant_id = ? AND charge_id = ?",
                        (
                            amount,
                            amount,
                            record.mandate.tenant_id,
                            record.mandate.merchant_id,
                            record.mandate.charge_id,
                        ),
                    )
        else:
            self._persist(record)
        return record

    def list_intents(
        self, *, tenant_id: str | None = None, status: str | None = None
    ) -> list[IntentRecord]:
        if tenant_id is not None:
            self._load_tenant(tenant_id, refresh=True)
        elif self._database is not None and self._database.engine.dialect.name != "sqlite":
            raise ValueError("tenant_id is required for persistent PostgreSQL intent listing")
        items = list(self._by_id.values())
        if tenant_id is not None:
            items = [r for r in items if r.mandate.tenant_id == tenant_id]
        if status is not None:
            items = [r for r in items if r.status == status]
        return items
