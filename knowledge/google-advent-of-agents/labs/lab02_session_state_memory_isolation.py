"""Advent of Agents Lab 02: Session vs. State vs. Long-Term Memory Isolation.

Zero-GPU deterministic simulation grounding Season 4 Day 04 (Context & Memory: session vs.
state vs. long-term memory), Season 1 Days 08 & 10 (ADK Context as a compiled view; Big
Context != Better Memory), and Season 3 Day 15 (Memory Bank scopes across users/teams/regions):
1. Compares dumping raw multi-turn transcripts into every prompt vs. separating session logs,
   structured key-value application state, and distilled long-term memory.
2. Quantifies cross-tenant memory leakage when retrieval is unscoped vs. strictly scoped by
   (tenant_id, team_id, region) IAM conditions.
"""

from __future__ import annotations

import json
import random
from typing import Any

SEED = 202602


def simulate() -> dict[str, Any]:
    rng = random.Random(SEED)

    # --- Part A: Flat Transcript Dump vs. Compiled 3-Layer State/Memory View ---
    n_sessions = 300
    turns_per_session = 24
    tokens_per_raw_turn = 520

    flat_correct = 0
    layered_correct = 0
    flat_prompt_tokens = 0
    layered_prompt_tokens = 0

    for _ in range(n_sessions):
        # Active task flags mutate 4 times during a 24-turn session; older values are stale
        # Flat transcript suffers lost-in-the-middle & stale-flag confusion as context grows
        raw_context_tokens = turns_per_session * tokens_per_raw_turn
        flat_prompt_tokens += raw_context_tokens

        # Compiled view keeps only last 4 session turns + compact KV state (280 tok) +
        # top-3 distilled long-term preferences (220 tok)
        compiled_tokens = (4 * tokens_per_raw_turn) + 280 + 220
        layered_prompt_tokens += compiled_tokens

        # Recall accuracy degrades with distractor volume in flat transcripts
        p_flat_recall = max(0.45, 0.92 - 0.014 * turns_per_session)
        p_layered_recall = 0.96
        if rng.random() < p_flat_recall:
            flat_correct += 1
        if rng.random() < p_layered_recall:
            layered_correct += 1

    flat_accuracy = flat_correct / n_sessions
    layered_accuracy = layered_correct / n_sessions
    token_reduction_pct = (1.0 - layered_prompt_tokens / flat_prompt_tokens) * 100.0

    # --- Part B: Unscoped Shared Memory vs. Scoped Memory Bank Isolation ---
    tenants = ["tenant_alpha", "tenant_beta", "tenant_gamma", "tenant_delta"]
    regions = ["us-central1", "europe-west4"]
    records: list[dict[str, Any]] = []

    for idx in range(240):
        tenant = tenants[idx % len(tenants)]
        region = regions[(idx // len(tenants)) % len(regions)]
        topic_bucket = idx % 12
        records.append(
            {
                "id": idx,
                "tenant": tenant,
                "region": region,
                "topic_bucket": topic_bucket,
                "score_noise": rng.random(),
            }
        )

    n_queries = 400
    top_k = 3
    unscoped_leaks = 0
    scoped_leaks = 0
    scoped_hits = 0

    for _ in range(n_queries):
        q_tenant = rng.choice(tenants)
        q_region = rng.choice(regions)
        q_bucket = rng.randrange(12)

        # Unscoped semantic retrieval matches on topic_bucket across ALL tenants/regions
        unscoped_candidates = [r for r in records if r["topic_bucket"] == q_bucket]
        unscoped_candidates.sort(key=lambda r: (r["score_noise"] + rng.uniform(-0.2, 0.2)), reverse=True)
        unscoped_top = unscoped_candidates[:top_k]
        if any(r["tenant"] != q_tenant or r["region"] != q_region for r in unscoped_top):
            unscoped_leaks += 1

        # Scoped Memory Bank enforces deterministic (tenant, region) predicate BEFORE ranking
        scoped_candidates = [
            r
            for r in records
            if r["tenant"] == q_tenant and r["region"] == q_region and r["topic_bucket"] == q_bucket
        ]
        scoped_top = scoped_candidates[:top_k]
        if scoped_top:
            scoped_hits += 1
        if any(r["tenant"] != q_tenant or r["region"] != q_region for r in scoped_top):
            scoped_leaks += 1

    unscoped_leak_rate = unscoped_leaks / n_queries
    scoped_leak_rate = scoped_leaks / n_queries
    scoped_hit_rate = scoped_hits / n_queries

    return {
        "lab_id": "aoa_lab02",
        "topic": "Session vs. State vs. Long-Term Memory Isolation & Scoped Memory Bank",
        "fundamental_limit": "information",
        "metrics": {
            "sessions_evaluated": n_sessions,
            "flat_transcript_recall_accuracy": round(flat_accuracy, 4),
            "layered_state_memory_accuracy": round(layered_accuracy, 4),
            "prompt_token_reduction_pct": round(token_reduction_pct, 2),
            "memory_queries_evaluated": n_queries,
            "unscoped_cross_tenant_leak_rate": round(unscoped_leak_rate, 4),
            "scoped_cross_tenant_leak_rate": round(scoped_leak_rate, 4),
            "scoped_relevant_hit_rate": round(scoped_hit_rate, 4),
        },
        "takeaway": (
            f"Separating session logs, KV state, and distilled memory lifts active-state recall "
            f"from {flat_accuracy * 100:.1f}% to {layered_accuracy * 100:.1f}% while cutting "
            f"prompt tokens by {token_reduction_pct:.1f}%; deterministic tenant/region scoping "
            f"eliminates cross-tenant leakage ({unscoped_leak_rate * 100:.1f}% -> "
            f"{scoped_leak_rate * 100:.1f}%)."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(simulate(), indent=2))
