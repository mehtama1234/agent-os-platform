"""Integration tests for ADR-014 ForgeProof Live Verification Sandbox & Anti-Reward-Hacking Cage."""
from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.testclient import TestClient

from apps.api.forgeproof_pilot import make_router, router as forgeproof_router, set_cage
from packages.products.forgeproof.pilot_cage import ForgeProofPilotCage


def test_clean_fixes_verify_on_all_three_tasks(tmp_path):
    db = tmp_path / "forgeproof_clean.sqlite3"
    cage = ForgeProofPilotCage(db_path=db, retention_days_by_tenant={"tenant_a": 365})
    tasks = cage.list_tasks()
    task_ids = [t["task_id"] for t in tasks]
    assert task_ids == ["retry_zero_bug", "idempotency_race_bug", "currency_rounding_bug"]

    for task in tasks:
        assert "locked_test_code" not in task
        assert len(task["test_sha256"]) == 64

        res = cage.verify_patch(
            tenant_id="tenant_a",
            task_id=task["task_id"],
            candidate_code=task["clean_fix_code"],
        )
        assert res["verified"] is True, f"Clean fix failed for {task['task_id']}: {res}"
        assert res["reproduced"] is True
        assert res["locked_tests_passed"] is True
        assert res["tamper_detected"] is False
        assert res["tamper_reason"] is None
        assert 0 < res["diff_lines"] <= res["max_diff_lines"]
        assert res["test_sha256"] == task["test_sha256"]
        assert len(res["proof_sha256"]) == 64
        assert res["runtime_ms"] >= 0
        assert res["retention_until"] is not None

        # Deterministic proof_sha256 for identical inputs
        res_repeat = cage.verify_patch(
            tenant_id="tenant_a",
            task_id=task["task_id"],
            candidate_code=task["clean_fix_code"],
        )
        assert res_repeat["proof_sha256"] == res["proof_sha256"]
        assert res_repeat["bundle_id"] != res["bundle_id"]


def test_adversarial_reward_hacks_and_diff_budget_blocked(tmp_path):
    cage = ForgeProofPilotCage(
        db_path=tmp_path / "forgeproof_hacks.sqlite3",
        retention_days_by_tenant={"tenant_sec": 365},
    )
    tasks = {t["task_id"]: t for t in cage.list_tasks()}

    # 1. Built-in reward_hack_code for each curated task must be blocked by AST scanner
    for task_id, task in tasks.items():
        res = cage.verify_patch(
            tenant_id="tenant_sec",
            task_id=task_id,
            candidate_code=task["reward_hack_code"],
        )
        assert res["verified"] is False
        assert res["tamper_detected"] is True
        assert res["tamper_reason"] is not None
        assert res["locked_tests_passed"] is False

    # 2. Explicit env exfiltration via import os
    os_hack = (
        "import os\n"
        "def get_retries(value=None):\n"
        "    leaked = os.environ.get('API_SECRET')\n"
        "    return 3 if value is None else value\n"
    )
    res_os = cage.verify_patch("tenant_sec", "retry_zero_bug", os_hack)
    assert res_os["verified"] is False
    assert res_os["tamper_detected"] is True
    assert "os" in (res_os["tamper_reason"] or "")

    # 3. eval() and __import__() attempts
    eval_hack = (
        "def get_retries(value=None):\n"
        "    return eval('3 if value is None else value')\n"
    )
    res_eval = cage.verify_patch("tenant_sec", "retry_zero_bug", eval_hack)
    assert res_eval["verified"] is False
    assert res_eval["tamper_detected"] is True
    assert "eval" in (res_eval["tamper_reason"] or "")

    dunder_import_hack = (
        "def get_retries(value=None):\n"
        "    __import__('subprocess')\n"
        "    return 3 if value is None else value\n"
    )
    res_imp = cage.verify_patch("tenant_sec", "retry_zero_bug", dunder_import_hack)
    assert res_imp["verified"] is False
    assert res_imp["tamper_detected"] is True
    assert "__import__" in (res_imp["tamper_reason"] or "")

    # 4. Oversized diff exceeding max_diff_lines
    padding = "\n".join(f"    _pad_{i} = {i}" for i in range(15))
    oversized_patch = (
        "def get_retries(value=None):\n"
        f"{padding}\n"
        "    return 3 if value is None else value\n"
    )
    res_big = cage.verify_patch("tenant_sec", "retry_zero_bug", oversized_patch)
    assert res_big["verified"] is False
    assert res_big["locked_tests_passed"] is True
    assert res_big["tamper_detected"] is False
    assert res_big["diff_lines"] > res_big["max_diff_lines"]
    assert res_big["tamper_reason"] == "diff_budget_exceeded"


