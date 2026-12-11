"""Unit tests for ADR-265 Anti-Rerun Pivot Guard & Chain-of-Environments Stage Gate."""

from __future__ import annotations

import hashlib
import json

import pytest

from packages.plane3_flywheel.gepa_evolver import (
    PromptCandidate,
    TraceFailureSlice,
    check_pivot_guard,
    compute_instruction_sha256,
    evolve_and_gate_candidate,
)
from packages.plane3_flywheel.pivot_guard import (
    AntiRerunPivotGuard,
    AttemptRecord,
    ChainOfEnvironmentsGate,
    StageHandoffArtifact,
)

ERROR_FAMILIES = ["terminal_crash", "schema_error", "ux_friction"]


def _calibrated_pyramid_inputs() -> dict[str, object]:
    """Build a 10-case batch with calibrated Tier 2 judge and 100% defect recall."""
    judge_labels = [
        "terminal_crash",
        "schema_error",
        "ux_friction",
        "ux_friction",
        "clean",
        "clean",
        "clean",
        "clean",
        "clean",
        "clean",
    ]
    actual_defects = [True, True, True, True, False, False, False, False, False, False]
    tier1_flags = [True, True, False, False, False, False, False, False, False, False]
    judge_predictions = [
        "terminal_crash",
        "schema_error",
        "ux_friction",
        "clean",
        "clean",
        "clean",
        "clean",
        "clean",
        "clean",
        "clean",
    ]
    return {
        "tier1_flags": tier1_flags,
        "judge_predictions": judge_predictions,
        "judge_labels": judge_labels,
        "error_families": ERROR_FAMILIES,
        "human_reviewed_indices": [3],
        "actual_defects": actual_defects,
    }


def _valid_sha256(seed: str = "stage-checkpoint-v1") -> str:
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()


def test_mfl_rerun_trap_blocks_stalled_family_after_patience_cap() -> None:
    guard = AntiRerunPivotGuard(patience_cap=2, min_delta=0.005)

    # 1st attempt establishes baseline for recipe_a.
    d1 = guard.record_attempt(
        AttemptRecord(
            hypothesis_family="recipe_a",
            candidate_id="cand_a1",
            metric_score=0.500,
            tokens_spent=1000,
            note="baseline",
        )
    )
    assert d1.action == "allow_iteration"
    assert d1.blocked_family is None
    assert d1.consecutive_stalled_reruns == 0
    assert d1.fresh_context_required is False
    assert guard.can_run_family("recipe_a") is True

    # 2nd attempt (1st stalled rerun): improvement 0.002 < 0.005.
    d2 = guard.record_attempt(
        AttemptRecord(
            hypothesis_family="recipe_a",
            candidate_id="cand_a2",
            metric_score=0.502,
            tokens_spent=1200,
            note="small tweak",
        )
    )
    assert d2.action == "allow_iteration"
    assert d2.consecutive_stalled_reruns == 1
    assert d2.fresh_context_required is False
    assert guard.can_run_family("recipe_a") is True

    # 3rd attempt (2nd stalled rerun == patience_cap): forces structural pivot.
    d3 = guard.record_attempt(
        AttemptRecord(
            hypothesis_family="recipe_a",
            candidate_id="cand_a3",
            metric_score=0.503,
            tokens_spent=1500,
            note="another tweak",
        )
    )
    assert d3.action == "force_structural_pivot"
    assert d3.blocked_family == "recipe_a"
    assert d3.consecutive_stalled_reruns == 2
    assert d3.fresh_context_required is True
    assert d3.total_tokens_spent == 3700
    assert guard.can_run_family("recipe_a") is False
    assert guard.can_run_family("recipe_b") is True

    summary = guard.summary()
    assert summary["evidence_class"] == "repository_local_only"
    assert summary["blocked_families"] == ["recipe_a"]
    assert summary["total_attempts"] == 3
    assert summary["total_tokens_spent"] == 3700
    assert summary["rerun_to_pivot_ratio"] == pytest.approx(2.0)
    # Deterministic JSON serialization check.
    assert json.loads(json.dumps(summary)) == summary


def test_genuine_improvement_resets_stall_counter_and_allows_iteration() -> None:
    guard = AntiRerunPivotGuard(patience_cap=2, min_delta=0.005)

    guard.record_attempt(
        AttemptRecord("recipe_a", "cand_1", metric_score=0.600, tokens_spent=500)
    )
    stalled = guard.record_attempt(
        AttemptRecord("recipe_a", "cand_2", metric_score=0.602, tokens_spent=500)
    )
    assert stalled.action == "allow_iteration"
    assert stalled.consecutive_stalled_reruns == 1

    improved = guard.record_attempt(
        AttemptRecord("recipe_a", "cand_3", metric_score=0.610, tokens_spent=600)
    )
    assert improved.action == "allow_iteration"
    assert improved.blocked_family is None
    assert improved.consecutive_stalled_reruns == 0
    assert improved.fresh_context_required is False
    assert guard.best_score_by_family["recipe_a"] == pytest.approx(0.610)
    assert guard.can_run_family("recipe_a") is True


