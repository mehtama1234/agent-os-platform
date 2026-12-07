"""Advent of Agents Lab 04: ADK Parallel Fan-Out Graph Workflows & Strict Retry Caps.

Zero-GPU deterministic simulation grounding Season 4 Day 04 (ADK graph workflows for parallel
unit + browser checks and retry limits) and Season 2 Day 10 (Parallel Fanout & State
Interpolation) + Season 3 Day 28 (Cap agent loops and spend):
1. Compares sequential execution of 4 independent verification branches against ADK parallel
   fan-out execution on wall-clock latency (p50, p95).
2. Contrasts uncapped retries against strict per-node retry caps (max_retries=3) with circuit
   breakers across transient vs. deterministic failures.
"""

from __future__ import annotations

import json
import random
from typing import Any

SEED = 202604


def _percentile(sorted_vals: list[float], pct: float) -> float:
    idx = min(len(sorted_vals) - 1, int(round((pct / 100.0) * (len(sorted_vals) - 1))))
    return sorted_vals[idx]


def simulate() -> dict[str, Any]:
    rng = random.Random(SEED)

    # --- Part A: Sequential vs. Parallel Fan-Out Verification Branches ---
    n_runs = 400
    seq_latencies: list[float] = []
    par_latencies: list[float] = []

    for _ in range(n_runs):
        # Four independent verification nodes (seconds): unit, lint/type, browser E2E, sec scan
        t_unit = rng.uniform(4.0, 9.5)
        t_lint = rng.uniform(2.0, 5.0)
        t_browser = rng.uniform(7.5, 16.0)
        t_sec = rng.uniform(3.5, 8.5)
        orchestration_overhead = 0.6

        seq_latencies.append(t_unit + t_lint + t_browser + t_sec)
        par_latencies.append(max(t_unit, t_lint, t_browser, t_sec) + orchestration_overhead)

    seq_latencies.sort()
    par_latencies.sort()
    seq_p50 = _percentile(seq_latencies, 50)
    seq_p95 = _percentile(seq_latencies, 95)
    par_p50 = _percentile(par_latencies, 50)
    par_p95 = _percentile(par_latencies, 95)
    speedup_p50 = seq_p50 / par_p50

    # --- Part B: Uncapped Loops vs. Strict Per-Node Retry Caps (max_retries=3) ---
    n_nodes = 400
    cap_limit = 3
    uncapped_hard_stop = 15

    capped_calls = 0
    uncapped_calls = 0
    capped_transient_recovered = 0
    uncapped_transient_recovered = 0
    total_transient = 0
    deterministic_fail_capped_calls = 0
    deterministic_fail_uncapped_calls = 0

    for _ in range(n_nodes):
        u = rng.random()
        if u < 0.72:
            # Succeeds on first attempt
            capped_calls += 1
            uncapped_calls += 1
        elif u < 0.90:
            # Transient flake: recovers with p=0.65 per retry
            total_transient += 1
            outcomes = [rng.random() < 0.65 for _ in range(uncapped_hard_stop)]

            # Capped node
            capped_calls += 1
            for idx in range(cap_limit):
                capped_calls += 1
                if outcomes[idx]:
                    capped_transient_recovered += 1
                    break

            # Uncapped node
            uncapped_calls += 1
            for idx in range(uncapped_hard_stop):
                uncapped_calls += 1
                if outcomes[idx]:
                    uncapped_transient_recovered += 1
                    break
        else:
            # Deterministic bug (e.g., broken schema or permission denied): never recovers on retry
            capped_calls += 1 + cap_limit
            uncapped_calls += 1 + uncapped_hard_stop
            deterministic_fail_capped_calls += 1 + cap_limit
            deterministic_fail_uncapped_calls += 1 + uncapped_hard_stop

    capped_recovery_rate = capped_transient_recovered / total_transient
    uncapped_recovery_rate = uncapped_transient_recovered / total_transient
    runaway_call_reduction_pct = (
        1.0 - deterministic_fail_capped_calls / deterministic_fail_uncapped_calls
    ) * 100.0
    total_call_reduction_pct = (1.0 - capped_calls / uncapped_calls) * 100.0

    return {
        "lab_id": "aoa_lab04",
        "topic": "ADK Parallel Fan-Out Graph Workflows & Strict Per-Node Retry Caps",
        "fundamental_limit": "waiting_or_movement",
        "metrics": {
            "workflow_runs": n_runs,
            "sequential_p50_sec": round(seq_p50, 2),
            "parallel_p50_sec": round(par_p50, 2),
            "sequential_p95_sec": round(seq_p95, 2),
            "parallel_p95_sec": round(par_p95, 2),
            "parallel_p50_speedup_x": round(speedup_p50, 2),
            "capped_transient_recovery_rate": round(capped_recovery_rate, 4),
            "uncapped_transient_recovery_rate": round(uncapped_recovery_rate, 4),
            "runaway_calls_reduction_on_hard_failures_pct": round(runaway_call_reduction_pct, 2),
            "total_tool_calls_reduction_pct": round(total_call_reduction_pct, 2),
        },
        "takeaway": (
            f"ADK parallel fan-out cuts p50 verification latency from {seq_p50:.1f}s to "
            f"{par_p50:.1f}s ({speedup_p50:.2f}x speedup), while capping retries at {cap_limit} "
            f"retains {capped_recovery_rate * 100:.1f}% transient recovery and cuts runaway calls "
            f"on deterministic failures by {runaway_call_reduction_pct:.1f}%."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(simulate(), indent=2))
