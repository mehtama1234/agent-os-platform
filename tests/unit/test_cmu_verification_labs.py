"""Unit tests for CMU 11-768 Deterministic Zero-GPU Verification Labs (ADR-278)."""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
LAB_RUNNER_PATH = ROOT / "knowledge" / "cmu-11768" / "labs" / "run_cmu_verification_labs.py"
EXPORT_JSON_PATH = (
    ROOT / "knowledge" / "cmu-11768" / "data" / "exports" / "lab-verification-results.json"
)
CS329Z_EXPORT_PATH = (
    ROOT / "knowledge" / "stanford-cs329z" / "data" / "exports" / "lab-verification-results.json"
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
    spec = importlib.util.spec_from_file_location("run_cmu_verification_labs", LAB_RUNNER_PATH)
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


def test_cmu_labs_deterministic_output_matches_export() -> None:
    mod = _load_runner_module()
    assert mod.SEED == 202611768

    run_one = mod.run_all_labs()
    run_two = mod.run_all_labs()
    assert run_one == run_two, "Lab runner output must be 100% deterministic across calls"

    assert EXPORT_JSON_PATH.is_file(), f"Missing exported JSON: {EXPORT_JSON_PATH}"
    exported = json.loads(EXPORT_JSON_PATH.read_text(encoding="utf-8"))
    assert run_one == exported, (
        "In-process runner output drifted from committed lab-verification-results.json; "
        "re-run python3 knowledge/cmu-11768/labs/run_cmu_verification_labs.py"
    )


def test_cmu_labs_schema_and_all_passed() -> None:
    exported = json.loads(EXPORT_JSON_PATH.read_text(encoding="utf-8"))
    cs329z = json.loads(CS329Z_EXPORT_PATH.read_text(encoding="utf-8"))

    # Top-level keys match stanford-cs329z schema exactly.
    assert set(exported.keys()) == set(cs329z.keys())
    assert exported["course"] == "cmu-11768"
    assert exported["labs_total"] == 8
    assert exported["labs_passed"] == 8
    assert exported["all_passed"] is True

    results = exported["results"]
    assert len(results) == 8
    expected_ids = [f"cmu_lab0{i}" for i in range(1, 9)]
    assert [r["lab_id"] for r in results] == expected_ids

    expected_entry_keys = set(cs329z["results"][0].keys())
    for r in results:
        assert set(r.keys()) == expected_entry_keys
        assert r["fundamental_limit"] in VALID_FUNDAMENTAL_LIMITS
        assert isinstance(r["metrics"], dict) and len(r["metrics"]) > 0
        assert isinstance(r["topic"], str) and r["topic"].strip()
        assert isinstance(r["takeaway"], str) and r["takeaway"].strip()


def test_cmu_labs_key_quantitative_invariants() -> None:
    exported = json.loads(EXPORT_JSON_PATH.read_text(encoding="utf-8"))
    by_id = {r["lab_id"]: r for r in exported["results"]}

    # Lab 01: 84.6% KV-cache savings + COMPACT_THRESHOLD=6000 compaction
    m1 = by_id["cmu_lab01"]["metrics"]
    assert by_id["cmu_lab01"]["fundamental_limit"] == "waiting_or_movement"
    assert m1["turns_simulated"] == 12
    assert 84.5 <= m1["kv_cache_token_savings_pct"] <= 84.7
    assert m1["compact_threshold_tokens"] == 6000
    assert m1["compaction_token_savings_pct"] > 50.0

    # Lab 02: Progressive disclosure 0 leakage + token reduction
    m2 = by_id["cmu_lab02"]["metrics"]
    assert by_id["cmu_lab02"]["fundamental_limit"] == "information"
    assert m2["skills_in_catalog"] == 12
    assert m2["unloaded_skill_leakage_count"] == 0
    assert m2["prompt_token_reduction_pct"] > 75.0

    # Lab 03: 4-way chess observation A/B
    m3 = by_id["cmu_lab03"]["metrics"]
    assert by_id["cmu_lab03"]["fundamental_limit"] == "information"
    assert m3["deepseek_v4_flash_illegal_drop_pts"] > 20.0
    assert m3["gpt_oss_illegal_drop_pts"] > 25.0

    # Lab 04: Harbor mutation testing + VLM Macro-MCC calibration
    m4 = by_id["cmu_lab04"]["metrics"]
    assert by_id["cmu_lab04"]["fundamental_limit"] == "incentive_or_proxy_gap"
    assert m4["oracle_reward"] == 1.0
    assert m4["nop_reward"] == 0.0
    assert m4["mutant_forgery_reward"] == 0.0
    assert m4["mutant_hardcoded_reward"] == 0.0
    assert m4["mutant_sum_crates_reward"] == 0.0
    assert m4["mutant_illegible_reward"] == 1.0
    assert m4["calibrated_vlm_macro_mcc"] > m4["uncalibrated_vlm_macro_mcc"] + 0.4

    # Lab 05: TITO 0-drift vs string detokenization drift
    m5 = by_id["cmu_lab05"]["metrics"]
    assert by_id["cmu_lab05"]["fundamental_limit"] == "boundary_constraint"
    assert m5["detok_drift_episodes"] > 0
    assert m5["tito_drift_episodes"] == 0
    assert m5["tito_token_mismatch_count"] == 0
    assert m5["tito_logprob_alignment_pct"] == 100.0

    # Lab 06: ScottyRL Sync vs Async GRPO & Staleness IW
    m6 = by_id["cmu_lab06"]["metrics"]
    assert by_id["cmu_lab06"]["fundamental_limit"] == "sample_support"
    assert m6["sync_grpo_g8_final_reward"] > m6["reinforce_g1_final_reward"]
    assert m6["async_stale4_iw_final_reward"] > m6["async_stale4_noiw_final_reward"]
    assert m6["async_stale4_iw_grad_variance"] < m6["async_stale4_noiw_grad_variance"]
    assert m6["async_throughput_speedup_x"] >= 2.2

    # Lab 07: pass^10 consistent 60% specialist beats noisy 80% generalist
    m7 = by_id["cmu_lab07"]["metrics"]
    assert by_id["cmu_lab07"]["fundamental_limit"] == "incentive_or_proxy_gap"
    assert m7["specialist_pass_power_10_exact"] == 0.6
    assert abs(m7["generalist_pass_power_10_exact"] - 0.1074) < 1e-4
    assert m7["specialist_pass_power_10_exact"] > m7["generalist_pass_power_10_exact"]

    # Lab 08: Emergent protocol drift vs typed handoff contracts
    m8 = by_id["cmu_lab08"]["metrics"]
    assert by_id["cmu_lab08"]["fundamental_limit"] == "feedback_or_delay"
    assert m8["typed_contract_auditability_budget2_pct"] == 100.0
    assert m8["typed_contract_silent_misread_budget2_pct"] == 0.0
    assert m8["free_text_auditability_budget2_pct"] < 30.0


def test_cmu_labs_no_marketing_cliches_or_circular_words() -> None:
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

    assert not violations, "Content quality violations in CMU labs:\n" + "\n".join(violations)
