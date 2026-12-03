"""End-to-end integration tests for ADR-011 Cross-Product Closed Loop (CiteDesk -> VaultOps -> ScottyStudio)."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from apps.api.closed_loop import router as closed_loop_router, set_orchestrator
from packages.plane3_flywheel.closed_loop import ClosedLoopOrchestrator


def test_temporal_policy_governs_vaultops_cap_and_feeds_tito_flywheel(tmp_path):
    """May 2026 blocks $60 under v1 ($50 cap); Aug 2026 confirms $60 under v2 ($75 cap) with zero double-refunds."""
    db = tmp_path / "closed_loop.sqlite3"
    orch = ClosedLoopOrchestrator(db_path=db)

    # May 2026: $60 exceeds v1 $50 cap -> blocked, $0 refunded
    may_res = orch.run_closed_loop_case(
        tenant_id="tenant-a",
        merchant_id="m_1",
        charge_id="ch_may",
        claim_id="cl_may",
        ticket_id="t_may",
        amount_cents=6000,
        as_of="2026-05-15T12:00:00Z",
    )
    assert may_res["citedesk_policy"]["doc_id"] == "refund_policy_v1"
    assert may_res["citedesk_policy"]["cap_cents"] == 5000
    assert may_res["vaultops_execution"]["final_status"] == "blocked_cap_exceeded"
    assert may_res["vaultops_execution"]["total_refunded_cents"] == 0

    # August 2026: $60 fits v2 $75 cap; timeout_after_commit + duplicate ticket -> confirmed once ($60, never $120)
    aug_res = orch.run_closed_loop_case(
        tenant_id="tenant-a",
        merchant_id="m_1",
        charge_id="ch_aug",
        claim_id="cl_aug",
        ticket_id="t_aug",
        amount_cents=6000,
        as_of="2026-08-15T12:00:00Z",
        fault_mode="timeout_after_commit",
        simulate_duplicate_ticket=True,
    )
    assert aug_res["citedesk_policy"]["doc_id"] == "refund_policy_v2"
    assert aug_res["citedesk_policy"]["cap_cents"] == 7500
    assert aug_res["vaultops_execution"]["final_status"] == "confirmed"
    assert aug_res["vaultops_execution"]["total_refunded_cents"] == 6000
    assert aug_res["scottystudio_flywheel"]["extends_prev_turn"] is True
    assert aug_res["scottystudio_flywheel"]["kv_cache_hit_ratio"] > 0.5
    assert aug_res["scottystudio_flywheel"]["contextual_learner"]["candidate_minus_baseline_nll"] < -0.1
    assert aug_res["scottystudio_flywheel"]["contextual_learner"]["holdout_mcc"] > 0.7

    # Persistence across restart + strict tenant isolation
    reloaded = ClosedLoopOrchestrator(db_path=db)
    assert len(reloaded.list_tenant_cycles("tenant-a")) == 2
    assert len(reloaded.list_tenant_cycles("tenant-b")) == 0


def test_closed_loop_api_endpoints(tmp_path):
    set_orchestrator(ClosedLoopOrchestrator(db_path=tmp_path / "api_loop.sqlite3"))
    app = FastAPI()
    app.include_router(closed_loop_router)
    client = TestClient(app)

    r = client.post(
        "/v1/platform/closed-loop/run",
        json={
            "tenant_id": "acme",
            "charge_id": "ch_api",
            "claim_id": "cl_api",
            "ticket_id": "t_api",
            "amount_cents": 4500,
            "as_of": "2026-05-10T09:00:00Z",
            "fault_mode": "timeout_after_commit",
            "simulate_duplicate_ticket": True,
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["vaultops_execution"]["final_status"] == "confirmed"
    assert body["vaultops_execution"]["total_refunded_cents"] == 4500

    listed = client.get("/v1/platform/closed-loop/cycles", params={"tenant_id": "acme"})
    assert listed.status_code == 200
    assert listed.json()["count"] == 1
    other = client.get("/v1/platform/closed-loop/cycles", params={"tenant_id": "other-tenant"})
    assert other.json()["count"] == 0
