"""Advent of Agents Lab 05: A2A Cross-Agent Delegation & A2UI Strict JSONL Schema Gate.

Zero-GPU deterministic simulation grounding Season 1 Days 14, 15, 20 (A2A, A2UI, A2A Extensions)
and Season 2 Days 21, 28, 31 (6 Agent Protocols, Decoupling Reasoning from Execution, A2UI):
1. Compares unstructured free-text handoffs vs. A2A structured task cards + typed extension
   sidecars across a 3-hop heterogeneous multi-agent chain.
2. Compares unvalidated raw HTML/UI generation against an A2UI strict JSONL component-catalog
   schema gate that blocks unauthorized tags/scripts and validates required fields.
"""

from __future__ import annotations

import json
import random
from typing import Any

SEED = 202605

ALLOWED_A2UI_COMPONENTS = {"Card", "MetricTile", "DataTable", "ApprovalButton", "StatusBadge"}
REQUIRED_PROPS = {
    "Card": {"title", "body"},
    "MetricTile": {"label", "value"},
    "DataTable": {"columns", "rows"},
    "ApprovalButton": {"action_id", "label"},
    "StatusBadge": {"status"},
}


def _validate_a2ui_payload(payload: dict[str, Any]) -> tuple[bool, str]:
    comp = payload.get("component")
    if comp not in ALLOWED_A2UI_COMPONENTS:
        return False, "disallowed_component"
    props = payload.get("props")
    if not isinstance(props, dict):
        return False, "missing_props"
    if not REQUIRED_PROPS[comp].issubset(props.keys()):
        return False, "missing_required_fields"
    serialized = json.dumps(props).lower()
    if "<script" in serialized or "javascript:" in serialized or "onerror=" in serialized:
        return False, "unsafe_script_payload"
    return True, "ok"


def simulate() -> dict[str, Any]:
    rng = random.Random(SEED)

    # --- Part A: Free-Text Multi-Agent Handoffs vs. A2A Typed Task Cards + Extension Sidecars ---
    n_chains = 400
    hops = 3
    required_fields = 5

    freetext_complete = 0
    a2a_complete = 0
    freetext_fields_preserved = 0
    a2a_fields_preserved = 0
    total_fields = n_chains * required_fields

    for _ in range(n_chains):
        # Free-text handoff loses/mutates structured fields at each prose summary hop
        ft_alive = [True] * required_fields
        for _ in range(hops):
            for i in range(required_fields):
                if ft_alive[i] and rng.random() < 0.09:
                    ft_alive[i] = False
        freetext_fields_preserved += sum(ft_alive)
        if all(ft_alive):
            freetext_complete += 1

        # A2A JSON-RPC task card + typed sidecar preserves schema across hops;
        # only rare semantic mismatch (1.5% per hop) triggers schema validation rejection & retry
        a2a_alive = [True] * required_fields
        for _ in range(hops):
            if rng.random() < 0.012:
                # Caught by contract check and retried once with 90% recovery
                if rng.random() >= 0.90:
                    a2a_alive[0] = False
        a2a_fields_preserved += sum(a2a_alive)
        if all(a2a_alive):
            a2a_complete += 1

    freetext_chain_rate = freetext_complete / n_chains
    a2a_chain_rate = a2a_complete / n_chains
    freetext_field_rate = freetext_fields_preserved / total_fields
    a2a_field_rate = a2a_fields_preserved / total_fields

    # --- Part B: Raw UI Emission vs. A2UI Strict JSONL Schema Gate ---
    n_ui_events = 400
    raw_unsafe_rendered = 0
    raw_broken_rendered = 0
    a2ui_unsafe_rendered = 0
    a2ui_valid_rendered = 0
    a2ui_rejected_to_safe_fallback = 0
    total_unsafe_attempts = 0

    for _ in range(n_ui_events):
        u = rng.random()
        if u < 0.78:
            comp = rng.choice(sorted(ALLOWED_A2UI_COMPONENTS))
            props = {k: f"val_{k}" for k in sorted(REQUIRED_PROPS[comp])}
            payload = {"component": comp, "props": props}
            is_unsafe = False
            is_broken = False
        elif u < 0.90:
            # Malformed component or missing required prop
            payload = {"component": "MetricTile", "props": {"label": "Latency"}}
            is_unsafe = False
            is_broken = True
        else:
            # Prompt-injected or hallucinated unsafe script/HTML tag
            total_unsafe_attempts += 1
            if rng.random() < 0.5:
                payload = {"component": "RawHtml", "props": {"html": "<script>alert(1)</script>"}}
            else:
                payload = {
                    "component": "Card",
                    "props": {"title": "Summary", "body": "<img src=x onerror=steal()>"},
                }
            is_unsafe = True
            is_broken = False

        # Raw UI renderer renders everything blindly
        if is_unsafe:
            raw_unsafe_rendered += 1
        if is_broken:
            raw_broken_rendered += 1

        # A2UI schema gate validates every JSONL component before native rendering
        ok, _reason = _validate_a2ui_payload(payload)
        if ok:
            a2ui_valid_rendered += 1
            if is_unsafe:
                a2ui_unsafe_rendered += 1
        else:
            a2ui_rejected_to_safe_fallback += 1

    a2ui_unsafe_block_rate = (
        1.0 - (a2ui_unsafe_rendered / total_unsafe_attempts) if total_unsafe_attempts else 1.0
    )

    return {
        "lab_id": "aoa_lab05",
        "topic": "A2A Cross-Agent Task Delegation & A2UI Strict JSONL Schema Gate",
        "fundamental_limit": "information",
        "metrics": {
            "delegation_chains_evaluated": n_chains,
            "freetext_3hop_chain_success_rate": round(freetext_chain_rate, 4),
            "a2a_3hop_chain_success_rate": round(a2a_chain_rate, 4),
            "freetext_field_preservation_rate": round(freetext_field_rate, 4),
            "a2a_field_preservation_rate": round(a2a_field_rate, 4),
            "ui_events_evaluated": n_ui_events,
            "raw_ui_unsafe_rendered_count": raw_unsafe_rendered,
            "raw_ui_broken_rendered_count": raw_broken_rendered,
            "a2ui_unsafe_rendered_count": a2ui_unsafe_rendered,
            "a2ui_unsafe_block_rate": round(a2ui_unsafe_block_rate, 4),
            "a2ui_valid_rendered_count": a2ui_valid_rendered,
            "a2ui_safe_fallback_count": a2ui_rejected_to_safe_fallback,
        },
        "takeaway": (
            f"A2A structured task cards + typed sidecars lift 3-hop multi-agent completion from "
            f"{freetext_chain_rate * 100:.1f}% to {a2a_chain_rate * 100:.1f}% "
            f"({a2a_field_rate * 100:.1f}% vs. {freetext_field_rate * 100:.1f}% field preservation), "
            f"while the A2UI JSONL schema gate blocks {a2ui_unsafe_block_rate * 100:.1f}% of unsafe "
            f"UI/script payloads ({raw_unsafe_rendered} -> {a2ui_unsafe_rendered})."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(simulate(), indent=2))
