"""Unit tests for Stanford CS329A Deterministic Zero-GPU Verification Labs (ADR-279)."""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
LAB_RUNNER_PATH = ROOT / "knowledge" / "stanford-cs329a" / "labs" / "run_cs329a_verification_labs.py"
EXPORT_JSON_PATH = (
    ROOT / "knowledge" / "stanford-cs329a" / "data" / "exports" / "lab-verification-results.json"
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
    spec = importlib.util.spec_from_file_location("run_cs329a_verification_labs", LAB_RUNNER_PATH)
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


def test_cs329a_labs_deterministic_output_matches_export() -> None:
    mod = _load_runner_module()
    assert mod.SEED == 2026329

    run_one = mod.run_all_labs()
    run_two = mod.run_all_labs()
    assert run_one == run_two, "Lab runner output must be 100% deterministic across calls"

    assert EXPORT_JSON_PATH.is_file(), f"Missing exported JSON: {EXPORT_JSON_PATH}"
    exported = json.loads(EXPORT_JSON_PATH.read_text(encoding="utf-8"))
    assert run_one == exported, (
        "In-process runner output drifted from committed lab-verification-results.json; "
        "re-run python3 knowledge/stanford-cs329a/labs/run_cs329a_verification_labs.py"
    )


def test_cs329a_labs_schema_and_all_passed() -> None:
    exported = json.loads(EXPORT_JSON_PATH.read_text(encoding="utf-8"))
    cmu = json.loads(CMU_EXPORT_PATH.read_text(encoding="utf-8"))

    # Top-level keys match cmu-11768 schema exactly.
    assert set(exported.keys()) == set(cmu.keys())
    assert exported["course"] == "stanford-cs329a"
    assert exported["labs_total"] == 4
    assert exported["labs_passed"] == 4
    assert exported["all_passed"] is True

    results = exported["results"]
    assert len(results) == 4
    expected_ids = [f"cs329a_lab0{i}" for i in range(1, 5)]
    assert [r["lab_id"] for r in results] == expected_ids

    expected_entry_keys = set(cmu["results"][0].keys())
    for r in results:
        assert set(r.keys()) == expected_entry_keys
        assert r["fundamental_limit"] in VALID_FUNDAMENTAL_LIMITS
        assert isinstance(r["metrics"], dict) and len(r["metrics"]) > 0
        assert isinstance(r["topic"], str) and r["topic"].strip()
        assert isinstance(r["takeaway"], str) and r["takeaway"].strip()


def test_cs329a_labs_key_quantitative_invariants() -> None:
    exported = json.loads(EXPORT_JSON_PATH.read_text(encoding="utf-8"))
    by_id = {r["lab_id"]: r for r in exported["results"]}

    # Lab 01: PRM step verification vs ORM credit assignment
    m1 = by_id["cs329a_lab01"]["metrics"]
    assert by_id["cs329a_lab01"]["fundamental_limit"] == "feedback_or_delay"
    assert m1["trajectories_simulated"] == 120
    assert m1["steps_per_trajectory"] == 8
    assert m1["lucky_wrong_step_chains"] > 0
    assert m1["prm_valid_chain_precision"] > m1["orm_valid_chain_precision"] + 0.15
    assert m1["prm_early_error_localization_rate"] > 0.75
    assert m1["prm_mean_steps_to_first_error_flag"] < m1["orm_mean_feedback_delay_steps"] - 2.0

    # Lab 02: Self-play synthetic data collapse vs verifier-filtered bootstrapping
    m2 = by_id["cs329a_lab02"]["metrics"]
    assert by_id["cs329a_lab02"]["fundamental_limit"] == "sample_support"
    assert m2["generations"] == 6
    assert m2["unfiltered_gen6_solve_rate"] < m2["initial_solve_rate"] - 0.15
    assert m2["verifier_filtered_gen6_solve_rate"] > m2["initial_solve_rate"] + 0.15
    assert m2["unfiltered_variance_retention_pct"] < 55.0
    assert m2["verifier_filtered_variance_retention_pct"] > 80.0
    assert m2["verifier_filtered_gen6_active_modes"] == m2["ground_truth_modes"]
    assert m2["unfiltered_gen6_active_modes"] < m2["ground_truth_modes"]
    assert m2["verifier_filtered_gen6_mean_abs_offset"] < m2["unfiltered_gen6_mean_abs_offset"] * 0.4

    # Lab 03: Test-time compute scaling — Best-of-N vs Process-Guided Beam Search
    m3 = by_id["cs329a_lab03"]["metrics"]
    assert by_id["cs329a_lab03"]["fundamental_limit"] == "waiting_or_movement"
    assert m3["tasks_evaluated"] == 100
    assert m3["best_of_n_tokens_per_task"] == m3["beam_search_tokens_per_task"]
    assert m3["beam_search_solve_rate"] > m3["best_of_n_solve_rate"] + 0.15
    assert m3["best_of_n_solve_rate"] > m3["single_sample_solve_rate"]
    assert (
        m3["beam_search_wasted_post_error_token_pct"]
        < m3["best_of_n_wasted_post_error_token_pct"] - 20.0
    )

    # Lab 04: Reflective Prompt Evolution (GEPA) vs Blind Random Mutation
    m4 = by_id["cs329a_lab04"]["metrics"]
    assert by_id["cs329a_lab04"]["fundamental_limit"] == "information"
    assert m4["optimization_rounds"] == 20
    assert m4["gepa_final_held_out_pass_rate"] > m4["blind_mutation_final_held_out_pass_rate"] + 0.25
    assert m4["gepa_final_held_out_pass_rate"] >= 0.90
    assert m4["gepa_rounds_to_80pct"] <= 14
    assert m4["gepa_rounds_to_surpass_blind_final"] <= 6
    assert m4["convergence_speedup_x"] >= 3.0


def test_cs329a_labs_no_marketing_cliches_or_circular_words() -> None:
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

    assert not violations, "Content quality violations in CS329A labs:\n" + "\n".join(violations)
