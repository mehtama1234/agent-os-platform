"""Advent of Agents Lab 07: Three-Tier Evaluation Pyramid (Code + LLM Judge + Human Review).

Zero-GPU deterministic simulation grounding Season 4 Day 04 (Three-part evaluation:
deterministic checks, evidence-grounded LLM-as-a-judge, human review for UX) and
Season 2 Day 22 (ADK Evaluation: Trajectory Tests & Rubric-Based Scoring):
1. Evaluates 600 candidate agent runs containing 4 defect types: objective functional bugs,
   tool-trajectory violations, unclear/ungrounded explanations, and subtle UX workflow flaws.
2. Compares deterministic-only, LLM-judge-only, full-human-review, and the 3-Tier Eval
   Pyramid on defect recall, UX capture, total cost (USD), and cost per caught defect.
"""

from __future__ import annotations

import json
import random
from typing import Any

SEED = 202607


def simulate() -> dict[str, Any]:
    rng = random.Random(SEED)

    n_runs = 600
    # Defect distribution across runs (a run can be clean or have one primary defect)
    # 55% clean, 18% objective_bug, 10% trajectory_bug, 10% explanation_flaw, 7% ux_gap
    runs: list[str] = []
    for _ in range(n_runs):
        u = rng.random()
        if u < 0.55:
            runs.append("clean")
        elif u < 0.73:
            runs.append("objective_bug")
        elif u < 0.83:
            runs.append("trajectory_bug")
        elif u < 0.93:
            runs.append("explanation_flaw")
        else:
            runs.append("ux_gap")

    total_defects = sum(1 for r in runs if r != "clean")
    total_ux = sum(1 for r in runs if r == "ux_gap")

    # Per-run evaluation costs (USD)
    cost_det = 0.002
    cost_judge = 0.045
    cost_human = 4.50

    # Detection probabilities per tier by defect type
    p_det = {
        "clean": 0.0,
        "objective_bug": 0.98,
        "trajectory_bug": 0.92,
        "explanation_flaw": 0.05,
        "ux_gap": 0.02,
    }
    p_judge = {
        "clean": 0.0,
        "objective_bug": 0.62,
        "trajectory_bug": 0.68,
        "explanation_flaw": 0.88,
        "ux_gap": 0.25,
    }
    p_human = {
        "clean": 0.0,
        "objective_bug": 0.80,
        "trajectory_bug": 0.75,
        "explanation_flaw": 0.92,
        "ux_gap": 0.94,
    }

    det_only_caught = 0
    judge_only_caught = 0
    full_human_caught = 0

    pyramid_caught = 0
    pyramid_ux_caught = 0
    pyramid_cost = 0.0
    pyramid_human_reviews = 0

    for defect in runs:
        caught_by_det = rng.random() < p_det[defect]
        caught_by_judge = rng.random() < p_judge[defect]
        caught_by_human = rng.random() < p_human[defect]

        if defect != "clean":
            if caught_by_det:
                det_only_caught += 1
            if caught_by_judge:
                judge_only_caught += 1
            if caught_by_human:
                full_human_caught += 1

        # 3-Tier Eval Pyramid:
        # Tier 1: Deterministic code + trajectory checks run on 100% of runs
        pyramid_cost += cost_det
        if caught_by_det:
            if defect != "clean":
                pyramid_caught += 1
                if defect == "ux_gap":
                    pyramid_ux_caught += 1
            continue

        # Tier 2: Evidence-grounded LLM-as-a-Judge runs on survivors of Tier 1
        pyramid_cost += cost_judge
        if caught_by_judge:
            if defect != "clean":
                pyramid_caught += 1
                if defect == "ux_gap":
                    pyramid_ux_caught += 1
            continue

        # Tier 3: Targeted human review on 20% high-risk / UX-touching survivors
        # (UX-touching PRs are routed to human review with 85% targeting precision)
        routed_to_human = (
            rng.random() < 0.85 if defect == "ux_gap" else rng.random() < 0.14
        )
        if routed_to_human:
            pyramid_human_reviews += 1
            pyramid_cost += cost_human
            if caught_by_human and defect != "clean":
                pyramid_caught += 1
                if defect == "ux_gap":
                    pyramid_ux_caught += 1

    det_only_cost = n_runs * cost_det
    judge_only_cost = n_runs * cost_judge
    full_human_cost = n_runs * cost_human

    det_recall = det_only_caught / total_defects
    judge_recall = judge_only_caught / total_defects
    human_recall = full_human_caught / total_defects
    pyramid_recall = pyramid_caught / total_defects
    pyramid_ux_recall = pyramid_ux_caught / total_ux if total_ux else 1.0
    cost_savings_vs_full_human_pct = (1.0 - pyramid_cost / full_human_cost) * 100.0

    return {
        "lab_id": "aoa_lab07",
        "topic": "Three-Tier Evaluation Pyramid (Deterministic Code + LLM Judge + Human Review)",
        "fundamental_limit": "incentive_or_proxy_gap",
        "metrics": {
            "runs_evaluated": n_runs,
            "total_defects": total_defects,
            "det_only_defect_recall": round(det_recall, 4),
            "llm_judge_only_defect_recall": round(judge_recall, 4),
            "full_human_defect_recall": round(human_recall, 4),
            "pyramid_defect_recall": round(pyramid_recall, 4),
            "pyramid_ux_defect_recall": round(pyramid_ux_recall, 4),
            "det_only_cost_usd": round(det_only_cost, 2),
            "llm_judge_only_cost_usd": round(judge_only_cost, 2),
            "full_human_cost_usd": round(full_human_cost, 2),
            "pyramid_cost_usd": round(pyramid_cost, 2),
            "pyramid_human_reviews_count": pyramid_human_reviews,
            "pyramid_cost_savings_vs_full_human_pct": round(cost_savings_vs_full_human_pct, 2),
        },
        "takeaway": (
            f"The 3-Tier Eval Pyramid achieves {pyramid_recall * 100:.1f}% total defect recall "
            f"({pyramid_ux_recall * 100:.1f}% on subtle UX flaws) vs. {det_recall * 100:.1f}% "
            f"(code-only) and {judge_recall * 100:.1f}% (LLM-judge-only), while cutting cost by "
            f"{cost_savings_vs_full_human_pct:.1f}% vs. full human review "
            f"(${pyramid_cost:.2f} vs. ${full_human_cost:.2f})."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(simulate(), indent=2))
