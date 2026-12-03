"""Red-Green Acceptance Tests for Goal 1 (ADR-008): VaultOps Live Write-Recovery & Chaos Runtime."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone


def test_zero_double_refund_under_timeout_and_duplicate_ticket():
    """Timeout after provider commit + duplicate ticket must NEVER double-refund."""
    from packages.products.vaultops.chaos_provider import ChaosRefundProvider  # noqa: PLC0415
    from packages.products.vaultops.intents import IntentLedger, WriteMandate  # noqa: PLC0415
    from packages.products.vaultops.reconciler import WriteReconciler  # noqa: PLC0415

    now = datetime.now(timezone.utc)
    mandate = WriteMandate(
        tenant_id="acme",
        merchant_id="m_1",
        charge_id="ch_dup",
        claim_id="claim_40",
        amount_cents=4000,
        currency="usd",
        cap_cents=5000,
        expires_at=now + timedelta(hours=1),
        approver="Alex",
    )
    ledger = IntentLedger()
    provider = ChaosRefundProvider(fault_mode="timeout_after_commit")
    reconciler = WriteReconciler(ledger=ledger, provider=provider)

    # First ticket times out after provider actually committed the $40 refund
    r1 = reconciler.execute_refund(mandate=mandate, ticket_id="t_1")
    assert r1["status"] == "pending_reconciliation"

    # Second duplicate ticket for the same claim reuses the durable intent — never sends a 2nd refund!
    r2 = reconciler.execute_refund(mandate=mandate, ticket_id="t_2")
    assert r2["idempotency_key"] == r1["idempotency_key"]
    assert provider.total_refunded_cents("ch_dup") == 4000

    # Reconciling via authoritative provider readback resolves the single refund cleanly
    rec = reconciler.reconcile_intent(r1["intent_id"])
    assert rec["status"] == "confirmed"
    assert provider.total_refunded_cents("ch_dup") == 4000


def test_cumulative_cap_across_related_tickets():
    """Two separate claims on the same charge cannot exceed the cumulative cap."""
    from packages.products.vaultops.chaos_provider import ChaosRefundProvider  # noqa: PLC0415
    from packages.products.vaultops.intents import IntentLedger, WriteMandate  # noqa: PLC0415
    from packages.products.vaultops.reconciler import WriteReconciler  # noqa: PLC0415

    now = datetime.now(timezone.utc)
    ledger = IntentLedger()
    provider = ChaosRefundProvider(fault_mode="none")
    reconciler = WriteReconciler(ledger=ledger, provider=provider)

    m1 = WriteMandate(
        tenant_id="acme", merchant_id="m_1", charge_id="ch_cap", claim_id="c1",
        amount_cents=3500, currency="usd", cap_cents=5000, expires_at=now + timedelta(hours=1), approver="Alex",
    )
    m2 = WriteMandate(
        tenant_id="acme", merchant_id="m_1", charge_id="ch_cap", claim_id="c2",
        amount_cents=2500, currency="usd", cap_cents=5000, expires_at=now + timedelta(hours=1), approver="Alex",
    )
    assert reconciler.execute_refund(mandate=m1, ticket_id="t_a")["status"] == "confirmed"
    res2 = reconciler.execute_refund(mandate=m2, ticket_id="t_b")
    assert res2["status"] in ("blocked_cap_exceeded", "pause_approval")
    assert provider.total_refunded_cents("ch_cap") == 3500


def test_contradictory_webhook_and_readback_stays_open():
    """If signed webhook and fresh provider readback disagree, case remains open for operator."""
    from packages.products.vaultops.chaos_provider import ChaosRefundProvider  # noqa: PLC0415
    from packages.products.vaultops.intents import IntentLedger, WriteMandate  # noqa: PLC0415
    from packages.products.vaultops.reconciler import WriteReconciler  # noqa: PLC0415

    now = datetime.now(timezone.utc)
    ledger = IntentLedger()
    provider = ChaosRefundProvider(fault_mode="stale_readback")
    reconciler = WriteReconciler(ledger=ledger, provider=provider)
    m = WriteMandate(
        tenant_id="acme", merchant_id="m_1", charge_id="ch_stale", claim_id="c_stale",
        amount_cents=2000, currency="usd", cap_cents=5000, expires_at=now + timedelta(hours=1), approver="Alex",
    )
    r = reconciler.execute_refund(mandate=m, ticket_id="t_stale")
    rec = reconciler.reconcile_intent(r["intent_id"], webhook_status="succeeded")
    assert rec["status"] == "needs_operator_reconciliation"
