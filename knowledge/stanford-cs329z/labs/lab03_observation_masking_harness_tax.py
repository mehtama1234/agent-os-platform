"""CS329Z Lab 03: Observation Masking vs. LLM Summarization & The Harness Tax.

Zero-GPU deterministic simulation grounding Lectures 5, 6, and 18 (Frameworks &
Orchestration, Agent Design Patterns & Scaffolds, Coding & Software Agents):
1. Compares unbounded history, LLM summarization, and sliding-window observation
   masking across 200 multi-turn coding/terminal trajectories.
2. Quantifies the "Harness Tax" (framework abstraction prompt bloat vs. minimal ACI).
"""

from __future__ import annotations

import json
import random
from typing import Any

SEED = 32903


def simulate() -> dict[str, Any]:
    rng = random.Random(SEED)

    n_trajectories = 200
    window_w = 4
    context_soft_limit = 28000
    base_prompt_tokens = 2400
    action_tokens = 180
    masked_placeholder_tokens = 22
    summary_output_tokens = 750

    unbounded_solved = 0
    summary_solved = 0
    masking_solved = 0

    unbounded_tokens_total = 0
    summary_tokens_total = 0
    masking_tokens_total = 0

    # Harness tax comparison: bloated multi-layer framework vs minimal ACI scaffold
    minimal_aci_overhead_per_turn = 320
    bloated_framework_overhead_per_turn = 1480
    total_turns_all = 0

    for _ in range(n_trajectories):
        turns = rng.randint(12, 28)
        total_turns_all += turns
        obs_sizes = [rng.randint(850, 2400) for _ in range(turns)]
        # Whether task requires recalling an exact earlier error symbol/line number
        needs_exact_trace_anchor = rng.random() < 0.45

        # 1. Unbounded history: cumulative prefill grows quadratically; attention degrades past soft limit
        unb_ctx = base_prompt_tokens
        unb_tok = 0
        unb_degraded_turns = 0
        for obs in obs_sizes:
            unb_ctx += action_tokens + obs
            unb_tok += unb_ctx
            if unb_ctx > context_soft_limit:
                unb_degraded_turns += 1
        unbounded_tokens_total += unb_tok
        p_unb = max(0.28, 0.78 - 0.032 * unb_degraded_turns)
        if rng.random() < p_unb:
            unbounded_solved += 1

        # 2. LLM summarization every 5 turns: reads full context to summarize + busts KV cache on rewrite
        sum_ctx = base_prompt_tokens
        sum_tok = 0
        lost_exact_detail = False
        for idx, obs in enumerate(obs_sizes, start=1):
            sum_ctx += action_tokens + obs
            sum_tok += sum_ctx
            if idx % 5 == 0:
                # Summarizer must ingest the entire active context + emit summary (output weighted 4x input)
                sum_tok += sum_ctx + 4 * summary_output_tokens
                sum_ctx = base_prompt_tokens + 1800
                if needs_exact_trace_anchor and rng.random() < 0.26:
                    lost_exact_detail = True
        summary_tokens_total += sum_tok
        p_sum = 0.54 if lost_exact_detail else 0.75
        if rng.random() < p_sum:
            summary_solved += 1

        # 3. Observation masking (window W=4): keeps full action/reasoning history + recent W raw observations
        mask_tok = 0
        for idx in range(turns):
            recent_start = max(0, idx - window_w + 1)
            recent_obs = sum(obs_sizes[recent_start : idx + 1])
            masked_old_obs = recent_start * masked_placeholder_tokens
            ctx = base_prompt_tokens + (idx + 1) * action_tokens + recent_obs + masked_old_obs
            mask_tok += ctx
        masking_tokens_total += mask_tok
        # Keeps pinned action trace + exact recent observations without LLM summary loss
        p_mask = 0.82 if not needs_exact_trace_anchor else 0.80
        if rng.random() < p_mask:
            masking_solved += 1

    unb_avg = unbounded_tokens_total / n_trajectories
    sum_avg = summary_tokens_total / n_trajectories
    mask_avg = masking_tokens_total / n_trajectories

    masking_savings_vs_unbounded_pct = (1.0 - (mask_avg / unb_avg)) * 100.0
    masking_savings_vs_summary_pct = (1.0 - (mask_avg / sum_avg)) * 100.0

    # Harness tax overhead percentage on masking baseline
    avg_turns = total_turns_all / n_trajectories
    minimal_overhead = avg_turns * minimal_aci_overhead_per_turn
    bloated_overhead = avg_turns * bloated_framework_overhead_per_turn
    harness_tax_overhead_pct = ((bloated_overhead - minimal_overhead) / mask_avg) * 100.0

    metrics = {
        "trajectories_simulated": n_trajectories,
        "observation_window_w": window_w,
        "unbounded_solve_rate": round(unbounded_solved / n_trajectories, 4),
        "summarization_solve_rate": round(summary_solved / n_trajectories, 4),
        "observation_masking_solve_rate": round(masking_solved / n_trajectories, 4),
        "unbounded_avg_tokens": round(unb_avg, 1),
        "summarization_avg_tokens": round(sum_avg, 1),
        "observation_masking_avg_tokens": round(mask_avg, 1),
        "masking_token_savings_vs_unbounded_pct": round(masking_savings_vs_unbounded_pct, 2),
        "masking_token_savings_vs_summary_pct": round(masking_savings_vs_summary_pct, 2),
        "harness_tax_overhead_pct": round(harness_tax_overhead_pct, 2),
    }

    return {
        "lab_id": "cs329z_lab03",
        "topic": "Observation Masking vs. LLM Summarization & The Harness Tax",
        "fundamental_limit": "waiting_or_movement",
        "metrics": metrics,
        "takeaway": (
            f"Sliding-window observation masking (W={window_w}) cuts trajectory tokens by "
            f"{masking_savings_vs_unbounded_pct:.1f}% vs. unbounded history and "
            f"{masking_savings_vs_summary_pct:.1f}% vs. LLM summarization while reaching "
            f"{metrics['observation_masking_solve_rate']:.1%} solve rate; bloated orchestration "
            f"wrappers add a {harness_tax_overhead_pct:.1f}% harness tax."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(simulate(), indent=2))
