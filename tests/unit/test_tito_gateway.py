"""Unit and standalone FastAPI router tests for Track 2 (ADR-009): TITO Gateway & Contextual Learner."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
from uuid import uuid4

from apps.api.tito_gateway import reset_gateway, router
from packages.plane2_verification.tito_gateway import (
    InferenceCapabilities,
    TitoContractError,
    TitoGateway,
)
from packages.plane3_flywheel.contextual_learner import ContextualPolicyLearner


def _make_client() -> TestClient:
    reset_gateway(
        provider="vllm",
        base_checkpoint="qwen3.5-4b",
        tokenizer_revision="tok-v1",
    )
    app = FastAPI()
    app.include_router(router)
    class PurposeLedger:
        def __init__(self):
            self.records = {}
        def get(self, tenant, grant_id):
            return self.records.get((tenant or "demo", grant_id))
    app.state.purpose_consents = PurposeLedger()
    return TestClient(app)


def _authorize_capture(client, path, body):
    body = {**body, "source_ref": "synthetic-tito-source"}
    prepared = client.post(path + "/prepare", json=body)
    assert prepared.status_code == 200, prepared.text
    digest = prepared.json()["source_sha256"]
    ids = {purpose: uuid4().hex for purpose in prepared.json()["purposes_required"]}
    for purpose, grant_id in ids.items():
        client.app.state.purpose_consents.records[("demo", grant_id)] = {
            "status": "active", "purpose": purpose, "source_ref": body["source_ref"],
            "source_sha256": digest,
        }
    return {**body, "inference_grant_id": ids["inference"],
            "provider_processing_grant_id": ids["provider_processing"],
            "retention_grant_id": ids["retention"]}


def test_tito_gateway_lineage_immutability_and_prefix_overlap():
    gw = TitoGateway(
        provider="vllm",
        base_checkpoint="qwen3.5-4b",
        tokenizer_revision="tok-v1",
        sampling_checkpoint="qwen3.5-4b-step12",
    )
    turn0 = gw.record_completion(
        run_id="run-1",
        turn_index=0,
        policy_version=2,
        prompt_token_ids=[1, 2, 3, 4],
        output_token_ids=[5, 6],
        sampling_logprobs=[-0.25, -0.4],
    )
    assert turn0["extends_prev_turn"] is False
    assert turn0["kv_cache_hit_ratio"] == 0.0
    assert turn0["lineage"]["sampling_checkpoint"] == "qwen3.5-4b-step12"

    # Mutating returned dict must not corrupt stored journal or lineage.
    turn0["lineage"]["tokenizer_revision"] = "corrupted"
    turn0["prompt_token_ids"].append(999)

    turn1 = gw.record_completion(
        run_id="run-1",
        turn_index=1,
        policy_version=2,
        prompt_token_ids=[1, 2, 3, 4, 5, 6, 7, 8],
        output_token_ids=[9],
        sampling_logprobs=[-0.1],
    )
    assert turn1["extends_prev_turn"] is True
    assert turn1["lcp_tokens"] == 6
    assert turn1["kv_cache_hit_ratio"] == pytest.approx(6 / 8, rel=1e-6)

    # Prefix-busting header mutation breaks extends_prev_turn and drops KV hit ratio.
    turn2 = gw.record_completion(
        run_id="run-1",
        turn_index=2,
        policy_version=2,
        prompt_token_ids=[1, 2, 999, 4, 5, 6, 7, 8, 9, 10],
        output_token_ids=[11],
        sampling_logprobs=[-0.2],
    )
    assert turn2["extends_prev_turn"] is False
    assert turn2["lcp_tokens"] == 2
    assert turn2["kv_cache_hit_ratio"] == pytest.approx(2 / 10, rel=1e-6)

    telemetry = gw.get_run_telemetry("run-1")
    assert telemetry["turn_count"] == 3
    assert telemetry["lineage"]["tokenizer_revision"] == "tok-v1"
    assert telemetry["all_extensions_valid"] is False
    assert telemetry["mean_kv_cache_hit_ratio"] == pytest.approx((0.75 + 0.2) / 2, rel=1e-6)


def test_tito_gateway_policy_version_change_breaks_extension():
    gw = TitoGateway(provider="sglang", base_checkpoint="qwen3.5-4b", tokenizer_revision="tok-v1")
    gw.record_completion(
        run_id="run-ver",
        turn_index=0,
        policy_version=1,
        prompt_token_ids=[10, 20],
        output_token_ids=[30],
        sampling_logprobs=[-0.1],
    )
    turn1 = gw.record_completion(
        run_id="run-ver",
        turn_index=1,
        policy_version=2,
        prompt_token_ids=[10, 20, 30, 40],
        output_token_ids=[50],
        sampling_logprobs=[-0.1],
    )
    # Token prefix still overlaps for KV cache, but policy version changed so sequence cannot stitch.
    assert turn1["kv_cache_hit_ratio"] == pytest.approx(3 / 4, rel=1e-6)
    assert turn1["extends_prev_turn"] is False


def test_tito_gateway_validation_and_upstream_ingestion():
    gw = TitoGateway(provider="vllm", base_checkpoint="qwen3.5-4b", tokenizer_revision="tok-v1")

    with pytest.raises(TitoContractError):
        gw.ingest_upstream_response(
            run_id="run-text-only",
            payload={"choices": [{"message": {"content": "hello world"}}]},
        )

    with pytest.raises(TitoContractError):
        gw.record_completion(
            run_id="run-bad-lp",
            turn_index=0,
            policy_version=1,
            prompt_token_ids=[1, 2],
            output_token_ids=[3],
            sampling_logprobs=[0.5],  # Positive logprob is invalid
        )

    with pytest.raises(TitoContractError):
        gw.record_completion(
            run_id="run-bad-len",
            turn_index=0,
            policy_version=1,
            prompt_token_ids=[1, 2],
            output_token_ids=[3, 4],
            sampling_logprobs=[-0.1],
        )

    # Valid OpenAI/vLLM-compatible payload with exact token_ids and logprobs content.
    ingested = gw.ingest_upstream_response(
        run_id="run-vllm",
        payload={
            "prompt_token_ids": [10, 20, 30],
            "policy_version": 3,
            "choices": [
                {
                    "logprobs": {
                        "content": [
                            {"token_id": 40, "logprob": -0.15},
                            {"token_id": 50, "logprob": -0.25},
                        ]
                    }
                }
            ],
        },
    )
    assert ingested["output_token_ids"] == [40, 50]
    assert ingested["sampling_logprobs"] == [-0.15, -0.25]
    assert ingested["policy_version"] == 3
    assert ingested["tito_eligible"] is False
    assert ingested["capture_source"] == "caller_payload"


def test_tito_eligibility_requires_trusted_capabilities_and_provider_metadata():
    capabilities = InferenceCapabilities(
        exact_prompt_token_ids=True,
        exact_sampled_token_ids=True,
        aligned_sampling_logprobs=True,
        request_id=True,
        idempotent_request_retries=True,
        tokenizer_revision="tok-v1",
    )
    gw = TitoGateway(
        provider="vllm-adapter",
        base_checkpoint="model@sha256:abc",
        tokenizer_revision="tok-v1",
        capabilities=capabilities,
    )
    payload = {
        "id": "req_123",
        "tokenizer_revision": "tok-v1",
        "usage": {"prompt_tokens": 2, "completion_tokens": 1},
        "prompt_token_ids": [1, 2],
        "choices": [
            {
                "finish_reason": "stop",
                "token_ids": [3],
                "sampling_logprobs": [-0.2],
            }
        ],
    }
    client_capture = gw.ingest_upstream_response("run-client", payload)
    assert client_capture["tito_eligible"] is False
    assert client_capture["eligibility_reason"] == "capture did not come from a trusted provider adapter"

    verified_capture = gw.ingest_upstream_response(
        "run-proxy", payload, trusted_provider=True
    )
    assert verified_capture["tito_eligible"] is True
    assert verified_capture["request_id"] == "req_123"
    assert verified_capture["finish_reason"] == "stop"
    assert verified_capture["usage"]["completion_tokens"] == 1

    wrong_tokenizer = gw.ingest_upstream_response(
        "run-wrong-tokenizer",
        payload | {"tokenizer_revision": "other"},
        trusted_provider=True,
    )
    assert wrong_tokenizer["tito_eligible"] is False


def test_contextual_learner_determinism_and_multiclass_uplift():
    train_cases = [
        {"features": {"discrepancy_cents": 5000, "tier": "vip"}, "label": "escalate"},
        {"features": {"discrepancy_cents": 1200, "tier": "standard"}, "label": "review"},
        {"features": {"discrepancy_cents": 0, "tier": "standard"}, "label": "matched"},
    ] * 12
    holdout_cases = [
        {"features": {"discrepancy_cents": 4800, "tier": "vip"}, "label": "escalate"},
        {"features": {"discrepancy_cents": 1500, "tier": "standard"}, "label": "review"},
        {"features": {"discrepancy_cents": 0, "tier": "standard"}, "label": "matched"},
        {"features": {"discrepancy_cents": 5200, "tier": "vip"}, "label": "escalate"},
        {"features": {"discrepancy_cents": 1000, "tier": "standard"}, "label": "review"},
        {"features": {"discrepancy_cents": 0, "tier": "standard"}, "label": "matched"},
    ]

    report_a = ContextualPolicyLearner(seed=42).fit_and_evaluate(train_cases, holdout_cases)
    report_b = ContextualPolicyLearner(seed=42).fit_and_evaluate(train_cases, holdout_cases)

    assert report_a == report_b
    assert report_a["candidate_minus_baseline_nll"] < -0.5
    assert report_a["holdout_mcc"] > 0.8
    assert len(report_a["predictions"]) == len(holdout_cases)
    assert all(p["correct"] for p in report_a["predictions"])


def test_fastapi_tito_router_end_to_end():
    client = _make_client()

    r0 = client.post(
        "/v1/tito/turns",
        json=_authorize_capture(client, "/v1/tito/turns", {
            "run_id": "run-api-1",
            "turn_index": 0,
            "policy_version": 1,
            "prompt_token_ids": [10, 20, 30, 40],
            "output_token_ids": [50, 60],
            "sampling_logprobs": [-0.2, -0.3],
        }),
    )
    assert r0.status_code == 200
    assert r0.headers["cache-control"] == "no-store"
    assert len(r0.json()["purpose_grant_bindings"]) == 3
    assert r0.json()["lineage"]["tokenizer_revision"] == "tok-v1"

    r1 = client.post(
        "/v1/tito/turns",
        json=_authorize_capture(client, "/v1/tito/turns", {
            "run_id": "run-api-1",
            "turn_index": 1,
            "policy_version": 1,
            "prompt_token_ids": [10, 20, 30, 40, 50, 60, 70, 80],
            "output_token_ids": [90],
            "sampling_logprobs": [-0.1],
        }),
    )
    assert r1.status_code == 200
    assert r1.json()["extends_prev_turn"] is True
    assert r1.json()["kv_cache_hit_ratio"] == pytest.approx(6 / 8, rel=1e-3)

    run_resp = client.get("/v1/tito/runs/run-api-1")
    assert run_resp.status_code == 200
    body = run_resp.json()
    assert body["turn_count"] == 2
    assert body["all_extensions_valid"] is True
    assert body["mean_kv_cache_hit_ratio"] == pytest.approx(0.75, rel=1e-3)

    # Text-only upstream ingestion must be rejected with 422.
    bad_payload = {
        "run_id": "run-api-bad",
        "payload": {"choices": [{"message": {"content": "text-only"}}]},
    }
    bad_resp = client.post(
        "/v1/tito/ingest",
        json=_authorize_capture(client, "/v1/tito/ingest", bad_payload),
    )
    assert bad_resp.status_code == 422
    assert "Text-only" in bad_resp.json()["detail"]

    ingest_body = {
        "run_id": "run-api-ingest-authorized",
        "payload": {
            "prompt_token_ids": [10, 20],
            "output_token_ids": [30],
            "sampling_logprobs": [-0.1],
            "tokenizer_revision": "tok-v1",
        },
    }
    ingest = client.post(
        "/v1/tito/ingest",
        json=_authorize_capture(client, "/v1/tito/ingest", ingest_body),
    )
    assert ingest.status_code == 200, ingest.text
    assert ingest.headers["cache-control"] == "no-store"
    assert len(ingest.json()["purpose_grant_bindings"]) == 3

    # Contextual learner endpoint returns NLL/MCC uplift.
    eval_resp = client.post(
        "/v1/tito/contextual-learner/evaluate",
        json={"seed": 42, "use_demo_dataset": True},
    )
    assert eval_resp.status_code == 200
    eval_body = eval_resp.json()
    assert eval_body["candidate_minus_baseline_nll"] < -0.1
    assert eval_body["holdout_mcc"] > 0.7
    assert len(eval_body["predictions"]) == 4
