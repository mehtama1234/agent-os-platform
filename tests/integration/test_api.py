import json
import hashlib
import math
import re
import asyncio
from functools import partial
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jsonschema
import pytest
import yaml
from fastapi.testclient import TestClient

from apps.api.main import create_app
from apps.api.citedesk_evidence import source_snapshot_digest
from packages.plane1_execution.security_proxy import SecurityProxy
from packages.plane1_execution.tool_dispatch import digest
from tests.support.training_consent import install_synthetic_training_grants

ROOT = Path(__file__).resolve().parents[2]
ALPHA = {"Authorization": "Bearer alpha-key"}
BETA = {"Authorization": "Bearer beta-key"}


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_POLICY", "mock")
    monkeypatch.setenv("AGENT_SANDBOX", "fixture")
    monkeypatch.setenv("AGENT_TRAINER", "offline")
    monkeypatch.setenv("PURPOSE_CONSENT_USE_RETENTION_DAYS", '{"alpha":365,"beta":365}')
    monkeypatch.setenv(
        "CITEDESK_ARTIFACT_KEY",
        "QUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUE=",
    )
    app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / "test.sqlite3").as_posix(),
        {"alpha": "alpha-key", "beta": "beta-key"},
    )
    with TestClient(app) as client:
        client.headers.update(ALPHA)
        install_synthetic_training_grants(client)
        yield client


def launch(api, product):
    r = api.post(
        "/v1/runs",
        json=dict(
            tenant_id="alpha",
            product=product,
            task="Test the fixture",
            clarify_first=True,
        ),
    )
    assert r.status_code == 201, r.text
    return "/v1/runs/" + r.json()["run_id"]


def register_test_source_family(
    client,
    tenant_id,
    family_id,
    *,
    product,
    source_ref,
    source_sha256,
    additional_source_bindings=None,
):
    additional_source_bindings = additional_source_bindings or {}
    members = [
        {
            "product": member_product,
            "record_id": f"{family_id}-{member_product}",
            "record_digest": "a" * 64,
            "record_version": "synthetic-test-v1",
            "source_ref": (
                additional_source_bindings.get(member_product, (source_ref, source_sha256))[0]
                if member_product == product or member_product in additional_source_bindings
                else None
            ),
            "source_sha256": (
                additional_source_bindings.get(member_product, (source_ref, source_sha256))[1]
                if member_product == product or member_product in additional_source_bindings
                else None
            ),
        }
        for member_product in ("forgeproof", "vaultops", "citedesk", "scottystudio")
    ]
    return client.portal.call(
        partial(
            client.app.state.source_family_registry.register,
            tenant_id,
            family_id,
            authority_ref="synthetic-test-owner-record",
            authority_sha256="b" * 64,
            registered_by="synthetic-test-owner",
            members=members,
        )
    )


def test_forgeproof_run_is_disabled_by_hosted_purpose_gate(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_ENV", "production")
    monkeypatch.setenv("AGENT_POLICY", "mock")
    monkeypatch.setenv("AGENT_SANDBOX", "fixture")
    monkeypatch.setenv("AGENT_TRAINER", "offline")
    token = "tenant-a-token-with-sufficient-length"
    app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / "production-forgeproof.sqlite3").as_posix(),
        {"tenant-a": token},
    )
    with TestClient(app) as client:
        response = client.post(
            "/v1/runs",
            headers={"Authorization": "Bearer " + token},
            json={"tenant_id": "tenant-a", "product": "forgeproof", "task": "verify patch"},
        )
    assert response.status_code == 503
    assert "consent grant" in response.json()["detail"]


@pytest.mark.parametrize("environment", ["staging", "production"])
def test_hosted_training_and_checkpoint_scoring_fail_closed_without_purpose_consent(
    tmp_path, monkeypatch, environment
):
    monkeypatch.setenv("AGENT_ENV", environment)
    token = "tenant-a-token-with-sufficient-length"
    app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / "production-consent.sqlite3").as_posix(),
        {"tenant-a": token},
    )
    with TestClient(app) as client:
        response = client.post(
            "/v1/rl/jobs",
            headers={"Authorization": "Bearer " + token},
            json={
                "tenant_id": "tenant-a",
                "base_model": "model-v1",
                "algorithm": "sft_masked",
                "source_run_ids": ["source-run"],
                "holdout_run_ids": ["holdout-run"],
            },
        )
    assert response.status_code == 503
    assert "purpose-specific consent" in response.json()["detail"]


@pytest.mark.parametrize("environment", ["staging", "production"])
@pytest.mark.parametrize(
    "method,path",
    [
        ("post", "/v1/vaultops/studies"),
        ("get", "/v1/vaultops/studies"),
        ("post", "/v1/vaultops/shadow/reconcile"),
        ("post", "/v1/vaultops/shadow/cases/test-case/decisions"),
        ("get", "/v1/vaultops/shadow/audit"),
        ("get", "/v1/vaultops/routing/evaluations/prior-evaluation"),
        ("get", "/v1/rl/jobs/prior-job"),
        ("get", "/v1/tito/runs"),
        ("post", "/v1/tito/completions"),
        ("post", "/v1/tito/turns/prepare"),
        ("post", "/v1/tito/turns"),
        ("post", "/v1/tito/ingest/prepare"),
        ("post", "/v1/tito/ingest"),
        ("post", "/v1/tito/contextual-learner/evaluate"),
        ("post", "/v1/skills/ablate"),
        ("post", "/v1/evals/score"),
        ("post", "/v1/platform/closed-loop/run"),
        ("get", "/v1/platform/closed-loop/cycles?tenant_id=tenant-a"),
        ("post", "/v1/flywheel/fast-loop/propose"),
        ("post", "/v1/flywheel/fast-loop/prune"),
        ("get", "/v1/flywheel/fast-loop/patches?tenant_id=tenant-a"),
        ("get", "/v1/vaultops/routing/state"),
        ("post", "/v1/vaultops/routing/predict"),
        ("get", "/v1/vaultops/writes/intents"),
        ("get", "/v1/vaultops/writes/intents/untrusted-intent"),
        ("post", "/v1/vaultops/writes/execute"),
        ("post", "/v1/vaultops/writes/intents/untrusted-intent/reconcile"),
        ("post", "/v1/vaultops/writes/chaos"),
        ("post", "/v1/vaultops/writes/reset"),
        ("get", "/v1/forgeproof/pilot/bundles?tenant_id=tenant-a"),
        ("post", "/v1/runs"),
        ("get", "/v1/runs/untrusted-run-id"),
        ("post", "/v1/proxy/execute"),
        ("post", "/v1/trajectories"),
        ("get", "/v1/trajectories/untrusted-trajectory-id"),
        ("post", "/v1/trajectory-splits"),
        ("get", "/v1/trajectory-splits/untrusted-split-id"),
        ("post", "/v1/citedesk/pilot/evidence"),
        ("get", "/v1/citedesk/pilot/evidence/{evidence_id}"),
    ],
)
def test_hosted_customer_data_purposes_fail_closed_without_scoped_consent(
    tmp_path, monkeypatch, environment, method, path
):
    monkeypatch.setenv("AGENT_ENV", environment)
    token = "tenant-a-token-with-sufficient-length"
    app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / "purpose-consent.sqlite3").as_posix(),
        {"tenant-a": token},
    )
    with TestClient(app) as client:
        unauthenticated = client.request(
            method.upper(), path, json={} if method == "post" else None
        )
        response = client.request(
            method.upper(),
            path,
            headers={"Authorization": "Bearer " + token},
            json={} if method == "post" else None,
        )
    assert unauthenticated.status_code == 401, (path, unauthenticated.text)
    assert unauthenticated.headers["Cache-Control"] == "no-store"
    assert response.status_code == 503, (path, response.text)
    assert response.headers["Cache-Control"] == "no-store"
    assert "consent grant" in response.json()["detail"]


def test_hosted_purpose_gates_are_documented_in_openapi_and_contract(tmp_path):
    import yaml

    root = Path(__file__).resolve().parents[2]
    contract = yaml.safe_load((root / "specs/contracts/openapi.yaml").read_bytes())
    app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / "openapi-purpose-consent.sqlite3").as_posix(),
        {"tenant-a": "tenant-a-token-with-sufficient-length"},
    )
    operations = [
        ("post", "/v1/rl/jobs"),
        ("get", "/v1/rl/jobs/{key}"),
        ("post", "/v1/vaultops/routing/evaluations"),
        ("get", "/v1/vaultops/routing/evaluations/{evaluation_id}"),
        ("post", "/v1/vaultops/routing/changes"),
        ("get", "/v1/vaultops/writes/intents"),
        ("get", "/v1/vaultops/writes/intents/{intent_id}"),
        ("post", "/v1/vaultops/writes/execute"),
        ("post", "/v1/vaultops/writes/intents/{intent_id}/reconcile"),
        ("post", "/v1/vaultops/writes/chaos"),
        ("post", "/v1/vaultops/writes/reset"),
        ("post", "/v1/vaultops/studies"),
        ("get", "/v1/vaultops/studies/{study_id}/results"),
        ("post", "/v1/vaultops/shadow/reconcile"),
        ("post", "/v1/vaultops/shadow/cases/{case_id}/decisions"),
        ("get", "/v1/vaultops/shadow/audit"),
        ("post", "/v1/evals/score"),
        ("post", "/v1/skills/ablate"),
        ("post", "/v1/tito/completions/prepare"),
        ("post", "/v1/tito/completions"),
        ("post", "/v1/tito/turns/prepare"),
        ("post", "/v1/tito/turns"),
        ("post", "/v1/tito/ingest/prepare"),
        ("post", "/v1/tito/ingest"),
        ("get", "/v1/tito/runs"),
        ("post", "/v1/tito/contextual-learner/evaluate"),
        ("post", "/v1/platform/closed-loop/run"),
        ("get", "/v1/platform/closed-loop/cycles"),
        ("post", "/v1/flywheel/fast-loop/propose"),
        ("post", "/v1/flywheel/fast-loop/prune"),
        ("get", "/v1/flywheel/fast-loop/patches"),
        ("get", "/v1/vaultops/routing/state"),
        ("get", "/v1/vaultops/routing/evaluations/{evaluation_id}"),
        ("post", "/v1/vaultops/routing/predict"),
        ("post", "/v1/vaultops/routing/changes"),
        ("get", "/v1/forgeproof/pilot/bundles"),
        ("post", "/v1/forgeproof/pilot/verify"),
        ("post", "/v1/runs"),
        ("get", "/v1/runs/{key}"),
        ("post", "/v1/runs/{key}/clarify"),
        ("post", "/v1/runs/{key}/approve"),
        ("get", "/v1/runs/{key}/stream"),
        ("post", "/v1/proxy/execute"),
        ("post", "/v1/trajectories"),
        ("get", "/v1/trajectories/{trajectory_id}"),
        ("get", "/v1/trajectories/{trajectory_id}/integrity"),
        ("post", "/v1/trajectories/{trajectory_id}/integrity/receipts"),
        ("get", "/v1/trajectories/{trajectory_id}/integrity/receipts/{receipt_id}"),
        ("post", "/v1/trajectory-splits"),
        ("get", "/v1/trajectory-splits/{split_id}"),
    ]
    live = app.openapi()["paths"]
    for method, path in operations:
        assert "503" in live[path][method]["responses"], (method, path, "live")
        assert "503" in contract["paths"][path][method]["responses"], (
            method,
            path,
            "contract",
        )
    corpus_path = "/v1/citedesk/pilot/corpus"
    for schema, label in ((live, "live"), (contract["paths"], "contract")):
        corpus_response = schema[corpus_path]["get"]["responses"]
        assert "503" not in corpus_response, label
        assert "Cache-Control" in corpus_response["200"].get("headers", {}), label
    query_path = "/v1/citedesk/pilot/query"
    prepare_path = "/v1/citedesk/pilot/query/prepare"
    exact_operations = (
        (query_path, "MultiHopQueryRequest"),
        ("/v1/citedesk/pilot/policy/resolve", "PolicyResolveRequest"),
        ("/v1/citedesk/pilot/verify", "VerifyGroundingRequest"),
    )
    preparation_operations = (
        (prepare_path, "CiteDeskQueryPrepareRequest"),
        ("/v1/citedesk/pilot/policy/resolve/prepare", "PolicyResolvePrepareRequest"),
        ("/v1/citedesk/pilot/verify/prepare", "VerifyGroundingPrepareRequest"),
        ("/v1/citedesk/pilot/evidence/prepare", "CiteDeskEvidencePrepareRequest"),
    )
    def without_titles(value):
        if isinstance(value, list):
            return [without_titles(item) for item in value]
        if isinstance(value, dict):
            return {
                key: without_titles(item)
                for key, item in value.items()
                if key != "title"
            }
        return value

    for schema, label in ((live, "live"), (contract["paths"], "contract")):
        for path, _schema_name in exact_operations:
            responses = schema[path]["post"]["responses"]
            assert "503" not in responses, (label, path)
            assert "403" in responses, (label, path)
            assert "Cache-Control" in responses["200"].get("headers", {}), (label, path)
        for path, _schema_name in preparation_operations:
            responses = schema[path]["post"]["responses"]
            assert "503" not in responses, (label, path)
            assert "Cache-Control" in responses["200"].get("headers", {}), (label, path)
    for path in (
        corpus_path,
        *(path for path, _ in exact_operations),
        *(path for path, _ in preparation_operations),
    ):
        assert without_titles(contract["paths"][path]) == without_titles(live[path])
    for _path, name in (*exact_operations, *preparation_operations):
        assert without_titles(contract["components"]["schemas"][name]) == without_titles(
            app.openapi()["components"]["schemas"][name]
        )


