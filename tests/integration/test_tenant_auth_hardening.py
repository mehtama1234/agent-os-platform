"""Integration tests for ADR-012 Multi-Tenant Auth Hardening across platform routers."""
from __future__ import annotations

from fastapi.testclient import TestClient
from datetime import datetime, timedelta, timezone
from uuid import uuid4
import pytest

from apps.api.closed_loop import set_orchestrator
from apps.api.main import create_app
from apps.api.tito_gateway import reset_gateway
from apps.api.vaultops_writes import reset_write_runtime
from packages.plane3_flywheel.closed_loop import ClosedLoopOrchestrator


ACCESS_MAP = {
    "tenant_a": {
        "coord_a": "tok_a_1234567890",
        "rev_a": "rev_a_1234567890",
    },
    "tenant_b": {
        "coord_b": "tok_b_1234567890",
    },
}


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _authorize_tito_capture(client, path, body, owner, headers):
    body = {**body, "tenant_id": owner, "source_ref": "synthetic-auth-tito"}
    prepared = client.post(path + "/prepare", headers=headers, json=body)
    assert prepared.status_code == 200, prepared.text
    source_sha256 = prepared.json()["source_sha256"]
    ids = {purpose: uuid4().hex for purpose in prepared.json()["purposes_required"]}
    for purpose, grant_id in ids.items():
        client.app.state.purpose_consents.create(owner, "synthetic-operator", {
            "grant_id": grant_id, "purpose": purpose, "source_ref": body["source_ref"],
            "source_sha256": source_sha256, "agreement_ref": "synthetic-only",
            "expires_at": datetime.now(timezone.utc) + timedelta(days=1),
        })
    return {**body, "inference_grant_id": ids["inference"],
            "provider_processing_grant_id": ids["provider_processing"],
            "retention_grant_id": ids["retention"]}


def _build_hardened_app(tmp_path, monkeypatch):
    monkeypatch.setenv("VAULTOPS_STUDY_REVIEWERS", '{"tenant_a": ["rev_a"]}')
    reset_write_runtime()
    reset_gateway()
    set_orchestrator(ClosedLoopOrchestrator(db_path=tmp_path / "closed_loop_auth.sqlite3"))
    return create_app(
        url="sqlite+aiosqlite:///" + (tmp_path / "hardened.sqlite3").as_posix(),
        access=ACCESS_MAP,
    )


def test_unauthenticated_and_invalid_tokens_rejected_with_401(tmp_path, monkeypatch):
    app = _build_hardened_app(tmp_path, monkeypatch)
    with TestClient(app) as client:
        calls = [
            ("GET", "/v1/vaultops/writes/intents", None),
            (
                "POST",
                "/v1/vaultops/writes/execute",
                {
                    "tenant_id": "tenant_a",
                    "charge_id": "ch_unauth",
                    "claim_id": "cl_unauth",
                    "ticket_id": "t_unauth",
                    "amount_cents": 1000,
                },
            ),
            ("POST", "/v1/vaultops/writes/chaos", {"tenant_id": "tenant_a"}),
            ("GET", "/v1/tito/runs", None),
            (
                "POST",
                "/v1/tito/turns",
                {
                    "run_id": "run-unauth",
                    "turn_index": 0,
                    "policy_version": 1,
                    "prompt_token_ids": [1, 2],
                    "output_token_ids": [3],
                    "sampling_logprobs": [-0.1],
                },
            ),
            (
                "POST",
                "/v1/tito/contextual-learner/evaluate",
                {"seed": 42, "use_demo_dataset": True},
            ),
            ("GET", "/v1/citedesk/pilot/corpus", None),
            ("POST", "/v1/citedesk/pilot/query", {"question": "What is total debt?"}),
            (
                "POST",
                "/v1/citedesk/pilot/policy/resolve",
                {"topic": "refund_cap", "as_of": "2026-05-15T12:00:00Z"},
            ),
            ("POST", "/v1/citedesk/pilot/verify", {"claims": []}),
            (
                "POST",
                "/v1/platform/closed-loop/run",
                {
                    "tenant_id": "tenant_a",
                    "charge_id": "ch_cl_unauth",
                    "claim_id": "cl_cl_unauth",
                    "ticket_id": "t_cl_unauth",
                    "amount_cents": 4000,
                    "as_of": "2026-05-15T12:00:00Z",
                },
            ),
            ("GET", "/v1/platform/closed-loop/cycles?tenant_id=tenant_a", None),
        ]

        for method, path, payload in calls:
            unauth = client.request(method, path, json=payload)
            assert unauth.status_code == 401, f"Expected 401 for {method} {path}, got {unauth.status_code}"

            bad_tok = client.request(
                method,
                path,
                json=payload,
                headers=_auth_header("invalid_token_xyz"),
            )
            assert bad_tok.status_code == 401, f"Expected 401 for invalid token on {method} {path}"


