"""CS329Z Lab 01: Compound AI Systems, Routing & Context-Window Budget Mechanics.

Zero-GPU deterministic simulation grounding Lectures 1-2 (Intro to Agentic Systems,
LLMs for Builders):
1. Compares a monolithic frontier model against a compound routed system
   (router + small model + frontier escalation + deterministic verifier).
2. Models quadratic multi-turn prefill growth vs. KV-cache prefix reuse across a
   20-turn agent session.
"""

from __future__ import annotations

import json
import random
from typing import Any

SEED = 32901


def simulate() -> dict[str, Any]:
    rng = random.Random(SEED)

    # --- Part A: Monolithic Frontier vs. Compound Routed System (400 tasks) ---
    n_tasks = 400
    # Task difficulty mix: 55% easy, 25% medium, 20% hard
    difficulties = []
    for _ in range(n_tasks):
        u = rng.random()
        if u < 0.55:
            difficulties.append("easy")
        elif u < 0.80:
            difficulties.append("medium")
        else:
            difficulties.append("hard")

    # Solve probabilities by model tier
    p_small = {"easy": 0.90, "medium": 0.58, "hard": 0.18}
    p_frontier = {"easy": 0.97, "medium": 0.88, "hard": 0.72}
    # Cost per call (USD)
    cost_router = 0.0002
    cost_small = 0.0012
    cost_frontier = 0.0180
    # Router accuracy in classifying difficulty (hard vs non-hard)
    router_detect_hard = 0.86
    router_false_hard = 0.08
    # Verifier catches 85% of wrong answers on non-hard tasks and escalates once
    verifier_catch_wrong = 0.85

    mono_solved = 0
    mono_cost = 0.0
    comp_solved = 0
    comp_cost = 0.0
    escalations = 0

    for diff in difficulties:
        # Monolithic frontier baseline: always calls frontier once
        mono_cost += cost_frontier
        if rng.random() < p_frontier[diff]:
            mono_solved += 1

        # Compound system: cheap router -> small or frontier -> deterministic check -> optional escalation
        comp_cost += cost_router
        routed_hard = (
            rng.random() < router_detect_hard
            if diff == "hard"
            else rng.random() < router_false_hard
        )
        if routed_hard:
            comp_cost += cost_frontier
            if rng.random() < p_frontier[diff]:
                comp_solved += 1
        else:
            comp_cost += cost_small
            solved_small = rng.random() < p_small[diff]
            if solved_small:
                comp_solved += 1
            else:
                # Deterministic verifier detects failure and escalates to frontier
                if rng.random() < verifier_catch_wrong:
                    escalations += 1
                    comp_cost += cost_frontier
                    if rng.random() < p_frontier[diff]:
                        comp_solved += 1

    mono_solve_rate = mono_solved / n_tasks
    comp_solve_rate = comp_solved / n_tasks
    cost_reduction_pct = (1.0 - (comp_cost / mono_cost)) * 100.0

    # --- Part B: Quadratic Multi-Turn Prefill vs. KV-Cache Prefix Reuse ---
    turns = 20
    system_prefix_tokens = 3200
    avg_turn_delta_tokens = 650

    uncached_prefill_tokens = 0
    cached_new_prefill_tokens = 0
    for t in range(1, turns + 1):
        turn_context = system_prefix_tokens + (t - 1) * avg_turn_delta_tokens
        # Without stable prefix caching, entire context is recomputed every turn
        uncached_prefill_tokens += turn_context
        # With byte-stable prefix + append-only tail, only new delta (and turn 1 prefix) is computed
        cached_new_prefill_tokens += system_prefix_tokens if t == 1 else avg_turn_delta_tokens

    kv_cache_token_savings_pct = (
        1.0 - (cached_new_prefill_tokens / uncached_prefill_tokens)
    ) * 100.0

    metrics = {
        "tasks_evaluated": n_tasks,
        "monolithic_solve_rate": round(mono_solve_rate, 4),
        "compound_solve_rate": round(comp_solve_rate, 4),
        "monolithic_cost_usd": round(mono_cost, 4),
        "compound_cost_usd": round(comp_cost, 4),
        "cost_reduction_pct": round(cost_reduction_pct, 2),
        "compound_escalations": escalations,
        "monolithic_cost_per_solved_usd": round(mono_cost / mono_solved, 5),
        "compound_cost_per_solved_usd": round(comp_cost / comp_solved, 5),
        "turns_simulated": turns,
        "prefill_tokens_uncached": uncached_prefill_tokens,
        "prefill_tokens_cached": cached_new_prefill_tokens,
        "kv_cache_token_savings_pct": round(kv_cache_token_savings_pct, 2),
    }

    return {
        "lab_id": "cs329z_lab01",
        "topic": "Compound AI Systems, Routing & Context-Window Budget Mechanics",
        "fundamental_limit": "waiting_or_movement",
        "metrics": metrics,
        "takeaway": (
            f"Routing + verifier escalation matches monolithic frontier solve rate "
            f"({comp_solve_rate:.1%} vs. {mono_solve_rate:.1%}) while cutting inference spend by "
            f"{cost_reduction_pct:.1f}%, and stable-prefix KV caching eliminates "
            f"{kv_cache_token_savings_pct:.1f}% of redundant 20-turn prefill movement."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(simulate(), indent=2))