@pytest.mark.parametrize("environment", ["staging", "production"])
def test_hosted_data_route_gate_matrix_covers_every_registered_operation(
    tmp_path, monkeypatch, environment
):
    import re

    monkeypatch.setenv("AGENT_ENV", environment)
    token = "tenant-a-matrix-token-with-sufficient-length"
    app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / "route-matrix.sqlite3").as_posix(),
        {"tenant-a": token},
    )
    protected_prefixes = (
        "/v1/vaultops/studies",
        "/v1/vaultops/shadow",
        "/v1/vaultops/routing",
        "/v1/vaultops/writes",
        "/v1/trajectories",
        "/v1/trajectory-splits",
        "/v1/runs",
        "/v1/rl/jobs",
        "/v1/rl/tito-training-sources",
        "/v1/tito",
        "/v1/platform/closed-loop",
        "/v1/flywheel/fast-loop",
        "/v1/forgeproof/pilot",
        "/v1/citedesk/pilot",
        "/v1/governance/decision-replay",
    )
    protected_exact = {
        ("post", "/v1/proxy/execute"),
        ("post", "/v1/skills/ablate"),
        ("post", "/v1/evals/score"),
    }
    explicitly_unheld = {
        ("get", "/v1/session"),
        ("post", "/v1/session"),
        ("get", "/v1/platform/slo"),
        ("get", "/v1/consents/grants"),
        ("post", "/v1/consents/grants"),
        ("get", "/v1/consents/grants/{grant_id}"),
        ("get", "/v1/consents/grants/{grant_id}/cleanup-attempts"),
        ("post", "/v1/consents/grants/{grant_id}/withdraw"),
        ("post", "/v1/source-families/{source_family_id}"),
        ("get", "/v1/source-families/{source_family_id}"),
        ("get", "/v1/source-families/{source_family_id}/cleanup-attempts"),
        ("post", "/v1/source-families/{source_family_id}/authorization"),
        ("post", "/v1/source-families/{source_family_id}/withdraw"),
        ("post", "/v1/operator/provider-deletion-evidence"),
        ("get", "/v1/operator/provider-deletion-evidence/{submission_id}"),
        ("post", "/v1/operator/provider-deletion-evidence/{submission_id}/review"),
        ("get", "/v1/rl/kill-switch"),
        ("put", "/v1/rl/kill-switch"),
        ("get", "/v1/vaultops/writes/kill-switch"),
        ("put", "/v1/vaultops/writes/kill-switch"),
        ("delete", "/v1/citedesk/pilot/evidence/{evidence_id}"),
        ("post", "/v1/citedesk/pilot/evidence/retention/purge"),
        ("get", "/v1/citedesk/pilot/corpus"),
        ("post", "/v1/citedesk/pilot/query"),
        ("post", "/v1/citedesk/pilot/query/prepare"),
        ("post", "/v1/citedesk/pilot/policy/resolve"),
        ("post", "/v1/citedesk/pilot/policy/resolve/prepare"),
        ("post", "/v1/citedesk/pilot/verify"),
        ("post", "/v1/citedesk/pilot/verify/prepare"),
        ("post", "/v1/citedesk/pilot/evidence/prepare"),
    }
    contract = yaml.safe_load((ROOT / "specs/contracts/openapi.yaml").read_bytes())
    operations = []
    classified = set()
    for path, path_item in app.openapi()["paths"].items():
        for method, operation in path_item.items():
            if method not in {"get", "post", "put", "patch", "delete"}:
                continue
            key = (method, path)
            if key in explicitly_unheld:
                classified.add(key)
                continue
            under_prefix = any(
                path == prefix or path.startswith(prefix + "/")
                for prefix in protected_prefixes
            )
            is_protected = under_prefix or key in protected_exact
            if not is_protected:
                pytest.fail(f"Unclassified hosted API operation: {method.upper()} {path}")
            if path.startswith("/v1/vaultops/writes/kill-switch"):
                pytest.fail(f"Safety control is missing from explicitly_unheld: {method.upper()} {path}")
            if method == "post" and path == "/v1/trajectories/{trajectory_id}/revoke":
                classified.add(key)
                continue
            if method == "post" and path == "/v1/rl/jobs/{key}/interrupt":
                classified.add(key)
                continue

            assert "503" in operation.get("responses", {}), (method, path, "live")
            assert "503" in contract["paths"][path][method]["responses"], (
                method,
                path,
                "contract",
            )
            concrete_path = re.sub(r"\{[^}]+\}", "matrix-id", path)
            operations.append((method, concrete_path, path))
            classified.add(key)

    assert classified == {
        (method, path)
        for path, path_item in app.openapi()["paths"].items()
        for method in path_item
        if method in {"get", "post", "put", "patch", "delete"}
    }
    assert operations
    with TestClient(app) as client:
        for method, path, template in operations:
            response = client.request(
                method.upper(),
                path,
                headers={"Authorization": "Bearer " + token},
                json={} if method != "get" else None,
            )
            assert response.status_code == 503, (template, method, response.text)
            assert response.headers["Cache-Control"] == "no-store", (template, method)


def test_hosted_source_revocation_remains_available_during_data_hold(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("AGENT_ENV", "staging")
    token = "tenant-a-token-with-sufficient-length"
    app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / "revocation-control.sqlite3").as_posix(),
        {"tenant-a": token},
    )
    with TestClient(app) as client:
        response = client.post(
            "/v1/trajectories/missing-source/revoke",
            headers={"Authorization": "Bearer " + token},
            json={"reason": "Source grant withdrawn"},
        )
    assert response.status_code == 404


@pytest.mark.parametrize("environment", ["staging", "production"])
def test_hosted_citedesk_corpus_serves_only_checked_in_synthetic_fixture(
    tmp_path, monkeypatch, environment
):
    monkeypatch.setenv("AGENT_ENV", environment)
    token = "tenant-a-synthetic-corpus-token-with-sufficient-length"
    app = create_app(
        "sqlite+aiosqlite:///"
        + (tmp_path / f"synthetic-corpus-{environment}.sqlite3").as_posix(),
        {"tenant-a": token},
    )
    with TestClient(app) as client:
        response = client.get(
            "/v1/citedesk/pilot/corpus?tenant_id=tenant-a",
            headers={"Authorization": "Bearer " + token},
        )
        cross_tenant = client.get(
            "/v1/citedesk/pilot/corpus?tenant_id=tenant-b",
            headers={"Authorization": "Bearer " + token},
        )
    assert response.status_code == 200, response.text
    assert response.headers["Cache-Control"] == "no-store"
    assert response.json()["tenant_id"] == "tenant-a"
    assert {doc["doc_id"] for doc in response.json()["documents"]} >= {
        "10k_main_note4",
        "exhibit_21_4_helios",
        "refund_policy_v1",
        "refund_policy_v2",
    }
    assert cross_tenant.status_code == 403


@pytest.mark.parametrize("environment", ["staging", "production"])
def test_hosted_vaultops_kill_switch_remains_available_during_data_hold(
    tmp_path, monkeypatch, environment
):
    monkeypatch.setenv("AGENT_ENV", environment)
    token = "tenant-a-operator-token-with-sufficient-length"
    app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / "writes-kill-switch.sqlite3").as_posix(),
        {"tenant-a": {"Owner": token}},
    )
    with TestClient(app) as client:
        headers = {"Authorization": "Bearer " + token}
        unauthenticated = client.get("/v1/vaultops/writes/kill-switch")
        enabled = client.get("/v1/vaultops/writes/kill-switch", headers=headers)
        disabled = client.put(
            "/v1/vaultops/writes/kill-switch",
            headers=headers,
            json={"disabled": True, "reason": "Hosted purpose hold"},
        )
    assert unauthenticated.status_code == 401
    assert enabled.status_code == 200, enabled.text
    assert disabled.status_code == 200, disabled.text
    assert disabled.json()["disabled"] is True


def test_training_holdout_uses_frozen_verified_actions(api, monkeypatch):
    paths = []
    for product in ("citedesk", "scottystudio", "citedesk"):
        path = launch(api, product)
        assert api.post(
            path + "/clarify", json={"answers": {"scope": "fixture"}}
        ).is_success
        paths.append(path)
    training, heldout, sibling = [p.rsplit("/", 1)[1] for p in paths]
    body = dict(
        tenant_id="alpha",
        base_model="mock-policy-v1",
        algorithm="sft_masked",
        source_run_ids=[training],
        holdout_run_ids=[heldout, heldout],
    )
    for overlap in (training, sibling):
        assert (
            api.post(
                "/v1/rl/jobs", json=body | {"holdout_run_ids": [overlap]}
            ).status_code
            == 422
        )


    foreign = body | {"tenant_id": "beta", "source_run_ids": []}
    assert api.post("/v1/rl/jobs", headers=BETA, json=foreign).status_code == 404
    pending = api.post("/v1/rl/jobs", json=body | {"algorithm": "sync_grpo"}).json()
    assert pending["holdout"]["status"] == "awaiting_checkpoint"
    result = api.post("/v1/rl/jobs", json=body)
    assert result.status_code == 201, result.text
    job = result.json()
    report = job["holdout"]
    contract = yaml.safe_load((ROOT / "specs/contracts/openapi.yaml").read_bytes())
    jsonschema.validate(
        job,
        {
            "$ref": "#/components/schemas/TrainingResult",
            "components": contract["components"],
        },
    )
    assert api.get("/v1/rl/jobs/" + job["job_id"]).json() == job
    assert report["status"] == "scored"
    assert [item["run_id"] for item in job["source_manifest"]] == [training]
    assert (
        report["suite_sha256"]
        == digest(report["manifest"])
        == pending["holdout"]["suite_sha256"]
    )
    (entry,) = report["manifest"]
    assert entry["run_id"] == heldout
    assert entry["proof_sha256"] == digest(api.get(paths[1]).json()["proof"])
    events = [
        json.loads(line[6:])
        for line in api.get(paths[1] + "/stream").text.splitlines()
        if line.startswith("data: ")
    ]
    turns = [
        event["payload"]["turn"]
        for event in events
        if event["type"] == "turn_completed"
    ]
    assert entry["turns_sha256"] == digest(turns)
    ids = [
        token
        for turn in turns
        for token, mask in zip(
            turn["output_token_ids"], turn["action_loss_mask"], strict=True
        )
        if mask
    ]
    weights = job["checkpoint"]["logits"]
    expected = math.log(sum(math.exp(w) for w in weights)) - sum(
        weights[i] for i in ids
    ) / len(ids)
    assert entry["action_tokens"] == report["action_tokens"] == len(ids)
    assert report["capture_base_checkpoint"] == body["base_model"]
    assert report["baseline_checkpoint"] == digest({"step": 0, "logits": [0.0] * 256})
    assert report["candidate_checkpoint"] == job["checkpoint"]["checkpoint_id"]
    assert report["baseline_nll"] == pytest.approx(math.log(256))
    assert report["candidate_nll"] == pytest.approx(expected)
    assert report["candidate_minus_baseline_nll"] == pytest.approx(
        expected - math.log(256)
    )

    async def unavailable(*args):
        raise TimeoutError("sampler unavailable")

    from packages.plane3_flywheel.async_grpo_trainer import OfflineLearner

    monkeypatch.setattr(OfflineLearner, "reference_scorers", unavailable)
    failure = api.post("/v1/rl/jobs", json=body).json()
    assert failure["checkpoint"] == job["checkpoint"]
    assert failure["holdout"]["status"] == "scoring_failed"
    assert "candidate_nll" not in failure["holdout"]


def test_learning_kill_switch_is_audited_tenant_scoped_and_blocks_training(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_ENV", "test")
    monkeypatch.setenv("VAULTOPS_RELEASE_OPERATORS", '{"alpha":["Manager"]}')
    database = "sqlite+aiosqlite:///" + (tmp_path / "learning-stop.sqlite3").as_posix()
    access = {
        "alpha": {
            "Operator": "alpha-operator-key-with-unique-0001",
            "Manager": "alpha-manager-key-with-unique-0002",
        },
        "beta": {"Operator": "beta-operator-key-with-unique-0003"},
    }
    with TestClient(create_app(database, access)) as client:
        client.headers.update({"Authorization": "Bearer " + access["alpha"]["Operator"]})
        stopped = client.put(
            "/v1/rl/kill-switch",
            json={"disabled": True, "reason": "Learning consent review"},
        )
        assert stopped.status_code == 200
        assert stopped.json()["events"][0]["actor"] == "Operator"
        blocked = client.post(
            "/v1/rl/jobs",
            json={"tenant_id": "alpha", "base_model": "m1", "algorithm": "sft_masked"},
        )
        assert blocked.status_code == 423
        denied = client.put(
            "/v1/rl/kill-switch",
            json={"disabled": False, "reason": "Not authorized"},
        )
        assert denied.status_code == 403
        client.headers.update({"Authorization": "Bearer " + access["beta"]["Operator"]})
        assert client.get("/v1/rl/kill-switch").json()["events"] == []

    with TestClient(create_app(database, access)) as client:
        client.headers.update({"Authorization": "Bearer " + access["alpha"]["Manager"]})
        enabled = client.put(
            "/v1/rl/kill-switch",
            json={"disabled": False, "reason": "Consent review complete"},
        )
        assert enabled.status_code == 200
        assert enabled.json()["disabled"] is False
        assert len(enabled.json()["events"]) == 2


def test_slo_endpoint_applies_configured_thresholds_only_to_their_tenant(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_ENV", "test")
    monkeypatch.setenv(
        "PILOT_SLO_THRESHOLDS", '{"alpha":{"max_metric_age_minutes":1}}'
    )
    app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / "slo-thresholds.sqlite3").as_posix(),
        {"alpha": "alpha-key", "beta": "beta-key"},
    )
    with TestClient(app) as client:
        first = client.get("/v1/platform/slo", headers=ALPHA).json()
        assert first["alert_evaluation"]["state"] == "firing"
        assert first["alert_delivery"] == {
            "configured": False,
            "state": "unknown",
            "pending_events": 0,
            "last_delivery": "none",
            "last_error_code": None,
        }
        second = client.get("/v1/platform/slo", headers=ALPHA).json()
        assert second["alert_evaluation"]["state"] == "ok"
        beta = client.get("/v1/platform/slo", headers=BETA).json()
        assert beta["alert_evaluation"] == {
            "state": "unconfigured",
            "violations": [],
        }


def test_published_openapi_covers_public_operations(api):
    contract = yaml.safe_load((ROOT / "specs/contracts/openapi.yaml").read_bytes())
    generated = api.get("/openapi.json").json()

    def operations(spec):
        return {
            (re.sub(r"\{[^}]+\}", "{}", path), method)
            for path, methods in spec["paths"].items()
            for method in methods
        }

    assert operations(contract) == operations(generated)
    for schema_name in (
        "CiteDeskEvidencePrepareRequest",
        "CiteDeskEvidenceRequest",
        "ProviderDeletionEvidenceReviewInput",
    ):
        assert contract["components"]["schemas"][schema_name] == generated["components"]["schemas"][schema_name]
    assert (
        contract["components"]["schemas"]["VerifyPatchRequest"]
        == generated["components"]["schemas"]["VerifyPatchRequest"]
    )
    assert contract["components"]["schemas"]["CompletionRequest"]["properties"][
        "prompt_token_ids"
    ]["maxItems"] == generated["components"]["schemas"]["CompletionRequest"][
        "properties"
    ]["prompt_token_ids"]["maxItems"] == 131072