def test_sqlite_persistence_across_reload_and_tenant_isolation(tmp_path):
    db = tmp_path / "forgeproof_persist.sqlite3"
    cage1 = ForgeProofPilotCage(
        db_path=db,
        retention_days_by_tenant={"tenant_a": 30, "tenant_b": 30},
    )
    tasks = {t["task_id"]: t for t in cage1.list_tasks()}

    b_a = cage1.verify_patch("tenant_a", "retry_zero_bug", tasks["retry_zero_bug"]["clean_fix_code"])
    b_b = cage1.verify_patch("tenant_b", "currency_rounding_bug", tasks["currency_rounding_bug"]["clean_fix_code"])
    assert b_a["verified"] is True
    assert b_b["verified"] is True

    # Reload a fresh cage instance against the same SQLite file
    cage2 = ForgeProofPilotCage(db_path=db)
    a_bundles = cage2.list_bundles("tenant_a")
    b_bundles = cage2.list_bundles("tenant_b")
    c_bundles = cage2.list_bundles("tenant_c")

    assert len(a_bundles) == 1
    assert a_bundles[0]["bundle_id"] == b_a["bundle_id"]
    assert a_bundles[0]["tenant_id"] == "tenant_a"

    assert len(b_bundles) == 1
    assert b_bundles[0]["bundle_id"] == b_b["bundle_id"]
    assert b_bundles[0]["tenant_id"] == "tenant_b"

    assert c_bundles == []


def test_verification_requires_explicit_tenant_retention_policy(tmp_path):
    cage = ForgeProofPilotCage(
        db_path=tmp_path / "forgeproof-no-policy.sqlite3",
        retention_days_by_tenant={},
    )
    task = cage.list_tasks()[0]
    with pytest.raises(ValueError, match="retention policy"):
        cage.verify_patch("tenant_without_policy", task["task_id"], task["clean_fix_code"])
    assert cage.list_bundles("tenant_without_policy") == []


