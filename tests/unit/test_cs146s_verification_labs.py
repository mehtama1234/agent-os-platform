"""Unit tests for Stanford CS146S Deterministic Zero-GPU Verification Labs."""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
LAB_RUNNER_PATH = (
    ROOT / "knowledge" / "stanford-cs146s" / "labs" / "run_cs146s_verification_labs.py"
)
EXPORT_JSON_PATH = (
    ROOT / "knowledge" / "stanford-cs146s" / "data" / "exports" / "lab-verification-results.json"
)
CMU_EXPORT_PATH = (
    ROOT / "knowledge" / "cmu-11768" / "data" / "exports" / "lab-verification-results.json"
)

VALID_FUNDAMENTAL_LIMITS = {
    "information",
    "waiting_or_movement",
    "feedback_or_delay",
    "sample_support",
    "boundary_constraint",
    "incentive_or_proxy_gap",
}

MARKETING_CLICHES = (
    "revolutionary",
    "paradigm shift",
    "state-of-the-art",
    "holistic",
    "unlocks",
    "seamless",
    "game-changer",
    "synergy",
    "cutting-edge",
    "next-generation",
)

CIRCULAR_RESULT_WORDS = (
    "more robust",
    "more efficient",
    "works better",
    "better performance",
    "higher accuracy",
    "more scalable",
)