def test_citedesk_supplied_documents_require_exact_evaluation_grant(api):
    from uuid import uuid4

    docs = [{
        "doc_id": "policy-v1",
        "text": "Refund cap is $25 for late delivery.",
        "topic": "refund_cap",
        "effective_from": "2026-01-01T00:00:00Z",
        "effective_until": "2027-01-01T00:00:00Z",
    }]
    source_ref = "citedesk-exact-grant-test"
    query_prepared = api.post("/v1/citedesk/pilot/query/prepare", json={
        "source_ref": source_ref,
        "question": "What is the refund cap?",
        "documents": docs,
    })
    assert query_prepared.status_code == 200, query_prepared.text
    query_digest = query_prepared.json()["source_sha256"]
    query_grant_id = uuid4().hex
    policy_grant_id = uuid4().hex
    verify_grant_id = uuid4().hex
    claims = [{
        "claim": "Refund cap is $25.",
        "citations": [{
            "doc_id": "policy-v1",
            "sha256": hashlib.sha256(docs[0]["text"].encode()).hexdigest(),
            "span": docs[0]["text"],
        }],
    }]
    query = {
        "documents": docs,
        "source_ref": source_ref,
        "evaluation_grant_id": query_grant_id,
        "question": "What is the refund cap?",
    }
    policy_scope = {"topic": "refund_cap", "as_of": "2026-06-01T00:00:00Z"}
    policy_prepared = api.post(
        "/v1/citedesk/pilot/policy/resolve/prepare",
        json={"source_ref": source_ref, **policy_scope, "documents": docs},
    )
    assert policy_prepared.status_code == 200, policy_prepared.text
    policy_digest = policy_prepared.json()["source_sha256"]
    policy = {
        "documents": docs, "source_ref": source_ref,
        "evaluation_grant_id": policy_grant_id, **policy_scope,
    }
    verify_prepared = api.post(
        "/v1/citedesk/pilot/verify/prepare",
        json={"source_ref": source_ref, "claims": claims, "documents": docs},
    )
    assert verify_prepared.status_code == 200, verify_prepared.text
    verify_digest = verify_prepared.json()["source_sha256"]
    verify = {
        "documents": docs, "source_ref": source_ref,
        "evaluation_grant_id": verify_grant_id, "claims": claims,
    }
    requests = (
        ("/v1/citedesk/pilot/query", query),
        ("/v1/citedesk/pilot/policy/resolve", policy),
        ("/v1/citedesk/pilot/verify", verify),
    )
    for path, payload in requests:
        without_grant = {key: value for key, value in payload.items() if key != "evaluation_grant_id"}
        assert api.post(path, json=without_grant).status_code == 403

    for active_grant_id, active_digest in (
        (query_grant_id, query_digest),
        (policy_grant_id, policy_digest),
        (verify_grant_id, verify_digest),
    ):
        api.app.state.purpose_consents.create("alpha", "synthetic-operator", {
            "grant_id": active_grant_id,
            "purpose": "evaluation",
            "source_ref": source_ref,
            "source_sha256": active_digest,
            "agreement_ref": "synthetic-only",
            "expires_at": datetime.now(timezone.utc) + timedelta(days=30),
        })
    for path, payload in requests:
        authorized = api.post(path, json=payload)
        assert authorized.status_code == 200, authorized.text
        assert authorized.headers["cache-control"] == "no-store"
        expected_digests = {
            "/v1/citedesk/pilot/query": query_digest,
            "/v1/citedesk/pilot/policy/resolve": policy_digest,
            "/v1/citedesk/pilot/verify": verify_digest,
        }
        assert authorized.json()["source_sha256"] == expected_digests[path]
        assert authorized.json()["purpose"] == "evaluation"

    uses = api.app.state.purpose_consents.list_uses("alpha", query_grant_id)
    assert len(uses) == 1
    assert uses[0]["operation"] == "citedesk.query"
    assert uses[0]["snapshot_sha256"] == query_digest
    assert "What is the refund cap?" not in str(uses[0])
    assert "Refund cap is $25" not in str(uses[0])
    policy_uses = api.app.state.purpose_consents.list_uses("alpha", policy_grant_id)
    assert len(policy_uses) == 1
    assert policy_uses[0]["operation"] == "citedesk.policy.resolve"
    verify_uses = api.app.state.purpose_consents.list_uses("alpha", verify_grant_id)
    assert len(verify_uses) == 1
    assert verify_uses[0]["operation"] == "citedesk.verify"
    assert api.post(
        "/v1/citedesk/pilot/policy/resolve",
        json={**policy, "as_of": "2026-07-01T00:00:00Z"},
    ).status_code == 403
    assert api.post(
        "/v1/citedesk/pilot/verify",
        json={**verify, "claims": [*claims, {"claim": "Unbound claim."}]},
    ).status_code == 403
    configured_days = api.app.state.purpose_consents.retention_days.pop("alpha")
    assert api.post("/v1/citedesk/pilot/query", json=query).status_code == 403
    api.app.state.purpose_consents.retention_days["alpha"] = configured_days
    assert len(api.app.state.purpose_consents.list_uses("alpha", query_grant_id)) == 1

    changed = {**query, "documents": [{"doc_id": "policy-v1", "text": "Changed source."}]}
    assert api.post("/v1/citedesk/pilot/query", json=changed).status_code == 403
    api.app.state.purpose_consents.withdraw(
        "alpha", "synthetic-operator", query_grant_id, "synthetic test withdrawal"
    )
    assert api.post("/v1/citedesk/pilot/query", json=query).status_code == 403
    assert len(api.app.state.purpose_consents.list_uses("alpha", query_grant_id)) == 1


def test_hosted_citedesk_query_requires_live_exact_snapshot_grant(tmp_path, monkeypatch):
    from datetime import datetime, timedelta, timezone
    from uuid import uuid4

    monkeypatch.setenv("AGENT_ENV", "staging")
    monkeypatch.setenv("PURPOSE_CONSENT_USE_RETENTION_DAYS", '{"tenant-a":365}')
    monkeypatch.setenv("AGENT_PURPOSE_GRANTORS", '{"tenant-a":["Grantor"]}')
    token = "tenant-a-query-token-with-sufficient-length"
    app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / "hosted-query-grants.sqlite3").as_posix(),
        {"tenant-a": {"Grantor": token}},
    )
    headers = {"Authorization": "Bearer " + token}
    documents = [{
        "doc_id": "policy-v1",
        "text": "Refund cap is $25 for late delivery.",
        "topic": "refund_cap",
        "effective_from": "2026-01-01T00:00:00Z",
        "effective_until": "2027-01-01T00:00:00Z",
    }]
    source_ref = "synthetic-hosted-query-v1"
    question = "What refund cap does the synthetic policy state?"
    with TestClient(app) as client:
        register_test_source_family(
            client,
            "tenant-a",
            source_ref,
            product="citedesk",
            source_ref=source_ref,
            source_sha256=source_snapshot_digest(documents),
        )
        corpus = client.get("/v1/citedesk/pilot/corpus", headers=headers)
        assert corpus.status_code == 200
        default_demo = client.post(
            "/v1/citedesk/pilot/query",
            headers=headers,
            json={"question": corpus.json()["default_question"]},
        )
        assert default_demo.status_code == 200, default_demo.text
        assert default_demo.headers["cache-control"] == "no-store"
        ungranted_custom = client.post(
            "/v1/citedesk/pilot/query",
            headers=headers,
            json={"question": question, "documents": documents},
        )
        assert ungranted_custom.status_code == 403
        assert ungranted_custom.headers["cache-control"] == "no-store"
        prepared = client.post(
            "/v1/citedesk/pilot/query/prepare",
            headers=headers,
            json={"source_ref": source_ref, "source_family_id": source_ref, "question": question, "documents": documents},
        )
        assert prepared.status_code == 200, prepared.text
        assert prepared.headers["cache-control"] == "no-store"
        assert prepared.json()["purpose_grants_required"] == ["evaluation"]
        grant_id = uuid4().hex
        app.state.purpose_consents.create("tenant-a", "Grantor", {
            "grant_id": grant_id,
            "purpose": "evaluation",
            "source_ref": source_ref,
            "source_sha256": prepared.json()["source_sha256"],
            "agreement_ref": "synthetic-only",
            "expires_at": datetime.now(timezone.utc) + timedelta(days=1),
        })
        authorized_payload = {
            "source_ref": source_ref,
            "source_family_id": source_ref,
            "evaluation_grant_id": grant_id,
            "question": question,
            "documents": documents,
        }
        wrong_purpose_id = uuid4().hex
        app.state.purpose_consents.create("tenant-a", "Grantor", {
            "grant_id": wrong_purpose_id,
            "purpose": "training",
            "source_ref": source_ref,
            "source_sha256": prepared.json()["source_sha256"],
            "agreement_ref": "synthetic-only",
            "expires_at": datetime.now(timezone.utc) + timedelta(days=1),
        })
        wrong_purpose = client.post(
            "/v1/citedesk/pilot/query",
            headers=headers,
            json=authorized_payload | {"evaluation_grant_id": wrong_purpose_id},
        )
        assert wrong_purpose.status_code == 403
        assert wrong_purpose.headers["cache-control"] == "no-store"
        wrong_source_ref = client.post(
            "/v1/citedesk/pilot/query",
            headers=headers,
            json=authorized_payload | {"source_ref": source_ref + "-other"},
        )
        assert wrong_source_ref.status_code == 403
        assert wrong_source_ref.headers["cache-control"] == "no-store"
        wrong_tenant = client.post(
            "/v1/citedesk/pilot/query",
            headers=headers,
            json=authorized_payload | {"tenant_id": "tenant-b"},
        )
        assert wrong_tenant.status_code == 403
        authorized = client.post(
            "/v1/citedesk/pilot/query", headers=headers, json=authorized_payload
        )
        assert authorized.status_code == 200, authorized.text
        assert authorized.headers["cache-control"] == "no-store"
        assert authorized.json()["source_ref"] == source_ref
        assert authorized.json()["source_sha256"] == prepared.json()["source_sha256"]
        assert authorized.json()["purpose"] == "evaluation"
        changed_question = client.post(
            "/v1/citedesk/pilot/query",
            headers=headers,
            json=authorized_payload | {"question": question + " changed"},
        )
        assert changed_question.status_code == 403
        assert changed_question.headers["cache-control"] == "no-store"
        changed_hop_bound = client.post(
            "/v1/citedesk/pilot/query",
            headers=headers,
            json=authorized_payload | {"max_hops": 3},
        )
        assert changed_hop_bound.status_code == 403
        assert changed_hop_bound.headers["cache-control"] == "no-store"
        withdrawn = client.post(
            f"/v1/consents/grants/{grant_id}/withdraw",
            headers=headers,
            json={"reason": "Synthetic query grant withdrawal"},
        )
        assert withdrawn.status_code == 200, withdrawn.text
        after_withdrawal = client.post(
            "/v1/citedesk/pilot/query", headers=headers, json=authorized_payload
        )
        assert after_withdrawal.status_code == 403
        assert after_withdrawal.headers["cache-control"] == "no-store"


@pytest.mark.parametrize("environment", ["staging", "production"])
def test_hosted_citedesk_policy_and_verify_bind_full_operation(tmp_path, monkeypatch, environment):
    from uuid import uuid4

    monkeypatch.setenv("AGENT_ENV", environment)
    monkeypatch.setenv("AGENT_PURPOSE_GRANTORS", '{"tenant-a":["Grantor"]}')
    monkeypatch.setenv("PURPOSE_CONSENT_USE_RETENTION_DAYS", '{"tenant-a":365}')
    token = "tenant-a-evaluation-token-with-sufficient-length"
    app = create_app(
        "sqlite+aiosqlite:///"
        + (tmp_path / f"citedesk-exact-operations-{environment}.sqlite3").as_posix(),
        {"tenant-a": {"Grantor": token}},
    )
    headers = {"Authorization": "Bearer " + token}
    source_ref = "synthetic-policy-verify-v1"
    documents = [{
        "doc_id": "grant-policy-v1",
        "text": "Synthetic policy sets a $25 cap for late delivery.",
        "topic": "refund_cap",
        "effective_from": "2026-01-01T00:00:00Z",
        "effective_until": "2027-01-01T00:00:00Z",
    }]
    claims = [{
        "claim": "The synthetic refund cap is $25.",
        "citations": [{
            "doc_id": "grant-policy-v1",
            "sha256": hashlib.sha256(documents[0]["text"].encode()).hexdigest(),
            "span": documents[0]["text"],
        }],
    }]
    policy_scope = {
        "topic": "refund_cap",
        "as_of": "2026-06-01T00:00:00Z",
        "case_id": "synthetic-case-42",
    }
    with TestClient(app) as client:
        register_test_source_family(
            client,
            "tenant-a",
            source_ref,
            product="citedesk",
            source_ref=source_ref,
            source_sha256=source_snapshot_digest(documents),
        )
        policy_prepare_body = {
            "source_ref": source_ref, "source_family_id": source_ref, "documents": documents, **policy_scope,
        }
        verify_prepare_body = {
            "source_ref": source_ref, "source_family_id": source_ref, "documents": documents, "claims": claims,
        }
        policy_prepared = client.post(
            "/v1/citedesk/pilot/policy/resolve/prepare",
            headers=headers,
            json=policy_prepare_body,
        )
        verify_prepared = client.post(
            "/v1/citedesk/pilot/verify/prepare",
            headers=headers,
            json=verify_prepare_body,
        )
        assert policy_prepared.status_code == verify_prepared.status_code == 200
        assert policy_prepared.headers["cache-control"] == "no-store"
        assert verify_prepared.headers["cache-control"] == "no-store"
        assert policy_prepared.json()["purpose_grants_required"] == ["evaluation"]
        assert verify_prepared.json()["purpose_grants_required"] == ["evaluation"]

        policy_grant_id = uuid4().hex
        verify_grant_id = uuid4().hex
        for grant_id, digest in (
            (policy_grant_id, policy_prepared.json()["source_sha256"]),
            (verify_grant_id, verify_prepared.json()["source_sha256"]),
        ):
            created = client.post(
                "/v1/consents/grants",
                headers=headers,
                json={
                    "grant_id": grant_id,
                    "purpose": "evaluation",
                    "source_ref": source_ref,
                    "source_sha256": digest,
                    "agreement_ref": "synthetic-only",
                    "expires_at": (datetime.now(timezone.utc) + timedelta(days=10)).isoformat(),
                },
            )
            assert created.status_code == 201, created.text

        policy_payload = {
            "source_ref": source_ref,
            "source_family_id": source_ref,
            "evaluation_grant_id": policy_grant_id,
            "documents": documents,
            **policy_scope,
        }
        verify_payload = {
            "source_ref": source_ref,
            "source_family_id": source_ref,
            "evaluation_grant_id": verify_grant_id,
            "documents": documents,
            "claims": claims,
        }
        for route, payload, operation, grant_id, digest in (
            ("/v1/citedesk/pilot/policy/resolve", policy_payload,
             "citedesk.policy.resolve", policy_grant_id,
             policy_prepared.json()["source_sha256"]),
            ("/v1/citedesk/pilot/verify", verify_payload,
             "citedesk.verify", verify_grant_id,
             verify_prepared.json()["source_sha256"]),
        ):
            denied = client.post(route, headers=headers, json={
                key: value for key, value in payload.items()
                if key != "evaluation_grant_id"
            })
            assert denied.status_code == 403
            assert denied.headers["cache-control"] == "no-store"
            allowed = client.post(route, headers=headers, json=payload)
            assert allowed.status_code == 200, allowed.text
            assert allowed.headers["cache-control"] == "no-store"
            assert allowed.json()["source_sha256"] == digest
            uses = app.state.purpose_consents.list_uses("tenant-a", grant_id)
            assert len(uses) == 1
            assert uses[0]["operation"] == operation
            assert uses[0]["snapshot_sha256"] == digest
            assert claims[0]["claim"] not in str(uses[0])

        changed_policy = client.post(
            "/v1/citedesk/pilot/policy/resolve",
            headers=headers,
            json={**policy_payload, "as_of": "2026-07-01T00:00:00Z"},
        )
        changed_claims = client.post(
            "/v1/citedesk/pilot/verify",
            headers=headers,
            json={**verify_payload, "claims": [*claims, {"claim": "Changed claim."}]},
        )
        assert changed_policy.status_code == changed_claims.status_code == 403
        for grant_id in (policy_grant_id, verify_grant_id):
            assert len(app.state.purpose_consents.list_uses("tenant-a", grant_id)) == 1
        withdrawn = client.post(
            f"/v1/consents/grants/{policy_grant_id}/withdraw",
            headers=headers,
            json={"reason": "synthetic exact-operation test withdrawal"},
        )
        assert withdrawn.status_code == 200
        assert client.post(
            "/v1/citedesk/pilot/policy/resolve",
            headers=headers,
            json=policy_payload,
        ).status_code == 403


