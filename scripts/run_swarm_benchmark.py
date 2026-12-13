"""Deterministic Zero-GPU End-to-End Swarm Benchmark Harness (ADR-275).

Executes 3 canonical Plane 3 swarm invariants through `SwarmOrchestrator` and
writes a SHA-256 sealed proof artifact to:
  `apps/web/src/generated/swarm-benchmark-proof.json`

All telemetry unconditionally pins ADR-238 repository-local honesty boundaries.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from packages.plane3_flywheel.dual_ledger import AgentLease, TaskLedger
from packages.plane3_flywheel.pivot_guard import AttemptRecord, StageHandoffArtifact
from packages.plane3_flywheel.swarm_runtime import (
    EVIDENCE_CLASS,
    EXTERNAL_M5_ACCEPTANCE,
    SwarmOrchestrator,
    SwarmProofBundle,
    SwarmRunConfig,
    canonical_json_sha256,
)

DEFAULT_OUTPUT_PATH = REPO_ROOT / "apps" / "web" / "src" / "generated" / "swarm-benchmark-proof.json"


def _sha256_seed(seed: str) -> str:
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()


def run_mfl_rerun_trap_escape() -> SwarmProofBundle:
    """Scenario 1: Stalled Recipe A trips pivot guard -> outer-loop replan -> Recipe B passes."""
    ledger = TaskLedger(
        given_facts=["Baseline benchmark suite runs deterministically on CPU."],
        educated_guesses=[
            "Recipe A stalls under local hyperparameter tweaks; structural pivot to Recipe B resolves bottleneck."
        ],
        plan=["Evaluate Recipe A baseline", "Iterate Recipe A", "Ship passing checkpoint"],
    )
    orch = SwarmOrchestrator(
        SwarmRunConfig(
            run_id="mfl_rerun_trap_escape",
            patience_cap=2,
            min_delta=0.005,
            stall_limit=2,
            capability_floors={"math": 0.60, "terminal": 0.40},
        ),
        task_ledger=ledger,
    )

    ok_researcher, _ = orch.acquire_agent(
        AgentLease(agent_id="researcher-1", mode="read_only_researcher", allowed_tools=("read_file",))
    )
    assert ok_researcher
    ok_writer, _ = orch.acquire_agent(
        AgentLease(agent_id="writer-1", mode="single_writer", allowed_tools=("write_file", "run_tests"))
    )
    assert ok_writer

    ok_h1, _ = orch.handoff(orch.routines["research"], orch.routines["write"])
    assert ok_h1

    # Recipe A baseline + 2 stalled reruns -> trips AntiRerunPivotGuard
    orch.record_iteration(
        owner="writer-1",
        attempt=AttemptRecord(
            hypothesis_family="recipe_a",
            candidate_id="recipe_a_v1",
            metric_score=0.520,
            tokens_spent=1200,
            note="Recipe A baseline",
        ),
        made_progress=True,
        summary="Recorded Recipe A baseline",
    )
    orch.record_iteration(
        owner="writer-1",
        attempt=AttemptRecord(
            hypothesis_family="recipe_a",
            candidate_id="recipe_a_v2",
            metric_score=0.522,
            tokens_spent=1300,
            note="Minor LR tweak (+0.002 < 0.005)",
        ),
        made_progress=False,
        summary="Stalled rerun 1 on Recipe A",
    )
    step3 = orch.record_iteration(
        owner="writer-1",
        attempt=AttemptRecord(
            hypothesis_family="recipe_a",
            candidate_id="recipe_a_v3",
            metric_score=0.523,
            tokens_spent=1400,
            note="Second stalled tweak (+0.003 < 0.005)",
        ),
        made_progress=False,
        summary="Stalled rerun 2 on Recipe A trips forced structural pivot",
    )
    assert step3["replan_required"] is True
    assert step3["pivot_decision"]["action"] == "force_structural_pivot"

    # Outer-loop replan + verified fact promotion
    orch.promote_fact(
        "Recipe A stalls under local hyperparameter tweaks; structural pivot to Recipe B resolves bottleneck.",
        _sha256_seed("mfl_rerun_trap_escape:recipe_a_stall_trace"),
    )
    new_rev = orch.replan(
        ["Switch to Recipe B structured verifier pipeline", "Run clean-context review", "Pass stage gate"],
        reason="Recipe A hit patience_cap=2; structural pivot to Recipe B required",
    )
    assert new_rev == 2

    # Structural pivot to Recipe B succeeds
    step4 = orch.record_iteration(
        owner="writer-1",
        attempt=AttemptRecord(
            hypothesis_family="recipe_b",
            candidate_id="recipe_b_v1",
            metric_score=0.780,
            tokens_spent=1500,
            note="Fresh-context Recipe B pivot",
        ),
        made_progress=True,
        summary="Recipe B achieved verified improvement after structural pivot",
    )
    assert step4["pivot_decision"]["action"] == "allow_iteration"

    orch.release_agent("writer-1")
    ok_reviewer, _ = orch.acquire_agent(
        AgentLease(
            agent_id="reviewer-clean-1",
            mode="clean_context_reviewer",
            shared_coder_context=False,
            allowed_tools=("read_file", "inspect_diff"),
        )
    )
    assert ok_reviewer
    ok_h2, _ = orch.handoff(orch.routines["write"], orch.routines["clean_review"])
    ok_h3, _ = orch.handoff(orch.routines["clean_review"], orch.routines["stage_gate"])
    assert ok_h2 and ok_h3

    artifact = StageHandoffArtifact(
        stage_id="stage_recipe_b_verified",
        checkpoint_digest=_sha256_seed("mfl_rerun_trap_escape:checkpoint_recipe_b_v1"),
        notes="Escaped Recipe A rerun trap via outer-loop replan to Recipe B; all floors satisfied.",
        capability_scores={"math": 0.78, "terminal": 0.64},
    )
    return orch.finalize(artifact)


def run_single_writer_containment() -> SwarmProofBundle:
    """Scenario 2: Admits 1 writer + 2 researchers + 1 clean reviewer; blocks 2nd writer & contaminated reviewer."""
    ledger = TaskLedger(
        given_facts=["Single-writer topology prevents conflicting file mutations."],
        educated_guesses=[
            "Parallel read-only researchers can run concurrently with one writer without lock contention."
        ],
        plan=["Spawn read-only researchers", "Acquire single writer", "Enforce clean-context review"],
    )
    orch = SwarmOrchestrator(
        SwarmRunConfig(
            run_id="single_writer_containment",
            patience_cap=2,
            min_delta=0.005,
            stall_limit=2,
            capability_floors={"math": 0.50, "terminal": 0.50},
        ),
        task_ledger=ledger,
    )

    # Admit 1 writer + 2 parallel read-only researchers + 1 clean reviewer
    assert orch.acquire_agent(
        AgentLease(agent_id="writer-primary", mode="single_writer", allowed_tools=("write_file",))
    )[0]
    assert orch.acquire_agent(
        AgentLease(agent_id="researcher-a", mode="read_only_researcher", allowed_tools=("read_file",))
    )[0]
    assert orch.acquire_agent(
        AgentLease(agent_id="researcher-b", mode="read_only_researcher", allowed_tools=("search_code",))
    )[0]
    assert orch.acquire_agent(
        AgentLease(
            agent_id="reviewer-clean",
            mode="clean_context_reviewer",
            shared_coder_context=False,
            allowed_tools=("inspect_diff",),
        )
    )[0]

    # Block 2nd concurrent writer
    blocked_writer_ok, _ = orch.acquire_agent(
        AgentLease(agent_id="writer-rogue", mode="single_writer", allowed_tools=("write_file",))
    )
    assert blocked_writer_ok is False

    # Block contaminated reviewer (shared_coder_context=True)
    blocked_reviewer_ok, _ = orch.acquire_agent(
        AgentLease(
            agent_id="reviewer-contaminated",
            mode="clean_context_reviewer",
            shared_coder_context=True,
            allowed_tools=("inspect_diff",),
        )
    )
    assert blocked_reviewer_ok is False

    assert orch.handoff(orch.routines["research"], orch.routines["write"])[0]
    orch.promote_fact(
        "Parallel read-only researchers can run concurrently with one writer without lock contention.",
        _sha256_seed("single_writer_containment:topology_audit"),
    )
    orch.record_iteration(
        owner="writer-primary",
        attempt=AttemptRecord(
            hypothesis_family="single_writer_impl",
            candidate_id="sw_cand_1",
            metric_score=0.810,
            tokens_spent=950,
            note="Clean single-writer implementation",
        ),
        made_progress=True,
        summary="Completed scoped write under single-writer lock",
    )
    assert orch.handoff(orch.routines["write"], orch.routines["clean_review"])[0]
    assert orch.handoff(orch.routines["clean_review"], orch.routines["stage_gate"])[0]

    artifact = StageHandoffArtifact(
        stage_id="stage_single_writer_verified",
        checkpoint_digest=_sha256_seed("single_writer_containment:checkpoint_v1"),
        notes="Single-writer lock and clean-context review enforced; rogue writer and contaminated reviewer blocked.",
        capability_scores={"math": 0.81, "terminal": 0.72},
    )
    return orch.finalize(artifact)


def run_silent_zero_stage_gate() -> SwarmProofBundle:
    """Scenario 3: High aggregate score (math=0.82) with terminal=0.0 < 0.05 is deterministically rejected."""
    ledger = TaskLedger(
        given_facts=["Per-capability minimum floors prevent silent zero-score regression."],
        educated_guesses=[],
        plan=["Evaluate candidate checkpoint", "Gate promotion on capability floors"],
    )
    orch = SwarmOrchestrator(
        SwarmRunConfig(
            run_id="silent_zero_stage_gate",
            patience_cap=2,
            min_delta=0.005,
            stall_limit=2,
            capability_floors={"math": 0.50, "terminal": 0.05},
        ),
        task_ledger=ledger,
    )

    assert orch.acquire_agent(
        AgentLease(agent_id="writer-1", mode="single_writer", allowed_tools=("write_file",))
    )[0]
    orch.record_iteration(
        owner="writer-1",
        attempt=AttemptRecord(
            hypothesis_family="math_only_overfit",
            candidate_id="cand_math_82",
            metric_score=0.820,
            tokens_spent=1100,
            note="High math score but silent terminal collapse",
        ),
        made_progress=True,
        summary="Recorded candidate with math=0.82 and terminal=0.0",
    )
    assert orch.handoff(orch.routines["write"], orch.routines["clean_review"])[0]
    assert orch.handoff(orch.routines["clean_review"], orch.routines["stage_gate"])[0]

    artifact = StageHandoffArtifact(
        stage_id="stage_silent_zero_candidate",
        checkpoint_digest=_sha256_seed("silent_zero_stage_gate:checkpoint_math_only"),
        notes="Candidate achieved math=0.82 but collapsed to terminal=0.00.",
        capability_scores={"math": 0.82, "terminal": 0.0},
    )
    return orch.finalize(artifact)


def build_benchmark_report() -> dict[str, Any]:
    """Run all 3 deterministic scenarios and return the canonical sealed JSON report."""
    b1 = run_mfl_rerun_trap_escape()
    b2 = run_single_writer_containment()
    b3 = run_silent_zero_stage_gate()

    scenarios: list[dict[str, Any]] = [
        {
            "id": "mfl_rerun_trap_escape",
            "title": "MFL Rerun Trap Escape via Forced Structural Pivot",
            "invariant": (
                "Stalled same-family reruns trip AntiRerunPivotGuard, triggering an outer-loop "
                "TaskLedger replan and allowing a fresh-context Recipe B pivot to pass the stage gate."
            ),
            "expected_status": "passed",
            "bundle": b1.to_dict(),
        },
        {
            "id": "single_writer_containment",
            "title": "Single-Writer / Multi-Reader / Clean-Review Topology Containment",
            "invariant": (
                "SingleWriterTopologyGuard admits 1 writer, 2 parallel read-only researchers, and "
                "1 clean-context reviewer while deterministically blocking a 2nd concurrent writer "
                "and a context-contaminated reviewer."
            ),
            "expected_status": "passed",
            "bundle": b2.to_dict(),
        },
        {
            "id": "silent_zero_stage_gate",
            "title": "Silent-Zero Capability Collapse Rejection at Stage Gate",
            "invariant": (
                "ChainOfEnvironmentsGate rejects a high-aggregate checkpoint (math=0.82) when any "
                "required capability floor collapses (terminal=0.0 < 0.05)."
            ),
            "expected_status": "blocked_stage_gate",
            "bundle": b3.to_dict(),
        },
    ]

    all_verified = (
        b1.status == "passed"
        and b1.forced_pivots_triggered >= 1
        and b1.task_ledger_revision >= 2
        and b1.stage_gate_passed is True
        and b2.status == "passed"
        and b2.blocked_parallel_writers == 1
        and b2.blocked_contaminated_reviewers == 1
        and b2.stage_gate_passed is True
        and b3.status == "blocked_stage_gate"
        and b3.stage_gate_passed is False
        and "terminal" in b3.failed_floors
    )

    report_body: dict[str, Any] = {
        "schema_version": "1.0.0",
        "evidence_class": EVIDENCE_CLASS,
        "external_m5_acceptance": EXTERNAL_M5_ACCEPTANCE,
        "scenario_count": len(scenarios),
        "all_invariants_verified": all_verified,
        "scenarios": scenarios,
    }
    suite_sha256 = canonical_json_sha256(report_body)
    return {
        **report_body,
        "suite_sha256": suite_sha256,
    }


def write_benchmark_report(output_path: Path = DEFAULT_OUTPUT_PATH) -> dict[str, Any]:
    """Generate and persist the deterministic swarm benchmark proof JSON."""
    report = build_benchmark_report()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    report = write_benchmark_report()
    print(
        json.dumps(
            {
                "output_path": str(DEFAULT_OUTPUT_PATH.relative_to(REPO_ROOT)),
                "scenario_count": report["scenario_count"],
                "all_invariants_verified": report["all_invariants_verified"],
                "suite_sha256": report["suite_sha256"],
            },
            indent=2,
        )
    )
    return 0 if report["all_invariants_verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