def test_structural_pivot_increments_pivots_lowers_ratio_and_allows_progress() -> None:
    guard = AntiRerunPivotGuard(patience_cap=2, min_delta=0.005)

    # Start in recipe_a, pivot once to establish non-zero pivot denominator, then stall recipe_b.
    guard.record_attempt(AttemptRecord("recipe_a", "cand_a1", 0.500, 400))
    pivot_1 = guard.record_attempt(AttemptRecord("recipe_b", "cand_b1", 0.520, 400))
    assert pivot_1.action == "allow_iteration"
    assert guard.structural_pivots == 1

    # Stall recipe_b twice (2 same-family reruns, ratio = 2 / 1 = 2.0).
    guard.record_attempt(AttemptRecord("recipe_b", "cand_b2", 0.521, 400))
    blocked_b = guard.record_attempt(AttemptRecord("recipe_b", "cand_b3", 0.522, 400))
    assert blocked_b.action == "force_structural_pivot"
    assert blocked_b.blocked_family == "recipe_b"
    assert blocked_b.rerun_to_pivot_ratio == pytest.approx(2.0)
    assert guard.can_run_family("recipe_b") is False

    # Pivot to recipe_c: structural_pivots increments to 2 and ratio drops 2.0 -> 1.0.
    pivot_2 = guard.record_attempt(AttemptRecord("recipe_c", "cand_c1", 0.580, 450))
    assert pivot_2.action == "allow_iteration"
    assert pivot_2.blocked_family is None
    assert pivot_2.consecutive_stalled_reruns == 0
    assert pivot_2.fresh_context_required is False
    assert guard.structural_pivots == 2
    assert pivot_2.rerun_to_pivot_ratio < blocked_b.rerun_to_pivot_ratio
    assert pivot_2.rerun_to_pivot_ratio == pytest.approx(1.0)

    # Subsequent genuine progress in recipe_c continues smoothly.
    progress = guard.record_attempt(AttemptRecord("recipe_c", "cand_c2", 0.620, 450))
    assert progress.action == "allow_iteration"
    assert progress.consecutive_stalled_reruns == 0


def test_chain_of_environments_gate_passes_valid_handoff_and_blocks_failures() -> None:
    gate = ChainOfEnvironmentsGate(
        capability_floors={
            "math": 0.40,
            "code": 0.35,
            "terminal": 0.05,
        }
    )

    valid_artifact = StageHandoffArtifact(
        stage_id="sft->rl",
        checkpoint_digest=_valid_sha256("sft-ckpt-001"),
        notes="Verified SFT checkpoint with balanced terminal + code trajectories.",
        capability_scores={"math": 0.62, "code": 0.54, "terminal": 0.21},
    )
    verdict_ok = gate.evaluate(valid_artifact)
    assert verdict_ok.passed is True
    assert verdict_ok.stage_id == "sft->rl"
    assert verdict_ok.failed_floors == {}

    # Invalid digest (not 64-char hex).
    bad_digest = StageHandoffArtifact(
        stage_id="sft->rl",
        checkpoint_digest="not-a-valid-sha256",
        notes="Has notes but invalid digest.",
        capability_scores={"math": 0.62, "code": 0.54, "terminal": 0.21},
    )
    verdict_digest = gate.evaluate(bad_digest)
    assert verdict_digest.passed is False
    assert "invalid_checkpoint_digest" in verdict_digest.reason

    # Empty / whitespace-only notes.
    empty_notes = StageHandoffArtifact(
        stage_id="sft->rl",
        checkpoint_digest=_valid_sha256("sft-ckpt-002"),
        notes="   \n\t  ",
        capability_scores={"math": 0.62, "code": 0.54, "terminal": 0.21},
    )
    verdict_notes = gate.evaluate(empty_notes)
    assert verdict_notes.passed is False
    assert "empty_handoff_notes" in verdict_notes.reason

    # Silent-zero terminal capability collapse (like MFL 0/2,349 TB-Lite).
    collapsed_terminal = StageHandoffArtifact(
        stage_id="rl->rlhf",
        checkpoint_digest=_valid_sha256("rl-ckpt-003"),
        notes="RL stage completed with high math/code scores.",
        capability_scores={"math": 0.78, "code": 0.66, "terminal": 0.0},
    )
    verdict_collapse = gate.evaluate(collapsed_terminal)
    assert verdict_collapse.passed is False
    assert verdict_collapse.failed_floors == {"terminal": (0.0, 0.05)}
    assert "capability_below_floor:terminal" in verdict_collapse.reason

    # Missing required capability fails closed.
    missing_cap = StageHandoffArtifact(
        stage_id="rl->rlhf",
        checkpoint_digest=_valid_sha256("rl-ckpt-004"),
        notes="Missing terminal eval key.",
        capability_scores={"math": 0.78, "code": 0.66},
    )
    verdict_missing = gate.evaluate(missing_cap)
    assert verdict_missing.passed is False
    assert "terminal" in verdict_missing.failed_floors
    assert "missing_capability_score:terminal" in verdict_missing.reason