def test_supplied_evaluation_and_ablation_data_require_exact_grant(api):
    from uuid import uuid4

    source_ref = "evaluation-suite-synthetic-v1"
    grant_id = uuid4().hex
    score_payload = {
        "families": ["billing", "support", "execution_failure"],
        "terminal_family": "execution_failure",
        "ground_truth": [["billing"], ["support"], ["execution_failure"]],
        "predictions": [["billing"], ["support"], ["execution_failure"]],
    }
    score_body = {
        **score_payload,
        "source_ref": source_ref,
        "evaluation_grant_id": grant_id,
    }
    digest_payload = digest(score_payload)
    missing = api.post("/v1/evals/score", json=score_payload)
    assert missing.status_code == 403
    api.app.state.purpose_consents.create("alpha", "synthetic-operator", {
        "grant_id": grant_id,
        "purpose": "evaluation",
        "source_ref": source_ref,
        "source_sha256": digest_payload,
        "agreement_ref": "synthetic-only",
        "expires_at": datetime.now(timezone.utc) + timedelta(days=30),
    })
    scored = api.post("/v1/evals/score", json=score_body)
    assert scored.status_code == 200, scored.text
    assert scored.headers["cache-control"] == "no-store"
    assert scored.json()["source_sha256"] == digest_payload
    assert scored.json()["purpose"] == "evaluation"
    changed = {**score_body, "predictions": [["support"], ["support"], ["execution_failure"]]}
    assert api.post("/v1/evals/score", json=changed).status_code == 403
    wrong_purpose_id = uuid4().hex
    api.app.state.purpose_consents.create("alpha", "synthetic-operator", {
        "grant_id": wrong_purpose_id,
        "purpose": "retention",
        "source_ref": source_ref,
        "source_sha256": digest_payload,
        "agreement_ref": "synthetic-only",
        "expires_at": datetime.now(timezone.utc) + timedelta(days=30),
    })
    wrong_purpose = {**score_payload, "source_ref": source_ref,
                     "evaluation_grant_id": wrong_purpose_id}
    assert api.post("/v1/evals/score", json=wrong_purpose).status_code == 403
    cross_tenant_id = uuid4().hex
    api.app.state.purpose_consents.create("beta", "synthetic-operator", {
        "grant_id": cross_tenant_id,
        "purpose": "evaluation",
        "source_ref": source_ref,
        "source_sha256": digest_payload,
        "agreement_ref": "synthetic-only",
        "expires_at": datetime.now(timezone.utc) + timedelta(days=30),
    })
    cross_tenant = {**score_payload, "source_ref": source_ref,
                    "evaluation_grant_id": cross_tenant_id}
    assert api.post("/v1/evals/score", json=cross_tenant).status_code == 403

    ablation_payload = {
        **score_payload,
        "candidate": score_payload["predictions"],
        "skill_slug": "scoped-review",
    }
    missing_ablation = api.post("/v1/skills/ablate", json=ablation_payload)
    assert missing_ablation.status_code == 403
    ablation_grant_id = uuid4().hex
    ablation_digest = digest(ablation_payload)
    api.app.state.purpose_consents.create("alpha", "synthetic-operator", {
        "grant_id": ablation_grant_id,
        "purpose": "evaluation",
        "source_ref": source_ref,
        "source_sha256": ablation_digest,
        "agreement_ref": "synthetic-only",
        "expires_at": datetime.now(timezone.utc) + timedelta(days=30),
    })
    ablation_body = {
        **ablation_payload,
        "source_ref": source_ref,
        "evaluation_grant_id": ablation_grant_id,
    }
    ablated = api.post("/v1/skills/ablate", json=ablation_body)
    assert ablated.status_code == 200, ablated.text
    assert ablated.headers["cache-control"] == "no-store"
    assert ablated.json()["source_sha256"] == ablation_digest
    api.app.state.purpose_consents.withdraw(
        "alpha", "synthetic-operator", grant_id, "synthetic test withdrawal"
    )
    assert api.post("/v1/evals/score", json=score_body).status_code == 403
    # The fixture-only no-body ablation remains available in local development.
    assert api.post("/v1/skills/ablate").status_code == 200


def test_tito_contextual_evaluation_requires_exact_grant_for_custom_cases(api):
    from uuid import uuid4

    train_cases = [
        {
            "features": {"discrepancy_cents": 4000, "duplicate_ticket": 1},
            "label": "needs_review",
        },
        {
            "features": {"discrepancy_cents": 2500, "duplicate_ticket": 1},
            "label": "needs_review",
        },
        {"features": {"discrepancy_cents": 0, "duplicate_ticket": 0}, "label": "matched"},
        {"features": {"discrepancy_cents": 0, "duplicate_ticket": 0}, "label": "matched"},
    ]
    holdout_cases = [
        {
            "features": {"discrepancy_cents": 3000, "duplicate_ticket": 1},
            "label": "needs_review",
        },
        {"features": {"discrepancy_cents": 0, "duplicate_ticket": 0}, "label": "matched"},
        {
            "features": {"discrepancy_cents": 1500, "duplicate_ticket": 1},
            "label": "needs_review",
        },
        {"features": {"discrepancy_cents": 0, "duplicate_ticket": 0}, "label": "matched"},
    ]
    source_ref = "contextual-eval-synthetic-v1"
    source_payload = {
        "seed": 23,
        "train_cases": train_cases,
        "holdout_cases": holdout_cases,
    }
    source_sha256 = digest(source_payload)
    grant_id = uuid4().hex
    custom_body = {
        **source_payload,
        "source_ref": source_ref,
        "evaluation_grant_id": grant_id,
    }
    url = "/v1/tito/contextual-learner/evaluate"
    missing_grant = {
        key: value for key, value in custom_body.items() if key != "evaluation_grant_id"
    }
    assert api.post(url, json=missing_grant).status_code == 403
    api.app.state.purpose_consents.create(
        "alpha",
        "synthetic-operator",
        {
            "grant_id": grant_id,
            "purpose": "evaluation",
            "source_ref": source_ref,
            "source_sha256": source_sha256,
            "agreement_ref": "synthetic-only",
            "expires_at": datetime.now(timezone.utc) + timedelta(days=30),
        },
    )
    authorized = api.post(url, json=custom_body)
    assert authorized.status_code == 200, authorized.text
    assert authorized.headers["cache-control"] == "no-store"
    assert authorized.json()["source_sha256"] == source_sha256
    assert authorized.json()["purpose"] == "evaluation"
    assert api.post(url, json={**custom_body, "seed": 24}).status_code == 403
    beta_grant_id = uuid4().hex
    api.app.state.purpose_consents.create(
        "beta",
        "synthetic-operator",
        {
            "grant_id": beta_grant_id,
            "purpose": "evaluation",
            "source_ref": source_ref,
            "source_sha256": source_sha256,
            "agreement_ref": "synthetic-only",
            "expires_at": datetime.now(timezone.utc) + timedelta(days=30),
        },
    )
    beta_request = {
        **source_payload,
        "source_ref": source_ref,
        "evaluation_grant_id": beta_grant_id,
    }
    assert api.post(url, json=beta_request).status_code == 403
    mixed_demo = {"use_demo_dataset": True, "train_cases": train_cases}
    assert api.post(url, json=mixed_demo).status_code == 422
    demo = api.post(url, json={"seed": 42, "use_demo_dataset": True})
    assert demo.status_code == 200, demo.text
    assert demo.headers["cache-control"] == "no-store"
    api.app.state.purpose_consents.withdraw(
        "alpha", "synthetic-operator", grant_id, "synthetic test withdrawal"
    )
    assert api.post(url, json=custom_body).status_code == 403


def test_tito_completion_requires_exact_inference_processing_and_retention_grants(api):
    from types import SimpleNamespace
    from uuid import uuid4

    identity = SimpleNamespace(
        provider="synthetic-provider",
        model="fixture-model-v1",
        tokenizer_revision="fixture-tokenizer-v1",
        sampling_checkpoint="fixture-checkpoint-v1",
    )
    adapter = SimpleNamespace(
        identity=identity,
        capabilities=SimpleNamespace(tito_ready=True),
    )
    provider_calls = []

    async def fake_complete(**kwargs):
        provider_calls.append(kwargs)
        return {
            "run_id": kwargs["run_id"],
            "turn_index": kwargs["turn_index"],
            "policy_version": kwargs["policy_version"],
            "request_id": kwargs["request_id"],
            "prompt_token_ids": kwargs["prompt_token_ids"],
            "output_token_ids": [905],
            "sampling_logprobs": [-0.25],
            "action_loss_mask": [1],
            "sampling_checkpoint": identity.sampling_checkpoint,
            "capture_source": "synthetic-provider",
        }

    adapter.complete = fake_complete
    api.app.state.tito_proxy = adapter
    source_ref = "tito-provider-request-synthetic"
    prepare_body = {
        "run_id": "tito-grant-run-1",
        "turn_index": 0,
        "policy_version": 1,
        "source_ref": source_ref,
        "prompt_token_ids": [11, 22, 33],
        "sampling_params": {"temperature": 0},
    }
    prepared = api.post("/v1/tito/completions/prepare", json=prepare_body)
    assert prepared.status_code == 200, prepared.text
    assert prepared.headers["cache-control"] == "no-store"
    source_sha256 = prepared.json()["source_sha256"]
    assert prepared.json()["purposes_required"] == [
        "inference", "provider_processing", "retention"
    ]
    grant_ids = {purpose: uuid4().hex for purpose in prepared.json()["purposes_required"]}
    for purpose, grant_id in grant_ids.items():
        api.app.state.purpose_consents.create(
            "alpha",
            "synthetic-operator",
            {
                "grant_id": grant_id,
                "purpose": purpose,
                "source_ref": source_ref,
                "source_sha256": source_sha256,
                "agreement_ref": "synthetic-only",
                "expires_at": datetime.now(timezone.utc) + timedelta(days=30),
            },
        )
    completion_body = {
        **prepare_body,
        "inference_grant_id": grant_ids["inference"],
        "provider_processing_grant_id": grant_ids["provider_processing"],
        "retention_grant_id": grant_ids["retention"],
    }
    changed_request = {
        **completion_body,
        "prompt_token_ids": [11, 22, 34],
    }
    assert api.post("/v1/tito/completions", json=changed_request).status_code == 403
    wrong_purpose_request = {
        **completion_body,
        "retention_grant_id": grant_ids["provider_processing"],
    }
    assert api.post("/v1/tito/completions", json=wrong_purpose_request).status_code == 403
    assert provider_calls == []
    completed = api.post("/v1/tito/completions", json=completion_body)
    assert completed.status_code == 200, completed.text
    assert completed.headers["cache-control"] == "no-store"
    assert completed.json()["source_ref"] == source_ref
    assert completed.json()["source_sha256"] == source_sha256
    assert {binding["purpose"] for binding in completed.json()["purpose_grant_bindings"]} == set(grant_ids)
    assert len(provider_calls) == 1
    replayed = api.post("/v1/tito/completions", json=completion_body)
    assert replayed.status_code == 200, replayed.text
    assert replayed.headers["cache-control"] == "no-store"
    assert len(provider_calls) == 1
    api.app.state.purpose_consents.withdraw(
        "alpha", "synthetic-operator", grant_ids["inference"], "synthetic test withdrawal"
    )
    assert api.post("/v1/tito/completions", json=completion_body).status_code == 403
    assert len(provider_calls) == 1


