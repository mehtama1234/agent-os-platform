"""Unit tests for ADR-253 Plane 3 pass^k + 3-tier evaluation pyramid promotion gate."""

from __future__ import annotations

import math

import pytest

from packages.plane3_flywheel.promotion_gate import (
    PromotionThresholds,
    evaluate_promotion_readiness,
)

ERROR_FAMILIES = ["terminal_crash", "schema_error", "ux_friction"]


def _calibrated_pyramid_inputs() -> dict[str, object]:
    """Build a 10-case batch with calibrated Tier 2 judge and 100% defect recall."""
    judge_labels = [
        "terminal_crash",
        "schema_error",
        "ux_friction",
        "ux_friction",
        "clean",
        "clean",
        "clean",
        "clean",
        "clean",
        "clean",
    ]
    actual_defects = [True, True, True, True, False, False, False, False, False, False]
    tier1_flags = [True, True, False, False, False, False, False, False, False, False]
    # Calibrated judge catches cases 0, 1, 2; case 3 is escalated to Tier 3 human review.
    judge_predictions = [
        "terminal_crash",
        "schema_error",
        "ux_friction",
        "clean",
        "clean",
        "clean",
        "clean",
        "clean",
        "clean",
        "clean",
    ]
    return {
        "tier1_flags": tier1_flags,
        "judge_predictions": judge_predictions,
        "judge_labels": judge_labels,
        "error_families": ERROR_FAMILIES,
        "human_reviewed_indices": [3],
        "actual_defects": actual_defects,
    }


def test_blocks_high_pass_at_k_with_low_pass_power_k() -> None:
    # 10 tasks x 5 trials: every task passes at least once (pass@5 = 1.0 >= 0.99),
    # yet only 2 of 10 tasks pass all 5 consecutive runs (pass^5 = 0.20 < 0.80).
    trial_outcomes = [
        [True, True, True, True, True],
        [True, True, True, True, True],
        [True, True, True, True, False],
        [True, True, False, True, True],
        [True, False, True, True, True],
        [False, True, True, True, True],
        [True, True, False, True, False],
        [True, False, True, False, True],
        [False, True, True, False, True],
        [True, False, False, True, True],
    ]
    pyramid_inputs = _calibrated_pyramid_inputs()

    report = evaluate_promotion_readiness(
        candidate_id="cand_flaky_001",
        trial_outcomes=trial_outcomes,
        k=5,
        regressions=0,
        **pyramid_inputs,  # type: ignore[arg-type]
    )

    assert report["pass_at_k"] >= 0.99
    assert report["pass_power_k"] < 0.80
    assert report["promotion_allowed"] is False
    assert report["blocking_reasons"] == ["pass_power_k_below_threshold"]
    assert report["evidence_class"] == "repository_local_only"
    assert report["external_m5_acceptance"] == "not_established"
    assert report["hosted_release_authorized"] is False


def test_blocks_rubber_stamp_judge_with_high_accuracy_low_mcc() -> None:
    # 10 tasks x 3 trials: 100% consecutive-run stability.
    trial_outcomes = [[True, True, True] for _ in range(10)]
    judge_labels = [
        "terminal_crash",
        "ux_friction",
        "clean",
        "clean",
        "clean",
        "clean",
        "clean",
        "clean",
        "clean",
        "clean",
    ]
    actual_defects = [True, True, False, False, False, False, False, False, False, False]
    tier1_flags = [True, False, False, False, False, False, False, False, False, False]
    # Rubber-stamp judge predicts "clean" on every case: high raw accuracy (>= 80%),
    # but constant predictions and Macro-MCC = 0.0.
    rubber_stamp_predictions = ["clean"] * len(judge_labels)

    report = evaluate_promotion_readiness(
        candidate_id="cand_rubber_stamp_002",
        trial_outcomes=trial_outcomes,
        k=3,
        tier1_flags=tier1_flags,
        judge_predictions=rubber_stamp_predictions,
        judge_labels=judge_labels,
        error_families=ERROR_FAMILIES,
        human_reviewed_indices=[1],
        actual_defects=actual_defects,
        regressions=0,
    )

    assert report["judge_macro_accuracy"] >= 0.80
    assert report["judge_macro_mcc"] == pytest.approx(0.0)
    assert report["judge_calibrated"] is False
    assert report["total_defect_recall"] == pytest.approx(1.0)
    assert report["promotion_allowed"] is False
    assert report["blocking_reasons"] == ["judge_uncalibrated"]
    assert report["evidence_class"] == "repository_local_only"
    assert report["external_m5_acceptance"] == "not_established"
    assert report["hosted_release_authorized"] is False


