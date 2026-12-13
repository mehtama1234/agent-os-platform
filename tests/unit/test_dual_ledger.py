"""Unit tests for ADR-266 Single-Writer Topology Guard, Dual-Ledger & Typed Handoffs."""

from __future__ import annotations

import hashlib
import json

import pytest

from packages.plane3_flywheel.dual_ledger import (
    AgentLease,
    HandoffRoutine,
    ProgressLedger,
    ProgressStep,
    SingleWriterTopologyGuard,
    TaskLedger,
    validate_handoff,
)
from packages.plane3_flywheel.pivot_guard import AntiRerunPivotGuard, AttemptRecord


def _valid_sha256(seed: str = "verified-evidence-v1") -> str:
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()


def test_task_ledger_fact_guess_separation_and_sha256_promotion() -> None:
    ledger = TaskLedger(
        given_facts=["Repo uses pytest for unit tests"],
        facts_to_lookup=["Check ADR-265 pivot guard API"],
        facts_to_derive=["Compute stall threshold for outer-loop replan"],
        educated_guesses=["Module imports HOSTED_RELEASE_AUTHORIZED from promotion_gate"],
        plan=["Inspect pivot_guard.py", "Implement dual_ledger.py"],
    )

    assert ledger.revision == 1
    assert "Module imports HOSTED_RELEASE_AUTHORIZED from promotion_gate" in ledger.educated_guesses
    assert "Module imports HOSTED_RELEASE_AUTHORIZED from promotion_gate" not in ledger.given_facts

    # Reject invalid SHA-256 digest.
    with pytest.raises(ValueError, match="64-character hex SHA-256"):
        ledger.promote_guess_to_fact(
            "Module imports HOSTED_RELEASE_AUTHORIZED from promotion_gate",
            "not-a-sha256",
        )

    # Reject unknown guess (cannot silently inject unverified text as fact).
    with pytest.raises(ValueError, match="not in educated_guesses"):
        ledger.promote_guess_to_fact("Invented fact never in guesses", _valid_sha256("other"))

    # Valid SHA-256 promotion moves guess -> given_facts and records digest.
    digest = _valid_sha256("pivot_guard.py:line20")
    ledger.promote_guess_to_fact(
        "Module imports HOSTED_RELEASE_AUTHORIZED from promotion_gate",
        digest,
    )
    assert "Module imports HOSTED_RELEASE_AUTHORIZED from promotion_gate" not in ledger.educated_guesses
    assert "Module imports HOSTED_RELEASE_AUTHORIZED from promotion_gate" in ledger.given_facts
    assert (
        ledger.verified_evidence_digests[
            "Module imports HOSTED_RELEASE_AUTHORIZED from promotion_gate"
        ]
        == digest
    )

    # Outer-loop replan increments revision, replaces plan, and records reason.
    new_rev = ledger.apply_outer_loop_replan(
        ["Pivot to single-writer topology", "Add clean-context review"],
        reason="Inner loop stalled twice on parallel-writer lock contention",
    )
    assert new_rev == 2
    assert ledger.revision == 2
    assert ledger.plan == ["Pivot to single-writer topology", "Add clean-context review"]
    assert len(ledger.replan_reasons) == 1
    assert ledger.replan_reasons[0]["revision"] == 2
    assert "stalled twice" in ledger.replan_reasons[0]["reason"]

    summary = ledger.summary()
    assert summary["evidence_class"] == "repository_local_only"
    assert summary["revision"] == 2
    assert summary["given_facts_count"] == 2
    assert summary["educated_guesses_count"] == 0
    assert json.loads(json.dumps(summary)) == summary