def test_tito_turn_capture_requires_exact_purpose_grants(api):
    import sqlite3
    from uuid import uuid4

    body = {
        "run_id": "tito-capture-grant-run",
        "turn_index": 0,
        "policy_version": 1,
        "prompt_token_ids": [71, 72],
        "output_token_ids": [73],
        "sampling_logprobs": [-0.2],
        "source_ref": "synthetic-capture-source",
    }
    prepared = api.post("/v1/tito/turns/prepare", json=body)
    assert prepared.status_code == 200, prepared.text
    assert prepared.headers["cache-control"] == "no-store"
    source_sha256 = prepared.json()["source_sha256"]
    grant_ids = {purpose: uuid4().hex for purpose in prepared.json()["purposes_required"]}
    for purpose, grant_id in grant_ids.items():
        api.app.state.purpose_consents.create("alpha", "synthetic-operator", {
            "grant_id": grant_id,
            "purpose": purpose,
            "source_ref": body["source_ref"],
            "source_sha256": source_sha256,
            "agreement_ref": "synthetic-only",
            "expires_at": datetime.now(timezone.utc) + timedelta(days=30),
        })
    authorized = {
        **body,
        "inference_grant_id": grant_ids["inference"],
        "provider_processing_grant_id": grant_ids["provider_processing"],
        "retention_grant_id": grant_ids["retention"],
    }
    captured = api.post("/v1/tito/turns", json=authorized)
    assert captured.status_code == 200, captured.text
    assert captured.headers["cache-control"] == "no-store"
    assert captured.json()["source_sha256"] == source_sha256
    assert {item["purpose"] for item in captured.json()["purpose_grant_bindings"]} == set(grant_ids)
    assert api.post(
        "/v1/tito/turns", json={**authorized, "output_token_ids": [74]}
    ).status_code == 403
    api.app.state.purpose_consents.withdraw(
        "alpha", "synthetic-operator", grant_ids["inference"], "synthetic read gate check"
    )
    unavailable = api.get("/v1/tito/runs/tito-capture-grant-run")
    assert unavailable.status_code == 403
    assert unavailable.headers["cache-control"] == "no-store"
    database_path = api.app.state.journal.engine.url.database
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            "INSERT INTO tito_turns (tenant_id, run_id, turn_index, payload, captured_at, purged_at) "
            "VALUES (?, ?, ?, ?, ?, NULL)",
            (
                "alpha",
                "legacy-unbound-run",
                0,
                json.dumps({"run_id": "legacy-unbound-run", "turn_index": 0, "prompt_token_ids": [1]}),
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        connection.execute(
            "INSERT INTO tito_turns (tenant_id, run_id, turn_index, payload, captured_at, purged_at) "
            "VALUES (?, ?, ?, ?, ?, NULL)",
            (
                "alpha",
                "legacy-malformed-run",
                0,
                json.dumps(["malformed-shape"]),
                datetime.now(timezone.utc).isoformat(),
            ),
        )
    unbound = api.get("/v1/tito/runs/legacy-unbound-run")
    assert unbound.status_code == 403
    assert unbound.headers["cache-control"] == "no-store"
    malformed = api.get("/v1/tito/runs/legacy-malformed-run")
    assert malformed.status_code == 403
    run_list = api.get("/v1/tito/runs")
    assert run_list.status_code == 200
    assert run_list.json()["excluded_unavailable_run_count"] == 3
    assert run_list.json()["runs"] == []



def test_withdrawing_tito_grant_scrubs_bound_turn_and_provider_payload(tmp_path, monkeypatch):
    import sqlite3
    from uuid import uuid4

    for key, value in {
        "AGENT_ENV": "test",
        "AGENT_POLICY": "mock",
        "AGENT_SANDBOX": "fixture",
        "AGENT_TRAINER": "offline",
        "AGENT_PURPOSE_GRANTORS": '{"alpha":["owner"]}',
    }.items():
        monkeypatch.setenv(key, value)
    database_path = tmp_path / "tito-withdrawal.sqlite3"
    app = create_app(
        "sqlite+aiosqlite:///" + database_path.as_posix(),
        {"alpha": {"owner": "alpha-owner-key"}},
    )
    source_ref = "tito-withdrawal-source"
    source_sha256 = "d" * 64
    grant_ids = {
        purpose: uuid4().hex
        for purpose in ("inference", "provider_processing", "retention")
    }
    bindings = [
        {
            "purpose": purpose,
            "grant_id": grant_id,
            "source_ref": source_ref,
            "source_sha256": source_sha256,
        }
        for purpose, grant_id in grant_ids.items()
    ]
    payload = {
        "run_id": "withdrawal-run",
        "turn_index": 0,
        "request_id": "tito_withdrawal_request",
        "prompt_token_ids": [101, 102],
        "output_token_ids": [103],
        "sampling_logprobs": [-0.1],
        "purpose_grant_bindings": bindings,
    }
    now = datetime.now(timezone.utc).isoformat()
    headers = {"Authorization": "Bearer alpha-owner-key"}
    with TestClient(app) as client:
        for purpose, grant_id in grant_ids.items():
            app.state.purpose_consents.create(
                "alpha",
                "owner",
                {
                    "grant_id": grant_id,
                    "purpose": purpose,
                    "source_ref": source_ref,
                    "source_sha256": source_sha256,
                    "agreement_ref": "synthetic-only",
                    "expires_at": datetime.now(timezone.utc) + timedelta(days=30),
                },
            )
        with sqlite3.connect(database_path) as connection:
            connection.execute(
                "INSERT INTO tito_turns (tenant_id, run_id, turn_index, payload, captured_at, purged_at) "
                "VALUES (?, ?, ?, ?, ?, NULL)",
                ("alpha", "withdrawal-run", 0, json.dumps(payload), now),
            )
            connection.execute(
                "INSERT INTO tito_completion_requests "
                "(tenant_id, run_id, turn_index, request_hash, upstream_request_id, status, created_at, updated_at, purged_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL)",
                ("alpha", "withdrawal-run", 0, "e" * 64, payload["request_id"], "succeeded", now, now),
            )
            connection.execute(
                "INSERT INTO tito_provider_calls "
                "(tenant_id, request_id, input_hash, status, response_payload, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    "alpha",
                    payload["request_id"],
                    "f" * 64,
                    "succeeded",
                    json.dumps({"output_token_ids": [103]}),
                    now,
                    now,
                ),
            )
        withdrawn = client.post(
            f"/v1/consents/grants/{grant_ids['inference']}/withdraw",
            headers=headers,
            json={"reason": "synthetic TITO withdrawal"},
        )
        assert withdrawn.status_code == 200, withdrawn.text
        assert withdrawn.headers["cache-control"] == "no-store"

    with sqlite3.connect(database_path) as connection:
        turn = connection.execute(
            "SELECT payload, purged_at FROM tito_turns WHERE tenant_id = ? AND run_id = ?",
            ("alpha", "withdrawal-run"),
        ).fetchone()
        request = connection.execute(
            "SELECT purged_at FROM tito_completion_requests WHERE tenant_id = ? AND run_id = ?",
            ("alpha", "withdrawal-run"),
        ).fetchone()
        provider = connection.execute(
            "SELECT status, response_payload FROM tito_provider_calls WHERE tenant_id = ? AND request_id = ?",
            ("alpha", payload["request_id"]),
        ).fetchone()
    assert json.loads(turn[0]) == {}
    assert turn[1] is not None
    assert request[0] is not None
    assert provider[0] == "expired"
    assert provider[1] in (None, "null")


