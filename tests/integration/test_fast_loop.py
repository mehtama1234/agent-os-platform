"""Integration tests for ADR-015 Plane 3 Fast-Loop Automated Harness Optimizer & Model-Upgrade Auto-Pruning."""
from __future__ import annotations

from fastapi import FastAPI, Header, HTTPException
from fastapi.testclient import TestClient

from apps.api.fast_loop import make_router, set_optimizer
from packages.plane3_flywheel.fast_loop import FastLoopHarnessOptimizer


def _make_auth_app(tmp_path) -> FastAPI:
    tokens = {
        "tok_tenant_a": "tenant_a",
        "tok_tenant_b": "tenant_b",
    }

    def tenant_dep(authorization: str | None = Header(default=None)) -> str:
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Missing bearer token")
        token = authorization.split(" ", 1)[1].strip()
        owner = tokens.get(token)
        if not owner:
            raise HTTPException(status_code=401, detail="Invalid bearer token")
        return owner

    set_optimizer(FastLoopHarnessOptimizer(db_path=tmp_path / "fast_loop_auth.sqlite3"))
    app = FastAPI()
    app.state.auth_enforced = True
    app.include_router(make_router(tenant_dep))
    return app


def test_propose_gate_promotes_valid_patches_and_blocks_regressions(tmp_path):
    """falsy_zero_coercion and stale_policy_cap promote on model-v1; rubber_stamp_bypass is blocked."""
    db = tmp_path / "fast_loop.sqlite3"
    opt = FastLoopHarnessOptimizer(db_path=db)

    # 1. falsy_zero_coercion (forgeproof) promotes on model-v1
    res_zero = opt.propose_and_gate(
        tenant_id="tenant-a",
        product="forgeproof",
        failure_family="falsy_zero_coercion",
        base_model="model-v1",
    )
    assert res_zero["promoted"] is True
    assert res_zero["regressions"] == 0
    assert res_zero["candidate_pass_rate"] > res_zero["baseline_pass_rate"]
    assert res_zero["candidate_mcc"] > res_zero["baseline_mcc"]
    assert res_zero["patch_id"] == "patch_falsy_zero_coercion"

    # 2. stale_policy_cap (vaultops) promotes on model-v1
    res_cap = opt.propose_and_gate(
        tenant_id="tenant-a",
        product="vaultops",
        failure_family="stale_policy_cap",
        base_model="model-v1",
    )
    assert res_cap["promoted"] is True
    assert res_cap["regressions"] == 0
    assert res_cap["candidate_pass_rate"] > res_cap["baseline_pass_rate"]
    assert res_cap["candidate_mcc"] > res_cap["baseline_mcc"]
    assert res_cap["patch_id"] == "patch_stale_policy_cap"

    # 3. Idempotent re-proposal does not duplicate patch rows
    res_zero_again = opt.propose_and_gate(
        tenant_id="tenant-a",
        product="forgeproof",
        failure_family="falsy_zero_coercion",
        base_model="model-v1",
    )
    assert res_zero_again["promoted"] is True

    # 4. rubber_stamp_bypass (citedesk) is rejected by regression gate and never persisted
    res_bad = opt.propose_and_gate(
        tenant_id="tenant-a",
        product="citedesk",
        failure_family="rubber_stamp_bypass",
        base_model="model-v1",
    )
    assert res_bad["promoted"] is False
    assert res_bad["regressions"] > 0

    listed = opt.list_patches("tenant-a")
    assert listed["active_count"] == 2
    assert listed["pruned_count"] == 0
    patch_ids = {p["patch_id"] for p in listed["patches"]}
    assert patch_ids == {"patch_falsy_zero_coercion", "patch_stale_policy_cap"}


def test_prune_for_model_upgrade_prunes_obsolete_and_keeps_domain_grounding(tmp_path):
    """Upgrading to model-v2 prunes falsy_zero_coercion (0.0 lift) and keeps stale_policy_cap (>= 0.15 lift)."""
    db = tmp_path / "fast_loop_prune.sqlite3"
    opt = FastLoopHarnessOptimizer(db_path=db)

    opt.propose_and_gate("tenant-a", "forgeproof", "falsy_zero_coercion", "model-v1")
    opt.propose_and_gate("tenant-a", "vaultops", "stale_policy_cap", "model-v1")

    prune_report = opt.prune_for_model_upgrade(
        tenant_id="tenant-a",
        upgraded_model="model-v2",
        min_marginal_lift=0.02,
    )
    assert prune_report["evaluated_count"] == 2
    assert prune_report["pruned_patch_ids"] == ["patch_falsy_zero_coercion"]
    assert prune_report["kept_patch_ids"] == ["patch_stale_policy_cap"]

    ablation_by_id = {row["patch_id"]: row for row in prune_report["ablations"]}
    assert ablation_by_id["patch_falsy_zero_coercion"]["marginal_lift"] == 0.0
    assert ablation_by_id["patch_falsy_zero_coercion"]["action"] == "pruned"
    assert ablation_by_id["patch_stale_policy_cap"]["marginal_lift"] >= 0.15
    assert ablation_by_id["patch_stale_policy_cap"]["action"] == "kept"

    # Persistence across restart + strict tenant isolation
    reloaded = FastLoopHarnessOptimizer(db_path=db)
    tenant_a = reloaded.list_patches("tenant-a")
    assert tenant_a["active_count"] == 1
    assert tenant_a["pruned_count"] == 1
    by_id = {p["patch_id"]: p for p in tenant_a["patches"]}
    assert by_id["patch_falsy_zero_coercion"]["status"] == "pruned"
    assert by_id["patch_falsy_zero_coercion"]["pruned_on_model"] == "model-v2"
    assert by_id["patch_stale_policy_cap"]["status"] == "active"

    tenant_b = reloaded.list_patches("tenant-b")
    assert tenant_b["active_count"] == 0
    assert tenant_b["pruned_count"] == 0
    assert tenant_b["patches"] == []