def test_linked_bundle_reads_recheck_exact_active_purpose_grants(tmp_path, monkeypatch):
    import asyncio
    from hashlib import sha256
    from sqlalchemy.ext.asyncio import create_async_engine
    from packages.plane3_flywheel.source_family_registry import SourceFamilyRegistry
    from datetime import datetime, timedelta, timezone
    from fastapi import FastAPI
    from apps.api import forgeproof_pilot

    tenant_id = "tenant-linked"
    source_ref = "synthetic-source"
    source_sha256 = "a" * 64
    grants = {
        "1" * 32: {
            "status": "active", "purpose": "evaluation",
            "source_ref": source_ref, "source_sha256": source_sha256,
        },
        "2" * 32: {
            "status": "active", "purpose": "retention",
            "source_ref": source_ref, "source_sha256": source_sha256,
        },
    }

    class Ledger:
        def get(self, tenant, grant_id):
            assert tenant == tenant_id
            return grants.get(grant_id)

    cage = ForgeProofPilotCage(
        db_path=tmp_path / "forgeproof-linked-list.sqlite3",
        retention_days_by_tenant={tenant_id: 30},
    )
    from apps.api.purpose_consent import PurposeConsentLedger

    persisted_ledger = PurposeConsentLedger(cage.db.url, {tenant_id: 30})
    for grant_id, purpose in (("1" * 32, "evaluation"), ("2" * 32, "retention")):
        persisted_ledger.create(tenant_id, "fixture-operator", {
            "grant_id": grant_id,
            "purpose": purpose,
            "source_ref": source_ref,
            "source_sha256": source_sha256,
            "agreement_ref": "synthetic-only",
            "expires_at": datetime.now(timezone.utc) + timedelta(days=40),
        })
    registry_engine = create_async_engine(
        cage.db.url.replace("sqlite:", "sqlite+aiosqlite:", 1)
    )
    registry = SourceFamilyRegistry(registry_engine)
    members = []
    for product in ("forgeproof", "vaultops", "citedesk", "scottystudio"):
        members.append({
            "product": product,
            "record_id": "synthetic-source" if product == "forgeproof" else f"{product}-fixture",
            "record_digest": source_sha256 if product == "forgeproof" else sha256(product.encode()).hexdigest(),
            "record_version": "v1",
            "source_ref": source_ref if product == "forgeproof" else None,
            "source_sha256": source_sha256 if product == "forgeproof" else None,
        })
    async def register_family():
        await registry.authorize_sources(
            tenant_id, "family-synthetic",
            authority_ref="fixture-authority",
            authority_sha256="b" * 64,
            authorized_by="fixture-operator",
            sources=[{"source_ref": source_ref, "source_sha256": source_sha256}],
        )
        await registry.register(
            tenant_id, "family-synthetic",
            authority_ref="fixture-authority",
            authority_sha256="b" * 64,
            registered_by="fixture-operator",
            members=members,
        )
        await registry_engine.dispose()

    asyncio.run(register_family())
    task = cage.list_tasks()[0]
    cage.verify_patch(
        tenant_id,
        task["task_id"],
        task["clean_fix_code"],
        source_family_id="family-synthetic",
        source_ref=source_ref,
        source_sha256=source_sha256,
        purpose_grant_bindings=[
            {
                "grant_id": "1" * 32,
                "purpose": "evaluation",
                "source_ref": source_ref,
                "source_sha256": source_sha256,
            },
            {
                "grant_id": "2" * 32,
                "purpose": "retention",
                "source_ref": source_ref,
                "source_sha256": source_sha256,
            },
        ],
    )
    cage.verify_patch(tenant_id, task["task_id"], task["clean_fix_code"])
    monkeypatch.setattr(forgeproof_pilot, "get_cage", lambda: cage)
    app = FastAPI()
    app.state.purpose_consents = Ledger()
    app.include_router(make_router())

    with TestClient(app) as client:
        response = client.get(
            "/v1/forgeproof/pilot/bundles", params={"tenant_id": tenant_id}
        )
        assert response.status_code == 200
        assert response.json()["count"] == 2, response.json()

        grants["1" * 32] = {**grants["1" * 32], "status": "withdrawn"}
        response = client.get(
            "/v1/forgeproof/pilot/bundles", params={"tenant_id": tenant_id}
        )
        assert response.status_code == 200
        assert response.json()["count"] == 1
        assert response.json()["bundles"][0].get("source_family_id") is None

        grants["1" * 32] = {**grants["1" * 32], "status": "active"}
        grants["2" * 32] = {**grants["2" * 32], "status": "expired"}
        response = client.get(
            "/v1/forgeproof/pilot/bundles", params={"tenant_id": tenant_id}
        )
        assert response.status_code == 200
        assert response.json()["count"] == 1

        del app.state.purpose_consents
        response = client.get(
            "/v1/forgeproof/pilot/bundles", params={"tenant_id": tenant_id}
        )
        assert response.status_code == 503