def test_trajectory_integrity_route_checks_supported_record_without_granting_eligibility(
    api, monkeypatch
):
    import hashlib
    import sqlite3

    monkeypatch.setenv("FORGEPROOF_RETENTION_DAYS", '{"alpha":30}')

    started = api.post(
        "/v1/runs",
        json={
            "tenant_id": "alpha",
            "product": "scottystudio",
            "task": "Create a persisted fixture run",
            "clarify_first": True,
        },
    )
    assert started.status_code == 201
    run_id = started.json()["run_id"]
    database_path = api.app.state.journal.engine.url.database
    with sqlite3.connect(database_path) as connection:
        revision, raw_document = connection.execute(
            "SELECT revision, document FROM run_journal WHERE tenant = ? AND id = ?",
            ("alpha", run_id),
        ).fetchone()
    document = json.loads(raw_document)
    run_digest = hashlib.sha256(
        json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    source_family_id = "family-1"
    source_ref = "support-export-1"
    source_sha256 = "f" * 64
    citedesk_docs = [{
        "doc_id": "synthetic-policy-v1",
        "text": "Refund cap is $25 for late delivery.",
        "effective_from": "2026-01-01T00:00:00Z",
        "effective_until": "2027-01-01T00:00:00Z",
    }]
    citedesk_source_ref = "trajectory-source"
    register_test_source_family(
        api,
        "alpha",
        source_family_id,
        product="forgeproof",
        source_ref=source_ref,
        source_sha256=source_sha256,
        additional_source_bindings={
            "citedesk": (
                citedesk_source_ref,
                source_snapshot_digest(citedesk_docs),
            )
        },
    )
    register_test_source_family(
        api,
        "alpha",
        "family-2",
        product="forgeproof",
        source_ref="support-export-family-2",
        source_sha256="e" * 64,
    )
    grant_ids = {
        purpose: ("1" if purpose == "evaluation" else "2") * 32
        for purpose in ("evaluation", "retention")
    }
    for purpose, grant_id in grant_ids.items():
        api.app.state.purpose_consents.create(
            "alpha",
            "synthetic-owner",
            {
                "grant_id": grant_id,
                "purpose": purpose,
                "source_ref": source_ref,
                "source_sha256": source_sha256,
                "agreement_ref": f"synthetic-agreement-{purpose}",
                "expires_at": datetime.now(timezone.utc) + timedelta(days=30),
            },
        )
    tasks = api.get("/v1/forgeproof/pilot/tasks")
    assert tasks.status_code == 200
    forgeproof_task = tasks.json()["tasks"][0]
    missing_grants = api.post(
        "/v1/forgeproof/pilot/verify",
        json={
            "task_id": forgeproof_task["task_id"],
            "candidate_code": forgeproof_task["clean_fix_code"],
            "source_family_id": source_family_id,
        },
    )
    assert missing_grants.status_code == 422
    wrong_purpose_grant = api.post(
        "/v1/forgeproof/pilot/verify",
        json={
            "task_id": forgeproof_task["task_id"],
            "candidate_code": forgeproof_task["clean_fix_code"],
            "source_family_id": source_family_id,
            "source_ref": source_ref,
            "source_sha256": source_sha256,
            "evaluation_grant_id": grant_ids["retention"],
            "retention_grant_id": grant_ids["evaluation"],
        },
    )
    assert wrong_purpose_grant.status_code == 403
    proof = api.post(
        "/v1/forgeproof/pilot/verify",
        json={
            "task_id": forgeproof_task["task_id"],
            "candidate_code": forgeproof_task["clean_fix_code"],
            "source_family_id": source_family_id,
            "source_ref": source_ref,
            "source_sha256": source_sha256,
            "evaluation_grant_id": grant_ids["evaluation"],
            "retention_grant_id": grant_ids["retention"],
        },
    )
    assert proof.status_code == 200, proof.text
    proof_bundle = proof.json()
    assert proof_bundle["source_ref"] == source_ref
    assert proof_bundle["source_sha256"] == source_sha256
    assert {binding["purpose"] for binding in proof_bundle["purpose_grant_bindings"]} == {
        "evaluation", "retention"
    }
    citedesk_claims = [{
        "claim": "Refund cap is $25.",
        "citations": [{
            "doc_id": citedesk_docs[0]["doc_id"],
            "sha256": hashlib.sha256(citedesk_docs[0]["text"].encode()).hexdigest(),
            "span": citedesk_docs[0]["text"],
        }],
    }]
    citedesk_retention_until = (datetime.now(timezone.utc) + timedelta(days=20)).isoformat()
    citedesk_prepared = api.post(
        "/v1/citedesk/pilot/evidence/prepare",
        json={
            "source_ref": citedesk_source_ref,
            "source_family_id": source_family_id,
            "as_of": "2026-06-01T00:00:00Z",
            "documents": citedesk_docs,
            "claims": citedesk_claims,
            "retention_until": citedesk_retention_until,
        },
    )
    assert citedesk_prepared.status_code == 200, citedesk_prepared.text
    citedesk_digest = citedesk_prepared.json()["source_sha256"]
    from uuid import uuid4
    citedesk_grants = []
    for purpose in ("evaluation", "retention"):
        grant_id = uuid4().hex
        api.app.state.purpose_consents.create("alpha", "synthetic-operator", {
            "grant_id": grant_id,
            "purpose": purpose,
            "source_ref": citedesk_source_ref,
            "source_sha256": citedesk_digest,
            "agreement_ref": "synthetic-only",
            "expires_at": datetime.now(timezone.utc) + timedelta(days=30),
        })
        citedesk_grants.append(grant_id)
    citedesk_receipt = api.post("/v1/citedesk/pilot/evidence", json={
        "source_ref": citedesk_source_ref,
        "source_family_id": source_family_id,
        "as_of": "2026-06-01T00:00:00Z",
        "documents": citedesk_docs,
        "claims": citedesk_claims,
        "evaluation_grant_id": citedesk_grants[0],
        "retention_grant_id": citedesk_grants[1],
        "retention_until": citedesk_retention_until,
    })
    assert citedesk_receipt.status_code == 200, citedesk_receipt.text
    citedesk_record = citedesk_receipt.json()
    trajectory = {
        "tenant_id": "alpha",
        "trajectory_id": "trajectory-integrity-1",
        "task_family": "fixture",
        "source_family_id": source_family_id,
        "evidence": [
            {
                "product": product,
                "record_id": (
                    run_id if product == "scottystudio"
                    else proof_bundle["bundle_id"] if product == "forgeproof"
                    else citedesk_record["evidence_id"] if product == "citedesk"
                    else f"{product}-record"
                ),
                "digest": (
                    run_digest if product == "scottystudio"
                    else proof_bundle["proof_sha256"] if product == "forgeproof"
                    else citedesk_record["receipt_sha256"] if product == "citedesk"
                    else "a" * 64
                ),
                "version": (
                    f"run_journal:{revision}" if product == "scottystudio"
                    else proof_bundle["proof_schema_version"] if product == "forgeproof"
                    else citedesk_record["schema_version"] if product == "citedesk"
                    else "v1"
                ),
                "source_family_id": source_family_id,
                "independently_verified": True,
            }
            for product in ("forgeproof", "vaultops", "citedesk", "scottystudio")
        ],
        "authority_grant_ref": "grant-claim",
        "policy_ref": "policy-claim",
        "model_checkpoint": "model-claim",
        "tokenizer_revision": "tokenizer-claim",
        "tito_qualified": True,
        "sandbox_image_digest": "sha256:" + "b" * 64,
        "verifier_version": "verifier-claim",
        "proposed_action_ref": "action-claim",
        "disposition": "resolved",
        "independently_adjudicated": True,
        "retention_until": "2030-01-01T00:00:00+00:00",
        "consents": [],
        "costs": {
            "inference_usd": 0,
            "sandbox_usd": 0,
            "storage_usd": 0,
            "connector_usd": 0,
            "human_review_usd": 0,
        },
    }
    submitted = api.post("/v1/trajectories", json=trajectory)
    assert submitted.status_code == 201, submitted.text
    report = api.get(f"/v1/trajectories/{trajectory['trajectory_id']}/integrity")
    assert report.status_code == 200
    payload = report.json()
    checks = {item["product"]: item for item in payload["record_integrity_checks"]}
    assert checks["scottystudio"]["record_integrity_status"] == "matched"
    assert checks["scottystudio"]["record_digest"] == run_digest
    assert checks["scottystudio"]["record_version"] == f"run_journal:{revision}"
    assert checks["forgeproof"]["record_integrity_status"] == "matched"
    assert checks["forgeproof"]["purpose_authority_status"] == "active"
    assert checks["forgeproof"]["record_digest"] == proof_bundle["proof_sha256"]
    assert checks["forgeproof"]["record_version"] == proof_bundle["proof_schema_version"]
    assert checks["forgeproof"]["sandbox_outcome_status"] == "verified"
    assert payload["forgeproof_bundle_integrity_verified"] is True
    assert checks["vaultops"]["record_integrity_status"] == "unavailable"
    assert checks["citedesk"]["record_integrity_status"] == "matched"
    assert checks["citedesk"]["claim_verification_status"] == "verified"
    assert payload["citedesk_evidence_integrity_verified"] is True
    assert payload["independently_verified"] is False
    assert payload["evaluation_eligible"] is False
    assert payload["training_eligible"] is False
    assert "Create a persisted fixture run" not in report.text
    rejected_receipt = api.post(
        f"/v1/trajectories/{trajectory['trajectory_id']}/integrity/receipts"
    )
    assert rejected_receipt.status_code == 409
    assert "four-product" in rejected_receipt.json()["detail"]

    different_family = {
        **trajectory,
        "trajectory_id": "trajectory-wrong-forgeproof-family",
        "source_family_id": "family-2",
        "evidence": [
            {**reference, "source_family_id": "family-2"}
            for reference in trajectory["evidence"]
        ],
    }
    assert api.post("/v1/trajectories", json=different_family).status_code == 201
    mismatch = api.get(
        f"/v1/trajectories/{different_family['trajectory_id']}/integrity"
    ).json()
    forgeproof_mismatch = next(
        item for item in mismatch["record_integrity_checks"]
        if item["product"] == "forgeproof"
    )
    assert forgeproof_mismatch["record_integrity_status"] == "mismatch"
    assert forgeproof_mismatch["reason"] == "forgeproof_source_family_mismatch"

    tampered_bundle = {**proof_bundle, "diff": "tampered proof contents"}
    with sqlite3.connect(database_path) as connection:
        # Bypass the database immutability trigger to simulate out-of-band
        # tampering, then verify the application detects the changed payload.
        connection.execute('DROP TRIGGER "forgeproof_bundles_immutable_update"')
        connection.execute(
            "UPDATE forgeproof_bundles SET payload_json = ? "
            "WHERE tenant_id = ? AND bundle_id = ?",
            (json.dumps(tampered_bundle, sort_keys=True), "alpha", proof_bundle["bundle_id"]),
        )
    tampered = api.get(
        f"/v1/trajectories/{trajectory['trajectory_id']}/integrity"
    ).json()
    forgeproof_tampered = next(
        item for item in tampered["record_integrity_checks"]
        if item["product"] == "forgeproof"
    )
    assert forgeproof_tampered["record_integrity_status"] == "mismatch"
    assert forgeproof_tampered["reason"] == "forgeproof_bundle_digest_or_metadata_mismatch"
    hidden = api.get(f"/v1/trajectories/{trajectory['trajectory_id']}/integrity", headers=BETA)
    assert hidden.status_code == 404

    api.app.state.purpose_consents.withdraw(
        "alpha", "synthetic-owner", grant_ids["evaluation"], "synthetic withdrawal"
    )
    from apps.api.forgeproof_pilot import get_cage

    assert get_cage().purge_for_grant(
        "alpha", grant_ids["evaluation"], api.app.state.purpose_consents
    ) == 1
    assert api.get("/v1/forgeproof/pilot/bundles").json()["count"] == 0
    withdrawn_report = api.get(
        f"/v1/trajectories/{trajectory['trajectory_id']}/integrity"
    ).json()
    withdrawn_forgeproof = next(
        item for item in withdrawn_report["record_integrity_checks"]
        if item["product"] == "forgeproof"
    )
    assert withdrawn_forgeproof["record_integrity_status"] == "revoked"
    assert withdrawn_forgeproof["purpose_authority_status"] == "inactive"
    assert withdrawn_forgeproof["reason"] == "forgeproof_exact_source_grant_withdrawn"


def test_purpose_grant_withdrawal_purges_forgeproof_bundle_to_tombstone(tmp_path, monkeypatch):
    import sqlite3
    from uuid import uuid4

    monkeypatch.setenv("AGENT_ENV", "test")
    monkeypatch.setenv("AGENT_POLICY", "mock")
    monkeypatch.setenv("AGENT_SANDBOX", "fixture")
    monkeypatch.setenv("AGENT_TRAINER", "offline")
    monkeypatch.setenv("AGENT_PURPOSE_GRANTORS", '{"alpha":["owner"]}')
    monkeypatch.setenv("PURPOSE_CONSENT_USE_RETENTION_DAYS", '{"alpha":365}')
    monkeypatch.setenv("FORGEPROOF_RETENTION_DAYS", '{"alpha":30}')
    database_url = "sqlite+aiosqlite:///" + (tmp_path / "forgeproof-withdrawal.sqlite3").as_posix()
    app = create_app(database_url, {"alpha": {"owner": "alpha-key"}})
    with TestClient(app) as client:
        client.headers.update(ALPHA)
        grant_ids = {purpose: uuid4().hex for purpose in ("evaluation", "retention")}
        source_ref = "support-export-withdrawal"
        source_sha256 = "c" * 64
        register_test_source_family(
            client,
            "alpha",
            "family-withdrawal",
            product="forgeproof",
            source_ref=source_ref,
            source_sha256=source_sha256,
        )
        for purpose, grant_id in grant_ids.items():
            created = client.post(
                "/v1/consents/grants",
                json={
                    "grant_id": grant_id,
                    "purpose": purpose,
                    "source_ref": source_ref,
                    "source_sha256": source_sha256,
                    "agreement_ref": f"synthetic-{purpose}",
                    "expires_at": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(),
                },
            )
            assert created.status_code == 201, created.text

        task = client.get("/v1/forgeproof/pilot/tasks").json()["tasks"][0]
        proof = client.post(
            "/v1/forgeproof/pilot/verify",
            json={
                "task_id": task["task_id"],
                "candidate_code": task["clean_fix_code"],
                "source_family_id": "family-withdrawal",
                "source_ref": source_ref,
                "source_sha256": source_sha256,
                "evaluation_grant_id": grant_ids["evaluation"],
                "retention_grant_id": grant_ids["retention"],
            },
        )
        assert proof.status_code == 200, proof.text
        bundle_id = proof.json()["bundle_id"]
        proof_sha256 = proof.json()["proof_sha256"]

        withdrawn = client.post(
            f"/v1/consents/grants/{grant_ids['evaluation']}/withdraw",
            json={"reason": "synthetic withdrawal rehearsal"},
        )
        assert withdrawn.status_code == 200, withdrawn.text
        assert client.get("/v1/forgeproof/pilot/bundles").json()["count"] == 0

    with sqlite3.connect(tmp_path / "forgeproof-withdrawal.sqlite3") as connection:
        remaining = connection.execute(
            "SELECT COUNT(*) FROM forgeproof_bundles WHERE tenant_id = ? AND bundle_id = ?",
            ("alpha", bundle_id),
        ).fetchone()[0]
        tombstone = connection.execute(
            "SELECT proof_sha256, purge_reason FROM forgeproof_bundle_tombstones "
            "WHERE tenant_id = ? AND bundle_id = ?",
            ("alpha", bundle_id),
        ).fetchone()
    assert remaining == 0
    assert tombstone[1] == "purpose_grant_withdrawn"
    assert tombstone[0] == proof_sha256
    assert re.fullmatch(r"[a-f0-9]{64}", tombstone[0])


def test_source_family_registry_operations_require_named_purpose_grantor(tmp_path, monkeypatch):
    import sqlite3
    from uuid import uuid4

    monkeypatch.setenv("AGENT_ENV", "test")
    monkeypatch.setenv("AGENT_POLICY", "mock")
    monkeypatch.setenv("AGENT_SANDBOX", "fixture")
    monkeypatch.setenv("AGENT_TRAINER", "offline")
    monkeypatch.setenv("FORGEPROOF_RETENTION_DAYS", '{"alpha":30}')
    monkeypatch.setenv("PURPOSE_CONSENT_USE_RETENTION_DAYS", '{"alpha":365}')
    monkeypatch.setenv(
        "AGENT_PURPOSE_GRANTORS", '{"alpha":["owner"],"beta":["ops"]}'
    )
    monkeypatch.setenv(
        "CITEDESK_ARTIFACT_KEY", "QUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUE="
    )
    app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / "source-family-api.sqlite3").as_posix(),
        {
            "alpha": {"owner": "alpha-owner-key"},
            "beta": {"viewer": "beta-viewer-key", "ops": "beta-ops-key"},
        },
    )
    database_path = tmp_path / "source-family-api.sqlite3"
    docs = [{
        "doc_id": "policy-v1",
        "text": "Refund cap is $25 for late delivery.",
        "effective_from": "2026-01-01T00:00:00Z",
        "effective_until": "2027-01-01T00:00:00Z",
    }]
    source_ref = "synthetic-source-citedesk"
    citedesk_source_sha256 = source_snapshot_digest(docs)
    members = [
        {
            "product": product,
            "record_id": f"synthetic-{product}",
            "record_digest": str(index) * 64,
            "record_version": "synthetic-v1",
            "source_ref": source_ref if product == "citedesk" else f"synthetic-source-{product}",
            "source_sha256": citedesk_source_sha256 if product == "citedesk" else str(index + 4) * 64,
        }
        for index, product in enumerate(
            ("forgeproof", "vaultops", "citedesk", "scottystudio"), start=1
        )
    ]
    body = {
        "authority_ref": "synthetic-owner-authority-record",
        "authority_sha256": "a" * 64,
        "members": members,
    }
    path = "/v1/source-families/family-synthetic"
    with TestClient(app) as client:
        assert client.get(path).status_code == 401
        not_owner = client.post(
            path, headers={"Authorization": "Bearer beta-viewer-key"}, json=body
        )
        assert not_owner.status_code == 403

        owner = {"Authorization": "Bearer alpha-owner-key"}
        created = client.post(path, headers=owner, json=body)
        assert created.status_code == 201, created.text
        assert created.headers["Cache-Control"] == "no-store"
        assert created.json()["registered_by"] == "owner"
        assert created.json()["owner_attestation_recorded"] is True
        assert created.json()["member_records_resolved"] is False
        assert created.json()["external_provenance_verified"] is False
        read = client.get(path, headers=owner)
        assert read.headers["Cache-Control"] == "no-store"
        assert read.json()["registration_sha256"] == created.json()["registration_sha256"]

        conflict = client.post(
            path,
            headers=owner,
            json=body | {"authority_ref": "different-owner-reference"},
        )
        assert conflict.status_code == 409

        evidence_claims = [{
            "claim": "Refund cap is $25.",
            "citations": [{
                "doc_id": "policy-v1",
                "sha256": hashlib.sha256(docs[0]["text"].encode()).hexdigest(),
                "span": docs[0]["text"],
            }],
        }]
        evidence_retention_until = (datetime.now(timezone.utc) + timedelta(days=20)).isoformat()
        prepared = client.post(
            "/v1/citedesk/pilot/evidence/prepare",
            headers=owner,
            json={
                "source_ref": source_ref,
                "source_family_id": "family-synthetic",
                "as_of": "2026-06-01T00:00:00Z",
                "documents": docs,
                "claims": evidence_claims,
                "retention_until": evidence_retention_until,
            },
        )
        assert prepared.status_code == 200, prepared.text
        source_sha256 = prepared.json()["source_sha256"]
        grant_ids = {}
        for purpose in ("evaluation", "retention"):
            grant_id = uuid4().hex
            grant_ids[purpose] = grant_id
            granted = client.post(
                "/v1/consents/grants",
                headers=owner,
                json={
                    "grant_id": grant_id,
                    "purpose": purpose,
                    "source_ref": source_ref,
                    "source_sha256": source_sha256,
                    "agreement_ref": f"synthetic-{purpose}",
                    "expires_at": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(),
                },
            )
            assert granted.status_code == 201, granted.text
        evidence = {
            "source_ref": source_ref,
            "source_family_id": "family-synthetic",
            "as_of": "2026-06-01T00:00:00Z",
            "documents": docs,
            "claims": evidence_claims,
            "evaluation_grant_id": grant_ids["evaluation"],
            "retention_grant_id": grant_ids["retention"],
            "retention_until": evidence_retention_until,
        }
        assert app.state.purpose_consents.authorize_and_record_use_bundle(
            "alpha",
            [
                {
                    "grant_id": grant_ids[purpose],
                    "purpose": purpose,
                    "source_ref": source_ref,
                    "source_sha256": source_sha256,
                }
                for purpose in ("evaluation", "retention")
            ],
            source_family_id="family-synthetic",
            product="citedesk",
            operation="citedesk.evidence.persist",
            snapshot_sha256=source_sha256,
            source_family_member_sha256=citedesk_source_sha256,
            record_use=False,
        )
        stored = client.post(
            "/v1/citedesk/pilot/evidence", headers=owner, json=evidence
        )
        assert stored.status_code == 200, stored.text

        forgeproof_source_ref = "synthetic-source-forgeproof"
        forgeproof_source_sha256 = "5" * 64
        forgeproof_grants = {}
        for purpose in ("evaluation", "retention"):
            grant_id = uuid4().hex
            forgeproof_grants[purpose] = grant_id
            granted = client.post(
                "/v1/consents/grants",
                headers=owner,
                json={
                    "grant_id": grant_id,
                    "purpose": purpose,
                    "source_ref": forgeproof_source_ref,
                    "source_sha256": forgeproof_source_sha256,
                    "agreement_ref": f"synthetic-forgeproof-{purpose}",
                    "expires_at": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(),
                },
            )
            assert granted.status_code == 201, granted.text
        task = client.get("/v1/forgeproof/pilot/tasks", headers=owner).json()["tasks"][0]
        forgeproof_request = {
            "task_id": task["task_id"],
            "candidate_code": task["clean_fix_code"],
            "source_family_id": "family-synthetic",
            "source_ref": forgeproof_source_ref,
            "source_sha256": forgeproof_source_sha256,
            "evaluation_grant_id": forgeproof_grants["evaluation"],
            "retention_grant_id": forgeproof_grants["retention"],
        }
        verified = client.post(
            "/v1/forgeproof/pilot/verify", headers=owner, json=forgeproof_request
        )
        assert verified.status_code == 200, verified.text
        bundle_id = verified.json()["bundle_id"]

        withdrawn = client.post(
            path + "/withdraw",
            headers=owner,
            json={"reason": "synthetic owner withdrawal"},
        )
        assert withdrawn.status_code == 200
        assert withdrawn.headers["Cache-Control"] == "no-store"
        assert withdrawn.json()["status"] == "withdrawn"
        assert withdrawn.json()["cleanup_attempt"]["status"] == "complete"
        family_attempts = client.get(
            path + "/cleanup-attempts", headers=owner
        )
        assert family_attempts.status_code == 200
        assert family_attempts.headers["cache-control"] == "no-store"
        assert family_attempts.json()["attempts"][0]["status"] == "complete"
        assert withdrawn.json()["citedesk_evidence_payloads_purged"] == 1
        assert withdrawn.json()["forgeproof_bundles_purged"] == 1
        unavailable = client.get(
            f"/v1/citedesk/pilot/evidence/{stored.json()['evidence_id']}", headers=owner
        )
        assert unavailable.status_code == 410
        assert unavailable.json()["detail"] == "source_family_withdrawn"
        blocked = client.post(
            "/v1/citedesk/pilot/evidence", headers=owner, json=evidence
        )
        assert blocked.status_code == 403
        assert blocked.json()["detail"] == "source family has been withdrawn"
        import apps.api.forgeproof_pilot as forgeproof_api

        monkeypatch.setattr(
            forgeproof_api.get_cage(),
            "_run_in_subprocess",
            lambda *args, **kwargs: pytest.fail(
                "withdrawn-family requests must be rejected before sandbox execution"
            ),
        )
        forgeproof_retry = client.post(
            "/v1/forgeproof/pilot/verify", headers=owner, json=forgeproof_request
        )
        assert forgeproof_retry.status_code == 403
        assert forgeproof_retry.json()["detail"] == "source family has been withdrawn"
        assert client.get("/v1/forgeproof/pilot/bundles", headers=owner).json()["count"] == 0
        assert client.get(
            path, headers={"Authorization": "Bearer beta-ops-key"}
        ).status_code == 404
    with sqlite3.connect(database_path) as connection:
        tombstone = connection.execute(
            "SELECT purge_reason, source_family_id FROM forgeproof_bundle_tombstones "
            "WHERE tenant_id = ? AND bundle_id = ?",
            ("alpha", bundle_id),
        ).fetchone()
    assert tombstone == ("source_family_withdrawn", "family-synthetic")


def test_request_slo_metrics_are_durable_and_tenant_scoped(api):
    assert api.get("/v1/vaultops/writes/intents").status_code == 200
    alpha = api.get("/v1/platform/slo?window_minutes=60")
    assert alpha.status_code == 200
    assert alpha.json()["request_count"] >= 1
    assert alpha.json()["server_error_count"] == 0
    assert alpha.json()["mean_duration_ms"] >= 0

    api.headers.update(BETA)
    beta = api.get("/v1/platform/slo?window_minutes=60")
    assert beta.status_code == 200
    assert beta.json()["request_count"] == 0
    assert beta.json()["server_error_count"] == 0

    url = str(api.app.state.journal.engine.url)
    with TestClient(create_app(url, {"alpha": "alpha-key", "beta": "beta-key"})) as restarted:
        restarted.headers.update(ALPHA)
        after_restart = restarted.get("/v1/platform/slo?window_minutes=60")
        assert after_restart.status_code == 200
        assert after_restart.json()["request_count"] >= 2