def test_blocks_when_regressions_detected() -> None:
    trial_outcomes = [[True, True, True] for _ in range(10)]
    pyramid_inputs = _calibrated_pyramid_inputs()

    report = evaluate_promotion_readiness(
        candidate_id="cand_regressed_003",
        trial_outcomes=trial_outcomes,
        k=3,
        regressions=1,
        **pyramid_inputs,  # type: ignore[arg-type]
    )

    assert report["promotion_allowed"] is False
    assert report["blocking_reasons"] == ["regressions_detected"]
    assert report["regressions"] == 1
    assert report["evidence_class"] == "repository_local_only"
    assert report["external_m5_acceptance"] == "not_established"
    assert report["hosted_release_authorized"] is False


def test_blocks_when_defect_recall_below_threshold() -> None:
    trial_outcomes = [[True, True, True] for _ in range(10)]
    pyramid_inputs = _calibrated_pyramid_inputs()
    # Remove Tier 3 escalation on case 3 -> only 3 of 4 defects recalled (0.75 < 0.85).
    pyramid_inputs["human_reviewed_indices"] = []

    report = evaluate_promotion_readiness(
        candidate_id="cand_low_recall_004",
        trial_outcomes=trial_outcomes,
        k=3,
        regressions=0,
        **pyramid_inputs,  # type: ignore[arg-type]
    )

    assert report["judge_calibrated"] is True
    assert report["total_defect_recall"] == pytest.approx(0.75)
    assert report["promotion_allowed"] is False
    assert report["blocking_reasons"] == ["defect_recall_below_threshold"]
    assert report["evidence_class"] == "repository_local_only"
    assert report["external_m5_acceptance"] == "not_established"
    assert report["hosted_release_authorized"] is False


def test_allows_promotion_when_all_four_gates_pass_and_pins_honesty_fields() -> None:
    # 9 of 10 tasks pass all 5 consecutive trials (pass^5 = 0.90 >= 0.80).
    trial_outcomes = [[True, True, True, True, True] for _ in range(9)] + [
        [True, True, True, True, False]
    ]
    pyramid_inputs = _calibrated_pyramid_inputs()

    report = evaluate_promotion_readiness(
        candidate_id="cand_ready_005",
        trial_outcomes=trial_outcomes,
        k=5,
        regressions=0,
        **pyramid_inputs,  # type: ignore[arg-type]
    )

    assert report["candidate_id"] == "cand_ready_005"
    assert report["pass_power_k"] == pytest.approx(0.90)
    assert report["judge_calibrated"] is True
    assert report["judge_macro_mcc"] >= 0.60
    assert report["total_defect_recall"] == pytest.approx(1.0)
    assert report["regressions"] == 0
    assert report["blocking_reasons"] == []
    assert report["promotion_allowed"] is True
    assert report["evidence_class"] == "repository_local_only"
    assert report["external_m5_acceptance"] == "not_established"
    assert report["hosted_release_authorized"] is False


def test_rejects_invalid_thresholds_and_inputs() -> None:
    with pytest.raises(ValueError):
        PromotionThresholds(min_pass_power_k=1.2)
    with pytest.raises(ValueError):
        PromotionThresholds(min_judge_mcc=-1.5)
    with pytest.raises(ValueError):
        PromotionThresholds(max_regressions=-1)
    with pytest.raises(ValueError):
        PromotionThresholds(min_defect_recall=math.nan)

    pyramid_inputs = _calibrated_pyramid_inputs()
    with pytest.raises(ValueError):
        evaluate_promotion_readiness(
            candidate_id="",
            trial_outcomes=[[True, True]],
            k=2,
            regressions=0,
            **pyramid_inputs,  # type: ignore[arg-type]
        )
    with pytest.raises(ValueError):
        evaluate_promotion_readiness(
            candidate_id="cand_bad_reg",
            trial_outcomes=[[True, True]],
            k=2,
            regressions=-1,
            **pyramid_inputs,  # type: ignore[arg-type]
        )