def test_blind_reviewer_rejected_with_403_across_all_four_routers(tmp_path, monkeypatch):
    app = _build_hardened_app(tmp_path, monkeypatch)
    reviewer_headers = _auth_header("rev_a_1234567890")
    with TestClient(app) as client:
        assert client.get("/v1/vaultops/writes/intents", headers=reviewer_headers).status_code == 403
        assert (
            client.post(
                "/v1/vaultops/writes/execute",
                headers=reviewer_headers,
                json={
                    "tenant_id": "tenant_a",
                    "charge_id": "ch_rev",
                    "claim_id": "cl_rev",
                    "ticket_id": "t_rev",
                    "amount_cents": 1000,
                },
            ).status_code
            == 403
        )
        assert client.get("/v1/tito/runs", headers=reviewer_headers).status_code == 403
        assert (
            client.post(
                "/v1/tito/contextual-learner/evaluate",
                headers=reviewer_headers,
                json={"seed": 42, "use_demo_dataset": True},
            ).status_code
            == 403
        )
        assert client.get("/v1/citedesk/pilot/corpus", headers=reviewer_headers).status_code == 403
        assert (
            client.post(
                "/v1/citedesk/pilot/policy/resolve",
                headers=reviewer_headers,
                json={"topic": "refund_cap", "as_of": "2026-05-15T12:00:00Z"},
            ).status_code
            == 403
        )
        assert (
            client.get(
                "/v1/platform/closed-loop/cycles",
                params={"tenant_id": "tenant_a"},
                headers=reviewer_headers,
            ).status_code
            == 403
        )
        assert (
            client.post(
                "/v1/platform/closed-loop/run",
                headers=reviewer_headers,
                json={
                    "tenant_id": "tenant_a",
                    "charge_id": "ch_rev_cl",
                    "claim_id": "cl_rev_cl",
                    "ticket_id": "t_rev_cl",
                    "amount_cents": 3000,
                    "as_of": "2026-05-15T12:00:00Z",
                },
            ).status_code
            == 403
        )


def test_vaultops_writes_cross_tenant_isolation(tmp_path, monkeypatch):
    app = _build_hardened_app(tmp_path, monkeypatch)
    headers_a = _auth_header("tok_a_1234567890")
    headers_b = _auth_header("tok_b_1234567890")

    with TestClient(app) as client:
        # tenant_a executes a refund for itself -> 200
        exec_a = client.post(
            "/v1/vaultops/writes/execute",
            headers=headers_a,
            json={
                "tenant_id": "tenant_a",
                "charge_id": "ch_a_1",
                "claim_id": "cl_a_1",
                "ticket_id": "t_a_1",
                "amount_cents": 2000,
                "fault_mode": "timeout_after_commit",
            },
        )
        assert exec_a.status_code == 200
        intent_a = exec_a.json()["intent"]["intent_id"]

        # tenant_a cannot execute or run chaos under tenant_b
        assert (
            client.post(
                "/v1/vaultops/writes/execute",
                headers=headers_a,
                json={
                    "tenant_id": "tenant_b",
                    "charge_id": "ch_forged",
                    "claim_id": "cl_forged",
                    "ticket_id": "t_forged",
                    "amount_cents": 1000,
                },
            ).status_code
            == 403
        )
        assert (
            client.post(
                "/v1/vaultops/writes/chaos",
                headers=headers_a,
                json={"tenant_id": "tenant_b", "scenario": "timeout_and_duplicate_ticket"},
            ).status_code
            == 403
        )

        # tenant_b cannot fetch, reconcile, or query tenant_a's intents
        assert (
            client.get(f"/v1/vaultops/writes/intents/{intent_a}", headers=headers_b).status_code
            == 403
        )
        assert (
            client.post(
                f"/v1/vaultops/writes/intents/{intent_a}/reconcile",
                headers=headers_b,
                json={},
            ).status_code
            == 403
        )
        assert (
            client.get(
                "/v1/vaultops/writes/intents",
                params={"tenant_id": "tenant_a"},
                headers=headers_b,
            ).status_code
            == 403
        )

        # tenant_b's list and summary see zero of tenant_a's intents
        list_b = client.get("/v1/vaultops/writes/intents", headers=headers_b)
        assert list_b.status_code == 200
        assert list_b.json()["intents"] == []
        assert list_b.json()["summary"]["total"] == 0

        # tenant_a can read and reconcile its own intent
        assert (
            client.get(f"/v1/vaultops/writes/intents/{intent_a}", headers=headers_a).status_code
            == 200
        )
        rec_a = client.post(
            f"/v1/vaultops/writes/intents/{intent_a}/reconcile",
            headers=headers_a,
            json={},
        )
        assert rec_a.status_code == 200
        assert rec_a.json()["intent"]["status"] == "confirmed"


