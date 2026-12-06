"""Deterministic chaos fault-injection refund provider for VaultOps (ADR-008)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any


VALID_FAULT_MODES = frozenset(
    {
        "none",
        "timeout_after_commit",
        "stale_readback",
        "out_of_order_webhook",
        "duplicate_ticket_race",
    }
)


class ProviderError(RuntimeError):
    """Base error raised by the payment provider."""


class ProviderTimeoutError(ProviderError, TimeoutError):
    """Raised when the provider times out after or during a write attempt."""


@dataclass
class ProviderRefund:
    """Authoritative refund record stored inside the simulated provider."""

    refund_id: str
    idempotency_key: str
    charge_id: str
    amount_cents: int
    currency: str
    merchant_id: str
    status: str
    created_at: str

    def to_dict(self, *, status_override: str | None = None, stale: bool = False) -> dict[str, Any]:
        return {
            "found": True,
            "authoritative": True,
            "complete": True,
            "refund_id": self.refund_id,
            "idempotency_key": self.idempotency_key,
            "charge_id": self.charge_id,
            "amount_cents": self.amount_cents,
            "currency": self.currency,
            "merchant_id": self.merchant_id,
            "status": status_override if status_override is not None else self.status,
            "stale": stale,
            "created_at": self.created_at,
        }


class ChaosRefundProvider:
    """Deterministic refund provider supporting fault injection with strict idempotency."""

    def __init__(self, fault_mode: str = "none") -> None:
        if fault_mode not in VALID_FAULT_MODES:
            raise ValueError(
                f"Unsupported fault_mode {fault_mode!r}. Expected one of {sorted(VALID_FAULT_MODES)}"
            )
        self.fault_mode = fault_mode
        self._refunds_by_idem: dict[str, ProviderRefund] = {}
        self._seq = 0

    def set_fault_mode(self, fault_mode: str) -> None:
        if fault_mode not in VALID_FAULT_MODES:
            raise ValueError(
                f"Unsupported fault_mode {fault_mode!r}. Expected one of {sorted(VALID_FAULT_MODES)}"
            )
        self.fault_mode = fault_mode

    def create_refund(
        self,
        *,
        idempotency_key: str,
        charge_id: str,
        amount_cents: int,
        currency: str,
        merchant_id: str = "",
    ) -> dict[str, Any]:
        """Create a refund idempotently, applying the configured deterministic fault mode."""
        existing = self._refunds_by_idem.get(idempotency_key)
        if existing is None:
            self._seq += 1
            existing = ProviderRefund(
                refund_id=f"re_{self._seq:04d}_{idempotency_key[-8:]}",
                idempotency_key=idempotency_key,
                charge_id=charge_id,
                amount_cents=amount_cents,
                currency=currency.lower(),
                merchant_id=merchant_id,
                status="succeeded",
                created_at=datetime.now(timezone.utc).isoformat(),
            )
            self._refunds_by_idem[idempotency_key] = existing

        if self.fault_mode in ("timeout_after_commit", "duplicate_ticket_race"):
            raise ProviderTimeoutError(
                f"Simulated {self.fault_mode}: provider committed {existing.refund_id} "
                f"for charge {charge_id} before timing out."
            )

        if self.fault_mode == "stale_readback":
            return existing.to_dict(status_override="pending", stale=True)

        if self.fault_mode == "out_of_order_webhook":
            raise ProviderTimeoutError(
                f"Simulated out_of_order_webhook: provider committed {existing.refund_id}; "
                "awaiting webhook and authoritative readback."
            )

        return existing.to_dict()

    def get_refund(self, idempotency_key: str, *, charge_id: str | None = None) -> dict[str, Any]:
        """Authoritative GET readback by idempotency_key."""
        existing = self._refunds_by_idem.get(idempotency_key)
        if existing is not None and charge_id is not None and existing.charge_id != charge_id:
            return {
                "found": False,
                "authoritative": True,
                "complete": True,
                "refund_id": None,
                "idempotency_key": idempotency_key,
                "status": "not_found",
                "stale": False,
            }
        if existing is None:
            return {
                "found": False,
                "authoritative": True,
                "complete": True,
                "refund_id": None,
                "idempotency_key": idempotency_key,
                "status": "not_found",
                "stale": False,
            }

        if self.fault_mode == "stale_readback":
            return existing.to_dict(status_override="pending", stale=True)

        return existing.to_dict(stale=False)

    def total_refunded_cents(self, charge_id: str) -> int:
        """Total committed refund cents for a charge across unique idempotency keys."""
        return sum(
            refund.amount_cents
            for refund in self._refunds_by_idem.values()
            if refund.charge_id == charge_id and refund.status == "succeeded"
        )

    def list_refunds(self, charge_id: str | None = None) -> list[dict[str, Any]]:
        refunds = list(self._refunds_by_idem.values())
        if charge_id is not None:
            refunds = [r for r in refunds if r.charge_id == charge_id]
        return [r.to_dict() for r in refunds]
