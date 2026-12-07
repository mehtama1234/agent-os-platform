"""CS329Z Lab 04: Tiered Agent Memory (CoALA/MemGPT) & MAST Failure Compounding.

Zero-GPU deterministic simulation grounding Lectures 7-8 (Agent Memory Architectures,
Multi-Agent Systems — CoALA 2309.02427, MemGPT 2310.08560, MAST 2503.13657,
Science of Scaling Agent Systems 2512.08296):
1. Compares flat append-only memory against tiered memory (working + episodic +
   semantic + procedural with recency/relevance/conflict eviction).
2. Models MAST multi-agent failure compounding across 1, 4, and 6 unverified agents
   vs. verifier-checkpointed coordination.
"""

from __future__ import annotations

import json
import random
from typing import Any

SEED = 32904


def simulate() -> dict[str, Any]:
    rng = random.Random(SEED)

    # --- Part A: Flat Append-Only Memory vs. Tiered Memory (150 cross-session queries) ---
    n_mem_queries = 150
    flat_correct = 0
    tiered_correct = 0

    for _ in range(n_mem_queries):
        # 40% of facts were superseded by a newer update in a later session
        fact_superseded = rng.random() < 0.40
        if fact_superseded:
            # Flat vector store retrieves stale high-similarity entry 48% of the time
            flat_hit = rng.random() < 0.52
            # Tiered semantic memory overwrites/supersedes with timestamped truth (91%)
            tiered_hit = rng.random() < 0.91
        else:
            flat_hit = rng.random() < 0.80
            tiered_hit = rng.random() < 0.93

        if flat_hit:
            flat_correct += 1
        if tiered_hit:
            tiered_correct += 1

    flat_precision = flat_correct / n_mem_queries
    tiered_precision = tiered_correct / n_mem_queries

    # --- Part B: MAST Multi-Agent Failure Compounding (500 tasks) ---
    n_tasks = 500
    # Per-agent failure probabilities from MAST taxonomy:
    # (1) spec/design drift, (2) inter-agent misalignment at handoff, (3) missing verification
    p_single_agent_fail = 0.16
    p_spec_drift = 0.05
    p_handoff_misalign = 0.12
    p_verify_gap = 0.06

    single_ok = 0
    naive_4_ok = 0
    naive_6_ok = 0
    verified_4_ok = 0

    mast_counts = {"spec_design": 0, "inter_agent_misalignment": 0, "verification_gap": 0}

    for _ in range(n_tasks):
        # Single agent baseline
        if rng.random() >= p_single_agent_fail:
            single_ok += 1

        # Naive 4-agent pipeline (3 unverified handoffs)
        failed_4 = False
        for step in range(4):
            if rng.random() < p_spec_drift:
                mast_counts["spec_design"] += 1
                failed_4 = True
                break
            if step > 0 and rng.random() < p_handoff_misalign:
                mast_counts["inter_agent_misalignment"] += 1
                failed_4 = True
                break
            if rng.random() < p_verify_gap:
                mast_counts["verification_gap"] += 1
                failed_4 = True
                break
        if not failed_4:
            naive_4_ok += 1

        # Naive 6-agent pipeline (5 unverified handoffs)
        failed_6 = False
        for step in range(6):
            if (
                rng.random() < p_spec_drift
                or (step > 0 and rng.random() < p_handoff_misalign)
                or rng.random() < p_verify_gap
            ):
                failed_6 = True
                break
        if not failed_6:
            naive_6_ok += 1

        # Verifier-checkpointed 4-agent pipeline (typed schema + boundary check catches 80% of handoff errors)
        failed_v4 = False
        for step in range(4):
            if rng.random() < p_spec_drift * 0.45:
                failed_v4 = True
                break
            if step > 0 and rng.random() < p_handoff_misalign * 0.20:
                failed_v4 = True
                break
            if rng.random() < p_verify_gap * 0.25:
                failed_v4 = True
                break
        if not failed_v4:
            verified_4_ok += 1

    total_mast_failures = sum(mast_counts.values()) or 1
    inter_agent_share = mast_counts["inter_agent_misalignment"] / total_mast_failures

    # Token coordination multiplier (each agent re-ingests shared state + handoff messages)
    single_tokens = 4200
    naive_4_tokens = 4200 * 3.85
    coord_overhead_4agent_x = naive_4_tokens / single_tokens

    metrics = {
        "memory_queries_evaluated": n_mem_queries,
        "flat_memory_precision": round(flat_precision, 4),
        "tiered_memory_precision": round(tiered_precision, 4),
        "tasks_evaluated": n_tasks,
        "single_agent_success_rate": round(single_ok / n_tasks, 4),
        "naive_4agent_success_rate": round(naive_4_ok / n_tasks, 4),
        "naive_6agent_success_rate": round(naive_6_ok / n_tasks, 4),
        "verified_4agent_success_rate": round(verified_4_ok / n_tasks, 4),
        "coordination_token_overhead_4agent_x": round(coord_overhead_4agent_x, 2),
        "mast_inter_agent_misalignment_share": round(inter_agent_share, 4),
    }

    return {
        "lab_id": "cs329z_lab04",
        "topic": "Tiered Agent Memory (CoALA/MemGPT) & MAST Failure Compounding",
        "fundamental_limit": "feedback_or_delay",
        "metrics": metrics,
        "takeaway": (
            f"Tiered memory with supersession lifts cross-session recall precision from "
            f"{flat_precision:.1%} to {tiered_precision:.1%}, while unverified multi-agent "
            f"handoffs collapse success from {metrics['single_agent_success_rate']:.1%} (1 agent) "
            f"to {metrics['naive_6agent_success_rate']:.1%} (6 agents) unless gated by typed "
            f"checkpoint verifiers ({metrics['verified_4agent_success_rate']:.1%})."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(simulate(), indent=2))