def test_tito_gateway_cross_tenant_isolation(tmp_path, monkeypatch):
    app = _build_hardened_app(tmp_path, monkeypatch)
    headers_a = _auth_header("tok_a_1234567890")
    headers_b = _auth_header("tok_b_1234567890")

    with TestClient(app) as client:
        turn_a = client.post(
            "/v1/tito/turns",
            headers=headers_a,
            json=_authorize_tito_capture(client, "/v1/tito/turns", {
                "run_id": "run-tenant-a",
                "turn_index": 0,
                "policy_version": 1,
                "prompt_token_ids": [1, 2, 3],
                "output_token_ids": [4, 5],
                "sampling_logprobs": [-0.1, -0.2],
            }, "tenant_a", headers_a),
        )
        assert turn_a.status_code == 200
        assert turn_a.json()["tenant_id"] == "tenant_a"

        # tenant_b cannot read, append turns, or ingest into tenant_a's run
        assert client.get("/v1/tito/runs/run-tenant-a", headers=headers_b).status_code == 403
        assert (
            client.post(
                "/v1/tito/turns",
                headers=headers_b,
                json={
                    "run_id": "run-tenant-a",
                    "turn_index": 1,
                    "policy_version": 1,
                    "prompt_token_ids": [1, 2, 3, 4, 5, 6],
                    "output_token_ids": [7],
                    "sampling_logprobs": [-0.1],
                },
            ).status_code
            == 403
        )
        assert (
            client.post(
                "/v1/tito/ingest",
                headers=headers_b,
                json={
                    "run_id": "run-tenant-a",
                    "payload": {
                        "prompt_token_ids": [1, 2],
                        "output_token_ids": [3],
                        "sampling_logprobs": [-0.1],
                    },
                },
            ).status_code
            == 403
        )

        # tenant_b list does not expose tenant_a's run; tenant_a sees its own run
        list_b = client.get("/v1/tito/runs", headers=headers_b)
        assert list_b.status_code == 200
        assert list_b.json()["runs"] == []

        list_a = client.get("/v1/tito/runs", headers=headers_a)
        assert list_a.status_code == 200
        assert [r["run_id"] for r in list_a.json()["runs"]] == ["run-tenant-a"]

        # Contextual learner rejects mismatched explicit tenant_id
        assert (
            client.post(
                "/v1/tito/contextual-learner/evaluate",
                headers=headers_a,
                json={"tenant_id": "tenant_b", "seed": 42, "use_demo_dataset": True},
            ).status_code
            == 403
        )
        ok_eval = client.post(
            "/v1/tito/contextual-learner/evaluate",
            headers=headers_a,
            json={"tenant_id": "tenant_a", "seed": 42, "use_demo_dataset": True},
        )
        assert ok_eval.status_code == 200
        assert ok_eval.json()["tenant_id"] == "tenant_a"


