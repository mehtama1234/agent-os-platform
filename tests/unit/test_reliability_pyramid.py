"""Unit tests for ADR-250 pass^k consecutive-run reliability & 3-tier eval pyramid."""

from __future__ import annotations

import math

import pytest

from packages.plane2_verification.reliability import (
    EVIDENCE_CLASS,
    EXTERNAL_M5_ACCEPTANCE,
    compute_pass_at_k,
    compute_pass_power_k,
    evaluate_three_tier_pyramid,
    evaluate_trial_matrix,
)


def test_pass_at_k_vs_pass_power_k_exact_math() -> None:
    p = 0.70
    k = 5
    pass_at_5 = compute_pass_at_k(p, k)
    pass_power_5 = compute_pass_power_k(p, k)

    assert pass_at_5 == pytest.approx(0.99757, abs=1e-9)
    assert pass_power_5 == pytest.approx(0.16807, abs=1e-9)
    assert pass_at_5 - pass_power_5 == pytest.approx(0.8295, abs=1e-9)

    assert compute_pass_at_k(0.0, 5) == 0.0
    assert compute_pass_power_k(0.0, 5) == 0.0
    assert compute_pass_at_k(1.0, 5) == 1.0
    assert compute_pass_power_k(1.0, 5) == 1.0


@pytest.mark.parametrize("bad_p", [-0.01, 1.01, math.nan, math.inf, -math.inf, True])
def test_pass_metrics_reject_invalid_probability(bad_p: object) -> None:
    with pytest.raises(ValueError):
        compute_pass_at_k(bad_p, 3)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        compute_pass_power_k(bad_p, 3)  # type: ignore[arg-type]


@pytest.mark.parametrize("bad_k", [0, -1, -5, 1.5, True])
def test_pass_metrics_reject_invalid_k(bad_k: object) -> None:
    with pytest.raises(ValueError):
        compute_pass_at_k(0.8, bad_k)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        compute_pass_power_k(0.8, bad_k)  # type: ignore[arg-type]


def test_evaluate_trial_matrix_empirical_all_k_vs_any_k() -> None:
    # 4 tasks x 3 trials:
    # - Task 0: all 3 pass (counts for both pass@3 and pass^3)
    # - Task 1: 2 of 3 pass (counts for pass@3 only)
    # - Task 2: 1 of 3 pass (counts for pass@3 only)
    # - Task 3: 0 of 3 pass (counts for neither)
    matrix = [
        [True, True, True],
        [True, False, True],
        [False, True, False],
        [False, False, False],
    ]
    report = evaluate_trial_matrix(matrix, k=3)

    assert report["k"] == 3
    assert report["task_count"] == 4
    assert report["pass_at_k"] == pytest.approx(0.75)
    assert report["pass_power_k"] == pytest.approx(0.25)
    assert report["mean_per_trial_rate"] == pytest.approx(6 / 12)
    assert report["reliability_gap"] == pytest.approx(0.50)
    assert report["evidence_class"] == EVIDENCE_CLASS == "repository_local_only"
    assert report["external_m5_acceptance"] == EXTERNAL_M5_ACCEPTANCE == "not_established"


def test_evaluate_trial_matrix_rejects_invalid_inputs() -> None:
    with pytest.raises(ValueError):
        evaluate_trial_matrix([], k=2)
    with pytest.raises(ValueError):
        evaluate_trial_matrix([[True]], k=2)
    with pytest.raises(ValueError):
        evaluate_trial_matrix([[1, 0]], k=2)  # type: ignore[list-item]


def test_three_tier_pyramid_catches_rubber_stamp_judge() -> None:
    families = ["terminal_crash", "schema_error", "ux_friction"]
    ground_truth = [
        ["terminal_crash"],
        ["schema_error"],
        ["ux_friction"],
        [],
        [],
        [],
    ]
    tier1_flags = [
        ["terminal_crash"],
        ["schema_error"],
        [],
        [],
        [],
        [],
    ]
    # Rubber-stamp judge predicts no defects on every case (constant predictions).
    rubber_stamp_predictions: list[list[str]] = [[] for _ in ground_truth]

    report = evaluate_three_tier_pyramid(
        families=families,
        terminal_family="terminal_crash",
        ground_truth_defects=ground_truth,
        tier1_deterministic_flags=tier1_flags,
        tier2_judge_predictions=rubber_stamp_predictions,
        tier3_escalated_indices=[2],
        tier3_human_findings={2: ["ux_friction"]},
        min_judge_mcc=0.5,
    )

    assert report["judge_calibrated"] is False
    assert report["promotion_allowed"] is False
    assert report["tier2"]["constant_predictions"] is True
    assert report["tier2"]["macro_mcc"] == pytest.approx(0.0)
    assert "judge_constant_predictions" in report["promotion_block_reasons"]
    assert "judge_macro_mcc_below_threshold" in report["promotion_block_reasons"]
    # Tier 1 + Tier 3 still caught all 3 defects without trusting the uncalibrated judge.
    assert report["total_defect_recall"] == pytest.approx(1.0)
    assert report["evidence_class"] == "repository_local_only"
    assert report["external_m5_acceptance"] == "not_established"


def test_three_tier_pyramid_passes_calibrated_judge_and_computes_recall_and_savings() -> None:
    families = ["terminal_crash", "schema_error", "ux_friction"]
    ground_truth = [
        ["terminal_crash"],
        ["schema_error"],
        ["ux_friction"],
        ["ux_friction"],
        [],
        [],
        [],
        [],
        [],
        [],
    ]
    # Tier 1 catches deterministic crashes and schema errors.
    tier1_flags = [
        ["terminal_crash"],
        ["schema_error"],
        [],
        [],
        [],
        [],
        [],
        [],
        [],
        [],
    ]
    # Calibrated Tier 2 judge accurately flags terminal_crash, schema_error, and case 2 ux_friction
    # (misses borderline case 3, which is escalated to Tier 3 human review).
    calibrated_judge = [
        ["terminal_crash"],
        ["schema_error"],
        ["ux_friction"],
        [],
        [],
        [],
        [],
        [],
        [],
        [],
    ]

    report = evaluate_three_tier_pyramid(
        families=families,
        terminal_family="terminal_crash",
        ground_truth_defects=ground_truth,
        tier1_deterministic_flags=tier1_flags,
        tier2_judge_predictions=calibrated_judge,
        tier3_escalated_indices=[3],
        tier3_human_findings={3: ["ux_friction"]},
        min_judge_mcc=0.5,
        tier1_unit_cost=0.01,
        tier2_unit_cost=0.09,
        tier3_human_unit_cost=10.0,
    )

    assert report["judge_calibrated"] is True
    assert report["promotion_allowed"] is True
    assert report["promotion_block_reasons"] == []
    assert report["tier2"]["macro_mcc"] > 0.8
    assert report["total_ground_truth_defects"] == 4
    assert report["total_recalled_defects"] == 4
    assert report["total_defect_recall"] == pytest.approx(1.0)

    # Full human review: 10 * $10 = $100.
    # Pyramid cost: 10 * $0.01 + 10 * $0.09 + 1 * $10 = $11.00 -> 89% cost savings.
    assert report["full_human_review_cost"] == pytest.approx(100.0)
    assert report["pyramid_total_cost"] == pytest.approx(11.0)
    assert report["review_cost_savings_amount"] == pytest.approx(89.0)
    assert report["review_cost_savings_ratio"] == pytest.approx(0.89)
    assert report["human_review_reduction_ratio"] == pytest.approx(0.90)
    assert report["evidence_class"] == "repository_local_only"
    assert report["external_m5_acceptance"] == "not_established"