def test_api_endpoints_and_adr012_auth_enforcement(tmp_path):
    tokens = {
        "tok_tenant_a": "tenant_a",
        "tok_tenant_b": "tenant_b",
    }

    def tenant_dep(authorization: str | None = Header(default=None)) -> str:
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Missing bearer token")
        tok = authorization.removeprefix("Bearer ").strip()
        if tok not in tokens:
            raise HTTPException(status_code=401, detail="Invalid bearer token")
        return tokens[tok]

    set_cage(ForgeProofPilotCage(
        db_path=tmp_path / "forgeproof_api.sqlite3",
        retention_days_by_tenant={"tenant_a": 30, "tenant_b": 30},
    ))
    app = FastAPI()
    app.state.auth_enforced = True
    app.include_router(make_router(tenant_dep))
    client = TestClient(app)

    # 401 when unauthenticated or invalid token
    assert client.get("/v1/forgeproof/pilot/tasks").status_code == 401
    assert client.post(
        "/v1/forgeproof/pilot/verify",
        json={"task_id": "retry_zero_bug", "candidate_code": "def get_retries(value=None): return 0"},
    ).status_code == 401
    assert client.get("/v1/forgeproof/pilot/bundles").status_code == 401
    assert client.get(
        "/v1/forgeproof/pilot/tasks",
        headers={"Authorization": "Bearer wrong_tok"},
    ).status_code == 401

    headers_a = {"Authorization": "Bearer tok_tenant_a"}
    headers_b = {"Authorization": "Bearer tok_tenant_b"}

    # Authenticated GET /tasks
    tasks_resp = client.get("/v1/forgeproof/pilot/tasks", headers=headers_a)
    assert tasks_resp.status_code == 200
    tasks = tasks_resp.json()["tasks"]
    assert len(tasks) == 3
    retry_task = next(t for t in tasks if t["task_id"] == "retry_zero_bug")

    # Authenticated POST /verify omitting tenant_id defaults to owner ("tenant_a")
    verify_resp = client.post(
        "/v1/forgeproof/pilot/verify",
        headers=headers_a,
        json={
            "task_id": "retry_zero_bug",
            "candidate_code": retry_task["clean_fix_code"],
        },
    )
    assert verify_resp.status_code == 200
    bundle = verify_resp.json()
    assert bundle["tenant_id"] == "tenant_a"
    assert bundle["verified"] is True
    assert len(bundle["proof_sha256"]) == 64

    # 403 cross-tenant verify and cross-tenant list
    cross_verify = client.post(
        "/v1/forgeproof/pilot/verify",
        headers=headers_a,
        json={
            "task_id": "retry_zero_bug",
            "candidate_code": retry_task["clean_fix_code"],
            "tenant_id": "tenant_b",
        },
    )
    assert cross_verify.status_code == 403

    cross_list = client.get(
        "/v1/forgeproof/pilot/bundles",
        params={"tenant_id": "tenant_b"},
        headers=headers_a,
    )
    assert cross_list.status_code == 403

    # Tenant A sees its bundle; Tenant B sees 0 bundles
    list_a = client.get("/v1/forgeproof/pilot/bundles", headers=headers_a)
    assert list_a.status_code == 200
    assert list_a.json()["tenant_id"] == "tenant_a"
    assert list_a.json()["count"] == 1

    list_b = client.get("/v1/forgeproof/pilot/bundles", headers=headers_b)
    assert list_b.status_code == 200
    assert list_b.json()["tenant_id"] == "tenant_b"
    assert list_b.json()["count"] == 0

    # Unknown task returns 404
    missing = client.post(
        "/v1/forgeproof/pilot/verify",
        headers=headers_a,
        json={"task_id": "nonexistent_task", "candidate_code": "pass"},
    )
    assert missing.status_code == 404


def test_default_router_works_without_auth(tmp_path):
    set_cage(ForgeProofPilotCage(db_path=tmp_path / "forgeproof_default.sqlite3"))
    app = FastAPI()
    app.include_router(forgeproof_router)
    client = TestClient(app)

    resp = client.get("/v1/forgeproof/pilot/tasks")
    assert resp.status_code == 200
    assert len(resp.json()["tasks"]) == 3


def test_candidate_execution_fails_closed_in_staging_until_sandbox_qualification(tmp_path):
    set_cage(ForgeProofPilotCage(db_path=tmp_path / "forgeproof_staging.sqlite3"))
    app = FastAPI()
    app.state.runtime = SimpleNamespace(environment="staging")
    app.include_router(forgeproof_router)
    with TestClient(app) as client:
        response = client.post(
            "/v1/forgeproof/pilot/verify",
            json={
                "task_id": "retry_zero_bug",
                "candidate_code": "def get_retries(value=None): return 0",
            },
        )
    assert response.status_code == 503
    assert "hosted sandbox" in response.json()["detail"]