def test_tito_turns_survive_api_restart_and_remain_tenant_scoped(tmp_path, monkeypatch):
    app = _build_hardened_app(tmp_path, monkeypatch)
    headers_a = _auth_header("tok_a_1234567890")
    headers_b = _auth_header("tok_b_1234567890")
    with TestClient(app) as client:
        response = client.post(
            "/v1/tito/turns",
            headers=headers_a,
            json=_authorize_tito_capture(client, "/v1/tito/turns", {
                "run_id": "durable-tito-run",
                "turn_index": 0,
                "policy_version": 2,
                "prompt_token_ids": [10, 20],
                "output_token_ids": [30],
                "sampling_logprobs": [-0.25],
            }, "tenant_a", headers_a),
        )
        assert response.status_code == 200, response.text

    # A fresh app and gateway emulate a process restart against the same DB.
    app_after_restart = _build_hardened_app(tmp_path, monkeypatch)
    with TestClient(app_after_restart) as client:
        restored = client.get("/v1/tito/runs/durable-tito-run", headers=headers_a)
        assert restored.status_code == 200, restored.text
        assert restored.json()["turn_count"] == 1
        assert restored.json()["turns"][0]["prompt_token_ids"] == [10, 20]
        appended = client.post(
            "/v1/tito/turns",
            headers=headers_a,
            json=_authorize_tito_capture(client, "/v1/tito/turns", {
                "run_id": "durable-tito-run",
                "turn_index": 1,
                "policy_version": 2,
                "prompt_token_ids": [10, 20, 30, 40],
                "output_token_ids": [50],
                "sampling_logprobs": [-0.1],
            }, "tenant_a", headers_a),
        )
        assert appended.status_code == 200, appended.text
        assert appended.json()["extends_prev_turn"] is True
        assert client.get("/v1/tito/runs", headers=headers_b).json()["runs"] == []
        assert client.get("/v1/tito/runs/durable-tito-run", headers=headers_b).status_code == 403


def test_citedesk_pilot_and_closed_loop_cross_tenant_isolation(tmp_path, monkeypatch):
    app = _build_hardened_app(tmp_path, monkeypatch)
    headers_a = _auth_header("tok_a_1234567890")
    headers_b = _auth_header("tok_b_1234567890")

    with TestClient(app) as client:
        # CiteDesk pilot
        corpus_a = client.get("/v1/citedesk/pilot/corpus", headers=headers_a)
        assert corpus_a.status_code == 200
        assert corpus_a.json()["tenant_id"] == "tenant_a"

        assert (
            client.get(
                "/v1/citedesk/pilot/corpus",
                params={"tenant_id": "tenant_b"},
                headers=headers_a,
            ).status_code
            == 403
        )
        assert (
            client.post(
                "/v1/citedesk/pilot/policy/resolve",
                headers=headers_a,
                json={
                    "tenant_id": "tenant_b",
                    "topic": "refund_cap",
                    "as_of": "2026-05-15T12:00:00Z",
                },
            ).status_code
            == 403
        )
        ok_policy = client.post(
            "/v1/citedesk/pilot/policy/resolve",
            headers=headers_a,
            json={
                "tenant_id": "tenant_a",
                "topic": "refund_cap",
                "as_of": "2026-05-15T12:00:00Z",
            },
        )
        # Hosted policy resolution requires an exact, active operation grant.
        # Tenant authentication alone must not authorize a policy lookup.
        assert ok_policy.status_code == 403
        assert ok_policy.headers["Cache-Control"] == "no-store"

        # Closed-loop pipeline
        run_a = client.post(
            "/v1/platform/closed-loop/run",
            headers=headers_a,
            json={
                "tenant_id": "tenant_a",
                "charge_id": "ch_cl_a",
                "claim_id": "cl_cl_a",
                "ticket_id": "t_cl_a",
                "amount_cents": 4500,
                "as_of": "2026-05-15T12:00:00Z",
            },
        )
        assert run_a.status_code == 503
        assert run_a.headers["Cache-Control"] == "no-store"

        assert (
            client.post(
                "/v1/platform/closed-loop/run",
                headers=headers_a,
                json={
                    "tenant_id": "tenant_b",
                    "charge_id": "ch_cl_forged",
                    "claim_id": "cl_cl_forged",
                    "ticket_id": "t_cl_forged",
                    "amount_cents": 4500,
                    "as_of": "2026-05-15T12:00:00Z",
                },
            ).status_code
            == 403
        )
        assert (
            client.get(
                "/v1/platform/closed-loop/cycles",
                params={"tenant_id": "tenant_a"},
                headers=headers_b,
            ).status_code
            == 403
        )

        cycles_b = client.get(
            "/v1/platform/closed-loop/cycles",
            params={"tenant_id": "tenant_b"},
            headers=headers_b,
        )
        assert cycles_b.status_code == 503
        assert cycles_b.headers["Cache-Control"] == "no-store"

        cycles_a = client.get(
            "/v1/platform/closed-loop/cycles",
            params={"tenant_id": "tenant_a"},
            headers=headers_a,
        )
        assert cycles_a.status_code == 503
        assert cycles_a.headers["Cache-Control"] == "no-store"