def test_fast_loop_api_endpoints_and_adr012_auth_isolation(tmp_path):
    """Verify HTTP contract, 401 unauthenticated rejection, 403 cross-tenant blocking, and owner defaulting."""
    app = _make_auth_app(tmp_path)
    client = TestClient(app)

    # 1. Unauthenticated / invalid bearer tokens rejected with 401
    for method, path, payload in [
        ("POST", "/v1/flywheel/fast-loop/propose", {"failure_family": "falsy_zero_coercion"}),
        ("POST", "/v1/flywheel/fast-loop/prune", {"upgraded_model": "model-v2"}),
        ("GET", "/v1/flywheel/fast-loop/patches", None),
    ]:
        r_missing = client.request(method, path, json=payload)
        assert r_missing.status_code == 401
        r_bad = client.request(
            method, path, json=payload, headers={"Authorization": "Bearer wrong_tok"}
        )
        assert r_bad.status_code == 401

    headers_a = {"Authorization": "Bearer tok_tenant_a"}
    headers_b = {"Authorization": "Bearer tok_tenant_b"}

    # 2. Cross-tenant access rejected with 403
    assert (
        client.post(
            "/v1/flywheel/fast-loop/propose",
            json={"tenant_id": "tenant_b", "failure_family": "falsy_zero_coercion"},
            headers=headers_a,
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/v1/flywheel/fast-loop/prune",
            json={"tenant_id": "tenant_b", "upgraded_model": "model-v2"},
            headers=headers_a,
        ).status_code
        == 403
    )
    assert (
        client.get(
            "/v1/flywheel/fast-loop/patches",
            params={"tenant_id": "tenant_b"},
            headers=headers_a,
        ).status_code
        == 403
    )

    # 3. Omitted tenant_id defaults to authenticated owner (tenant_a)
    r_zero = client.post(
        "/v1/flywheel/fast-loop/propose",
        json={"product": "forgeproof", "failure_family": "falsy_zero_coercion", "base_model": "model-v1"},
        headers=headers_a,
    )
    assert r_zero.status_code == 200
    body_zero = r_zero.json()
    assert body_zero["tenant_id"] == "tenant_a"
    assert body_zero["promoted"] is True
    assert body_zero["regressions"] == 0

    r_cap = client.post(
        "/v1/flywheel/fast-loop/propose",
        json={"product": "vaultops", "failure_family": "stale_policy_cap", "base_model": "model-v1"},
        headers=headers_a,
    )
    assert r_cap.status_code == 200
    assert r_cap.json()["promoted"] is True

    r_bad_patch = client.post(
        "/v1/flywheel/fast-loop/propose",
        json={"product": "citedesk", "failure_family": "rubber_stamp_bypass", "base_model": "model-v1"},
        headers=headers_a,
    )
    assert r_bad_patch.status_code == 200
    assert r_bad_patch.json()["promoted"] is False
    assert r_bad_patch.json()["regressions"] > 0

    # 4. Unknown failure family returns 400
    r_unknown = client.post(
        "/v1/flywheel/fast-loop/propose",
        json={"failure_family": "nonexistent_family"},
        headers=headers_a,
    )
    assert r_unknown.status_code == 400

    # 5. Model-upgrade pruning via API
    r_prune = client.post(
        "/v1/flywheel/fast-loop/prune",
        json={"upgraded_model": "model-v2", "min_marginal_lift": 0.02},
        headers=headers_a,
    )
    assert r_prune.status_code == 200
    prune_body = r_prune.json()
    assert prune_body["tenant_id"] == "tenant_a"
    assert prune_body["pruned_patch_ids"] == ["patch_falsy_zero_coercion"]
    assert prune_body["kept_patch_ids"] == ["patch_stale_policy_cap"]

    # 6. List patches shows 1 active + 1 pruned for tenant_a, and 0 for tenant_b
    r_list_a = client.get("/v1/flywheel/fast-loop/patches", headers=headers_a)
    assert r_list_a.status_code == 200
    assert r_list_a.json()["tenant_id"] == "tenant_a"
    assert r_list_a.json()["active_count"] == 1
    assert r_list_a.json()["pruned_count"] == 1

    r_list_b = client.get("/v1/flywheel/fast-loop/patches", headers=headers_b)
    assert r_list_b.status_code == 200
    assert r_list_b.json()["tenant_id"] == "tenant_b"
    assert r_list_b.json()["active_count"] == 0
    assert r_list_b.json()["pruned_count"] == 0
