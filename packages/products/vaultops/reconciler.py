"""Uncertain-write state machine and authoritative reconciler for VaultOps (ADR-008)."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from packages.products.vaultops.chaos_provider import (
    ChaosRefundProvider,
    ProviderError,
    ProviderTimeoutError,
)
from packages.products.vaultops.intents import IntentLedger, WriteMandate


class WriteReconciler:
    """Executes supervised refunds with durable idempotency and authoritative readback recovery."""

    def __init__(self, ledger: IntentLedger, provider: ChaosRefundProvider) -> None:
        self.ledger = ledger
        self.provider = provider

    def execute_refund(
        self,
        mandate: WriteMandate,
        ticket_id: str,
        *,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Execute a refund under mandate constraints without ever double-refunding."""
        if not ticket_id or not ticket_id.strip():
            raise ValueError("ticket_id must be a non-empty string")

        # 1. Duplicate-ticket guard: reuse existing durable intent for the same claim.
        existing = self.ledger.get_by_claim(
            mandate.tenant_id, mandate.merchant_id, mandate.charge_id, mandate.claim_id
        )
        if existing is not None:
            record, _ = self.ledger.commit_intent(mandate=mandate, ticket_id=ticket_id)
            return record.to_dict(duplicate_ticket=True)

        # 2. Mandate expiry check before any provider call.
        if mandate.is_expired(now=now):
            record, _ = self.ledger.commit_intent(
                mandate=mandate,
                ticket_id=ticket_id,
                status="blocked_expired",
                reason="Write mandate expired before provider execution.",
            )
            return record.to_dict()

        # 3. Cumulative cap guard across related tickets/claims on the same charge.
        ledger_prior = self.ledger.cumulative_refunded_cents(
            mandate.tenant_id,
            mandate.merchant_id,
            mandate.charge_id,
            include_pending=True,
        )
        prior_cents = max(mandate.cumulative_prior_refunds_cents, ledger_prior)
        effective_cap = mandate.effective_cap_cents()
        if prior_cents + mandate.amount_cents > effective_cap:
            record, _ = self.ledger.commit_intent(
                mandate=mandate,
                ticket_id=ticket_id,
                status="blocked_cap_exceeded",
                cumulative_prior_refunds_cents=prior_cents,
                reason=(
                    f"Cumulative refunds ({prior_cents + mandate.amount_cents} cents) "
                    f"would exceed allowed cap ({effective_cap} cents)."
                ),
            )
            return record.to_dict()

        # 4. Durably commit ONE intent + idempotency key before external provider call.
        record, _ = self.ledger.commit_intent(
            mandate=mandate,
            ticket_id=ticket_id,
            status="committed_intent",
            cumulative_prior_refunds_cents=prior_cents,
        )

        # 5. Execute external provider write; uncertain outcomes transition to pending_reconciliation.
        try:
            response = self.provider.create_refund(
                idempotency_key=record.idempotency_key,
                charge_id=mandate.charge_id,
                amount_cents=mandate.amount_cents,
                currency=mandate.currency,
                merchant_id=mandate.merchant_id,
            )
        except (ProviderTimeoutError, ProviderError) as exc:
            updated = self.ledger.update_status(
                record.intent_id,
                "pending_reconciliation",
                provider_status="uncertain_timeout",
                reason=str(exc),
            )
            return updated.to_dict()

        provider_status = str(response.get("status", "pending"))
        provider_refund_id = response.get("refund_id")
        if provider_status == "succeeded" and not response.get("stale", False):
            updated = self.ledger.update_status(
                record.intent_id,
                "confirmed",
                provider_refund_id=provider_refund_id,
                provider_status=provider_status,
                reason="Provider confirmed refund synchronously.",
            )
        else:
            updated = self.ledger.update_status(
                record.intent_id,
                "pending_reconciliation",
                provider_refund_id=provider_refund_id,
                provider_status=provider_status,
                reason="Provider returned non-terminal or stale status; reconciliation required.",
            )
        return updated.to_dict()

    def reconcile_intent(
        self,
        intent_id: str,
        webhook_status: str | None = None,
        *,
        operator_resolution: str | None = None,
    ) -> dict[str, Any]:
        """Reconcile an intent via authoritative provider GET readback and optional webhook."""
        record = self.ledger.get_by_intent_id(intent_id)
        if record is None:
            raise KeyError(f"Unknown intent_id: {intent_id}")

        if operator_resolution is not None:
            normalized = operator_resolution.strip().lower()
            if normalized == "confirm":
                updated = self.ledger.update_status(
                    intent_id,
                    "confirmed",
                    reason="Operator manually confirmed reconciliation.",
                )
                return updated.to_dict()
            if normalized == "cancel":
                updated = self.ledger.update_status(
                    intent_id,
                    "failed",
                    reason="Operator manually closed intent as failed/canceled.",
                )
                return updated.to_dict()
            raise ValueError(
                f"Unsupported operator_resolution {operator_resolution!r}; use 'confirm' or 'cancel'."
            )

        readback = self.provider.get_refund(record.idempotency_key)
        readback_status = str(readback.get("status", "not_found"))
        readback_refund_id = readback.get("refund_id")
        is_stale = bool(readback.get("stale", False))

        if webhook_status is not None:
            if is_stale or readback_status != webhook_status:
                updated = self.ledger.update_status(
                    intent_id,
                    "needs_operator_reconciliation",
                    provider_refund_id=readback_refund_id,
                    provider_status=readback_status,
                    webhook_status=webhook_status,
                    reason=(
                        f"Contradictory or stale reconciliation: webhook reported {webhook_status!r} "
                        f"while provider readback reported {readback_status!r} (stale={is_stale})."
                    ),
                )
                return updated.to_dict()

            if webhook_status == "succeeded":
                updated = self.ledger.update_status(
                    intent_id,
                    "confirmed",
                    provider_refund_id=readback_refund_id,
                    provider_status=readback_status,
                    webhook_status=webhook_status,
                    reason="Signed webhook and authoritative provider readback agree: succeeded.",
                )
                return updated.to_dict()

            if webhook_status == "failed":
                updated = self.ledger.update_status(
                    intent_id,
                    "failed",
                    provider_refund_id=readback_refund_id,
                    provider_status=readback_status,
                    webhook_status=webhook_status,
                    reason="Signed webhook and authoritative provider readback agree: failed.",
                )
                return updated.to_dict()

            updated = self.ledger.update_status(
                intent_id,
                "pending_reconciliation",
                provider_refund_id=readback_refund_id,
                provider_status=readback_status,
                webhook_status=webhook_status,
                reason=f"Refund remains in non-terminal state {readback_status!r}.",
            )
            return updated.to_dict()

        # No webhook supplied: rely strictly on fresh authoritative provider readback.
        if is_stale:
            updated = self.ledger.update_status(
                intent_id,
                "needs_operator_reconciliation",
                provider_refund_id=readback_refund_id,
                provider_status=readback_status,
                reason="Authoritative provider readback returned stale data; operator review required.",
            )
            return updated.to_dict()

        if readback_status == "succeeded":
            updated = self.ledger.update_status(
                intent_id,
                "confirmed",
                provider_refund_id=readback_refund_id,
                provider_status=readback_status,
                reason="Confirmed via authoritative provider GET readback.",
            )
            return updated.to_dict()

        if readback_status == "failed":
            updated = self.ledger.update_status(
                intent_id,
                "failed",
                provider_refund_id=readback_refund_id,
                provider_status=readback_status,
                reason="Authoritative provider GET readback confirmed failure.",
            )
            return updated.to_dict()

        updated = self.ledger.update_status(
            intent_id,
            "pending_reconciliation",
            provider_refund_id=readback_refund_id,
            provider_status=readback_status,
            reason=f"Provider readback returned {readback_status!r}; keeping intent pending.",
        )
        return updated.to_dict()
