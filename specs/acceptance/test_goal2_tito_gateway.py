"""Red-Green Acceptance Tests for Goal 2 (ADR-009): Real TITO Gateway & Contextual Learner."""
from __future__ import annotations

import pytest


def test_tito_gateway_captures_exact_token_ids_and_kv_hit_ratio():
    """Gateway must capture exact token_ids + logprobs + lineage and compute token-exact KV hit ratio."""
    from packages.plane2_verification.tito_gateway import TitoGateway  # noqa: PLC0415

    gw = TitoGateway(provider="vllm", base_checkpoint="qwen3.5-4b", tokenizer_revision="tok-v1")
    turn0 = gw.record_completion(
        run_id="run-gw-1",
        turn_index=0,
        policy_version=1,
        prompt_token_ids=[10, 20, 30, 40],
        output_token_ids=[50, 60],
        sampling_logprobs=[-0.2, -0.3],
    )
    turn1 = gw.record_completion(
        run_id="run-gw-1",
        turn_index=1,
        policy_version=1,
        prompt_token_ids=[10, 20, 30, 40, 50, 60, 70, 80],
        output_token_ids=[90],
        sampling_logprobs=[-0.1],
    )
    assert turn0["lineage"]["tokenizer_revision"] == "tok-v1"
    assert turn1["extends_prev_turn"] is True
    assert turn1["kv_cache_hit_ratio"] == pytest.approx(6 / 8, rel=1e-3)


def test_tito_gateway_rejects_text_only_response():
    """Text-only responses lacking exact TITO token arrays must be rejected."""
    from packages.plane2_verification.tito_gateway import TitoGateway, TitoContractError  # noqa: PLC0415

    gw = TitoGateway(provider="openai", base_checkpoint="gpt-5", tokenizer_revision="tok-v2")
    with pytest.raises(TitoContractError):
        gw.ingest_upstream_response(run_id="run-bad", payload={"choices": [{"message": {"content": "hi"}}]})


def test_contextual_learner_beats_constant_baseline_on_holdout():
    """Contextual learner must outperform a constant/uniform baseline on held-out labeled cases."""
    from packages.plane3_flywheel.contextual_learner import ContextualPolicyLearner  # noqa: PLC0415

    train_cases = [
        {"features": {"discrepancy_cents": 4000, "duplicate_ticket": 1}, "label": "needs_review"},
        {"features": {"discrepancy_cents": 2500, "duplicate_ticket": 1}, "label": "needs_review"},
        {"features": {"discrepancy_cents": 0, "duplicate_ticket": 0}, "label": "matched"},
        {"features": {"discrepancy_cents": 0, "duplicate_ticket": 0}, "label": "matched"},
    ] * 10
    holdout_cases = [
        {"features": {"discrepancy_cents": 3000, "duplicate_ticket": 1}, "label": "needs_review"},
        {"features": {"discrepancy_cents": 0, "duplicate_ticket": 0}, "label": "matched"},
        {"features": {"discrepancy_cents": 1500, "duplicate_ticket": 1}, "label": "needs_review"},
        {"features": {"discrepancy_cents": 0, "duplicate_ticket": 0}, "label": "matched"},
    ]
    learner = ContextualPolicyLearner(seed=42)
    report = learner.fit_and_evaluate(train_cases=train_cases, holdout_cases=holdout_cases)
    assert report["candidate_minus_baseline_nll"] < -0.1
    assert report["holdout_mcc"] > 0.7