def test_vaultops_kill_switch_is_audited_tenant_scoped_and_role_gated(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_ENV", "test")
    monkeypatch.setenv("VAULTOPS_RELEASE_OPERATORS", '{"alpha":["Manager"]}')
    database = "sqlite+aiosqlite:///" + (tmp_path / "kill-switch.sqlite3").as_posix()
    access = {
        "alpha": {
            "Operator": "alpha-operator-key-with-unique-0001",
            "Manager": "alpha-manager-key-with-unique-0002",
        },
        "beta": {"Operator": "beta-operator-key-with-unique-0003"},
    }
    with TestClient(create_app(database, access)) as client:
        client.headers.update(
            {"Authorization": "Bearer " + access["alpha"]["Operator"]}
        )
        assert client.get("/v1/vaultops/writes/kill-switch").json()["disabled"] is False
        stopped = client.put(
            "/v1/vaultops/writes/kill-switch",
            json={"disabled": True, "reason": "Provider reconciliation incident"},
        )
        assert stopped.status_code == 200
        assert stopped.json()["disabled"] is True
        assert stopped.json()["updated_by"] == "Operator"
        assert stopped.json()["events"][0]["reason"] == "Provider reconciliation incident"

        blocked = client.post(
            "/v1/vaultops/writes/execute",
            json={
                "tenant_id": "alpha",
                "charge_id": "kill-switch-charge",
                "claim_id": "kill-switch-claim",
                "ticket_id": "kill-switch-ticket",
                "amount_cents": 100,
            },
        )
        assert blocked.status_code == 423

        reenable_denied = client.put(
            "/v1/vaultops/writes/kill-switch",
            json={"disabled": False, "reason": "Ordinary operator cannot resume"},
        )
        assert reenable_denied.status_code == 403

        client.headers.update(
            {"Authorization": "Bearer " + access["alpha"]["Manager"]}
        )
        reenabled = client.put(
            "/v1/vaultops/writes/kill-switch",
            json={"disabled": False, "reason": "Incident cleared"},
        )
        assert reenabled.status_code == 200
        assert reenabled.json()["disabled"] is False
        assert len(reenabled.json()["events"]) == 2

        client.headers.update(
            {"Authorization": "Bearer " + access["beta"]["Operator"]}
        )
        beta_state = client.get("/v1/vaultops/writes/kill-switch").json()
        assert beta_state["disabled"] is False
        assert beta_state["events"] == []

    with TestClient(create_app(database, access)) as restarted:
        restarted.headers.update(
            {"Authorization": "Bearer " + access["alpha"]["Operator"]}
        )
        persisted = restarted.get("/v1/vaultops/writes/kill-switch").json()
        assert persisted["disabled"] is False
        assert len(persisted["events"]) == 2


def test_trajectory_proposals_persist_per_tenant_without_claiming_eligibility(api):
    import asyncio

    from tests.unit.test_trajectory_manifest import make_manifest
    from tests.support.source_families import register_synthetic_source_family

    asyncio.run(register_synthetic_source_family(
        api.app.state.source_family_registry,
        "alpha",
        "support-case-family-1",
    ))

    body = make_manifest("trajectory-a", tenant_id="alpha").model_dump(mode="json")
    submitted = api.post("/v1/trajectories", json=body)
    assert submitted.status_code == 201, submitted.text
    assert submitted.json()["status"] == "proposed_unverified"
    assert submitted.json()["eligible_for_evaluation"] is False
    assert submitted.json()["eligible_for_training"] is False
    assert api.post("/v1/trajectories", json=body).json() == submitted.json()

    altered = body | {"task_family": "changed-after-submit"}
    assert api.post("/v1/trajectories", json=altered).status_code == 409
    assert api.get("/v1/trajectories/trajectory-a").json() == submitted.json()
    assert api.get("/v1/trajectories/trajectory-a", headers=BETA).status_code == 404
    spoofed = body | {"tenant_id": "beta"}
    spoofed["consents"] = [consent | {"tenant_id": "beta"} for consent in body["consents"]]
    assert api.post("/v1/trajectories", json=spoofed).status_code == 403


def test_grouped_split_registry_freezes_source_families_but_keeps_proposals_ineligible(api):
    from tests.unit.test_trajectory_manifest import make_manifest

    for family in ("family-a", "family-b"):
        members = [
            {
                "product": product,
                "record_id": f"{family}-{product}",
                "record_digest": str(index) * 64,
                "record_version": "synthetic-v1",
                "source_ref": None,
                "source_sha256": None,
            }
            for index, product in enumerate(
                ("forgeproof", "vaultops", "citedesk", "scottystudio"), start=1
            )
        ]
        import asyncio

        asyncio.run(
            api.app.state.source_family_registry.register(
                "alpha",
                family,
                authority_ref=f"synthetic-authority-{family}",
                authority_sha256="a" * 64,
                registered_by="synthetic-owner",
                members=members,
            )
        )

    for trajectory_id, family in (
        ("split-train-a", "family-a"),
        ("split-train-b", "family-a"),
        ("split-holdout", "family-b"),
    ):
        manifest = make_manifest(
            trajectory_id, tenant_id="alpha", source_family=family
        )
        assert api.post("/v1/trajectories", json=manifest.model_dump(mode="json")).status_code == 201

    body = {
        "tenant_id": "alpha",
        "split_id": "split-v1",
        "trajectory_ids": ["split-train-a", "split-train-b", "split-holdout"],
        "holdout_source_families": ["family-b"],
    }
    frozen = api.post("/v1/trajectory-splits", json=body)
    assert frozen.status_code == 201, frozen.text
    assert frozen.json()["status"] == "frozen_unverified"
    assert frozen.json()["eligible_for_evaluation"] is False
    assert frozen.json()["eligible_for_training"] is False
    split = frozen.json()["split"]
    assert split["train_trajectory_ids"] == ["split-train-a", "split-train-b"]
    assert split["holdout_trajectory_ids"] == ["split-holdout"]
    assert api.post("/v1/trajectory-splits", json=body).json() == frozen.json()
    assert api.get("/v1/trajectory-splits/split-v1").json() == frozen.json()
    assert api.get("/v1/trajectory-splits/split-v1", headers=BETA).status_code == 404
    assert api.post(
        "/v1/trajectory-splits", json=body | {"holdout_source_families": ["family-a"]}
    ).status_code == 409

    asyncio.run(
        api.app.state.source_family_registry.withdraw(
            "alpha",
            "family-b",
            withdrawn_by="synthetic-owner",
            reason="synthetic family withdrawal",
        )
    )
    family_invalidated = api.get("/v1/trajectory-splits/split-v1").json()
    assert family_invalidated["status"] == "invalidated_by_revocation"
    assert family_invalidated["revoked_source_family_ids"] == ["family-b"]
    assert api.post(
        "/v1/trajectory-splits", json=body | {"split_id": "withdrawn-family-split"}
    ).status_code == 409

    from concurrent.futures import ThreadPoolExecutor

    def revoke(reason):
        return api.post(
            "/v1/trajectories/split-train-a/revoke", json={"reason": reason}
        )

    with ThreadPoolExecutor(max_workers=4) as pool:
        revoke_responses = list(
            pool.map(revoke, ["Consent withdrawn"] + ["Concurrent retry"] * 3)
        )
    assert all(response.status_code == 200 for response in revoke_responses)
    revoked = revoke_responses[0]
    assert revoked.json()["status"] == "revoked"
    assert revoked.json()["eligible_for_evaluation"] is False
    assert all(response.json() == revoked.json() for response in revoke_responses)
    assert api.get("/v1/trajectories/split-train-a").json()["status"] == "revoked"
    invalidated = api.get("/v1/trajectory-splits/split-v1").json()
    assert invalidated["status"] == "invalidated_by_revocation"
    assert invalidated["revoked_trajectory_ids"] == ["split-train-a"]
    assert invalidated["revoked_source_family_ids"] == ["family-b"]
    assert invalidated["eligible_for_training"] is False
    assert api.post("/v1/trajectory-splits", json=body | {"split_id": "new-split"}).status_code == 409
    assert api.post(
        "/v1/trajectories",
        json=make_manifest("split-train-a", tenant_id="alpha").model_dump(mode="json"),
    ).status_code == 409


def test_source_family_withdrawal_purges_trajectory_and_split_payloads(tmp_path, monkeypatch):
    import asyncio
    import sqlite3

    monkeypatch.setenv("AGENT_ENV", "test")
    monkeypatch.setenv("AGENT_POLICY", "mock")
    monkeypatch.setenv("AGENT_SANDBOX", "fixture")
    monkeypatch.setenv("AGENT_TRAINER", "offline")
    monkeypatch.setenv("AGENT_PURPOSE_GRANTORS", '{"alpha":["owner"]}')
    db_path = tmp_path / "trajectory-family-withdrawal.sqlite3"
    app = create_app(
        "sqlite+aiosqlite:///" + db_path.as_posix(),
        {"alpha": {"owner": "alpha-owner-token"}},
    )
    from tests.unit.test_trajectory_manifest import make_manifest
    from packages.plane3_flywheel.split_registry import GroupedSplit
    from packages.core.database import Conflict

    owner = {"Authorization": "Bearer alpha-owner-token"}
    products = ("forgeproof", "vaultops", "citedesk", "scottystudio")
    with TestClient(app) as client:
        for family in ("family-train", "family-withdrawn"):
            members = [
                {
                    "product": product,
                    "record_id": f"{family}-{product}",
                    "record_digest": "a" * 64,
                    "record_version": "synthetic-v1",
                }
                for product in products
            ]
            registered = client.post(
                f"/v1/source-families/{family}",
                headers=owner,
                json={
                    "authority_ref": f"synthetic-authority-{family}",
                    "authority_sha256": "b" * 64,
                    "members": members,
                },
            )
            assert registered.status_code == 201, registered.text

        train = make_manifest(
            "family-train-trajectory", tenant_id="alpha", source_family="family-train"
        )
        holdout = make_manifest(
            "family-withdrawn-trajectory", tenant_id="alpha", source_family="family-withdrawn"
        )
        assert client.post(
            "/v1/trajectories", headers=owner, json=train.model_dump(mode="json")
        ).status_code == 201
        assert client.post(
            "/v1/trajectories", headers=owner, json=holdout.model_dump(mode="json")
        ).status_code == 201
        split = client.post(
            "/v1/trajectory-splits",
            headers=owner,
            json={
                "tenant_id": "alpha",
                "split_id": "family-withdrawal-split",
                "trajectory_ids": [train.trajectory_id, holdout.trajectory_id],
                "holdout_source_families": ["family-withdrawn"],
            },
        )
        assert split.status_code == 201, split.text
        split_payload = split.json()["split"]
        asyncio.run(
            app.state.journal.create(
                "alpha",
                "job-family-withdrawal",
                {
                    "job_id": "family-withdrawal-job",
                    "status": "completed",
                    "source_run_ids": [
                        holdout.trajectory_id,
                        "family-withdrawn-citedesk",
                    ],
                    "source_manifest": [
                        {
                            "run_id": holdout.trajectory_id,
                            "source_sha256": "e" * 64,
                            "training_grant_id": "f" * 32,
                            "used_for_update": True,
                        },
                        {
                            "run_id": "family-withdrawn-citedesk",
                            "source_sha256": "a" * 64,
                            "training_grant_id": "e" * 32,
                            "used_for_update": True,
                        },
                    ],
                    "checkpoint": {"checkpoint_id": "synthetic-external-checkpoint"},
                    "rollouts": [{"synthetic": "training payload"}],
                },
            )
        )

        with sqlite3.connect(db_path) as connection:
            connection.execute(
                "INSERT INTO trajectory_manifests "
                "(tenant_id, trajectory_id, manifest_sha256, manifest_json, created_at, purged_at) "
                "VALUES (?, ?, ?, ?, ?, NULL)",
                ("alpha", "legacy-lineage-review", "c" * 64, "{}", datetime.now(timezone.utc).isoformat()),
            )
            connection.execute(
                "INSERT INTO trajectory_splits "
                "(tenant_id, split_id, manifest_sha256, split_json, created_at, purged_at) "
                "VALUES (?, ?, ?, ?, ?, NULL)",
                ("alpha", "legacy-split-review", "d" * 64, "{}", datetime.now(timezone.utc).isoformat()),
            )

        withdrawn = client.post(
            "/v1/source-families/family-withdrawn/withdraw",
            headers=owner,
            json={"reason": "synthetic trajectory lineage withdrawal"},
        )
        assert withdrawn.status_code == 200, withdrawn.text
        result = withdrawn.json()
        assert result["trajectory_manifests_purged"] == 1
        assert result["trajectory_splits_purged"] == 1
        assert result["training_jobs_purged"] == 1
        assert result["trajectory_manifest_lineage_review"]["status"] == "review_required"
        assert result["trajectory_manifest_lineage_review"]["candidate_count"] == 1
        assert result["trajectory_split_lineage_review"]["status"] == "review_required"
        assert result["trajectory_split_lineage_review"]["candidate_count"] == 1
        assert re.fullmatch(
            r"[a-f0-9]{64}",
            result["trajectory_manifest_lineage_review"]["candidate_ids_sha256"],
        )
        assert re.fullmatch(
            r"[a-f0-9]{64}",
            result["trajectory_split_lineage_review"]["candidate_ids_sha256"],
        )
        assert client.get(
            "/v1/trajectories/family-withdrawn-trajectory", headers=owner
        ).status_code == 404
        assert client.get(
            "/v1/trajectory-splits/family-withdrawal-split", headers=owner
        ).status_code == 404
        assert client.get("/v1/trajectories/family-train-trajectory", headers=owner).status_code == 200
        job = asyncio.run(app.state.journal.load("alpha", "job-family-withdrawal"))
        assert job is not None and job[1]["payload_purged"] is True
        assert job[1]["external_checkpoint_deletion"] == "not_verified"
        assert client.post(
            "/v1/trajectories", headers=owner, json=holdout.model_dump(mode="json")
        ).status_code == 409
        replacement = make_manifest(
            "replacement-for-withdrawn-family",
            tenant_id="alpha",
            source_family="family-withdrawn",
        )
        assert client.post(
            "/v1/trajectories", headers=owner, json=replacement.model_dump(mode="json")
        ).status_code == 409
        with pytest.raises(Conflict, match="expired split IDs are tombstoned"):
            asyncio.run(
                app.state.splits.put("alpha", GroupedSplit.model_validate(split_payload))
            )

    with sqlite3.connect(db_path) as connection:
        manifest = connection.execute(
            "SELECT manifest_json, purged_at FROM trajectory_manifests "
            "WHERE tenant_id = ? AND trajectory_id = ?",
            ("alpha", holdout.trajectory_id),
        ).fetchone()
        split_row = connection.execute(
            "SELECT split_json, purged_at FROM trajectory_splits "
            "WHERE tenant_id = ? AND split_id = ?",
            ("alpha", "family-withdrawal-split"),
        ).fetchone()
        legacy_manifest = connection.execute(
            "SELECT manifest_json, purged_at FROM trajectory_manifests "
            "WHERE tenant_id = ? AND trajectory_id = ?",
            ("alpha", "legacy-lineage-review"),
        ).fetchone()
        legacy_split = connection.execute(
            "SELECT split_json, purged_at FROM trajectory_splits "
            "WHERE tenant_id = ? AND split_id = ?",
            ("alpha", "legacy-split-review"),
        ).fetchone()
    assert json.loads(manifest[0]) == {
        "format": "trajectory-withdrawal-tombstone/v1",
        "source_family_id": "family-withdrawn",
    }
    assert manifest[1] is not None
    assert split_row[0] == "{}" and split_row[1] is not None
    assert legacy_manifest == ("{}", None)
    assert legacy_split == ("{}", None)


def test_trajectory_revocation_blocks_future_training_and_revokes_published_job(api):
    import asyncio

    from tests.unit.test_trajectory_manifest import make_manifest
    from tests.support.source_families import register_synthetic_source_family

    asyncio.run(register_synthetic_source_family(
        api.app.state.source_family_registry,
        "alpha",
        "support-case-family-1",
    ))

    run_path = launch(api, "citedesk")
    run_id = run_path.rsplit("/", 1)[1]
    completed = api.post(
        run_path + "/clarify", json={"answers": {"scope": "Verify this source"}}
    )
    assert completed.status_code == 200
    run = api.get(run_path).json()["run"]
    training = {
        "tenant_id": "alpha",
        "base_model": run["model_id"],
        "algorithm": "sft_masked",
        "source_run_ids": [run_id],
    }
    trained = api.post("/v1/rl/jobs", json=training)
    assert trained.status_code == 201, trained.text
    assert trained.json()["checkpoint"]

    proposal = make_manifest(run_id, tenant_id="alpha")
    assert api.post(
        "/v1/trajectories", json=proposal.model_dump(mode="json")
    ).status_code == 201
    assert api.post(
        f"/v1/trajectories/{run_id}/revoke", json={"reason": "Source consent withdrawn"}
    ).status_code == 200

    revoked_job = api.get(f"/v1/rl/jobs/{trained.json()['job_id']}")
    assert revoked_job.status_code == 200
    assert revoked_job.json()["availability"] == "revoked"
    assert revoked_job.json()["checkpoint"] is None
    with api.app.state.training_invalidations.database.connect("alpha") as connection:
        stored_job = connection.execute(
            "SELECT document FROM run_journal WHERE tenant = ? AND id = ?",
            ("alpha", "job-" + trained.json()["job_id"]),
        ).fetchone()["document"]
    if isinstance(stored_job, str):
        stored_job = json.loads(stored_job)
    assert stored_job["payload_purged"] is True
    assert "source_manifest" not in stored_job
    assert api.post("/v1/rl/jobs", json=training).status_code == 409


def test_vaultops_checkpoint_faces_blinded_operator_cases(api, monkeypatch):
    snapshots = {}
    for name in ("tickets", "billing"):
        export = json.loads(
            (ROOT / "apps/web/public/shadow" / f"{name}.json").read_bytes()
        )
        snapshots[name] = export | {"tenant_id": "alpha"}
    snapshots["tickets"]["records"][0]["summary"] = "PRIVATE SUPPORT CONTENT"
    path = launch(api, "citedesk")
    assert api.post(
        path + "/clarify", json={"answers": {"scope": "fixture"}}
    ).is_success
    job = dict(
        tenant_id="alpha",
        base_model="mock-policy-v1",
        algorithm="sft_masked",
        source_run_ids=[path.rsplit("/", 1)[1]],
        vaultops_evaluation=snapshots,
    )
    base = "/v1/vaultops/shadow"
    cases = api.post(base + "/reconcile", json=snapshots).json()["cases"]

    def evaluate(body):
        result = api.post("/v1/rl/jobs", json=body)
        assert result.status_code == 201, result.text
        return result.json()

    assert evaluate(job)["vaultops_evaluation"]["status"] == "awaiting_reviews"
    assessed = [
        next(c for c in cases if c["disposition"] == kind)
        for kind in ("matched", "review")
    ]
    for case in assessed:
        response = api.post(
            base + "/cases/" + case["case_id"] + "/decisions",
            json=dict(
                snapshots=snapshots,
                evidence_hash=case["evidence_hash"],
                expected_revision=0,
                operator="Reviewer",
                decision="review_complete",
                expected_disposition=case["disposition"],
                reason="PRIVATE OPERATOR RATIONALE",
            ),
        )
        assert response.is_success, response.text
    original = api.post(base + "/reconcile", json=snapshots).json()
    pending = evaluate(job | {"source_run_ids": []})["vaultops_evaluation"]
    assert pending["status"] == "awaiting_checkpoint"
    result = evaluate(job)
    report = result["vaultops_evaluation"]
    assert (
        report["suite_sha256"] == pending["suite_sha256"] == digest(report["manifest"])
    )
    assert report["eligible"] == 2 and report["total"] == len(cases)
    assert report["candidate_checkpoint"] == result["checkpoint"]["checkpoint_id"]
    assert report["incumbent"]["macro_mcc"] == 1.0
    assert (
        report["candidate"]["macro_mcc"] == 0.0
        and report["candidate"]["constant_predictions"]
    )
    assert report["status"] == "scored" and len(report["decisions"]) == 2
    for decision in report["decisions"]:
        entry = next(
            e for e in report["manifest"] if e["case_id"] == decision["case_id"]
        )
        assert entry["review_revision"] == 1
        prompt = bytes(decision["prompt_token_ids"]).decode()
        assert digest(prompt) == entry["prompt_sha256"]
        assert all(
            secret not in prompt
            for secret in (
                "PRIVATE",
                "Reviewer",
                entry["case_id"],
                "expected_disposition",
            )
        )
        a, b = decision["choice_token_ids"]
        logits = result["checkpoint"]["logits"]
        assert decision["disposition"] == (
            "review" if logits[a] >= logits[b] else "matched"
        )
    contract = yaml.safe_load((ROOT / "specs/contracts/openapi.yaml").read_bytes())
    jsonschema.validate(
        result,
        {
            "$ref": "#/components/schemas/TrainingResult",
            "components": contract["components"],
        },
    )
    recorded_path = "/v1/rl/jobs/" + result["job_id"]
    assert api.get(recorded_path).json() == result
    assert api.get(recorded_path, headers=BETA).status_code == 404
    assert (
        api.post(
            "/v1/rl/jobs",
            headers=BETA,
            json=job | {"tenant_id": "beta", "source_run_ids": []},
        ).status_code
        == 403
    )
    assert api.post(base + "/reconcile", json=snapshots).json() == original

    changed = json.loads(json.dumps(snapshots))
    case = assessed[0]
    ticket = next(
        t
        for t in changed["tickets"]["records"]
        if t["ticket_id"] == case["tickets"][0]["ticket_id"]
    )
    ticket["summary"] += " revised"
    revised = evaluate(job | {"vaultops_evaluation": changed})["vaultops_evaluation"]
    assert (
        revised["eligible"] == 1
        and revised["candidate"]["per_family"]["review"]["insufficient_support"]
    )
    assert revised["suite_sha256"] != report["suite_sha256"]
    assert api.get(recorded_path).json()["vaultops_evaluation"] == report

    from packages.plane3_flywheel.async_grpo_trainer import OfflineLearner

    async def unavailable(*args):
        raise TimeoutError("sampler unavailable")

    monkeypatch.setattr(OfflineLearner, "candidate_scorer", unavailable)
    failure = evaluate(job)
    assert failure["checkpoint"] == result["checkpoint"]
    assert failure["vaultops_evaluation"]["status"] == "scoring_failed"
    assert "decisions" not in failure["vaultops_evaluation"]


@pytest.mark.parametrize(
    "product", ["forgeproof", "vaultops", "citedesk", "scottystudio"]
)
def test_verified_fixtures_and_sse_replay(api, product):
    path = launch(api, product)
    answer = dict(answers={"scope": "Use the supplied fixture"})
    assert api.post(path + "/clarify", json=answer).status_code == 200
    if product == "vaultops":
        assert (
            api.post(
                path + "/approve",
                json=dict(turn_id="refund-1", decision="approve_once"),
            ).status_code
            == 409
        )
        block = dict(
            turn_id="refund-1", decision="block_and_create_rule", note="Review refunds"
        )
        for _ in range(2):
            assert api.post(path + "/approve", json=block).status_code == 200
        assert api.get(path).json()["draft_rule"]["status"] == "draft"
    proof = api.get(path).json()["proof"]
    assert proof and proof["verified"]
    schemas = ROOT / "specs" / "contracts"
    jsonschema.validate(
        proof, json.loads((schemas / "proof-bundle.schema.json").read_bytes())
    )
    r = api.get(path + "/stream")
    assert r.headers["content-type"].startswith("text/event-stream")
    events = [
        json.loads(line[6:])
        for line in r.text.splitlines()
        if line.startswith("data: ")
    ]
    for e in events:
        jsonschema.validate(
            e, json.loads((schemas / "sse-events.schema.json").read_bytes())
        )
    assert [e["type"] for e in events][:2] == ["clarification_needed", "plan_proposed"]
    assert events[-1]["payload"]["proof"] == proof
    replay = api.get(path + "/stream", headers={"Last-Event-ID": str(len(events) - 1)})
    assert replay.text.count("data: ") == 1


def test_proxy_scoping_revocation_and_training(api, monkeypatch):
    original = SecurityProxy.build_sandbox_env
    issued = {}

    def capture(self, run_id):
        issued.update(original(self, run_id))
        return issued

    monkeypatch.setattr(SecurityProxy, "build_sandbox_env", capture)
    path = launch(api, "vaultops")
    key = path.rsplit("/", 1)[1]
    assert api.get(path, headers=BETA).status_code == 404
    assert api.get(path + "/stream", headers=BETA).status_code == 404
    assert (
        api.post(path + "/clarify", json={"answers": {"scope": "Dry run"}}).status_code
        == 200
    )
    call = dict(
        run_id=key,
        connector="stripe",
        action="refund.create",
        params={"charge_id": "ch_123", "amount_cents": 500000},
    )
    headers = {"X-Run-Token": issued["RUN_TOKEN"], "X-Tenant-ID": "alpha"}
    assert (
        api.post("/v1/proxy/execute", headers=headers, json=call).json()["verdict"]
        == "pause_approval"
    )
    assert (
        api.post(
            "/v1/proxy/execute", headers=headers | {"X-Run-Token": "invalid"}, json=call
        ).status_code
        == 403
    )
    assert (
        api.post(
            "/v1/proxy/execute", headers=headers, json=call | {"connector": "unknown"}
        ).json()["verdict"]
        == "block"
    )
    approved = {
        "turn_id": "refund-1",
        "decision": "edit_and_approve",
        "edited_args": {"charge_id": "ch_123", "amount_cents": 125},
    }
    for _ in range(2):
        assert api.post(path + "/approve", json=approved).status_code == 200
    assert api.get(path).json()["proof"]["evidence"]["after_cents"] == 125
    assert api.post("/v1/proxy/execute", headers=headers, json=call).status_code == 403
    job = dict(
        tenant_id="alpha",
        base_model="mock-policy-v1",
        algorithm="sft_masked",
        source_run_ids=[key],
    )
    result = api.post("/v1/rl/jobs", json=job)
    assert result.status_code == 201 and result.json()["checkpoint"]["step"] == 1
    snapshots = {
        name: json.loads((ROOT / "apps/web/public/shadow" / f"{name}.json").read_bytes()) | {"tenant_id": "alpha"}
        for name in ("tickets", "billing")
    }
    overlap = api.post("/v1/rl/jobs", json=job | {"vaultops_evaluation": snapshots})
    assert overlap.status_code == 422 and "disjoint" in overlap.json()["detail"]
    manifest = result.json()["source_manifest"]
    assert (
        len(manifest) == 1
        and manifest[0]["run_id"] == key
        and manifest[0]["used_for_update"]
    )
    assert manifest[0]["lineage"]["tokenizer_revision"] == "utf8-bytes-v1"
    events = [
        json.loads(line[6:])
        for line in api.get(path + "/stream").text.splitlines()
        if line.startswith("data: ")
    ]
    turns = [
        event["payload"]["turn"]
        for event in events
        if event["type"] == "turn_completed"
    ]
    assert manifest[0]["turns_sha256"] == digest(turns)
    assert manifest[0]["proof_sha256"] == digest(api.get(path).json()["proof"])
    incomplete = api.post("/v1/rl/jobs", json=job | {"algorithm": "sync_grpo"}).json()
    assert (
        incomplete["status"] == "awaiting_samples" and incomplete["max_staleness"] == 0
    )
    assert not incomplete["source_manifest"][0]["used_for_update"]
    contract = yaml.safe_load((ROOT / "specs/contracts/openapi.yaml").read_bytes())
    job_path = "/v1/rl/jobs/" + result.json()["job_id"]
    recorded = api.get(job_path)
    assert recorded.status_code == 200 and recorded.json() == result.json()
    jsonschema.validate(
        recorded.json(),
        {
            "$ref": "#/components/schemas/TrainingResult",
            "components": contract["components"],
        },
    )
    assert api.get(job_path, headers=BETA).status_code == 404
    assert (
        api.post(
            "/v1/rl/jobs", json=job | {"tenant_id": "beta"}, headers=BETA
        ).status_code
        == 404
    )


@pytest.mark.parametrize(
    "change", ["legacy", "tokenizer_revision", "base_checkpoint", "behavior_checkpoint"]
)
def test_training_rejects_unknown_or_conflicting_lineage(api, monkeypatch, change):
    from packages.core.policy import MockPolicy

    def verified_run():
        path = launch(api, "citedesk")
        answer = api.post(
            path + "/clarify", json={"answers": {"scope": "Use the supplied evidence"}}
        )
        assert answer.status_code == 200 and api.get(path).json()["proof"]["verified"]
        return path.rsplit("/", 1)[1]

    first = verified_run()
    sample = MockPolicy.sample

    async def sample_changed(self, *args, **kwargs):
        turn = await sample(self, *args, **kwargs)
        lineage = (
            None
            if change == "legacy"
            else turn.lineage.model_copy(update={change: "different"})
        )
        return turn.model_copy(update={"lineage": lineage})

    monkeypatch.setattr(MockPolicy, "sample", sample_changed)
    second = verified_run()
    request = dict(
        tenant_id="alpha",
        base_model=MockPolicy.model_id,
        algorithm="sft_masked",
        source_run_ids=[first, second],
    )
    result = api.post("/v1/rl/jobs", json=request)
    assert result.status_code == 422
    assert (
        api.post(
            "/v1/rl/jobs", json=request | {"source_run_ids": [first, first]}
        ).json()["checkpoint"]["step"]
        == 1
    )


def test_concurrent_forgeproof_transactions(api):
    from concurrent.futures import ThreadPoolExecutor

    paths = [launch(api, "forgeproof") for _ in range(2)]

    def verify(path):
        response = api.post(
            path + "/clarify", json={"answers": {"scope": "Keep explicit zero"}}
        )
        assert response.status_code == 200, response.text
        return api.get(path).json()["proof"]

    with ThreadPoolExecutor(max_workers=2) as pool:
        proofs = list(pool.map(verify, paths))
    assert all(p["verified"] for p in proofs)
    assert len({p["run_id"] for p in proofs}) == 2
