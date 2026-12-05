"""Run all 8 CS329Z Deterministic Zero-GPU Python Verification Labs.

Imports and executes lab01..lab08 in order, validates required schema and non-empty
metrics, writes `knowledge/stanford-cs329z/data/exports/lab-verification-results.json`,
and exits 0 on 8/8 pass.
"""

from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path
from typing import Any

VALID_FUNDAMENTAL_LIMITS = {
    "information",
    "waiting_or_movement",
    "feedback_or_delay",
    "sample_support",
    "boundary_constraint",
    "incentive_or_proxy_gap",
}

LAB_MODULES = [
    "lab01_compound_ai_context_budget",
    "lab02_hybrid_rag_rrf_mcp_routing",
    "lab03_observation_masking_harness_tax",
    "lab04_memory_tiers_and_mast_failure_compounding",
    "lab05_gepa_pareto_vs_scalar_rl",
    "lab06_data_flywheel_active_selection",
    "lab07_four_tuple_pass_at_k_vs_pass_power_k",
    "lab08_contextual_privacy_and_mixed_initiative",
]


def main() -> int:
    labs_dir = Path(__file__).resolve().parent
    course_dir = labs_dir.parent
    export_path = course_dir / "data" / "exports" / "lab-verification-results.json"
    export_path.parent.mkdir(parents=True, exist_ok=True)

    if str(labs_dir) not in sys.path:
        sys.path.insert(0, str(labs_dir))

    results: list[dict[str, Any]] = []
    for mod_name in LAB_MODULES:
        mod = importlib.import_module(mod_name)
        res = mod.simulate()
        assert isinstance(res, dict), f"{mod_name}: simulate() must return dict"
        for key in ("lab_id", "topic", "fundamental_limit", "metrics", "takeaway"):
            assert key in res, f"{mod_name}: missing key '{key}'"
        assert isinstance(res["lab_id"], str) and res["lab_id"].strip(), f"{mod_name}: empty lab_id"
        assert isinstance(res["topic"], str) and res["topic"].strip(), f"{mod_name}: empty topic"
        assert res["fundamental_limit"] in VALID_FUNDAMENTAL_LIMITS, (
            f"{mod_name}: invalid fundamental_limit '{res['fundamental_limit']}'"
        )
        assert isinstance(res["metrics"], dict) and len(res["metrics"]) > 0, (
            f"{mod_name}: metrics must be a non-empty dict"
        )
        assert isinstance(res["takeaway"], str) and res["takeaway"].strip(), (
            f"{mod_name}: empty takeaway"
        )
        results.append(res)
        print(f"[PASS] {res['lab_id']} ({res['fundamental_limit']}): {res['takeaway']}")

    payload = {
        "course": "stanford-cs329z",
        "labs_total": len(LAB_MODULES),
        "labs_passed": len(results),
        "all_passed": len(results) == len(LAB_MODULES),
        "results": results,
    }
    export_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"\n8/8 labs passed. Exported results to {export_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
