"""Unit tests for ADR-275 Unified Proof-Carrying Swarm Runtime & Benchmark Harness."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from packages.plane3_flywheel.dual_ledger import AgentLease, TaskLedger
from packages.plane3_flywheel.pivot_guard import AttemptRecord, StageHandoffArtifact
from packages.plane3_flywheel.swarm_runtime import (
    EVIDENCE_CLASS,
    SwarmOrchestrator,
    SwarmProofBundle,
    SwarmRunConfig,
    canonical_json_sha256,
)
from scripts.run_swarm_benchmark import (
    DEFAULT_OUTPUT_PATH,
    build_benchmark_report,
    run_mfl_rerun_trap_escape,
    run_silent_zero_stage_gate,
    run_single_writer_containment,
)


def _sha256(seed: str) -> str:
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()


def test_mfl_rerun_trap_escape_scenario() -> None:
    bundle = run_mfl_rerun_trap_escape()
    assert isinstance(bundle, SwarmProofBundle)
    assert bundle.run_id == "mfl_rerun_trap_escape"
    assert bundle.status == "passed"
    assert bundle.stage_gate_passed is True
    assert bundle.forced_pivots_triggered >= 1
    assert bundle.task_ledger_revision == 2
    assert bundle.facts_promoted_count == 1
    assert bundle.total_steps == 4
    assert bundle.failed_floors == {}
    assert bundle.evidence_class == EVIDENCE_CLASS
    assert len(bundle.bundle_sha256) == 64


def test_single_writer_containment_scenario() -> None:
    bundle = run_single_writer_containment()
    assert bundle.run_id == "single_writer_containment"
    assert bundle.status == "passed"
    assert bundle.stage_gate_passed is True
    assert bundle.blocked_parallel_writers == 1
    assert bundle.blocked_contaminated_reviewers == 1
    assert bundle.facts_promoted_count == 1
    assert bundle.failed_floors == {}
    assert bundle.evidence_class == EVIDENCE_CLASS


def test_silent_zero_stage_gate_scenario() -> None:
    bundle = run_silent_zero_stage_gate()
    assert bundle.run_id == "silent_zero_stage_gate"
    assert bundle.status == "blocked_stage_gate"
    assert bundle.stage_gate_passed is False
    assert bundle.failed_floors == {"terminal": [0.0, 0.05]}
    assert bundle.evidence_class == EVIDENCE_CLASS


def test_orchestrator_handoff_and_guard_fail_closed_semantics() -> None:
    ledger = TaskLedger(educated_guesses=["Guess A"])
    orch = SwarmOrchestrator(
        SwarmRunConfig(
            run_id="unit_contract_check",
            patience_cap=2,
            min_delta=0.01,
            stall_limit=2,
            capability_floors={"math": 0.5},
        ),
        task_ledger=ledger,
    )

    # Standard routine chain allows research -> write -> clean_review -> stage_gate,
    # but blocks skipping directly from research -> stage_gate.
    allowed_skip, reason_skip = orch.handoff(
        orch.routines["research"], orch.routines["stage_gate"]
    )
    assert allowed_skip is False
    assert "not declared" in reason_skip

    allowed_ok, _ = orch.handoff(orch.routines["research"], orch.routines["write"])
    assert allowed_ok is True

    # Writer lock blocks second writer without raising an uncaught exception.
    ok_w1, _ = orch.acquire_agent(AgentLease(agent_id="w1", mode="single_writer"))
    ok_w2, reason_w2 = orch.acquire_agent(AgentLease(agent_id="w2", mode="single_writer"))
    assert ok_w1 is True
    assert ok_w2 is False
    assert "concurrent single_writer" in reason_w2
    assert orch.blocked_parallel_writers == 1

    # Contaminated reviewer blocked without crashing.
    ok_rev, reason_rev = orch.acquire_agent(
        AgentLease(
            agent_id="rev-bad",
            mode="clean_context_reviewer",
            shared_coder_context=True,
        )
    )
    assert ok_rev is False
    assert "shared_coder_context=False" in reason_rev
    assert orch.blocked_contaminated_reviewers == 1

    # Releasing writer lets w2 acquire.
    orch.release_agent("w1")
    ok_w2_retry, _ = orch.acquire_agent(AgentLease(agent_id="w2", mode="single_writer"))
    assert ok_w2_retry is True

    # Fact promotion + replan reset progress ledger state.
    orch.promote_fact("Guess A", _sha256("guess-a-evidence"))
    assert orch.facts_promoted_count == 1
    assert "Guess A" in orch.task_ledger.given_facts

    orch.record_iteration(
        owner="w2",
        attempt=AttemptRecord("fam_x", "c1", 0.5, 100),
        made_progress=False,
        summary="stalled step 1",
    )
    orch.record_iteration(
        owner="w2",
        attempt=AttemptRecord("fam_x", "c2", 0.5, 100),
        made_progress=False,
        summary="stalled step 2",
    )
    assert orch.progress_ledger.replan_required is True
    rev = orch.replan(["Pivot to fam_y"], reason="stalled on fam_x")
    assert rev == 2
    assert orch.progress_ledger.replan_required is False
    assert orch.progress_ledger.stall_count == 0

    bundle = orch.finalize(
        StageHandoffArtifact(
            stage_id="stage_ok",
            checkpoint_digest=_sha256("ckpt"),
            notes="Verified notes.",
            capability_scores={"math": 0.75},
        )
    )
    assert bundle.status == "passed"
    assert bundle.task_ledger_revision == 2


def test_bundle_sha256_determinism_and_canonical_integrity() -> None:
    b1_a = run_mfl_rerun_trap_escape()
    b1_b = run_mfl_rerun_trap_escape()
    assert b1_a == b1_b
    assert b1_a.bundle_sha256 == b1_b.bundle_sha256

    payload = b1_a.to_dict()
    recorded_sha = payload.pop("bundle_sha256")
    assert canonical_json_sha256(payload) == recorded_sha

    # Distinct scenarios yield distinct sealed digests.
    b2 = run_single_writer_containment()
    b3 = run_silent_zero_stage_gate()
    assert len({b1_a.bundle_sha256, b2.bundle_sha256, b3.bundle_sha256}) == 3


def test_generated_swarm_benchmark_proof_json_parity() -> None:
    assert isinstance(DEFAULT_OUTPUT_PATH, Path)
    assert DEFAULT_OUTPUT_PATH.exists(), f"Missing generated proof file: {DEFAULT_OUTPUT_PATH}"

    on_disk = json.loads(DEFAULT_OUTPUT_PATH.read_text(encoding="utf-8"))
    fresh = build_benchmark_report()

    assert on_disk == fresh
    assert on_disk["schema_version"] == "1.0.0"
    assert on_disk["evidence_class"] == "repository_local_only"
    assert on_disk["external_m5_acceptance"] == "not_established"
    assert on_disk["scenario_count"] == 3
    assert on_disk["all_invariants_verified"] is True

    body_without_sha = {k: v for k, v in on_disk.items() if k != "suite_sha256"}
    assert canonical_json_sha256(body_without_sha) == on_disk["suite_sha256"]