def test_progress_ledger_stall_counter_trips_replan_and_acknowledges() -> None:
    progress = ProgressLedger(stall_limit=2)

    r0 = progress.record_step("writer-1", True, "Scaffolded module")
    assert r0["step_index"] == 0
    assert r0["stall_count"] == 0
    assert r0["replan_required"] is False
    assert progress.active_owner == "writer-1"

    # First stall does not trip stall_limit=2.
    r1 = progress.record_step("writer-1", False, "Test failed on edge case")
    assert r1["stall_count"] == 1
    assert r1["replan_required"] is False

    # Genuine progress resets stall_count back to 0.
    r2 = progress.record_step("writer-1", True, "Fixed edge case")
    assert r2["stall_count"] == 0
    assert r2["replan_required"] is False

    # Two consecutive stalls trip replan_required.
    r3 = progress.record_step("writer-1", False, "Stuck on schema mismatch")
    assert r3["stall_count"] == 1
    assert r3["replan_required"] is False

    r4 = progress.record_step("writer-1", False, "Still stuck on schema mismatch")
    assert r4["stall_count"] == 2
    assert r4["replan_required"] is True
    assert "stall_limit_reached" in r4["trigger_reasons"]
    assert progress.replan_required is True
    assert len(progress.steps) == 5
    assert isinstance(progress.steps[0], ProgressStep)

    # Outer loop acknowledges replan and resets stall state.
    progress.acknowledge_replan()
    assert progress.stall_count == 0
    assert progress.replan_required is False

    summary = progress.summary()
    assert summary["evidence_class"] == "repository_local_only"
    assert summary["total_steps"] == 5
    assert json.loads(json.dumps(summary)) == summary


def test_progress_ledger_integrates_with_anti_rerun_pivot_guard() -> None:
    guard = AntiRerunPivotGuard(patience_cap=2, min_delta=0.01)
    # High stall_limit so replan is specifically tripped by AntiRerunPivotGuard.
    progress = ProgressLedger(stall_limit=5, pivot_guard=guard)

    # Baseline attempt in family_alpha.
    d0 = progress.record_step(
        "writer-1",
        True,
        "Baseline eval for family_alpha",
        attempt=AttemptRecord("family_alpha", "cand_1", metric_score=0.70, tokens_spent=400),
    )
    assert d0["replan_required"] is False
    assert d0["pivot_decision"]["action"] == "allow_iteration"

    # 1st stalled rerun in family_alpha (delta 0.002 < 0.01).
    d1 = progress.record_step(
        "writer-1",
        True,
        "Small tweak to family_alpha",
        attempt=AttemptRecord("family_alpha", "cand_2", metric_score=0.702, tokens_spent=450),
    )
    assert d1["replan_required"] is False
    assert d1["pivot_decision"]["action"] == "allow_iteration"
    assert d1["pivot_decision"]["consecutive_stalled_reruns"] == 1

    # 2nd stalled rerun hits patience_cap=2 -> forces structural pivot & trips replan_required
    # even though made_progress=True kept stall_count at 0.
    d2 = progress.record_step(
        "writer-1",
        True,
        "Second small tweak to family_alpha",
        attempt=AttemptRecord("family_alpha", "cand_3", metric_score=0.704, tokens_spent=500),
    )
    assert d2["stall_count"] == 0
    assert d2["pivot_decision"]["action"] == "force_structural_pivot"
    assert d2["pivot_decision"]["blocked_family"] == "family_alpha"
    assert d2["replan_required"] is True
    assert "forced_structural_pivot" in d2["trigger_reasons"]
    assert progress.replan_required is True
    assert guard.can_run_family("family_alpha") is False