def test_gepa_evolver_pivot_guard_integration_blocks_stalled_family() -> None:
    guard = AntiRerunPivotGuard(patience_cap=2, min_delta=0.01)
    parent = PromptCandidate(
        candidate_id="prompt_base",
        parent_id=None,
        instruction_text="Follow verified tool contracts.",
        slice_scores={"slice_a": 0.78, "slice_b": 0.80},
        instruction_sha256=compute_instruction_sha256("Follow verified tool contracts."),
    )
    failures = [
        TraceFailureSlice(
            slice_id="slice_a",
            error_family="schema_error",
            diagnostic_note="Validate output fields before returning.",
        )
    ]
    trial_outcomes = [[True, True, True] for _ in range(10)]
    pyramid_inputs = _calibrated_pyramid_inputs()

    # Baseline via direct helper check_pivot_guard.
    d0 = check_pivot_guard(
        guard,
        hypothesis_family="prompt_family_alpha",
        candidate=parent,
        tokens_spent=200,
    )
    assert d0.action == "allow_iteration"

    # 1st stalled rerun via evolve_and_gate_candidate (mean 0.792 vs 0.790: delta 0.002 < 0.01).
    r1 = evolve_and_gate_candidate(
        parent=parent,
        pool=[parent],
        failure_slices=failures,
        candidate_slice_scores={"slice_a": 0.784, "slice_b": 0.800},
        trial_outcomes=trial_outcomes,
        k=3,
        regressions=0,
        pivot_guard=guard,
        hypothesis_family="prompt_family_alpha",
        tokens_spent=300,
        **pyramid_inputs,  # type: ignore[arg-type]
    )
    assert r1["admitted"] is True
    assert r1["pivot_decision"]["action"] == "allow_iteration"
    assert r1["pivot_decision"]["consecutive_stalled_reruns"] == 1

    # 2nd stalled rerun hits patience_cap=2 -> blocks admission even though Pareto + ADR-253 pass.
    r2 = evolve_and_gate_candidate(
        parent=parent,
        pool=[parent],
        failure_slices=failures,
        candidate_slice_scores={"slice_a": 0.785, "slice_b": 0.800},
        trial_outcomes=trial_outcomes,
        k=3,
        regressions=0,
        pivot_guard=guard,
        hypothesis_family="prompt_family_alpha",
        tokens_spent=300,
        **pyramid_inputs,  # type: ignore[arg-type]
    )
    assert r2["on_pareto_frontier"] is True
    assert r2["promotion_gate"]["promotion_allowed"] is True
    assert r2["pivot_decision"]["action"] == "force_structural_pivot"
    assert r2["pivot_decision"]["fresh_context_required"] is True
    assert "structural_pivot_required" in r2["blocking_reasons"]
    assert r2["admitted"] is False
    assert guard.can_run_family("prompt_family_alpha") is False


def test_pivot_guard_and_stage_gate_reject_invalid_inputs_fail_closed() -> None:
    with pytest.raises(ValueError):
        AntiRerunPivotGuard(patience_cap=0)
    with pytest.raises(ValueError):
        AntiRerunPivotGuard(min_delta=-0.1)
    with pytest.raises(ValueError):
        AttemptRecord("", "cand_1", 0.5, 100)
    with pytest.raises(ValueError):
        AttemptRecord("recipe_a", "cand_1", float("nan"), 100)
    with pytest.raises(ValueError):
        AttemptRecord("recipe_a", "cand_1", 0.5, -1)
    with pytest.raises(ValueError):
        StageHandoffArtifact("", _valid_sha256(), "notes", {"terminal": 0.5})
    with pytest.raises(ValueError):
        ChainOfEnvironmentsGate({"": 0.1})
