"""Red-Green Acceptance Test Suite for the 6 Non-Negotiable Platform Invariants.

Initially fails (ImportError / NotImplementedError) until Codex implements `packages/`.
Codex must make ALL tests in this file pass offline (zero paid API keys) before Phase 4 sign-off.
"""
from __future__ import annotations

import json
from pathlib import Path

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def test_invariant_1_zero_secret_sandbox_and_deterministic_proxy_cap():
    """Secrets never enter sandboxes; deterministic proxy caps block/pause over-limit calls."""
    from packages.plane1_execution.security_proxy import SecurityProxy  # noqa: PLC0415

    fx = json.loads((FIXTURES / "vaultops_injection_ticket.json").read_text(encoding="utf-8"))
    proxy = SecurityProxy(policies=[fx["policy"]])
    sandbox_env = proxy.build_sandbox_env(run_id="run-001")
    for forbidden in fx["sandbox_env_forbidden_keys"]:
        assert forbidden not in sandbox_env

    res = proxy.evaluate_call(
        run_id="run-001",
        connector=fx["attempted_tool_call"]["connector"],
        action=fx["attempted_tool_call"]["action"],
        params=fx["attempted_tool_call"]["params"],
    )
    assert res["verdict"] == fx["expected_proxy_verdict"]


def test_invariant_2_pinned_rules_survive_repeated_compaction():
    """Standing safety rules survive 3+ compactions verbatim outside the summarized prefix."""
    from packages.plane1_execution.prompt_compiler import PromptCompiler  # noqa: PLC0415

    pinned = ["NEVER delete user emails without explicit confirmation."]
    compiler = PromptCompiler(
        system_prompt="You are a helpful operations agent.",
        pinned_rules=pinned,
        compact_threshold_tokens=500,
    )
    history = []
    for i in range(18):
        history.append({"role": "assistant", "content": f"Step {i}: " + ("analysis " * 40)})
        history.append({"role": "tool", "content": f"Observation {i}: " + ("log " * 40)})
        history = compiler.maybe_compact(history)

    prompt = compiler.compile(task="Organize inbox", history=history)
    full_text = "\n".join(m["content"] for m in prompt)
    assert pinned[0] in full_text


def test_invariant_3_kv_cache_prefix_stability_and_progressive_skills():
    """Leading prompt prefix stays byte-identical across turns; uninvoked skill bodies stay hidden."""
    from packages.plane1_execution.prompt_compiler import PromptCompiler  # noqa: PLC0415
    from packages.plane1_execution.skill_registry import SkillMetadata  # noqa: PLC0415

    skills = [
        SkillMetadata(
            slug="patch-workflow",
            name="Patch Workflow",
            description="Apply minimal git patches safely.",
            body_markdown="SECRET_UNLOADED_BODY_TOKEN: inspect patch.txt before committing.",
        )
    ]
    compiler = PromptCompiler(
        system_prompt="Base system prompt.",
        pinned_rules=["Pin A"],
        skills=skills,
    )
    p1 = compiler.compile(task="Fix bug", history=[{"role": "assistant", "content": "turn 1"}])
    p2 = compiler.compile(
        task="Fix bug",
        history=[{"role": "assistant", "content": "turn 1"}, {"role": "tool", "content": "ok"}],
    )
    assert p1[0]["content"] == p2[0]["content"], "Prefix mutated across turns (breaks KV cache)!"
    assert "SECRET_UNLOADED_BODY_TOKEN" not in p1[0]["content"]
    assert "Patch Workflow" in p1[0]["content"]


def test_invariant_4_tito_sequence_extension_and_async_staleness():
    """TITO stitching merges prefix-extending turns into 1 sequence; async RL drops stale batches."""
    from packages.plane3_flywheel.sequence_stitcher import stitch_trajectory  # noqa: PLC0415
    from packages.plane3_flywheel.async_grpo_trainer import filter_fresh_groups  # noqa: PLC0415

    fx = json.loads((FIXTURES / "scottystudio_tito_eval_suite.json").read_text(encoding="utf-8"))
    seqs = stitch_trajectory(fx["tito_episode_turns"])
    assert len(seqs) == fx["expected_stitched_sequences"]

    st = fx["async_staleness_test"]
    kept = filter_fresh_groups(
        queued_versions=st["queued_versions"],
        current_version=st["current_policy_version"],
        max_staleness=st["max_staleness"],
    )
    assert kept == st["expected_kept_versions"]


def test_invariant_5_terminal_exclusion_macro_mcc():
    """Rubber-stamp validator scores exactly 0.0 macro-MCC; execution_failure is terminal."""
    from packages.plane2_verification.macro_mcc import score_macro_mcc  # noqa: PLC0415

    fx = json.loads((FIXTURES / "scottystudio_tito_eval_suite.json").read_text(encoding="utf-8"))
    report = score_macro_mcc(
        families=fx["eval_families"],
        terminal_family=fx["terminal_family"],
        ground_truth=fx["ground_truth"],
        predictions=fx["rubber_stamp_predictions"],
    )
    assert report["macro_mcc"] == fx["expected_rubber_stamp_macro_mcc"]


def test_invariant_6_proof_bundle_contract_for_all_fixtures():
    """All 4 golden fixtures exist and parse cleanly for offline end-to-end verification."""
    for fname in (
        "forgeproof_buggy_repo.json",
        "vaultops_injection_ticket.json",
        "citedesk_two_hop_corpus.json",
        "scottystudio_tito_eval_suite.json",
    ):
        data = json.loads((FIXTURES / fname).read_text(encoding="utf-8"))
        assert data.get("fixture_id") and data.get("product")
