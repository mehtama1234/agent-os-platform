"""CS329Z Lab 05: GEPA Reflective Pareto Evolution vs. Scalar-Reward RL (GRPO).

Zero-GPU deterministic simulation grounding Lecture 9 (Optimization — DSPy 2310.03714,
MIPROv2 2406.11695, GEPA 2507.19457, GRPO/DeepSeekMath 2402.03300):
1. Simulates optimizing a 4-stage compound agent pipeline across 4 heterogeneous
   task slices under tight vs. large rollout budgets.
2. Contrasts scalar-reward credit assignment (blind to which stage failed) against
   reflective trace-guided mutation with Pareto-frontier candidate preservation.
"""

from __future__ import annotations

import json
import random
from typing import Any

SEED = 32905


def _eval_candidate(weights: list[float], slice_targets: list[list[float]]) -> list[float]:
    scores = []
    for target in slice_targets:
        err = sum(abs(w - t) for w, t in zip(weights, target)) / len(weights)
        scores.append(max(0.0, 1.0 - err))
    return scores


def _is_dominated(a: list[float], b: list[float]) -> bool:
    return all(bv >= av for av, bv in zip(a, b)) and any(bv > av for av, bv in zip(a, b))


def simulate() -> dict[str, Any]:
    rng = random.Random(SEED)

    # 8-stage compound pipeline parameters in [0, 1]; 4 distinct task slices with partial trade-offs
    n_stages = 8
    slice_targets = [
        [0.85, 0.25, 0.75, 0.60, 0.80, 0.30, 0.70, 0.55],  # Slice 0: extraction-heavy
        [0.75, 0.45, 0.80, 0.55, 0.70, 0.40, 0.65, 0.75],  # Slice 1: tool-grounded QA
        [0.80, 0.35, 0.70, 0.85, 0.75, 0.35, 0.80, 0.65],  # Slice 2: strict-format synthesis
        [0.65, 0.55, 0.85, 0.70, 0.65, 0.45, 0.75, 0.80],  # Slice 3: edge-case recovery
    ]
    init_weights = [0.20, 0.85, 0.20, 0.15, 0.25, 0.85, 0.20, 0.15]

    # --- Strategy A: Scalar-Reward RL (GRPO-style group policy gradient, 1-bit Bernoulli outcome) ---
    # Perturbs all 8 stages blindly and only receives a noisy binary pass/fail rollout reward
    rl_w = list(init_weights)
    rl_score_120 = 0.0
    rl_rollouts_to_hit_gepa = None

    group_size = 8
    sigma = 0.12
    lr = 0.045
    rl_history: list[tuple[int, float, list[float]]] = []

    for step in range(1, 251):  # 250 steps * 8 rollouts = 2,000 rollouts
        deltas = []
        rewards = []
        for _ in range(group_size):
            d = [rng.gauss(0.0, sigma) for _ in range(n_stages)]
            cand = [min(1.0, max(0.0, w + di)) for w, di in zip(rl_w, d)]
            sc = _eval_candidate(cand, slice_targets)
            mean_p = sum(sc) / len(sc)
            # 1-bit pass/fail outcome reward (the sparse scalar credit-assignment bottleneck)
            r = 1.0 if rng.random() < (mean_p**2) else 0.0
            deltas.append(d)
            rewards.append(r)

        mean_r = sum(rewards) / len(rewards)
        var_r = sum((r - mean_r) ** 2 for r in rewards) / len(rewards)
        if var_r > 1e-6:
            std_r = var_r**0.5
            adv = [(r - mean_r) / std_r for r in rewards]
            for j in range(n_stages):
                grad = sum(adv[i] * deltas[i][j] for i in range(group_size)) / (group_size * sigma)
                rl_w[j] = min(1.0, max(0.0, rl_w[j] + lr * grad))

        rollouts_used = step * group_size
        cur_scores = _eval_candidate(rl_w, slice_targets)
        cur_mean = sum(cur_scores) / len(cur_scores)
        rl_history.append((rollouts_used, cur_mean, cur_scores))
        if rollouts_used == 120:
            rl_score_120 = cur_mean

    rl_score_2000 = rl_history[-1][1]
    rl_slice_min_2000 = min(rl_history[-1][2])

    # --- Strategy B: GEPA Reflective Pareto Evolution (120 rollouts total) ---
    # Each reflective step inspects the failing stage in the execution trace (directional feedback)
    # and keeps a Pareto archive across the 4 task slices.
    archive: list[tuple[list[float], list[float]]] = [
        (list(init_weights), _eval_candidate(init_weights, slice_targets))
    ]
    gepa_budget = 120
    # 4 rollouts per candidate evaluation (1 per slice) -> 30 candidate evaluations
    n_gepa_iters = gepa_budget // 4

    for _ in range(n_gepa_iters):
        # Sample a parent from the Pareto frontier
        parent_w, parent_sc = rng.choice(archive)
        if rng.random() < 0.75:
            target_slice_idx = min(range(len(parent_sc)), key=lambda idx: parent_sc[idx])
        else:
            target_slice_idx = rng.randrange(len(parent_sc))
        target = slice_targets[target_slice_idx]

        # Trace reflection pinpoints the top-2 highest-error stages and proposes targeted edits
        stage_errs = sorted(
            [(abs(parent_w[j] - target[j]), j) for j in range(n_stages)],
            reverse=True,
        )
        child_w = list(parent_w)
        for rank_idx in range(2):
            err_val, stage_j = stage_errs[rank_idx]
            step_size = rng.uniform(0.45, 0.75) if rank_idx == 0 else rng.uniform(0.25, 0.50)
            direction = 1.0 if target[stage_j] > child_w[stage_j] else -1.0
            child_w[stage_j] = min(
                1.0,
                max(0.0, child_w[stage_j] + direction * step_size * err_val),
            )

        child_sc = _eval_candidate(child_w, slice_targets)
        if not any(_is_dominated(child_sc, existing_sc) for _, existing_sc in archive):
            archive = [
                (w, sc) for (w, sc) in archive if not _is_dominated(sc, child_sc)
            ]
            archive.append((child_w, child_sc))

    best_gepa_w, best_gepa_sc = max(archive, key=lambda item: sum(item[1]) / len(item[1]))
    gepa_score_120 = sum(best_gepa_sc) / len(best_gepa_sc)
    pareto_slice_min = min(best_gepa_sc)

    for rollouts_used, mean_sc, _ in rl_history:
        if mean_sc >= gepa_score_120:
            rl_rollouts_to_hit_gepa = rollouts_used
            break
    if rl_rollouts_to_hit_gepa is None:
        rl_rollouts_to_hit_gepa = 2000

    sample_efficiency_gain_x = rl_rollouts_to_hit_gepa / gepa_budget

    metrics = {
        "gepa_rollout_budget": gepa_budget,
        "gepa_score_at_120_rollouts": round(gepa_score_120, 4),
        "scalar_rl_score_at_120_rollouts": round(rl_score_120, 4),
        "scalar_rl_score_at_2000_rollouts": round(rl_score_2000, 4),
        "rl_rollouts_to_match_gepa": rl_rollouts_to_hit_gepa,
        "gepa_sample_efficiency_gain_x": round(sample_efficiency_gain_x, 2),
        "pareto_frontier_size": len(archive),
        "pareto_slice_min_score": round(pareto_slice_min, 4),
        "scalar_rl_slice_min_score": round(rl_slice_min_2000, 4),
    }

    return {
        "lab_id": "cs329z_lab05",
        "topic": "GEPA Reflective Pareto Evolution vs. Scalar-Reward RL (GRPO)",
        "fundamental_limit": "feedback_or_delay",
        "metrics": metrics,
        "takeaway": (
            f"Trace-guided reflective evolution (GEPA) reaches {gepa_score_120:.3f} in just "
            f"{gepa_budget} rollouts vs. {rl_score_120:.3f} for scalar-reward RL at the same "
            f"budget ({sample_efficiency_gain_x:.1f}x sample-efficiency gain) while preserving "
            f"a {len(archive)}-candidate Pareto frontier across task slices."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(simulate(), indent=2))
