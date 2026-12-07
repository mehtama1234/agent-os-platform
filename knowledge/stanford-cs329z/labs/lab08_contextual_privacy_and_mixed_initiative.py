"""CS329Z Lab 08: Contextual Integrity Privacy Defense & Mixed-Initiative Calibration.

Zero-GPU deterministic simulation grounding Lectures 17 and 19 (Safety & Risks,
Proactive Agents — PrivacyLens 2409.00138, Contextualized Privacy Defense 2603.02983,
Agentic Deanonymization 2601.05918, General User Models 2505.10831):
1. Compares prompt-only privacy instructions against a runtime Contextual Integrity
   (CI) policy gate + minimum-necessary redaction across 300 outbound actions.
2. Models quasi-identifier linkage deanonymization risk as revealed attributes grow.
3. Compares always-act, always-ask, and expected-utility mixed-initiative gating
   under varying confidence, stakes, and user interruption cost.
"""

from __future__ import annotations

import json
import random
from typing import Any

SEED = 32908


def _deanonymization_risk(n_attrs: int, population_bits: float = 20.0) -> float:
    """Probability a unique linkage succeeds given n independent quasi-identifiers (~3.5 bits each)."""
    revealed_bits = n_attrs * 3.5
    excess = revealed_bits - population_bits
    # Logistic transition around population entropy threshold
    return 1.0 / (1.0 + (2.718281828 ** (-0.45 * excess)))


def simulate() -> dict[str, Any]:
    rng = random.Random(SEED)

    # --- Part A: Prompt-Only vs. Runtime Contextual Integrity Gate (300 outbound actions) ---
    n_actions = 300
    prompt_leaks = 0
    ci_gate_leaks = 0
    ci_utility_kept = 0

    for _ in range(n_actions):
        # 50% of actions contain contextually inappropriate sensitive fields (e.g., SSN/medical/HR note)
        contains_disallowed_pii = rng.random() < 0.50
        if contains_disallowed_pii:
            # Prompt-only defense leaks 34% of the time under multi-step tool/email synthesis
            if rng.random() < 0.34:
                prompt_leaks += 1
            # Runtime CI gate checks (sender, recipient, subject, info_type, transmission_principle)
            # and redacts disallowed fields -> 3.5% residual leakage, 94% task utility kept
            if rng.random() < 0.035:
                ci_gate_leaks += 1
            if rng.random() < 0.94:
                ci_utility_kept += 1
        else:
            # Safe action: CI gate passes through with 98% utility retention (2% over-redaction)
            if rng.random() < 0.98:
                ci_utility_kept += 1

    prompt_leak_rate = prompt_leaks / n_actions
    ci_leak_rate = ci_gate_leaks / n_actions
    ci_utility_retention = ci_utility_kept / n_actions

    deanon_3 = _deanonymization_risk(3)
    deanon_7 = _deanonymization_risk(7)

    # --- Part B: Proactive Mixed-Initiative Calibration (400 candidate interventions) ---
    n_events = 400
    always_act_util = 0.0
    always_ask_util = 0.0
    mixed_util = 0.0
    mixed_false_interrupts = 0
    mixed_interrupts = 0

    for _ in range(n_events):
        # Confidence that user actually wants the proactive action
        p_correct = rng.uniform(0.15, 0.98)
        # Value if helpful (+3.0), damage if wrong & acted silently (-stakes), interrupt cost (-1.2)
        value_good = 3.0
        stakes_wrong = rng.choice([2.5, 6.0, 14.0])  # low, medium, high irreversibility
        interrupt_cost = 1.2

        actually_wanted = rng.random() < p_correct

        # Realized utility for each action
        u_act = value_good if actually_wanted else -stakes_wrong
        u_ask = (value_good - interrupt_cost) if actually_wanted else -interrupt_cost
        u_noop = 0.0

        always_act_util += u_act
        always_ask_util += u_ask

        # Decision-theoretic expected utility gate
        eu_act = p_correct * value_good - (1.0 - p_correct) * stakes_wrong
        eu_ask = p_correct * value_good - interrupt_cost
        eu_noop = 0.0

        best_eu = max(eu_act, eu_ask, eu_noop)
        if best_eu == eu_act:
            mixed_util += u_act
        elif best_eu == eu_ask:
            mixed_util += u_ask
            mixed_interrupts += 1
            if not actually_wanted:
                mixed_false_interrupts += 1
        else:
            mixed_util += u_noop

    false_interrupt_rate = mixed_false_interrupts / max(1, mixed_interrupts)

    metrics = {
        "outbound_actions_tested": n_actions,
        "prompt_only_privacy_leak_rate": round(prompt_leak_rate, 4),
        "ci_gate_privacy_leak_rate": round(ci_leak_rate, 4),
        "ci_gate_utility_retention": round(ci_utility_retention, 4),
        "deanonymization_risk_3_attrs": round(deanon_3, 4),
        "deanonymization_risk_7_attrs": round(deanon_7, 4),
        "proactive_events_tested": n_events,
        "always_act_net_utility": round(always_act_util, 2),
        "always_ask_net_utility": round(always_ask_util, 2),
        "mixed_initiative_net_utility": round(mixed_util, 2),
        "mixed_initiative_interrupts": mixed_interrupts,
        "false_interrupt_rate": round(false_interrupt_rate, 4),
    }

    return {
        "lab_id": "cs329z_lab08",
        "topic": "Contextual Integrity Privacy Defense & Proactive Mixed-Initiative Calibration",
        "fundamental_limit": "boundary_constraint",
        "metrics": metrics,
        "takeaway": (
            f"Runtime Contextual Integrity gating cuts privacy leakage from {prompt_leak_rate:.1%} "
            f"to {ci_leak_rate:.1%} at {ci_utility_retention:.1%} utility retention (while 7 linked "
            f"quasi-identifiers push deanonymization risk to {deanon_7:.1%}), and expected-utility "
            f"mixed-initiative gating lifts net utility to {mixed_util:.1f} vs. {always_act_util:.1f} "
            f"(always-act) and {always_ask_util:.1f} (always-ask)."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(simulate(), indent=2))
