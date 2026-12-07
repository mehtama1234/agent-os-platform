"""Advent of Agents Lab 03: WebMCP Structured Tool Contracts & Progressive Skills Budgets.

Zero-GPU deterministic simulation grounding Season 2 Days 06-07 (ADK Progressive-Disclosure
SKILL.md), Season 3 Days 19 & 31 (Dynamic MCP Governance & WebMCP), and Season 4 Day 04:
1. Compares eagerly injecting all 60 SKILL.md manuals + 80 MCP tool schemas into every turn
   against progressive disclosure (compact skill catalog + on-demand SKILL.md & MCP fetch).
2. Compares brittle DOM/screenshot web navigation against WebMCP declarative browser tool
   contracts across 300 multi-step web workflows.
"""

from __future__ import annotations

import json
import random
from typing import Any

SEED = 202603


def simulate() -> dict[str, Any]:
    rng = random.Random(SEED)

    # --- Part A: Eager Skill/Tool Injection vs. Progressive Disclosure ---
    n_skills = 60
    n_mcp_tools = 80
    avg_skill_body_tokens = 950
    avg_skill_header_tokens = 28
    avg_tool_schema_tokens = 210

    eager_context_tokens = (n_skills * avg_skill_body_tokens) + (n_mcp_tools * avg_tool_schema_tokens)
    # Progressive disclosure sends compact headers + loads top-2 matched skills & top-5 MCP tools
    matched_skills = 2
    matched_tools = 5
    progressive_context_tokens = (
        (n_skills * avg_skill_header_tokens)
        + (matched_skills * avg_skill_body_tokens)
        + (matched_tools * avg_tool_schema_tokens)
    )
    context_token_savings_pct = (1.0 - progressive_context_tokens / eager_context_tokens) * 100.0

    # Tool/skill selection accuracy degrades under heavy context distraction
    n_routing_tasks = 400
    eager_hits = 0
    progressive_hits = 0
    for _ in range(n_routing_tasks):
        if rng.random() < 0.61:
            eager_hits += 1
        if rng.random() < 0.93:
            progressive_hits += 1

    eager_select_acc = eager_hits / n_routing_tasks
    progressive_select_acc = progressive_hits / n_routing_tasks

    # --- Part B: Raw DOM Scraping vs. WebMCP Declarative Tool Contracts ---
    n_web_workflows = 300
    dom_completed = 0
    webmcp_completed = 0
    dom_total_steps = 0
    webmcp_total_steps = 0
    dom_total_tokens = 0
    webmcp_total_tokens = 0

    for _ in range(n_web_workflows):
        # DOM scraping requires 5-9 fragile click/scroll/read steps; layout drift breaks steps
        required_dom_steps = rng.randint(5, 9)
        dom_ok = True
        steps_taken = 0
        for _ in range(required_dom_steps):
            steps_taken += 1
            dom_total_tokens += rng.randint(2400, 4200)
            if rng.random() < 0.085:  # selector/layout drift or modal interruption
                dom_ok = False
                break
        dom_total_steps += steps_taken
        if dom_ok:
            dom_completed += 1

        # WebMCP exposes typed site actions (e.g. search_catalog, add_to_cart, submit_order)
        required_webmcp_calls = rng.randint(2, 3)
        webmcp_ok = True
        calls_taken = 0
        for _ in range(required_webmcp_calls):
            calls_taken += 1
            webmcp_total_tokens += rng.randint(320, 580)
            if rng.random() < 0.015:  # transient backend/validation error
                webmcp_ok = False
                break
        webmcp_total_steps += calls_taken
        if webmcp_ok:
            webmcp_completed += 1

    dom_completion_rate = dom_completed / n_web_workflows
    webmcp_completion_rate = webmcp_completed / n_web_workflows
    dom_avg_steps = dom_total_steps / n_web_workflows
    webmcp_avg_steps = webmcp_total_steps / n_web_workflows
    webmcp_token_savings_pct = (1.0 - webmcp_total_tokens / dom_total_tokens) * 100.0

    return {
        "lab_id": "aoa_lab03",
        "topic": "WebMCP Declarative Tool Contracts & Progressive-Disclosure SKILL.md Budgets",
        "fundamental_limit": "waiting_or_movement",
        "metrics": {
            "eager_prompt_tokens_per_turn": eager_context_tokens,
            "progressive_prompt_tokens_per_turn": progressive_context_tokens,
            "progressive_token_reduction_pct": round(context_token_savings_pct, 2),
            "eager_tool_selection_accuracy": round(eager_select_acc, 4),
            "progressive_tool_selection_accuracy": round(progressive_select_acc, 4),
            "dom_workflow_completion_rate": round(dom_completion_rate, 4),
            "webmcp_workflow_completion_rate": round(webmcp_completion_rate, 4),
            "dom_avg_round_trips": round(dom_avg_steps, 2),
            "webmcp_avg_round_trips": round(webmcp_avg_steps, 2),
            "webmcp_token_reduction_pct": round(webmcp_token_savings_pct, 2),
        },
        "takeaway": (
            f"Progressive-disclosure SKILL.md + dynamic MCP loading cuts per-turn prompt movement "
            f"by {context_token_savings_pct:.1f}% while lifting selection accuracy from "
            f"{eager_select_acc * 100:.1f}% to {progressive_select_acc * 100:.1f}%; WebMCP "
            f"typed contracts lift web completion from {dom_completion_rate * 100:.1f}% to "
            f"{webmcp_completion_rate * 100:.1f}% at {webmcp_token_savings_pct:.1f}% fewer tokens."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(simulate(), indent=2))
