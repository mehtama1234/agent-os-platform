"""CS329Z Lab 02: Hybrid RAG (BM25 + Dense + RRF) & MCP Tool-Routing Precision.

Zero-GPU deterministic simulation grounding Lectures 3-4 (RAG + Agents, Tool Use):
1. Evaluates BM25-only, Dense-only, and Reciprocal Rank Fusion (RRF) across
   lexical-identifier, semantic-paraphrase, and mixed queries.
2. Compares flat injection of 48 MCP tool schemas against top-k routed tool
   discovery for selection accuracy and prompt token overhead.
"""

from __future__ import annotations

import json
import math
import random
from typing import Any

SEED = 32902


def _rrf_fuse(
    rank_a: list[int], rank_b: list[int], k: int = 60, top_n: int = 5
) -> list[int]:
    scores: dict[int, float] = {}
    for pos, doc_id in enumerate(rank_a, start=1):
        scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + pos)
    for pos, doc_id in enumerate(rank_b, start=1):
        scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + pos)
    return [doc for doc, _ in sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))[:top_n]]


def simulate() -> dict[str, Any]:
    rng = random.Random(SEED)

    # --- Part A: Hybrid RAG (BM25 + Dense + RRF) over 240 queries ---
    n_docs = 250
    n_queries = 240
    # 3 equal query classes: exact_id (lexical strong), paraphrase (dense strong), hybrid
    query_types = ["exact_id"] * 80 + ["paraphrase"] * 80 + ["hybrid"] * 80

    bm25_hits = 0
    dense_hits = 0
    rrf_hits = 0
    rrf_mrr_sum = 0.0

    for q_idx, q_type in enumerate(query_types):
        target_doc = q_idx % n_docs
        # Simulate ranked scores for target vs distractors
        bm25_scores: list[tuple[float, int]] = []
        dense_scores: list[tuple[float, int]] = []

        for d in range(n_docs):
            is_target = d == target_doc
            if q_type == "exact_id":
                b_mu = 2.6 if is_target else 0.0
                d_mu = 1.0 if is_target else 0.0
            elif q_type == "paraphrase":
                b_mu = 0.9 if is_target else 0.0
                d_mu = 2.6 if is_target else 0.0
            else:  # hybrid
                b_mu = 1.9 if is_target else 0.0
                d_mu = 1.9 if is_target else 0.0

            bm25_scores.append((rng.gauss(b_mu, 0.95), d))
            dense_scores.append((rng.gauss(d_mu, 0.95), d))

        bm25_rank = [d for _, d in sorted(bm25_scores, key=lambda x: (-x[0], x[1]))[:25]]
        dense_rank = [d for _, d in sorted(dense_scores, key=lambda x: (-x[0], x[1]))[:25]]
        rrf_top5 = _rrf_fuse(bm25_rank, dense_rank, k=60, top_n=5)

        if target_doc in bm25_rank[:5]:
            bm25_hits += 1
        if target_doc in dense_rank[:5]:
            dense_hits += 1
        if target_doc in rrf_top5:
            rrf_hits += 1
            rrf_mrr_sum += 1.0 / (rrf_top5.index(target_doc) + 1)

    bm25_recall = bm25_hits / n_queries
    dense_recall = dense_hits / n_queries
    rrf_recall = rrf_hits / n_queries
    rrf_mrr = rrf_mrr_sum / n_queries

    # --- Part B: Flat MCP Schema Injection (48 tools) vs. Routed Top-6 Discovery ---
    total_mcp_tools = 48
    routed_k = 6
    tokens_per_tool_schema = 145
    flat_mcp_prompt_tokens = total_mcp_tools * tokens_per_tool_schema
    routed_mcp_prompt_tokens = routed_k * tokens_per_tool_schema + 120  # router index summary

    n_tool_calls = 300
    flat_correct = 0
    routed_correct = 0

    for _ in range(n_tool_calls):
        # Distractor interference scales with log(number of schemas)
        flat_select_prob = max(0.50, 0.94 - 0.075 * math.log2(total_mcp_tools))
        if rng.random() < flat_select_prob:
            flat_correct += 1

        # Routed discovery: high recall retriever (96%) + clean top-6 selection (96%)
        retriever_hit = rng.random() < 0.96
        if retriever_hit and rng.random() < 0.96:
            routed_correct += 1

    flat_acc = flat_correct / n_tool_calls
    routed_acc = routed_correct / n_tool_calls
    mcp_token_reduction_pct = (
        1.0 - (routed_mcp_prompt_tokens / flat_mcp_prompt_tokens)
    ) * 100.0

    metrics = {
        "queries_evaluated": n_queries,
        "bm25_recall_at_5": round(bm25_recall, 4),
        "dense_recall_at_5": round(dense_recall, 4),
        "rrf_recall_at_5": round(rrf_recall, 4),
        "rrf_mrr": round(rrf_mrr, 4),
        "total_mcp_tools": total_mcp_tools,
        "routed_mcp_top_k": routed_k,
        "flat_mcp_tool_accuracy": round(flat_acc, 4),
        "routed_mcp_tool_accuracy": round(routed_acc, 4),
        "flat_mcp_prompt_tokens": flat_mcp_prompt_tokens,
        "routed_mcp_prompt_tokens": routed_mcp_prompt_tokens,
        "mcp_token_reduction_pct": round(mcp_token_reduction_pct, 2),
    }

    return {
        "lab_id": "cs329z_lab02",
        "topic": "Hybrid RAG (BM25 + Dense + RRF) & MCP Tool-Routing Precision",
        "fundamental_limit": "information",
        "metrics": metrics,
        "takeaway": (
            f"RRF lifts Recall@5 to {rrf_recall:.1%} vs. BM25 ({bm25_recall:.1%}) and Dense "
            f"({dense_recall:.1%}) alone, while routed MCP discovery cuts tool-schema prompt "
            f"tokens by {mcp_token_reduction_pct:.1f}% and raises tool selection accuracy "
            f"from {flat_acc:.1%} to {routed_acc:.1%}."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(simulate(), indent=2))
