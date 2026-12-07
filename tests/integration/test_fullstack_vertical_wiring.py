"""Integration tests for ADR-260 backend full-stack vertical wiring."""

from __future__ import annotations

from fastapi import FastAPI, Header, HTTPException
from fastapi.testclient import TestClient

from apps.api.decision_replay import make_router as make_decision_replay_router
from apps.api.fast_loop import make_router as make_fast_loop_router
from packages.plane4_surface.decision_replay import verify_decision_replay_bundle


def _make_auth_app() -> FastAPI:
    tokens = {
        "tok_tenant_a": "tenant_a",
        "tok_tenant_b": "tenant_b",
    }

    def tenant_dep(authorization: str | None = Header(default=None)) -> str:
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(
                status_code=401,
                detail="Missing bearer token",
                headers={"Cache-Control": "no-store"},
            )
        token = authorization.split(" ", 1)[1].strip()
        owner = tokens.get(token)
        if not owner:
            raise HTTPException(
                status_code=401,
                detail="Invalid bearer token",
                headers={"Cache-Control": "no-store"},
            )
        return owner

    app = FastAPI()
    app.state.auth_enforced = True
    app.include_router(make_decision_replay_router(tenant_dep))
    app.include_router(make_fast_loop_router(tenant_dep))
    return app


def test_decision_replay_vertical_wiring_and_crypto_verification() -> None:
    app = _make_auth_app()
    client = TestClient(app)

    # 1. Missing credentials -> 401
    unauth = client.get("/v1/governance/decision-replay/run-001")
    assert unauth.status_code == 401

    # 2. Cross-tenant access -> 403 with Cache-Control: no-store
    cross = client.get(
        "/v1/governance/decision-replay/run-001",
        params={"tenant_id": "tenant_b"},
        headers={"Authorization": "Bearer tok_tenant_a"},
    )
    assert cross.status_code == 403
    assert cross.headers.get("cache-control") == "no-store"

    # 3. Invalid run_id -> 422
    invalid_chars = client.get(
        "/v1/governance/decision-replay/bad!run",
        headers={"Authorization": "Bearer tok_tenant_a"},
    )
    assert invalid_chars.status_code == 422

    too_long = client.get(
        f"/v1/governance/decision-replay/{'a' * 129}",
        headers={"Authorization": "Bearer tok_tenant_a"},
    )
    assert too_long.status_code == 422

    # 4. Valid tenant-scoped replay -> 200 with verifiable cryptographic chain
    resp = client.get(
        "/v1/governance/decision-replay/run_2026.01-alpha",
        headers={"Authorization": "Bearer tok_tenant_a"},
    )
    assert resp.status_code == 200
    assert resp.headers.get("cache-control") == "no-store"

    payload = resp.json()
    assert payload["tenant_id"] == "tenant_a"
    assert payload["run_id"] == "run_2026.01-alpha"
    assert payload["decision_id"] == "run_2026.01-alpha"
    assert payload["evidence_class"] == "repository_local_only"
    assert payload["external_m5_acceptance"] == "not_established"
    assert len(payload["replay_chain_sha256"]) == 64
    assert verify_decision_replay_bundle(payload) is True

    # Five chain links exposed under both `chain` and `links`
    assert payload["links"] == payload["chain"]
    for key in (
        "source_span_sha256",
        "policy_sha256",
        "privacy_audit_sha256",
        "verifier_proof_sha256",
        "human_approval_digest",
    ):
        assert len(payload["links"][key]) == 64

    # Real digest-only privacy audit
    assert payload["privacy_audit"]["allowed"] is True
    assert payload["privacy_audit"]["findings"] == []
    assert len(payload["privacy_audit"]["payload_sha256"]) == 64

    # Four OTel spans across Planes 1-4 + summary metrics
    spans = payload["trace_export"]["resourceSpans"][0]["scopeSpans"][0]["spans"]
    assert [s["name"] for s in spans] == [
        "plane1.privacy_egress",
        "plane2.verifier_cage",
        "plane3.policy_check",
        "plane4.human_approval_gate",
    ]
    assert payload["summary_metrics"]["span_count"] == 4
    assert payload["summary_metrics"]["kv_cache_hit_ratio"] > 0.0
    assert payload["summary_metrics"]["total_cost_usd"] > 0.0

    # Deterministic replay_chain_sha256 across repeated calls for same (tenant, run_id)
    resp2 = client.get(
        "/v1/governance/decision-replay/run_2026.01-alpha",
        headers={"Authorization": "Bearer tok_tenant_a"},
    )
    assert resp2.status_code == 200
    assert resp2.json()["replay_chain_sha256"] == payload["replay_chain_sha256"]


