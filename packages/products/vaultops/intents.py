"""Durable WriteMandate & IntentLedger for VaultOps supervised write execution (ADR-008)."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
from typing import Any


ACTIVE_CAP_STATUSES = frozenset(
    {"committed_intent", "confirmed", "pending_reconciliation", "needs_operator_reconciliation"}
)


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

    def __init__(self, db_path: str | Path | None = None) -> None:
        self._db_path = Path(db_path) if db_path is not None else None
        self._by_id: dict[str, IntentRecord] = {}
        self._by_claim: dict[tuple[str, str, str, str], str] = {}
        self._by_idem: dict[str, str] = {}
        self._seq = 0
        if self._db_path is not None:
            self._init_sqlite()
            self._load_sqlite()

    def _init_sqlite(self) -> None:
        assert self._db_path is not None
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self._db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS vaultops_intents (
                    intent_id TEXT PRIMARY KEY,
                    idempotency_key TEXT UNIQUE NOT NULL,
                    claim_key TEXT UNIQUE NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def _load_sqlite(self) -> None:
        assert self._db_path is not None
        with sqlite3.connect(self._db_path) as conn:
            rows = conn.execute("SELECT payload_json FROM vaultops_intents").fetchall()
        for (raw,) in rows:
            data = json.loads(raw)
            mandate = WriteMandate(
                tenant_id=data["tenant_id"],
                merchant_id=data["merchant_id"],
                charge_id=data["charge_id"],
                claim_id=data["claim_id"],
                amount_cents=data["amount_cents"],
                currency=data["currency"],
                cap_cents=data["cap_cents"],
                expires_at=datetime.fromisoformat(data["expires_at"]),
                approver=data["approver"],
                cumulative_prior_refunds_cents=data.get("cumulative_prior_refunds_cents", 0),
                charge_amount_cents=data.get("charge_amount_cents"),
            )
            rec = IntentRecord(
                intent_id=data["intent_id"],
                idempotency_key=data["idempotency_key"],
                mandate=mandate,
                ticket_ids=list(data.get("ticket_ids", [])),
                status=data["status"],
                cumulative_prior_refunds_cents=data.get("cumulative_prior_refunds_cents", 0),
                provider_refund_id=data.get("provider_refund_id"),
                provider_status=data.get("provider_status"),
                webhook_status=data.get("webhook_status"),
                reason=data.get("reason"),
                created_at=data["created_at"],
                updated_at=data["updated_at"],
                events=list(data.get("events", [])),
            )
            self._by_id[rec.intent_id] = rec
            self._by_claim[mandate.claim_key()] = rec.intent_id
            self._by_idem[rec.idempotency_key] = rec.intent_id
            self._seq += 1

    def _persist(self, record: IntentRecord) -> None:
        if self._db_path is None:
            return
        payload = record.to_dict()
        payload["charge_amount_cents"] = record.mandate.charge_amount_cents
        claim_str = json.dumps(list(record.mandate.claim_key()))
        with sqlite3.connect(self._db_path) as conn:
            conn.execute(
                """
                INSERT INTO vaultops_intents (intent_id, idempotency_key, claim_key, payload_json)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(intent_id) DO UPDATE SET payload_json = excluded.payload_json
                """,
                (record.intent_id, record.idempotency_key, claim_str, json.dumps(payload)),
            )
            conn.commit()

    def get_by_claim(
        self, tenant_id: str, merchant_id: str, charge_id: str, claim_id: str
    ) -> IntentRecord | None:
        intent_id = self._by_claim.get((tenant_id, merchant_id, charge_id, claim_id))
        return self._by_id.get(intent_id) if intent_id else None

    def get_by_intent_id(self, intent_id: str) -> IntentRecord | None:
        return self._by_id.get(intent_id)

    def get_by_idempotency_key(self, idempotency_key: str) -> IntentRecord | None:
        intent_id = self._by_idem.get(idempotency_key)
        return self._by_id.get(intent_id) if intent_id else None

    def cumulative_refunded_cents(
        self,
        tenant_id: str,
        merchant_id: str,
        charge_id: str,
        *,
        include_pending: bool = True,
    ) -> int:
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

        self._seq += 1
        idem_key = mandate.idempotency_key()
        intent_id = f"int_{self._seq:04d}_{idem_key[5:13]}"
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
        self._by_id[intent_id] = record
        self._by_claim[claim_key] = intent_id
        self._by_idem[idem_key] = intent_id
        self._persist(record)
        return record, True

    def update_status(
        self,
        intent_id: str,
        status: str,
        *,
        provider_refund_id: str | None = None,
        provider_status: str | None = None,
        webhook_status: str | None = None,
        reason: str | None = None,
    ) -> IntentRecord:
        record = self._by_id.get(intent_id)
        if record is None:
            raise KeyError(f"Unknown intent_id: {intent_id}")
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
        self._persist(record)
        return record

    def list_intents(
        self, *, tenant_id: str | None = None, status: str | None = None
    ) -> list[IntentRecord]:
        items = list(self._by_id.values())
        if tenant_id is not None:
            items = [r for r in items if r.mandate.tenant_id == tenant_id]
        if status is not None:
            items = [r for r in items if r.status == status]
        return items
