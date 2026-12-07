"""CS329Z Lab 07: Four-Tuple Agent Eval, Pass@k vs. Pass^k, & Judge Calibration.

Zero-GPU deterministic simulation grounding Lectures 10, 13, and 15 (Terminal-Bench
& Harbor 2601.11868, Evaluation Fundamentals, LLM-as-Judge — AI Agents That Matter
2407.01502, Who Validates the Validators 2404.12272, tinyBenchmarks 2402.14992,
AutoMetrics 2512.17267):
1. Contrasts Pass@k (capability: >=1 success in k tries) against Pass^k (production
   reliability: all k consecutive tries succeed) for p = 0.70.
2. Evaluates a 4-tuple agent metric and exposes accuracy vs. MCC failure on a biased
   uncalibrated LLM judge, plus stratified tinyBenchmarks subset estimation error.
"""

from __future__ import annotations

import json
import math
import random
from typing import Any

SEED = 32907


def _mcc(tp: int, tn: int, fp: int, fn: int) -> float:
    denom = math.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    if denom == 0.0:
        return 0.0
    return (tp * tn - fp * fn) / denom


def simulate() -> dict[str, Any]:
    rng = random.Random(SEED)

    # --- Part A: Pass@k vs. Pass^k Reliability Divergence (p = 0.70) ---
    p = 0.70
    pass_at_1 = 1.0 - (1.0 - p) ** 1
    pass_at_5 = 1.0 - (1.0 - p) ** 5
    pass_power_5 = p**5
    pass_at_8 = 1.0 - (1.0 - p) ** 8
    pass_power_8 = p**8
    reliability_gap_at_5 = pass_at_5 - pass_power_5

    # --- Part B: Uncalibrated LLM Judge vs. Calibrated Rubric+Verifier Judge (400 evals) ---
    # Imbalanced failure distribution: 80% valid runs, 20% subtle failure runs
    n_evals = 400
    u_tp = u_tn = u_fp = u_fn = 0
    c_tp = c_tn = c_fp = c_fn = 0

    for _ in range(n_evals):
        true_pass = rng.random() < 0.80

        # Uncalibrated rubber-stamp/verbosity-biased judge:
        # Approves 96% of true passes AND falsely approves 72% of subtle failures!
        u_pred = (rng.random() < 0.96) if true_pass else (rng.random() < 0.72)
        if true_pass and u_pred:
            u_tp += 1
        elif not true_pass and not u_pred:
            u_tn += 1
        elif not true_pass and u_pred:
            u_fp += 1
        else:
            u_fn += 1

        # Calibrated rubric + deterministic check judge:
        # Approves 94% of true passes and only 8% false-positive rate on failures
        c_pred = (rng.random() < 0.94) if true_pass else (rng.random() < 0.08)
        if true_pass and c_pred:
            c_tp += 1
        elif not true_pass and not c_pred:
            c_tn += 1
        elif not true_pass and c_pred:
            c_fp += 1
        else:
            c_fn += 1

    u_acc = (u_tp + u_tn) / n_evals
    u_mcc = _mcc(u_tp, u_tn, u_fp, u_fn)
    c_acc = (c_tp + c_tn) / n_evals
    c_mcc = _mcc(c_tp, c_tn, c_fp, c_fn)

    # --- Part C: tinyBenchmarks Stratified Anchor Estimation (100 anchors vs 1,000 full) ---
    # Simulate 20 candidate agents evaluated on 1,000 items across 5 difficulty strata
    n_models = 20
    strata_weights = [0.20, 0.20, 0.20, 0.20, 0.20]
    strata_diffs = [0.15, 0.35, 0.55, 0.75, 0.90]
    abs_errors = []
    for m in range(n_models):
        ability = 0.25 + 0.65 * (m / (n_models - 1))
        full_scores = []
        tiny_scores = []
        for s_idx, diff in enumerate(strata_diffs):
            p_solve = 1.0 / (1.0 + math.exp(-5.0 * (ability - diff)))
            # 200 items per stratum in full benchmark; 20 stratified anchors in tiny subset
            s_full = [1 if rng.random() < p_solve else 0 for _ in range(200)]
            s_tiny = s_full[:20]
            full_scores.append(sum(s_full) / len(s_full) * strata_weights[s_idx])
            tiny_scores.append(sum(s_tiny) / len(s_tiny) * strata_weights[s_idx])
        abs_errors.append(abs(sum(full_scores) - sum(tiny_scores)))

    tiny_mae = sum(abs_errors) / len(abs_errors)

    metrics = {
        "base_trial_success_p": p,
        "pass_at_1": round(pass_at_1, 4),
        "pass_at_5": round(pass_at_5, 4),
        "pass_power_5": round(pass_power_5, 4),
        "pass_at_8": round(pass_at_8, 4),
        "pass_power_8": round(pass_power_8, 4),
        "reliability_gap_at_5": round(reliability_gap_at_5, 4),
        "uncalibrated_judge_accuracy": round(u_acc, 4),
        "uncalibrated_judge_mcc": round(u_mcc, 4),
        "calibrated_judge_accuracy": round(c_acc, 4),
        "calibrated_judge_mcc": round(c_mcc, 4),
        "tiny_benchmark_subset_mae": round(tiny_mae, 4),
    }

    return {
        "lab_id": "cs329z_lab07",
        "topic": "Four-Tuple Agent Eval, Pass@k vs. Pass^k Reliability, & Judge Calibration",
        "fundamental_limit": "incentive_or_proxy_gap",
        "metrics": metrics,
        "takeaway": (
            f"At p={p:.2f}, Pass@5 looks near-perfect ({pass_at_5:.1%}) while production "
            f"reliability Pass^5 collapses to {pass_power_5:.1%}; meanwhile an uncalibrated "
            f"judge achieves {u_acc:.1%} raw accuracy with only {u_mcc:.3f} MCC vs. "
            f"{c_mcc:.3f} MCC after rubric+verifier calibration."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(simulate(), indent=2))