def test_fast_loop_evolve_scenarios_and_tenant_isolation() -> None:
    app = _make_auth_app()
    client = TestClient(app)

    # 1. Unauthenticated -> 401
    unauth = client.post(
        "/v1/flywheel/fast-loop/evolve",
        json={"scenario": "passing_candidate"},
    )
    assert unauth.status_code == 401

    # 2. Cross-tenant -> 403 with Cache-Control: no-store
    cross = client.post(
        "/v1/flywheel/fast-loop/evolve",
        json={"tenant_id": "tenant_b", "scenario": "passing_candidate"},
        headers={"Authorization": "Bearer tok_tenant_a"},
    )
    assert cross.status_code == 403
    assert cross.headers.get("cache-control") == "no-store"

    # 3. Extra forbidden field & invalid scenario -> 422
    extra = client.post(
        "/v1/flywheel/fast-loop/evolve",
        json={"scenario": "passing_candidate", "unexpected": True},
        headers={"Authorization": "Bearer tok_tenant_a"},
    )
    assert extra.status_code == 422

    bad_scenario = client.post(
        "/v1/flywheel/fast-loop/evolve",
        json={"scenario": "nonexistent_scenario"},
        headers={"Authorization": "Bearer tok_tenant_a"},
    )
    assert bad_scenario.status_code == 422

    # 4. passing_candidate -> admitted=True
    passing = client.post(
        "/v1/flywheel/fast-loop/evolve",
        json={"scenario": "passing_candidate"},
        headers={"Authorization": "Bearer tok_tenant_a"},
    )
    assert passing.status_code == 200
    assert passing.headers.get("cache-control") == "no-store"
    passing_body = passing.json()
    assert passing_body["tenant_id"] == "tenant_a"
    assert passing_body["scenario"] == "passing_candidate"
    assert passing_body["admitted"] is True
    assert passing_body["on_pareto_frontier"] is True
    assert passing_body["blocking_reasons"] == []
    assert passing_body["promotion_gate"]["pass_power_k"] == 1.0
    assert passing_body["promotion_gate"]["judge_macro_mcc"] == 1.0
    assert passing_body["promotion_gate"]["regressions"] == 0
    assert passing_body["evidence_class"] == "repository_local_only"
    assert passing_body["external_m5_acceptance"] == "not_established"
    assert passing_body["hosted_release_authorized"] is False

    # 5. low_pass_power_k -> admitted=False, pass_power_k_below_threshold
    flaky = client.post(
        "/v1/flywheel/fast-loop/evolve",
        json={"scenario": "low_pass_power_k"},
        headers={"Authorization": "Bearer tok_tenant_a"},
    )
    assert flaky.status_code == 200
    assert flaky.headers.get("cache-control") == "no-store"
    flaky_body = flaky.json()
    assert flaky_body["admitted"] is False
    assert flaky_body["promotion_gate"]["pass_at_k"] == 1.0
    assert flaky_body["promotion_gate"]["pass_power_k"] == 0.2
    assert flaky_body["blocking_reasons"] == ["pass_power_k_below_threshold"]
    assert flaky_body["evidence_class"] == "repository_local_only"
    assert flaky_body["external_m5_acceptance"] == "not_established"
    assert flaky_body["hosted_release_authorized"] is False

    # 6. rubber_stamp_judge -> admitted=False, judge_uncalibrated in blocking_reasons
    rubber = client.post(
        "/v1/flywheel/fast-loop/evolve",
        json={"scenario": "rubber_stamp_judge"},
        headers={"Authorization": "Bearer tok_tenant_a"},
    )
    assert rubber.status_code == 200
    assert rubber.headers.get("cache-control") == "no-store"
    rubber_body = rubber.json()
    assert rubber_body["admitted"] is False
    assert rubber_body["promotion_gate"]["judge_calibrated"] is False
    assert "judge_uncalibrated" in rubber_body["blocking_reasons"]
    assert rubber_body["evidence_class"] == "repository_local_only"
    assert rubber_body["external_m5_acceptance"] == "not_established"
    assert rubber_body["hosted_release_authorized"] is False


def test_openapi_hosted_route_matrix_headers_declared() -> None:
    app = _make_auth_app()
    schema = app.openapi()

    expected_routes = [
        ("get", "/v1/governance/decision-replay/{run_id}"),
        ("post", "/v1/flywheel/fast-loop/evolve"),
    ]
    for method, path in expected_routes:
        responses = schema["paths"][path][method]["responses"]
        for status_code in ("200", "401", "403", "422", "503"):
            assert status_code in responses, f"Missing {status_code} on {method.upper()} {path}"
            cache_header = responses[status_code].get("headers", {}).get("Cache-Control", {})
            assert cache_header.get("schema", {}).get("const") == "no-store", (
                f"Missing Cache-Control: no-store on {method.upper()} {path} ({status_code})"
            )