def test_single_writer_topology_guard_enforces_convergence_law() -> None:
    guard = SingleWriterTopologyGuard()
    assert guard.active_writer() is None

    # Acquire 1 single_writer + N parallel read_only_researchers + 1 clean_context_reviewer.
    writer_1 = guard.acquire_lease(
        AgentLease(
            agent_id="writer-1",
            mode="single_writer",
            shared_coder_context=False,
            allowed_tools=("read_file", "edit_file", "run_pytest"),
        )
    )
    assert writer_1.agent_id == "writer-1"
    assert guard.active_writer() == "writer-1"

    for idx in range(1, 5):
        guard.acquire_lease(
            AgentLease(
                agent_id=f"researcher-{idx}",
                mode="read_only_researcher",
                allowed_tools=("read_file", "rg"),
            )
        )

    guard.acquire_lease(
        AgentLease(
            agent_id="reviewer-clean",
            mode="clean_context_reviewer",
            shared_coder_context=False,
            allowed_tools=("read_file", "git_diff"),
        )
    )

    # Block 2nd concurrent single_writer (parallel-writer swarm).
    with pytest.raises(ValueError, match="concurrent single_writer lease denied"):
        guard.acquire_lease(
            AgentLease(
                agent_id="writer-2",
                mode="single_writer",
                allowed_tools=("edit_file",),
            )
        )

    # Block clean_context_reviewer with shared_coder_context=True.
    with pytest.raises(ValueError, match="shared_coder_context=False"):
        guard.acquire_lease(
            AgentLease(
                agent_id="reviewer-contaminated",
                mode="clean_context_reviewer",
                shared_coder_context=True,
                allowed_tools=("read_file",),
            )
        )

    summary = guard.summary()
    assert summary["evidence_class"] == "repository_local_only"
    assert summary["active_writer"] == "writer-1"
    assert summary["active_researchers"] == [
        "researcher-1",
        "researcher-2",
        "researcher-3",
        "researcher-4",
    ]
    assert summary["active_reviewers"] == ["reviewer-clean"]
    assert summary["total_active_leases"] == 6
    assert json.loads(json.dumps(summary)) == summary

    # Release writer-1 -> new writer-2 can now acquire the single_writer lease.
    guard.release_lease("writer-1")
    assert guard.active_writer() is None

    writer_2 = guard.acquire_lease(
        AgentLease(
            agent_id="writer-2",
            mode="single_writer",
            allowed_tools=("read_file", "edit_file"),
        )
    )
    assert writer_2.agent_id == "writer-2"
    assert guard.active_writer() == "writer-2"

    # Releasing an unknown agent_id fails closed.
    with pytest.raises(ValueError, match="no active lease"):
        guard.release_lease("nonexistent-agent")


def test_handoff_routine_typed_transitions_allow_and_deny() -> None:
    research_routine = HandoffRoutine(
        routine_id="research_codebase",
        instructions="Inspect files read-only and gather pinned facts.",
        allowed_tools=("read_file", "rg"),
        target_mode="read_only_researcher",
        next_routines=("implement_patch",),
    )
    implement_routine = HandoffRoutine(
        routine_id="implement_patch",
        instructions="Apply single-writer edits and run targeted unit tests.",
        allowed_tools=("read_file", "edit_file", "pytest"),
        target_mode="single_writer",
        next_routines=("clean_review",),
    )
    review_routine = HandoffRoutine(
        routine_id="clean_review",
        instructions="Review diff with zero shared coder context.",
        allowed_tools=("read_file", "git_diff"),
        target_mode="clean_context_reviewer",
        next_routines=("implement_patch",),
    )

    # Allowed transitions.
    v1 = validate_handoff(research_routine, implement_routine)
    assert v1.allowed is True
    assert v1.from_routine_id == "research_codebase"
    assert v1.to_routine_id == "implement_patch"
    assert v1.target_mode == "single_writer"

    v2 = validate_handoff(implement_routine, review_routine)
    assert v2.allowed is True
    assert v2.target_mode == "clean_context_reviewer"

    # Disallowed transition: skipping implementation straight from research -> review.
    v_skip = validate_handoff(research_routine, review_routine)
    assert v_skip.allowed is False
    assert "not declared in next_routines" in v_skip.reason

    # Disallowed self-transition when not declared in next_routines.
    v_self = validate_handoff(implement_routine, implement_routine)
    assert v_self.allowed is False


def test_dual_ledger_rejects_invalid_inputs_fail_closed() -> None:
    with pytest.raises(ValueError):
        TaskLedger(revision=0)
    with pytest.raises(ValueError):
        TaskLedger(given_facts=[""])
    with pytest.raises(ValueError):
        ProgressStep(step_index=-1, owner="w1", made_progress=True, summary="ok")
    with pytest.raises(ValueError):
        ProgressLedger(stall_limit=0)
    with pytest.raises(ValueError):
        AgentLease(agent_id="a1", mode="parallel_swarm")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        HandoffRoutine(
            routine_id="",
            instructions="do work",
            allowed_tools=("read",),
            target_mode="single_writer",
        )
    with pytest.raises(ValueError):
        validate_handoff("not_a_routine", "also_not")  # type: ignore[arg-type]
