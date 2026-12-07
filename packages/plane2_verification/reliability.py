"""Consecutive-run reliability (pass^k) and 3-tier evaluation pyramid (ADR-250).

Plane 2 verification utilities for separating capability bounds (pass@k) from
consecutive-run production reliability (pass^k) and combining deterministic
assertions (Tier 1), Macro-MCC-audited LLM judges (Tier 2), and targeted human
UX review (Tier 3).

All reports pin repository-local evidence boundaries in parity with ADR-238.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

from packages.plane2_verification.macro_mcc import score_macro_mcc

EVIDENCE_CLASS = "repository_local_only"
EXTERNAL_M5_ACCEPTANCE = "not_established"


def _validate_probability(value: float, name: str = "per_trial_success_rate") -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite float in [0.0, 1.0]")
    rate = float(value)
    if not math.isfinite(rate) or rate < 0.0 or rate > 1.0:
        raise ValueError(f"{name} must be a finite float in [0.0, 1.0], got {value!r}")
    return rate


def _validate_k(k: int) -> int:
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError(f"k must be an integer >= 1, got {k!r}")
    return k


def _validate_finite_float(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{name} must be finite, got {value!r}")
    return number


def compute_pass_at_k(per_trial_success_rate: float, k: int) -> float:
    """Compute the capability upper bound pass@k = 1 - (1 - p)^k."""
    p = _validate_probability(per_trial_success_rate)
    trials = _validate_k(k)
    return 1.0 - (1.0 - p) ** trials


def compute_pass_power_k(per_trial_success_rate: float, k: int) -> float:
    """Compute consecutive-run production reliability pass^k = p^k."""
    p = _validate_probability(per_trial_success_rate)
    trials = _validate_k(k)
    return p**trials


def evaluate_trial_matrix(trial_outcomes: Sequence[Sequence[bool]], k: int) -> dict[str, Any]:
    """Evaluate empirical pass@k vs pass^k across a task x trial boolean matrix.

    For each task, evaluates the first `k` recorded trials:
    - empirical `pass_at_k`: fraction of tasks passing at least 1 of `k` trials.
    - empirical `pass_power_k`: fraction of tasks passing ALL `k` trials.
    - `mean_per_trial_rate`: mean pass rate across all evaluated task-trials.
    - `reliability_gap`: `pass_at_k - pass_power_k`.
    """
    trials = _validate_k(k)
    if not trial_outcomes:
        raise ValueError("trial_outcomes must contain at least one task")

    windows: list[list[bool]] = []
    for task_idx, row in enumerate(trial_outcomes):
        if len(row) < trials:
            raise ValueError(
                f"Task {task_idx} has {len(row)} trials, fewer than required k={trials}"
            )
        window: list[bool] = []
        for trial_idx, outcome in enumerate(row[:trials]):
            if not isinstance(outcome, bool):
                raise ValueError(
                    f"Task {task_idx} trial {trial_idx} must be bool, got {type(outcome).__name__}"
                )
            window.append(outcome)
        windows.append(window)

    task_count = len(windows)
    any_pass_count = sum(1 for window in windows if any(window))
    all_pass_count = sum(1 for window in windows if all(window))
    total_passes = sum(1 for window in windows for outcome in window if outcome)

    pass_at_k = any_pass_count / task_count
    pass_power_k = all_pass_count / task_count
    mean_per_trial_rate = total_passes / (task_count * trials)
    reliability_gap = pass_at_k - pass_power_k

    return {
        "k": trials,
        "task_count": task_count,
        "pass_at_k": pass_at_k,
        "pass_power_k": pass_power_k,
        "mean_per_trial_rate": mean_per_trial_rate,
        "theoretical_pass_at_k": compute_pass_at_k(mean_per_trial_rate, trials),
        "theoretical_pass_power_k": compute_pass_power_k(mean_per_trial_rate, trials),
        "reliability_gap": reliability_gap,
        "evidence_class": EVIDENCE_CLASS,
        "external_m5_acceptance": EXTERNAL_M5_ACCEPTANCE,
    }


def evaluate_three_tier_pyramid(
    *,
    families: Sequence[str],
    terminal_family: str,
    ground_truth_defects: Sequence[Sequence[str]],
    tier1_deterministic_flags: Sequence[Sequence[str]],
    tier2_judge_predictions: Sequence[Sequence[str]],
    tier3_escalated_indices: Sequence[int],
    tier3_human_findings: Mapping[int, Sequence[str]] | None = None,
    min_judge_mcc: float = 0.5,
    tier1_unit_cost: float = 0.001,
    tier2_unit_cost: float = 0.05,
    tier3_human_unit_cost: float = 10.0,
) -> dict[str, Any]:
    """Evaluate a batch of cases across the 3-tier verification pyramid.

    - Tier 1: Fast deterministic code assertions catching objective defects.
    - Tier 2: LLM-as-Judge predictions audited via terminal-exclusion Macro-MCC
      (`score_macro_mcc`); refuses promotion when `macro_mcc < min_judge_mcc`
      or when the judge emits constant/rubber-stamp predictions.
    - Tier 3: Targeted human UX review run only on escalated/borderline cases,
      reporting total defect recall and cost savings vs. 100% human review.
    """
    n = len(ground_truth_defects)
    if n == 0:
        raise ValueError("ground_truth_defects must be non-empty")
    if len(tier1_deterministic_flags) != n or len(tier2_judge_predictions) != n:
        raise ValueError(
            "ground_truth_defects, tier1_deterministic_flags, and "
            "tier2_judge_predictions must have equal length"
        )

    min_mcc = _validate_finite_float(min_judge_mcc, "min_judge_mcc")
    if min_mcc < -1.0 or min_mcc > 1.0:
        raise ValueError(f"min_judge_mcc must be in [-1.0, 1.0], got {min_judge_mcc!r}")

    t1_cost = _validate_finite_float(tier1_unit_cost, "tier1_unit_cost")
    t2_cost = _validate_finite_float(tier2_unit_cost, "tier2_unit_cost")
    t3_cost = _validate_finite_float(tier3_human_unit_cost, "tier3_human_unit_cost")
    if t1_cost < 0.0 or t2_cost < 0.0 or t3_cost <= 0.0:
        raise ValueError(
            "tier1_unit_cost and tier2_unit_cost must be >= 0.0 and "
            "tier3_human_unit_cost must be > 0.0"
        )

    family_set = set(families)
    for idx, row in enumerate(tier1_deterministic_flags):
        unknown = set(row).difference(family_set)
        if unknown:
            raise ValueError(f"Unknown error family in tier1_deterministic_flags[{idx}]: {unknown}")

    escalated_set: set[int] = set()
    for idx in tier3_escalated_indices:
        if isinstance(idx, bool) or not isinstance(idx, int) or idx < 0 or idx >= n:
            raise ValueError(f"Invalid escalated index {idx!r} for batch size {n}")
        escalated_set.add(idx)
    escalated = sorted(escalated_set)

    human_map: dict[int, set[str]] = {}
    if tier3_human_findings is not None:
        for idx, findings in tier3_human_findings.items():
            if isinstance(idx, bool) or not isinstance(idx, int) or idx not in escalated_set:
                raise ValueError(
                    f"tier3_human_findings key {idx!r} is not in tier3_escalated_indices"
                )
            unknown = set(findings).difference(family_set)
            if unknown:
                raise ValueError(f"Unknown error family in tier3_human_findings[{idx}]: {unknown}")
            human_map[idx] = set(findings)

    # Tier 2 audit via canonical terminal-exclusion Macro-MCC.
    judge_audit = score_macro_mcc(
        families=list(families),
        terminal_family=terminal_family,
        ground_truth=list(ground_truth_defects),
        predictions=list(tier2_judge_predictions),
    )
    judge_macro_mcc = float(judge_audit["macro_mcc"])
    judge_constant = bool(judge_audit["constant_predictions"])

    block_reasons: list[str] = []
    if judge_constant:
        block_reasons.append("judge_constant_predictions")
    if judge_macro_mcc < min_mcc:
        block_reasons.append("judge_macro_mcc_below_threshold")

    judge_calibrated = len(block_reasons) == 0
    promotion_allowed = judge_calibrated

    total_gt_defects = 0
    tier1_recalled = 0
    tier2_recalled = 0
    tier3_recalled = 0
    total_recalled = 0
    tier1_flagged_cases = 0

    for idx in range(n):
        gt_set = set(ground_truth_defects[idx])
        t1_set = set(tier1_deterministic_flags[idx])
        t2_set = set(tier2_judge_predictions[idx])
        t3_set = human_map.get(idx, set()) if idx in escalated_set else set()

        if t1_set:
            tier1_flagged_cases += 1

        total_gt_defects += len(gt_set)
        tier1_recalled += len(gt_set & t1_set)
        tier2_recalled += len(gt_set & t2_set)
        tier3_recalled += len(gt_set & t3_set)

        trusted_detected = t1_set | t3_set
        if judge_calibrated:
            trusted_detected = trusted_detected | t2_set
        total_recalled += len(gt_set & trusted_detected)

    total_defect_recall = (
        total_recalled / total_gt_defects if total_gt_defects > 0 else 1.0
    )
    tier1_defect_recall = (
        tier1_recalled / total_gt_defects if total_gt_defects > 0 else 1.0
    )

    escalation_rate = len(escalated) / n
    tier1_total_cost = n * t1_cost
    tier2_total_cost = n * t2_cost
    tier3_total_cost = len(escalated) * t3_cost
    full_human_review_cost = n * t3_cost
    pyramid_total_cost = tier1_total_cost + tier2_total_cost + tier3_total_cost
    review_cost_savings_amount = full_human_review_cost - pyramid_total_cost
    review_cost_savings_ratio = review_cost_savings_amount / full_human_review_cost

    return {
        "case_count": n,
        "tier1": {
            "flagged_cases": tier1_flagged_cases,
            "recalled_defects": tier1_recalled,
            "defect_recall": tier1_defect_recall,
            "total_cost": tier1_total_cost,
        },
        "tier2": {
            "macro_mcc": judge_macro_mcc,
            "macro_accuracy": float(judge_audit["macro_accuracy"]),
            "min_judge_mcc": min_mcc,
            "constant_predictions": judge_constant,
            "judge_calibrated": judge_calibrated,
            "per_family": judge_audit["per_family"],
            "recalled_defects": tier2_recalled,
            "total_cost": tier2_total_cost,
        },
        "tier3": {
            "escalated_count": len(escalated),
            "escalated_indices": escalated,
            "escalation_rate": escalation_rate,
            "recalled_defects": tier3_recalled,
            "total_cost": tier3_total_cost,
        },
        "judge_calibrated": judge_calibrated,
        "promotion_allowed": promotion_allowed,
        "promotion_block_reasons": block_reasons,
        "total_ground_truth_defects": total_gt_defects,
        "total_recalled_defects": total_recalled,
        "total_defect_recall": total_defect_recall,
        "full_human_review_cost": full_human_review_cost,
        "pyramid_total_cost": pyramid_total_cost,
        "review_cost_savings_amount": review_cost_savings_amount,
        "review_cost_savings_ratio": review_cost_savings_ratio,
        "human_review_reduction_ratio": 1.0 - escalation_rate,
        "evidence_class": EVIDENCE_CLASS,
        "external_m5_acceptance": EXTERNAL_M5_ACCEPTANCE,
    }
