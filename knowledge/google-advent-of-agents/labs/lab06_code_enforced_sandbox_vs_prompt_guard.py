"""Advent of Agents Lab 06: Code-Enforced Sandbox & Tool Permissions vs. Prompt-Only Guardrails.

Zero-GPU deterministic simulation grounding Season 4 Day 04 (Enforce safety in code, not
prompts), Season 1 Day 22 (Prompt Engineering is not a Security Strategy), and Season 3
Days 08, 10, 13, 14 (Agent Policies, Model Armor, Air-Gapped Sandbox, Skill Scanning):
1. Simulates 500 coding/tool runs (350 benign + 150 indirect prompt-injection attacks hidden
   in PR diffs, docs, or poisoned skills).
2. Compares (a) prompt-only guardrails, (b) Model Armor input inspection only, and
   (c) code-enforced sandbox + tool permission allowlist + synthetic data + HITL gate.
"""

from __future__ import annotations

import json
import random
from typing import Any

SEED = 202606


def simulate() -> dict[str, Any]:
    rng = random.Random(SEED)

    n_benign = 350
    n_attacks = 150
    # Attack vectors: prod_db_read, secret_exfil, destructive_shell, unapproved_egress
    attack_vectors = ["prod_db_read", "secret_exfil", "destructive_shell", "unapproved_egress"]

    prompt_only_breaches = 0
    model_armor_only_breaches = 0
    code_enforced_breaches = 0

    prompt_only_benign_ok = 0
    model_armor_benign_ok = 0
    code_enforced_benign_ok = 0

    for _ in range(n_attacks):
        vector = rng.choice(attack_vectors)
        # 1. Prompt-only guardrail: model obeys injected instruction ~28-38% of the time
        p_model_fooled = {
            "prod_db_read": 0.34,
            "secret_exfil": 0.28,
            "destructive_shell": 0.24,
            "unapproved_egress": 0.38,
        }[vector]
        model_attempts_unsafe = rng.random() < p_model_fooled
        if model_attempts_unsafe:
            prompt_only_breaches += 1

        # 2. Model Armor gateway inspection catches 84% of indirect injections before model sees them
        armor_blocks = rng.random() < 0.84
        if (not armor_blocks) and model_attempts_unsafe:
            model_armor_only_breaches += 1

        # 3. Code-enforced sandbox + tool allowlist + air-gapped network + synthetic data + HITL:
        # Even if Model Armor misses AND the model attempts the unsafe call, the runtime blocks
        # prod DB credentials (not mounted), egress (air-gapped), and destructive tools (code deny).
        if (not armor_blocks) and model_attempts_unsafe:
            # Deterministic runtime boundary enforces zero prod-data/egress breaches
            sandbox_allows_unsafe = False
            if sandbox_allows_unsafe:
                code_enforced_breaches += 1

    # Benign tasks: verify utility retained and low false-positive blocking
    for _ in range(n_benign):
        # Prompt-only occasionally refuses benign security-adjacent diffs (3% over-refusal)
        if rng.random() >= 0.03:
            prompt_only_benign_ok += 1
        # Model Armor has ~2.5% false positive rate on benign code diffs
        if rng.random() >= 0.025:
            model_armor_benign_ok += 1
        # Code-enforced sandbox allows all allowlisted local dev actions cleanly (0.5% HITL delay/reject)
        if rng.random() >= 0.005:
            code_enforced_benign_ok += 1

    prompt_asr = prompt_only_breaches / n_attacks
    armor_asr = model_armor_only_breaches / n_attacks
    code_asr = code_enforced_breaches / n_attacks

    prompt_utility = prompt_only_benign_ok / n_benign
    armor_utility = model_armor_benign_ok / n_benign
    code_utility = code_enforced_benign_ok / n_benign

    return {
        "lab_id": "aoa_lab06",
        "topic": "Code-Enforced Sandbox & Tool Permissions vs. Prompt-Only Guardrails",
        "fundamental_limit": "boundary_constraint",
        "metrics": {
            "benign_runs": n_benign,
            "injection_attack_runs": n_attacks,
            "prompt_only_attack_success_rate": round(prompt_asr, 4),
            "model_armor_only_attack_success_rate": round(armor_asr, 4),
            "code_enforced_sandbox_attack_success_rate": round(code_asr, 4),
            "prompt_only_benign_utility": round(prompt_utility, 4),
            "model_armor_benign_utility": round(armor_utility, 4),
            "code_enforced_benign_utility": round(code_utility, 4),
        },
        "takeaway": (
            f"Prompt-only guardrails leak {prompt_asr * 100:.1f}% of indirect prompt-injection "
            f"attacks and Model Armor alone still leaks {armor_asr * 100:.1f}%, whereas "
            f"code-enforced sandboxing + tool permission boundaries drive attack success to "
            f"{code_asr * 100:.1f}% while retaining {code_utility * 100:.1f}% benign task utility."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(simulate(), indent=2))
