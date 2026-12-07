"""Uncertain-write state machine and authoritative reconciler for VaultOps (ADR-008)."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Callable
from uuid import uuid4

from packages.products.vaultops.chaos_provider import (
    ChaosRefundProvider,
    ProviderError,
    ProviderTimeoutError,
)
from packages.products.vaultops.intents import IntentLedger, WriteMandate


def _readback_binds_intent(response: dict[str, Any], record: Any) -> bool:
    """Require provider evidence to bind to the exact committed mandate."""
    mandate = record.mandate
    if response.get("idempotency_key") != record.idempotency_key:
        return False
    if response.get("found") is False:
        return response.get("status") == "not_found"
    return (
        response.get("found") is True
        and response.get("charge_id") == mandate.charge_id
        and response.get("amount_cents") == mandate.amount_cents
        and isinstance(response.get("amount_cents"), int)
        and not isinstance(response.get("amount_cents"), bool)
        and str(response.get("currency", "")).lower() == mandate.currency.lower()
        and response.get("merchant_id") == mandate.merchant_id
    )


class WriteReconciler:
    """Executes supervised refunds with durable idempotency and authoritative readback recovery."""

    def __init__(self, ledger: IntentLedger, provider: Any) -> None:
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

        # 3. Reserve cumulative capacity and commit the outbox intent atomically.
        record, created = self.ledger.reserve_and_commit_intent(
            mandate,
            ticket_id,
            cap_cents=mandate.effective_cap_cents(),
        )
        if not created:
            return record.to_dict(duplicate_ticket=True)
        if record.status == "blocked_cap_exceeded":
            return record.to_dict()

        # 4. Execute external provider write outside the database transaction.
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
                tenant_id=mandate.tenant_id,
            )
            return updated.to_dict()

        provider_status = str(response.get("status", "pending"))
        provider_refund_id = response.get("refund_id")
        has_verified_response = (
            response.get("authoritative") is True and response.get("complete") is True
            and _readback_binds_intent(response, record)
        )
        if has_verified_response and provider_status == "succeeded" and not response.get("stale", False):
            updated = self.ledger.update_status(
                record.intent_id,
                "confirmed",
                provider_refund_id=provider_refund_id,
                provider_status=provider_status,
                reason="Provider confirmed refund synchronously.",
                tenant_id=mandate.tenant_id,
            )
        else:
            updated = self.ledger.update_status(
                record.intent_id,
                "pending_reconciliation",
                provider_refund_id=provider_refund_id,
                provider_status=provider_status,
                reason="Provider returned non-terminal or stale status; reconciliation required.",
                tenant_id=mandate.tenant_id,
            )
        return updated.to_dict()

    def recover_committed_intents(
        self,
        tenant_id: str,
        *,
        worker_id: str | None = None,
        lease_seconds: int = 120,
        write_enabled: Callable[[], bool] | None = None,
    ) -> list[dict[str, Any]]:
        """Drain durable intents with tenant-scoped, expiring recovery claims."""
        worker_id = worker_id or f"worker_{uuid4().hex}"
        recovered: list[dict[str, Any]] = []
        candidates = self.ledger.list_intents(tenant_id=tenant_id)
        for candidate in candidates:
            if candidate.status not in {"committed_intent", "pending_reconciliation"}:
                continue
            attempt = self.ledger.claim_recovery_attempt(
                tenant_id,
                candidate.intent_id,
                worker_id,
                lease_seconds=lease_seconds,
            )
            if not attempt:
                continue
            error_class = None
            attempted = False
            try:
                record = self.ledger.get_by_intent_id(candidate.intent_id, tenant_id)
                if record is None or record.status not in {
                    "committed_intent", "pending_reconciliation"
                }:
                    continue
                attempted = True
                result = self._recover_one(record, tenant_id, write_enabled)
                recovered.append(result)
            except Exception as exc:
                error_class = type(exc).__name__
                raise
            finally:
                latest = self.ledger.get_by_intent_id(candidate.intent_id, tenant_id)
                self.ledger.finish_recovery_attempt(
                    tenant_id,
                    candidate.intent_id,
                    worker_id,
                    outcome=latest.status if latest is not None else "not_found",
                    error_class=error_class,
                    attempted=attempted,
                )
        return recovered

    def _recover_one(
        self,
        record,
        tenant_id: str,
        write_enabled: Callable[[], bool] | None = None,
    ) -> dict[str, Any]:
        """Resolve a claimed intent by provider readback before any idempotent retry."""
        mandate = record.mandate
        try:
            readback = self.provider.get_refund(
                record.idempotency_key, charge_id=record.mandate.charge_id
            )
        except ProviderError as exc:
            return self.ledger.update_status(
                record.intent_id,
                "pending_reconciliation",
                provider_status="readback_error",
                reason=f"Recovery readback failed; retrying: {exc}",
                tenant_id=tenant_id,
            ).to_dict()

        status = str(readback.get("status", "not_found"))
        refund_id = readback.get("refund_id")
        if (
            readback.get("authoritative") is not True
            or readback.get("complete") is not True
            or not _readback_binds_intent(readback, record)
        ):
            return self.ledger.update_status(
                record.intent_id,
                "needs_operator_reconciliation",
                provider_refund_id=refund_id,
                provider_status="unverified_readback",
                reason="Provider readback is incomplete, non-authoritative, or not bound to the exact mandate; recovery is held.",
                tenant_id=tenant_id,
            ).to_dict()
        if readback.get("stale"):
            return self.ledger.update_status(
                record.intent_id,
                "needs_operator_reconciliation",
                provider_refund_id=refund_id,
                provider_status=status,
                reason="Recovery readback is stale; operator review is required.",
                tenant_id=tenant_id,
            ).to_dict()
        if status == "succeeded":
            return self.ledger.update_status(
                record.intent_id,
                "confirmed",
                provider_refund_id=refund_id,
                provider_status=status,
                reason="Recovery confirmed the write through authoritative provider readback.",
                tenant_id=tenant_id,
            ).to_dict()
        if status == "failed":
            return self.ledger.update_status(
                record.intent_id,
                "failed",
                provider_refund_id=refund_id,
                provider_status=status,
                reason="Recovery confirmed provider failure through authoritative readback.",
                tenant_id=tenant_id,
            ).to_dict()
        if status not in {"not_found", "pending"}:
            return self.ledger.update_status(
                record.intent_id,
                "pending_reconciliation",
                provider_status=status,
                reason="Provider returned a non-terminal recovery state.",
                tenant_id=tenant_id,
            ).to_dict()
        if status == "pending":
            if record.status != "pending_reconciliation" or record.provider_status != status:
                record = self.ledger.update_status(
                    record.intent_id,
                    "pending_reconciliation",
                    provider_refund_id=refund_id,
                    provider_status=status,
                    reason="Provider still reports a pending write; recovery will check again.",
                    tenant_id=tenant_id,
                )
            return record.to_dict()
        if mandate.is_expired():
            return self.ledger.update_status(
                record.intent_id,
                "blocked_expired",
                provider_status="not_found",
                reason="The committed write was not dispatched before its mandate expired.",
                tenant_id=tenant_id,
            ).to_dict()

        if write_enabled is not None and not write_enabled():
            return self.ledger.update_status(
                record.intent_id,
                "pending_reconciliation",
                provider_status="write_dispatch_disabled",
                reason="Provider readback found no refund; retry is held by the tenant kill switch.",
                tenant_id=tenant_id,
            ).to_dict()

        try:
            response = self.provider.create_refund(
                idempotency_key=record.idempotency_key,
                charge_id=mandate.charge_id,
                amount_cents=mandate.amount_cents,
                currency=mandate.currency,
                merchant_id=mandate.merchant_id,
            )
        except (ProviderTimeoutError, ProviderError) as exc:
            return self.ledger.update_status(
                record.intent_id,
                "pending_reconciliation",
                provider_status="uncertain_timeout",
                reason=f"Recovery retry has an uncertain result: {exc}",
                tenant_id=tenant_id,
            ).to_dict()

        provider_status = str(response.get("status", "pending"))
        if (
            response.get("authoritative") is True
            and response.get("complete") is True
            and _readback_binds_intent(response, record)
            and provider_status == "succeeded"
            and not response.get("stale", False)
        ):
            updated_status = "confirmed"
            reason = "Recovered dispatch succeeded with the existing idempotency key."
        else:
            updated_status = "pending_reconciliation"
            reason = "Recovery retry returned a non-terminal or stale result."
        return self.ledger.update_status(
            record.intent_id,
            updated_status,
            provider_refund_id=response.get("refund_id"),
            provider_status=provider_status,
            reason=reason,
            tenant_id=tenant_id,
        ).to_dict()

    def reconcile_intent(
        self,
        intent_id: str,
        webhook_status: str | None = None,
        *,
        tenant_id: str | None = None,
    ) -> dict[str, Any]:
        """Reconcile an intent via authoritative provider GET readback and optional webhook."""
        record = self.ledger.get_by_intent_id(intent_id, tenant_id=tenant_id)
        if record is None:
            raise KeyError(f"Unknown intent_id: {intent_id}")

        readback = self.provider.get_refund(
            record.idempotency_key, charge_id=record.mandate.charge_id
        )
        readback_status = str(readback.get("status", "not_found"))
        readback_refund_id = readback.get("refund_id")
        is_stale = bool(readback.get("stale", False))

        if (
            readback.get("authoritative") is not True
            or readback.get("complete") is not True
            or not _readback_binds_intent(readback, record)
        ):
            updated = self.ledger.update_status(
                intent_id,
                "needs_operator_reconciliation",
                provider_refund_id=readback_refund_id,
                provider_status="unverified_readback",
                webhook_status=webhook_status,
                reason="Provider readback is incomplete, non-authoritative, or not bound to the exact mandate; outcome remains unverified.",
                tenant_id=record.mandate.tenant_id,
            )
            return updated.to_dict()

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
                    tenant_id=record.mandate.tenant_id,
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
                    tenant_id=record.mandate.tenant_id,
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
                    tenant_id=record.mandate.tenant_id,
                )
                return updated.to_dict()

            updated = self.ledger.update_status(
                intent_id,
                "pending_reconciliation",
                provider_refund_id=readback_refund_id,
                provider_status=readback_status,
                webhook_status=webhook_status,
                reason=f"Refund remains in non-terminal state {readback_status!r}.",
                tenant_id=record.mandate.tenant_id,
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
                tenant_id=record.mandate.tenant_id,
            )
            return updated.to_dict()

        if readback_status == "succeeded":
            updated = self.ledger.update_status(
                intent_id,
                "confirmed",
                provider_refund_id=readback_refund_id,
                provider_status=readback_status,
                reason="Confirmed via authoritative provider GET readback.",
                tenant_id=record.mandate.tenant_id,
            )
            return updated.to_dict()

        if readback_status == "failed":
            updated = self.ledger.update_status(
                intent_id,
                "failed",
                provider_refund_id=readback_refund_id,
                provider_status=readback_status,
                reason="Authoritative provider GET readback confirmed failure.",
                tenant_id=record.mandate.tenant_id,
            )
            return updated.to_dict()

        updated = self.ledger.update_status(
            intent_id,
            "pending_reconciliation",
            provider_refund_id=readback_refund_id,
            provider_status=readback_status,
            reason=f"Provider readback returned {readback_status!r}; keeping intent pending.",
            tenant_id=record.mandate.tenant_id,
        )
        return updated.to_dict()
