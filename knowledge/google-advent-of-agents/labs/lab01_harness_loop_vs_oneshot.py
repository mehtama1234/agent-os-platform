"""Advent of Agents Lab 01: AI Harness Loop (Read-Edit-Test-Revise) vs. One-Shot Generation.

Zero-GPU deterministic simulation grounding Season 4 Day 04 ("AI harnesses and production
agents") and Season 2 Day 20 ("ADK Agent Harness: Generate-Validate-Refine Pipeline"):
1. Compares one-shot code generation against a bounded read-edit-test-revise harness loop
   across 400 coding tasks of varying difficulty (single-file, multi-file, edge-case/ambiguous).
2. Contrasts a bounded retry harness (max_retries=4 + human escalation on stall) against an
   uncapped retry loop to quantify token burn saved on non-converging tasks.
"""

from __future__ import annotations

import json
import random
from typing import Any

SEED = 202601


def simulate() -> dict[str, Any]:
    rng = random.Random(SEED)

    n_tasks = 400
    # Task mix: 45% straightforward, 40% multi-file/edge-case, 15% underspecified/ambiguous
    task_types: list[str] = []
    for _ in range(n_tasks):
        u = rng.random()
        if u < 0.45:
            task_types.append("straightforward")
        elif u < 0.85:
            task_types.append("multi_file")
        else:
            task_types.append("ambiguous")

    # Probability of passing deterministic tests on attempt 1 (one-shot)
    p_first = {"straightforward": 0.72, "multi_file": 0.28, "ambiguous": 0.08}
    # Conditional probability of fixing the bug on each subsequent test-feedback iteration
    p_fix_step = {"straightforward": 0.65, "multi_file": 0.48, "ambiguous": 0.05}

    tokens_per_oneshot = 1800
    tokens_per_loop_step = 2400
    max_retries_bounded = 4
    max_retries_uncapped = 12

    oneshot_solved = 0
    oneshot_tokens = 0

    bounded_solved = 0
    bounded_escalated = 0
    bounded_tokens = 0
    bounded_iters_when_solved: list[int] = []

    uncapped_solved = 0
    uncapped_tokens = 0

    for ttype in task_types:
        # 1. One-shot baseline (no test execution feedback)
        oneshot_tokens += tokens_per_oneshot
        first_pass = rng.random() < p_first[ttype]
        if first_pass:
            oneshot_solved += 1

        # Draw per-step fix outcomes once so bounded vs. uncapped share identical counterfactuals
        step_fixes = [rng.random() < p_fix_step[ttype] for _ in range(max_retries_uncapped)]

        # 2. Bounded harness loop (read -> edit -> run tests -> feed back, cap=4, then escalate)
        bounded_tokens += tokens_per_loop_step
        if first_pass:
            bounded_solved += 1
            bounded_iters_when_solved.append(1)
        else:
            solved = False
            for idx in range(max_retries_bounded):
                bounded_tokens += tokens_per_loop_step
                if step_fixes[idx]:
                    solved = True
                    bounded_solved += 1
                    bounded_iters_when_solved.append(idx + 2)
                    break
            if not solved:
                bounded_escalated += 1

        # 3. Uncapped retry loop (keeps burning tokens up to hard infra timeout of 12 retries)
        uncapped_tokens += tokens_per_loop_step
        if first_pass:
            uncapped_solved += 1
        else:
            for idx in range(max_retries_uncapped):
                uncapped_tokens += tokens_per_loop_step
                if step_fixes[idx]:
                    uncapped_solved += 1
                    break

    oneshot_rate = oneshot_solved / n_tasks
    bounded_rate = bounded_solved / n_tasks
    uncapped_rate = uncapped_solved / n_tasks
    lift_pp = (bounded_rate - oneshot_rate) * 100.0
    avg_iters = sum(bounded_iters_when_solved) / len(bounded_iters_when_solved)
    token_savings_vs_uncapped_pct = (1.0 - bounded_tokens / uncapped_tokens) * 100.0

    return {
        "lab_id": "aoa_lab01",
        "topic": "AI Harness Loop (Read-Edit-Test-Revise) vs. One-Shot Code Generation",
        "fundamental_limit": "feedback_or_delay",
        "metrics": {
            "tasks_evaluated": n_tasks,
            "oneshot_solve_rate": round(oneshot_rate, 4),
            "bounded_harness_solve_rate": round(bounded_rate, 4),
            "uncapped_harness_solve_rate": round(uncapped_rate, 4),
            "harness_lift_pct_points": round(lift_pp, 2),
            "bounded_avg_iterations_to_solve": round(avg_iters, 2),
            "bounded_human_escalations": bounded_escalated,
            "bounded_total_tokens": bounded_tokens,
            "uncapped_total_tokens": uncapped_tokens,
            "token_savings_vs_uncapped_pct": round(token_savings_vs_uncapped_pct, 2),
        },
        "takeaway": (
            f"Closing the read-edit-test-revise harness loop lifts solve rate from "
            f"{oneshot_rate * 100:.1f}% (one-shot) to {bounded_rate * 100:.1f}% "
            f"(+{lift_pp:.1f} pp) in {avg_iters:.2f} avg iterations, while capping retries "
            f"at {max_retries_bounded} with escalation saves {token_savings_vs_uncapped_pct:.1f}% "
            f"of tokens vs. uncapped retries."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(simulate(), indent=2))
