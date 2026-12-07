"""Plane 3 promotion gate enforcing pass^k reliability and 3-tier eval pyramid (ADR-253).

Combines consecutive-run reliability (`evaluate_trial_matrix`) with the 3-tier
verification pyramid (`evaluate_three_tier_pyramid`) from Plane 2 so candidate
harness or policy promotions fail closed whenever:
  1. Consecutive-run reliability `pass^k` falls below `min_pass_power_k`.
  2. The Tier 2 LLM-as-Judge is uncalibrated (`macro_mcc < min_judge_mcc` or
     constant/rubber-stamp predictions).
  3. Held-out regressions exceed `max_regressions`.
  4. Combined trusted defect recall falls below `min_defect_recall`.

All reports unconditionally pin ADR-238 repository-local honesty boundaries.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from typing import Any

from packages.plane2_verification.reliability import (
    EVIDENCE_CLASS,
    EXTERNAL_M5_ACCEPTANCE,
    evaluate_three_tier_pyramid,
    evaluate_trial_matrix,
)

HOSTED_RELEASE_AUTHORIZED = False
_CLEAN_LABEL_SENTINELS = frozenset({"", "none", "ok", "pass", "clean", "no_defect"})


@dataclass(frozen=True)
class PromotionThresholds:
    """Fail-closed thresholds required for Plane 3 candidate promotion."""

    min_pass_power_k: float = 0.80
    min_judge_mcc: float = 0.60
    max_regressions: int = 0
    min_defect_recall: float = 0.85

    def __post_init__(self) -> None:
        if (
            isinstance(self.min_pass_power_k, bool)
            or not isinstance(self.min_pass_power_k, (int, float))
            or not math.isfinite(self.min_pass_power_k)
            or not (0.0 <= float(self.min_pass_power_k) <= 1.0)
        ):
            raise ValueError(
                f"min_pass_power_k must be a finite float in [0.0, 1.0], got {self.min_pass_power_k!r}"
            )
        if (
            isinstance(self.min_judge_mcc, bool)
            or not isinstance(self.min_judge_mcc, (int, float))
            or not math.isfinite(self.min_judge_mcc)
            or not (-1.0 <= float(self.min_judge_mcc) <= 1.0)
        ):
            raise ValueError(
                f"min_judge_mcc must be a finite float in [-1.0, 1.0], got {self.min_judge_mcc!r}"
            )
        if (
            isinstance(self.max_regressions, bool)
            or not isinstance(self.max_regressions, int)
            or self.max_regressions < 0
        ):
            raise ValueError(
                f"max_regressions must be a non-negative int, got {self.max_regressions!r}"
            )
        if (
            isinstance(self.min_defect_recall, bool)
            or not isinstance(self.min_defect_recall, (int, float))
            or not math.isfinite(self.min_defect_recall)
            or not (0.0 <= float(self.min_defect_recall) <= 1.0)
        ):
            raise ValueError(
                f"min_defect_recall must be a finite float in [0.0, 1.0], got {self.min_defect_recall!r}"
            )


def _resolve_terminal_family(error_families: list[str]) -> str:
    if not error_families or any(not isinstance(f, str) or not f.strip() for f in error_families):
        raise ValueError("error_families must be a non-empty list of non-empty strings")
    if len(set(error_families)) != len(error_families):
        raise ValueError("error_families must contain unique family names")
    if "terminal_crash" in error_families:
        return "terminal_crash"
    for family in error_families:
        if "terminal" in family.lower():
            return family
    return error_families[0]


def _label_to_family_list(
    label: str,
    family_set: set[str],
    field_name: str,
    index: int,
) -> list[str]:
    if not isinstance(label, str):
        raise ValueError(f"{field_name}[{index}] must be a string, got {type(label).__name__}")
    if label in family_set:
        return [label]
    if label.strip().lower() in _CLEAN_LABEL_SENTINELS:
        return []
    raise ValueError(f"Unknown error family {label!r} in {field_name}[{index}]")


def evaluate_promotion_readiness(
    *,
    candidate_id: str,
    trial_outcomes: list[list[bool]],
    k: int,
    tier1_flags: list[bool],
    judge_predictions: list[str],
    judge_labels: list[str],
    error_families: list[str],
    human_reviewed_indices: list[int],
    actual_defects: list[bool],
    regressions: int = 0,
    thresholds: PromotionThresholds | None = None,
) -> dict[str, Any]:
    """Evaluate Plane 3 promotion readiness across pass^k and the 3-tier pyramid.

    Returns a structured promotion gate report with explicit `blocking_reasons`,
    `promotion_allowed`, underlying Plane 2 trial and pyramid reports, and
    unconditional ADR-238 repository-local honesty boundaries.
    """
    if not isinstance(candidate_id, str) or not candidate_id.strip():
        raise ValueError("candidate_id must be a non-empty string")
    if isinstance(regressions, bool) or not isinstance(regressions, int) or regressions < 0:
        raise ValueError(f"regressions must be a non-negative int, got {regressions!r}")

    active_thresholds = thresholds if thresholds is not None else PromotionThresholds()
    if not isinstance(active_thresholds, PromotionThresholds):
        raise ValueError("thresholds must be a PromotionThresholds instance or None")

    n = len(actual_defects)
    if n == 0:
        raise ValueError("actual_defects must be non-empty")
    if len(tier1_flags) != n or len(judge_predictions) != n or len(judge_labels) != n:
        raise ValueError(
            "tier1_flags, judge_predictions, judge_labels, and actual_defects "
            "must have equal length"
        )
    for idx, (flag, defect) in enumerate(zip(tier1_flags, actual_defects, strict=True)):
        if not isinstance(flag, bool):
            raise ValueError(f"tier1_flags[{idx}] must be bool, got {type(flag).__name__}")
        if not isinstance(defect, bool):
            raise ValueError(f"actual_defects[{idx}] must be bool, got {type(defect).__name__}")

    terminal_family = _resolve_terminal_family(error_families)
    family_set = set(error_families)
    fallback_family = error_families[0]

    ground_truth_defects: list[list[str]] = []
    tier1_deterministic_flags: list[list[str]] = []
    tier2_judge_predictions: list[list[str]] = []

    for idx in range(n):
        gt_families = _label_to_family_list(judge_labels[idx], family_set, "judge_labels", idx)
        if actual_defects[idx] and not gt_families:
            gt_families = [fallback_family]
        elif not actual_defects[idx]:
            gt_families = []
        ground_truth_defects.append(gt_families)

        if tier1_flags[idx]:
            tier1_deterministic_flags.append(
                list(gt_families) if gt_families else [fallback_family]
            )
        else:
            tier1_deterministic_flags.append([])

        tier2_judge_predictions.append(
            _label_to_family_list(judge_predictions[idx], family_set, "judge_predictions", idx)
        )

    human_findings: dict[int, list[str]] = {}
    for idx in human_reviewed_indices:
        if isinstance(idx, bool) or not isinstance(idx, int) or idx < 0 or idx >= n:
            raise ValueError(f"Invalid human_reviewed_indices entry {idx!r} for batch size {n}")
        human_findings[idx] = list(ground_truth_defects[idx]) if actual_defects[idx] else []

    trial_report = evaluate_trial_matrix(trial_outcomes, k=k)
    pyramid_report = evaluate_three_tier_pyramid(
        families=error_families,
        terminal_family=terminal_family,
        ground_truth_defects=ground_truth_defects,
        tier1_deterministic_flags=tier1_deterministic_flags,
        tier2_judge_predictions=tier2_judge_predictions,
        tier3_escalated_indices=human_reviewed_indices,
        tier3_human_findings=human_findings,
        min_judge_mcc=active_thresholds.min_judge_mcc,
    )

    blocking_reasons: list[str] = []
    if float(trial_report["pass_power_k"]) < active_thresholds.min_pass_power_k:
        blocking_reasons.append("pass_power_k_below_threshold")
    if not bool(pyramid_report["judge_calibrated"]):
        blocking_reasons.append("judge_uncalibrated")
    if regressions > active_thresholds.max_regressions:
        blocking_reasons.append("regressions_detected")
    if float(pyramid_report["total_defect_recall"]) < active_thresholds.min_defect_recall:
        blocking_reasons.append("defect_recall_below_threshold")

    return {
        "candidate_id": candidate_id,
        "promotion_allowed": len(blocking_reasons) == 0,
        "blocking_reasons": blocking_reasons,
        "thresholds": asdict(active_thresholds),
        "k": int(trial_report["k"]),
        "pass_at_k": float(trial_report["pass_at_k"]),
        "pass_power_k": float(trial_report["pass_power_k"]),
        "reliability_gap": float(trial_report["reliability_gap"]),
        "judge_macro_mcc": float(pyramid_report["tier2"]["macro_mcc"]),
        "judge_macro_accuracy": float(pyramid_report["tier2"]["macro_accuracy"]),
        "judge_calibrated": bool(pyramid_report["judge_calibrated"]),
        "total_defect_recall": float(pyramid_report["total_defect_recall"]),
        "regressions": regressions,
        "trial_reliability": trial_report,
        "evaluation_pyramid": pyramid_report,
        "evidence_class": EVIDENCE_CLASS,
        "external_m5_acceptance": EXTERNAL_M5_ACCEPTANCE,
        "hosted_release_authorized": HOSTED_RELEASE_AUTHORIZED,
    }