def test_unauthenticated_dev_mode_backwards_compatible(tmp_path):
    reset_write_runtime()
    reset_gateway()
    set_orchestrator(ClosedLoopOrchestrator(db_path=tmp_path / "closed_loop_dev.sqlite3"))
    app = create_app(
        url="sqlite+aiosqlite:///" + (tmp_path / "dev.sqlite3").as_posix(),
    )
    with TestClient(app) as client:
        assert client.get("/v1/vaultops/writes/intents").status_code == 200
        assert client.get("/v1/tito/runs").status_code == 200
        assert client.get("/v1/citedesk/pilot/corpus").status_code == 200
        assert (
            client.get("/v1/platform/closed-loop/cycles", params={"tenant_id": "acme"}).status_code
            == 200
        )


@pytest.mark.parametrize("environment", ["staging", "production"])
def test_hosted_environment_requires_tenant_credentials(monkeypatch, environment):
    from apps.api.runtime_config import load_runtime_config

    monkeypatch.setenv("AGENT_ENV", environment)
    monkeypatch.delenv("AGENT_TENANT_KEYS", raising=False)
    with pytest.raises(ValueError, match="AGENT_TENANT_KEYS is required"):
        load_runtime_config()


@pytest.mark.parametrize(
    "access, message",
    [
        ({"tenant": "short"}, "at least 24 characters"),
        (
            {"tenant_a": "a-unique-long-tenant-secret-0001", "tenant_b": "a-unique-long-tenant-secret-0001"},
            "must be unique",
        ),
        ({}, "must define tenants"),
    ],
)
def test_hosted_environment_rejects_weak_or_reused_credentials(
    tmp_path, monkeypatch, access, message
):
    monkeypatch.setenv("AGENT_ENV", "production")
    monkeypatch.setenv("VAULTOPS_STUDY_REVIEWERS", "{}")
    with pytest.raises(ValueError, match=message):
        create_app(
            url="sqlite+aiosqlite:///" + (tmp_path / "invalid-keys.sqlite3").as_posix(),
            access=access,
        )


def test_simulated_refund_provider_is_disabled_in_production(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_ENV", "production")
    monkeypatch.setenv("VAULTOPS_STUDY_REVIEWERS", "{}")
    access = {
        "tenant_a": {
            "coordinator": "tenant-a-coordinator-token-unique-24chars"
        }
    }
    app = create_app(
        url="sqlite+aiosqlite:///" + (tmp_path / "production.sqlite3").as_posix(),
        access=access,
    )
    with TestClient(app) as client:
        response = client.post(
            "/v1/vaultops/writes/execute",
            headers=_auth_header(access["tenant_a"]["coordinator"]),
            json={
                "tenant_id": "tenant_a",
                "charge_id": "ch_simulation_guard",
                "claim_id": "claim_simulation_guard",
                "ticket_id": "ticket_simulation_guard",
                "amount_cents": 100,
            },
        )
        tito_response = client.post(
            "/v1/tito/turns",
            headers=_auth_header(access["tenant_a"]["coordinator"]),
            json={
                "run_id": "run_unverified_provider",
                "turn_index": 0,
                "policy_version": 1,
                "prompt_token_ids": [1],
                "output_token_ids": [2],
                "sampling_logprobs": [-0.1],
            },
        )
    assert response.status_code == 503
    assert "purpose-specific consent" in response.json()["detail"]
    assert tito_response.status_code == 503
    assert "purpose-specific consent" in tito_response.json()["detail"]
