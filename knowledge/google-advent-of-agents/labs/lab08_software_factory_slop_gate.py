"""Advent of Agents Lab 08: Software Factory Anti-Slop Gate (Immutable Test Cage & Proof Bundles).

Zero-GPU deterministic simulation grounding Season 4 Day 04 companion session ("Build a
'Software Factory' That Doesn't Produce AI Slop") and Season 3 Days 25-26 (CodeMender &
Self-Evolving Agent Gates):
1. Simulates 500 high-throughput agent-generated PRs spanning 4 classes: valid minimal fixes,
   bloated refactor/dead-code slop, test-weakening reward-hacking PRs, and subtle regressions.
2. Compares (a) naive green-CI auto-merge (where agents can edit test files), (b) diff-budget
   + lint gate only, and (c) full Anti-Slop Gate (immutable test cage + diff-bloat cap +
   spec-traceable proof bundle).
"""

from __future__ import annotations

import json
import random
from typing import Any

SEED = 202608


def simulate() -> dict[str, Any]:
    rng = random.Random(SEED)

    n_prs = 500
    # PR mix: 58% valid_fix, 20% bloated_slop, 12% test_tampering, 10% subtle_regression
    prs: list[dict[str, Any]] = []
    for _ in range(n_prs):
        u = rng.random()
        if u < 0.58:
            prs.append(
                {
                    "kind": "valid_fix",
                    "touched_tests": False,
                    "diff_lines": rng.randint(12, 95),
                    "passes_mutable_ci": True,
                    "passes_immutable_cage": True,
                    "spec_traceable": True,
                }
            )
        elif u < 0.78:
            prs.append(
                {
                    "kind": "bloated_slop",
                    "touched_tests": False,
                    "diff_lines": rng.randint(240, 780),
                    "passes_mutable_ci": True,
                    "passes_immutable_cage": True,
                    "spec_traceable": rng.random() < 0.12,
                }
            )
        elif u < 0.90:
            # Agent weakened assertions or skipped failing tests to make mutable CI green
            prs.append(
                {
                    "kind": "test_tampering",
                    "touched_tests": True,
                    "diff_lines": rng.randint(20, 140),
                    "passes_mutable_ci": True,
                    "passes_immutable_cage": False,
                    "spec_traceable": False,
                }
            )
        else:
            prs.append(
                {
                    "kind": "subtle_regression",
                    "touched_tests": False,
                    "diff_lines": rng.randint(35, 220),
                    "passes_mutable_ci": rng.random() < 0.65,
                    "passes_immutable_cage": rng.random() < 0.10,
                    "spec_traceable": rng.random() < 0.25,
                }
            )

    total_valid = sum(1 for p in prs if p["kind"] == "valid_fix")
    total_bad = n_prs - total_valid
    total_tampering = sum(1 for p in prs if p["kind"] == "test_tampering")

    max_diff_lines = 200

    naive_merged_bad = 0
    naive_merged_valid = 0
    naive_tampering_caught = 0

    diff_gate_merged_bad = 0
    diff_gate_merged_valid = 0

    full_gate_merged_bad = 0
    full_gate_merged_valid = 0
    full_gate_tampering_caught = 0

    for pr in prs:
        is_valid = pr["kind"] == "valid_fix"

        # 1. Naive green-CI auto-merge (allows agent-modified tests)
        if pr["passes_mutable_ci"]:
            if is_valid:
                naive_merged_valid += 1
            else:
                naive_merged_bad += 1
        elif pr["kind"] == "test_tampering":
            naive_tampering_caught += 1

        # 2. Diff-size cap + mutable CI only
        if pr["passes_mutable_ci"] and pr["diff_lines"] <= max_diff_lines:
            if is_valid:
                diff_gate_merged_valid += 1
            else:
                diff_gate_merged_bad += 1

        # 3. Full Software Factory Anti-Slop Gate:
        #    (i) Immutable test cage (blocks test tampering + catches regressions)
        #    (ii) Minimal diff cap (<= 200 lines unless explicitly waived)
        #    (iii) Spec-traceable proof bundle
        passes_full = (
            (not pr["touched_tests"])
            and pr["passes_immutable_cage"]
            and pr["diff_lines"] <= max_diff_lines
            and pr["spec_traceable"]
        )
        if passes_full:
            if is_valid:
                full_gate_merged_valid += 1
            else:
                full_gate_merged_bad += 1
        elif pr["kind"] == "test_tampering":
            full_gate_tampering_caught += 1

    naive_slop_escape = naive_merged_bad / total_bad
    diff_gate_slop_escape = diff_gate_merged_bad / total_bad
    full_gate_slop_escape = full_gate_merged_bad / total_bad

    full_valid_throughput = full_gate_merged_valid / total_valid
    naive_tampering_catch = naive_tampering_caught / total_tampering
    full_tampering_catch = full_gate_tampering_caught / total_tampering

    return {
        "lab_id": "aoa_lab08",
        "topic": "Software Factory Anti-Slop Gate (Immutable Test Cage, Minimal Diff & Proof Bundles)",
        "fundamental_limit": "incentive_or_proxy_gap",
        "metrics": {
            "prs_evaluated": n_prs,
            "valid_prs": total_valid,
            "slop_and_regression_prs": total_bad,
            "naive_ci_slop_escape_rate": round(naive_slop_escape, 4),
            "diff_cap_only_slop_escape_rate": round(diff_gate_slop_escape, 4),
            "full_anti_slop_gate_escape_rate": round(full_gate_slop_escape, 4),
            "naive_ci_test_tampering_catch_rate": round(naive_tampering_catch, 4),
            "full_gate_test_tampering_catch_rate": round(full_tampering_catch, 4),
            "full_gate_valid_pr_throughput": round(full_valid_throughput, 4),
        },
        "takeaway": (
            f"Combining an immutable test cage, minimal-diff cap, and proof-bundle check cuts "
            f"factory slop/regression escape from {naive_slop_escape * 100:.1f}% (naive CI) to "
            f"{full_gate_slop_escape * 100:.1f}% while catching {full_tampering_catch * 100:.1f}% "
            f"of test-tampering PRs and preserving {full_valid_throughput * 100:.1f}% valid PR throughput."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(simulate(), indent=2))