def _load_runner_module() -> Any:
    assert LAB_RUNNER_PATH.is_file(), f"Missing lab runner: {LAB_RUNNER_PATH}"
    spec = importlib.util.spec_from_file_location("run_cs146s_verification_labs", LAB_RUNNER_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _find_forbidden_phrases(text: str, phrases: tuple[str, ...]) -> list[str]:
    lowered = text.lower()
    hits: list[str] = []
    for phrase in phrases:
        if re.search(r"\b" + re.escape(phrase.lower()) + r"\b", lowered):
            hits.append(phrase)
    return hits


def test_cs146s_labs_deterministic_output_matches_export() -> None:
    mod = _load_runner_module()
    assert mod.SEED == 2026146

    run_one = mod.run_all_labs()
    run_two = mod.run_all_labs()
    assert run_one == run_two, "Lab runner output must be 100% deterministic across calls"

    assert EXPORT_JSON_PATH.is_file(), f"Missing exported JSON: {EXPORT_JSON_PATH}"
    exported = json.loads(EXPORT_JSON_PATH.read_text(encoding="utf-8"))
    assert run_one == exported, (
        "In-process runner output drifted from committed lab-verification-results.json; "
        "re-run python3 knowledge/stanford-cs146s/labs/run_cs146s_verification_labs.py"
    )


def test_cs146s_labs_schema_and_all_passed() -> None:
    exported = json.loads(EXPORT_JSON_PATH.read_text(encoding="utf-8"))
    cmu = json.loads(CMU_EXPORT_PATH.read_text(encoding="utf-8"))

    # Top-level keys match cmu-11768 schema exactly.
    assert set(exported.keys()) == set(cmu.keys())
    assert exported["course"] == "stanford-cs146s"
    assert exported["labs_total"] == 8
    assert exported["labs_passed"] == 8
    assert exported["all_passed"] is True

    results = exported["results"]
    assert len(results) == 8
    expected_ids = [f"cs146s_lab0{i}" for i in range(1, 9)]
    assert [r["lab_id"] for r in results] == expected_ids

    expected_entry_keys = set(cmu["results"][0].keys())
    for r in results:
        assert set(r.keys()) == expected_entry_keys
        assert r["fundamental_limit"] in VALID_FUNDAMENTAL_LIMITS
        assert isinstance(r["metrics"], dict) and len(r["metrics"]) > 0
        assert isinstance(r["topic"], str) and r["topic"].strip()
        assert isinstance(r["takeaway"], str) and r["takeaway"].strip()


def test_cs146s_labs_key_quantitative_invariants() -> None:
    exported = json.loads(EXPORT_JSON_PATH.read_text(encoding="utf-8"))
    by_id = {r["lab_id"]: r for r in exported["results"]}

    # Lab 01: MCP least-privilege tool scoping blocks 100% of unauthorized calls
    m1 = by_id["cs146s_lab01"]["metrics"]
    assert by_id["cs146s_lab01"]["fundamental_limit"] == "boundary_constraint"
    assert m1["injection_attempts"] == 100
    assert m1["wildcard_unauthorized_executed"] > 20
    assert m1["scoped_token_unauthorized_executed"] == 0
    assert m1["scoped_token_blocked_rate_pct"] == 100.0
    assert m1["scoped_token_legitimate_pass_rate_pct"] == 100.0

    # Lab 02: Spec-driven test-first patch verification lifts clean merge rate
    m2 = by_id["cs146s_lab02"]["metrics"]
    assert by_id["cs146s_lab02"]["fundamental_limit"] == "incentive_or_proxy_gap"
    assert m2["bugfix_tasks"] == 80
    assert m2["test_first_clean_merge_rate_pct"] > 85.0
    assert m2["clean_merge_rate_gain_pts"] > 30.0
    assert m2["test_first_regression_rate_pct"] < m2["unconstrained_regression_rate_pct"]

    # Lab 03: Repo-map context budgeting cuts prompt tokens >80% while keeping recall
    m3 = by_id["cs146s_lab03"]["metrics"]
    assert by_id["cs146s_lab03"]["fundamental_limit"] == "waiting_or_movement"
    assert m3["prompt_token_reduction_pct"] > 80.0
    assert m3["repo_map_target_file_recall_pct"] >= 98.0

    # Lab 04: Deterministic AST & lockfile drift gate catches 100% pre-merge with 0 FPs
    m4 = by_id["cs146s_lab04"]["metrics"]
    assert by_id["cs146s_lab04"]["fundamental_limit"] == "boundary_constraint"
    assert m4["prs_simulated"] == 60
    assert m4["deterministic_gate_catch_rate_pct"] == 100.0
    assert m4["deterministic_gate_false_positive_count"] == 0
    assert m4["manual_review_catch_rate_pct"] < 70.0

    # Lab 05: Metric-gated canary rollout cuts blast radius and speeds rollback
    m5 = by_id["cs146s_lab05"]["metrics"]
    assert by_id["cs146s_lab05"]["fundamental_limit"] == "feedback_or_delay"
    assert m5["canary_max_traffic_stage_pct"] == 5
    assert m5["blast_radius_reduction_pct"] > 95.0
    assert m5["rollback_speedup_x"] >= 5.0
    assert m5["canary_impacted_requests"] < m5["big_bang_impacted_requests"]

    # Lab 06: Invariant-backed code-review triage cuts false alarms and raises acceptance
    m6 = by_id["cs146s_lab06"]["metrics"]
    assert by_id["cs146s_lab06"]["fundamental_limit"] == "information"
    assert m6["false_alarm_reduction_pts"] > 70.0
    assert m6["acceptance_rate_gain_pts"] > 60.0
    assert m6["invariant_dev_acceptance_rate_pct"] > 80.0

    # Lab 07: Idempotent CI retry + flake quarantine cuts wasted compute >80%
    m7 = by_id["cs146s_lab07"]["metrics"]
    assert by_id["cs146s_lab07"]["fundamental_limit"] == "sample_support"
    assert m7["ci_runs_simulated"] == 200
    assert m7["transient_flake_rate_pct"] == 4.0
    assert m7["wasted_compute_reduction_pct"] > 80.0
    assert m7["quarantine_spurious_red_builds"] == 0

    # Lab 08: Human diff comprehension decays steeply above 400 LOC vs stacked small PRs
    m8 = by_id["cs146s_lab08"]["metrics"]
    assert by_id["cs146s_lab08"]["fundamental_limit"] == "feedback_or_delay"
    assert m8["detection_rate_80_loc_pct"] > 75.0
    assert m8["detection_rate_200_loc_pct"] > 70.0
    assert m8["detection_rate_1600_loc_pct"] < 25.0
    assert m8["decay_above_400_loc_pts"] > 35.0
    assert m8["stacked_vs_monolithic_gain_pts"] > 55.0


def test_cs146s_labs_no_marketing_cliches_or_circular_words() -> None:
    exported = json.loads(EXPORT_JSON_PATH.read_text(encoding="utf-8"))
    violations: list[str] = []

    for r in exported["results"]:
        for field in ("topic", "takeaway"):
            text = str(r[field])
            cliches = _find_forbidden_phrases(text, MARKETING_CLICHES)
            circular = _find_forbidden_phrases(text, CIRCULAR_RESULT_WORDS)
            if cliches:
                violations.append(f"{r['lab_id']}.{field} clichés: {cliches}")
            if circular:
                violations.append(f"{r['lab_id']}.{field} circular words: {circular}")

    assert not violations, "Content quality violations in CS146S labs:\n" + "\n".join(violations)
