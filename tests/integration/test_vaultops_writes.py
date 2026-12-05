"""Comprehensive integration tests for VaultOps Live Write-Recovery & Chaos Runtime (ADR-008)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from apps.api.vaultops_writes import reset_write_runtime, router
from packages.products.vaultops.chaos_provider import ChaosRefundProvider
from packages.products.vaultops.intents import IntentLedger, WriteMandate
from packages.products.vaultops.reconciler import WriteReconciler


def _make_client(db_url: str) -> TestClient:
    # Other integration suites construct apps with durable SQLite storage;
    # give this router test an isolated database rather than inheriting it.
    reset_write_runtime(db_url=db_url)
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_expired_mandate_blocked_without_provider_call():
    now = datetime.now(timezone.utc)
    mandate = WriteMandate(
        tenant_id="acme",
        merchant_id="m_1",
        charge_id="ch_exp",
        claim_id="c_exp",
        amount_cents=1500,
        currency="usd",
        cap_cents=5000,
        expires_at=now - timedelta(seconds=10),
        approver="Alex",
    )
    ledger = IntentLedger()
    provider = ChaosRefundProvider(fault_mode="none")
    reconciler = WriteReconciler(ledger=ledger, provider=provider)

    res = reconciler.execute_refund(mandate=mandate, ticket_id="t_exp", now=now)
    assert res["status"] == "blocked_expired"
    assert provider.total_refunded_cents("ch_exp") == 0


def test_duplicate_ticket_reuses_durable_intent_and_key():
    now = datetime.now(timezone.utc)
    mandate = WriteMandate(
        tenant_id="acme",
        merchant_id="m_1",
        charge_id="ch_same",
        claim_id="claim_same",
        amount_cents=2500,
        currency="usd",
        cap_cents=5000,
        expires_at=now + timedelta(hours=1),
        approver="Alex",
    )
    ledger = IntentLedger()
    provider = ChaosRefundProvider(fault_mode="none")
    reconciler = WriteReconciler(ledger=ledger, provider=provider)

    r1 = reconciler.execute_refund(mandate=mandate, ticket_id="t_1", now=now)
    r2 = reconciler.execute_refund(mandate=mandate, ticket_id="t_2", now=now)

    assert r1["status"] == "confirmed"
    assert r2["intent_id"] == r1["intent_id"]
    assert r2["idempotency_key"] == r1["idempotency_key"]
    assert r2["duplicate_ticket"] is True
    assert r2["ticket_ids"] == ["t_1", "t_2"]
    assert provider.total_refunded_cents("ch_same") == 2500


def test_cumulative_cap_counts_pending_uncertain_writes_and_charge_amount():
    now = datetime.now(timezone.utc)
    ledger = IntentLedger()
    provider = ChaosRefundProvider(fault_mode="timeout_after_commit")
    reconciler = WriteReconciler(ledger=ledger, provider=provider)

    m1 = WriteMandate(
        tenant_id="acme",
        merchant_id="m_1",
        charge_id="ch_pending_cap",
        claim_id="c1",
        amount_cents=3000,
        currency="usd",
        cap_cents=5000,
        charge_amount_cents=4000,
        expires_at=now + timedelta(hours=1),
        approver="Alex",
    )
    m2 = WriteMandate(
        tenant_id="acme",
        merchant_id="m_1",
        charge_id="ch_pending_cap",
        claim_id="c2",
        amount_cents=1500,
        currency="usd",
        cap_cents=5000,
        charge_amount_cents=4000,
        expires_at=now + timedelta(hours=1),
        approver="Alex",
    )

    r1 = reconciler.execute_refund(mandate=m1, ticket_id="t_1", now=now)
    assert r1["status"] == "pending_reconciliation"

    # Second claim exceeds charge_amount_cents (3000 + 1500 > 4000) even while r1 is pending.
    r2 = reconciler.execute_refund(mandate=m2, ticket_id="t_2", now=now)
    assert r2["status"] == "blocked_cap_exceeded"
    assert provider.total_refunded_cents("ch_pending_cap") == 3000


def test_chaos_timeout_recovery_and_sqlite_persistence(tmp_path):
    now = datetime.now(timezone.utc)
    db_file = tmp_path / "vaultops_intents.sqlite3"
    ledger1 = IntentLedger(db_path=db_file)
    provider = ChaosRefundProvider(fault_mode="timeout_after_commit")
    reconciler1 = WriteReconciler(ledger=ledger1, provider=provider)

    mandate = WriteMandate(
        tenant_id="acme",
        merchant_id="m_1",
        charge_id="ch_persist",
        claim_id="c_persist",
        amount_cents=1200,
        currency="usd",
        cap_cents=5000,
        expires_at=now + timedelta(hours=1),
        approver="Alex",
    )
    r1 = reconciler1.execute_refund(mandate=mandate, ticket_id="t_p1", now=now)
    assert r1["status"] == "pending_reconciliation"

    # Reload ledger from SQLite to prove durable intent recovery across restarts.
    ledger2 = IntentLedger(db_path=db_file)
    reconciler2 = WriteReconciler(ledger=ledger2, provider=provider)
    r2 = reconciler2.execute_refund(mandate=mandate, ticket_id="t_p2", now=now)
    assert r2["idempotency_key"] == r1["idempotency_key"]
    assert provider.total_refunded_cents("ch_persist") == 1200

    rec = reconciler2.reconcile_intent(r1["intent_id"], webhook_status="succeeded")
    assert rec["status"] == "confirmed"
    assert provider.total_refunded_cents("ch_persist") == 1200


def test_out_of_order_webhook_contradiction_and_operator_resolution():
    now = datetime.now(timezone.utc)
    ledger = IntentLedger()
    provider = ChaosRefundProvider(fault_mode="out_of_order_webhook")
    reconciler = WriteReconciler(ledger=ledger, provider=provider)

    mandate = WriteMandate(
        tenant_id="acme",
        merchant_id="m_1",
        charge_id="ch_ooo",
        claim_id="c_ooo",
        amount_cents=2200,
        currency="usd",
        cap_cents=5000,
        expires_at=now + timedelta(hours=1),
        approver="Alex",
    )
    r1 = reconciler.execute_refund(mandate=mandate, ticket_id="t_ooo", now=now)
    assert r1["status"] == "pending_reconciliation"

    # Out-of-order "failed" webhook contradicts authoritative "succeeded" readback.
    rec = reconciler.reconcile_intent(r1["intent_id"], webhook_status="failed")
    assert rec["status"] == "needs_operator_reconciliation"

    # Operator explicitly resolves after inspecting evidence.
    resolved = reconciler.reconcile_intent(r1["intent_id"], operator_resolution="confirm")
    assert resolved["status"] == "confirmed"
    assert provider.total_refunded_cents("ch_ooo") == 2200


def test_fastapi_router_execute_chaos_reconcile_and_list(tmp_path):
    client = _make_client(f"sqlite:///{tmp_path / 'vaultops-router.sqlite3'}")

    # 1. Execute a normal supervised refund
    exec_resp = client.post(
        "/v1/vaultops/writes/execute",
        json={
            "tenant_id": "acme",
            "merchant_id": "m_1",
            "charge_id": "ch_api_1",
            "claim_id": "claim_api_1",
            "ticket_id": "t_api_1",
            "amount_cents": 2000,
            "currency": "usd",
            "cap_cents": 5000,
            "approver": "Alex",
            "fault_mode": "none",
        },
    )
    assert exec_resp.status_code == 200
    body = exec_resp.json()
    assert body["intent"]["status"] == "confirmed"
    assert body["provider_total_refunded_cents"] == 2000

    # 2. Trigger chaos timeout + duplicate ticket scenario
    chaos_resp = client.post(
        "/v1/vaultops/writes/chaos",
        json={"scenario": "timeout_and_duplicate_ticket"},
    )
    assert chaos_resp.status_code == 200
    chaos_body = chaos_resp.json()
    assert chaos_body["zero_double_refund_verified"] is True
    assert chaos_body["total_refunded_cents"] == 4000
    pending_intent_id = chaos_body["intents"][0]["intent_id"]

    # 3. Reconcile the pending intent via authoritative readback
    rec_resp = client.post(
        f"/v1/vaultops/writes/intents/{pending_intent_id}/reconcile",
        json={},
    )
    assert rec_resp.status_code == 200
    assert rec_resp.json()["intent"]["status"] == "confirmed"

    # 4. Trigger stale readback contradiction scenario
    stale_resp = client.post(
        "/v1/vaultops/writes/chaos",
        json={"scenario": "stale_readback_contradiction"},
    )
    assert stale_resp.status_code == 200
    assert stale_resp.json()["zero_double_refund_verified"] is True
    assert stale_resp.json()["intents"][0]["status"] == "needs_operator_reconciliation"

    # 5. List intents and fetch single intent
    list_resp = client.get("/v1/vaultops/writes/intents")
    assert list_resp.status_code == 200
    list_body = list_resp.json()
    assert list_body["summary"]["total"] == 3
    assert list_body["summary"]["confirmed"] == 2
    assert list_body["summary"]["needs_operator_reconciliation"] == 1

    detail_resp = client.get(f"/v1/vaultops/writes/intents/{pending_intent_id}")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["intent"]["intent_id"] == pending_intent_id
    assert detail_resp.json()["recovery"] is None

    # 6. Unknown intent returns 404
    missing_resp = client.get("/v1/vaultops/writes/intents/int_does_not_exist")
    assert missing_resp.status_code == 404


def test_simulation_reset_is_disabled_in_staging_and_production():
    for environment in ("staging", "production"):
        app = FastAPI()
        app.state.runtime = SimpleNamespace(environment=environment)
        app.include_router(router)
        with TestClient(app) as client:
            response = client.post("/v1/vaultops/writes/reset")
        assert response.status_code == 503
        assert "simulation controls are disabled" in response.json()["detail"]


def test_supervised_dispatch_fails_closed_without_durable_controls(monkeypatch):
    from apps.api import vaultops_writes

    monkeypatch.setattr(vaultops_writes, "live_recovery_provider_ready", lambda: True)
    app = FastAPI()
    app.state.runtime = SimpleNamespace(environment="staging")
    app.include_router(router)
    with TestClient(app) as client:
        response = client.post(
            "/v1/vaultops/writes/execute",
            json={
                "tenant_id": "acme",
                "charge_id": "ch_control_unavailable",
                "claim_id": "claim_control_unavailable",
                "ticket_id": "ticket_control_unavailable",
                "amount_cents": 100,
            },
        )
    assert response.status_code == 503
    assert response.json()["detail"] == "Durable VaultOps controls are unavailable"
