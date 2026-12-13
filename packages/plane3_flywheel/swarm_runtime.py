"""Plane 3 Unified Proof-Carrying Swarm Runtime (ADR-275).

Composes the ADR-265 Anti-Rerun Pivot Guard & Chain-of-Environments Stage Gate
with the ADR-266 Single-Writer Topology Guard, Dual-Ledger Orchestrator, and
Typed Handoff Routines into a single deterministic, fail-closed runtime that
emits a SHA-256 sealed `SwarmProofBundle`.

All telemetry unconditionally pins ADR-238 repository-local honesty boundaries.
Zero imports from `apps.*` or `plane4_surface` (enforced by ADR-271 CI gate).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import hashlib
import json
import math
from typing import Any, Literal

from packages.plane3_flywheel.dual_ledger import (
    AgentLease,
    HandoffRoutine,
    ProgressLedger,
    SingleWriterTopologyGuard,
    TaskLedger,
    validate_handoff,
)
from packages.plane3_flywheel.pivot_guard import (
    AntiRerunPivotGuard,
    AttemptRecord,
    ChainOfEnvironmentsGate,
    StageHandoffArtifact,
)

EVIDENCE_CLASS = "repository_local_only"
EXTERNAL_M5_ACCEPTANCE = "not_established"

SwarmStatus = Literal["passed", "blocked_stage_gate"]


def _validate_non_empty_str(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")
    return value


def _validate_positive_int(value: Any, field_name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{field_name} must be an int >= 1, got {value!r}")
    return value


def _validate_finite_non_negative_float(value: Any, field_name: str) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or float(value) < 0.0
    ):
        raise ValueError(f"{field_name} must be a finite float >= 0.0, got {value!r}")
    return float(value)


def canonical_json_sha256(payload: dict[str, Any]) -> str:
    """Return deterministic SHA-256 hex digest of a JSON-serializable payload."""
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def build_standard_swarm_routines() -> dict[str, HandoffRoutine]:
    """Build the standard typed routine chain: research -> write -> clean_review -> stage_gate."""
    return {
        "research": HandoffRoutine(
            routine_id="research",
            instructions="Inspect primary sources in read-only mode and gather evidence digests.",
            allowed_tools=("read_file", "search_code"),
            target_mode="read_only_researcher",
            next_routines=("write",),
        ),
        "write": HandoffRoutine(
            routine_id="write",
            instructions="Apply scoped mutations under the single-writer lock.",
            allowed_tools=("read_file", "write_file", "run_tests"),
            target_mode="single_writer",
            next_routines=("clean_review", "research"),
        ),
        "clean_review": HandoffRoutine(
            routine_id="clean_review",
            instructions="Audit diff and tests with zero shared coder context.",
            allowed_tools=("read_file", "inspect_diff", "run_tests"),
            target_mode="clean_context_reviewer",
            next_routines=("stage_gate", "write"),
        ),
        "stage_gate": HandoffRoutine(
            routine_id="stage_gate",
            instructions="Verify SHA-256 checkpoint, structured notes, and capability floors.",
            allowed_tools=("verify_checkpoint", "evaluate_floors"),
            target_mode="clean_context_reviewer",
            next_routines=(),
        ),
    }


@dataclass(frozen=True)
class SwarmRunConfig:
    """Immutable configuration for a deterministic proof-carrying swarm run."""

    run_id: str
    patience_cap: int = 2
    min_delta: float = 0.005
    stall_limit: int = 2
    capability_floors: dict[str, float] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _validate_non_empty_str(self.run_id, "run_id")
        _validate_positive_int(self.patience_cap, "patience_cap")
        _validate_finite_non_negative_float(self.min_delta, "min_delta")
        _validate_positive_int(self.stall_limit, "stall_limit")
        if not isinstance(self.capability_floors, dict):
            raise ValueError("capability_floors must be a dict[str, float]")
        for cap_name, floor in self.capability_floors.items():
            _validate_non_empty_str(cap_name, "capability_floors key")
            if isinstance(floor, bool) or not isinstance(floor, (int, float)) or not math.isfinite(floor):
                raise ValueError(f"capability_floors[{cap_name!r}] must be a finite float")


@dataclass(frozen=True)
class SwarmProofBundle:
    """Canonical SHA-256 sealed proof bundle emitted by `SwarmOrchestrator.finalize`."""

    run_id: str
    status: SwarmStatus
    total_steps: int
    forced_pivots_triggered: int
    rerun_to_pivot_ratio: float
    blocked_parallel_writers: int
    blocked_contaminated_reviewers: int
    facts_promoted_count: int
    task_ledger_revision: int
    stage_gate_passed: bool
    failed_floors: dict[str, list[float]]
    evidence_class: str
    bundle_sha256: str

    def to_dict(self) -> dict[str, Any]:
        """Return a deterministic JSON-serializable dict representation."""
        return asdict(self)


class SwarmOrchestrator:
    """Unified Plane 3 proof-carrying swarm orchestrator (ADR-275).

    Composes:
      - `SingleWriterTopologyGuard` (single writer, parallel read-only researchers, clean review)
      - `AntiRerunPivotGuard` (blocks stalled same-family reruns)
      - `TaskLedger` & `ProgressLedger` (outer/inner dual-ledger loop)
      - `ChainOfEnvironmentsGate` (SHA-256 checkpoint + per-capability floors)
      - Standard typed `HandoffRoutine` chain (`research -> write -> clean_review -> stage_gate`)
    """

    def __init__(
        self,
        config: SwarmRunConfig,
        *,
        task_ledger: TaskLedger | None = None,
        routines: dict[str, HandoffRoutine] | None = None,
    ) -> None:
        if not isinstance(config, SwarmRunConfig):
            raise ValueError("config must be a SwarmRunConfig instance")
        if task_ledger is not None and not isinstance(task_ledger, TaskLedger):
            raise ValueError("task_ledger must be a TaskLedger instance or None")

        self._config = config
        self._topology_guard = SingleWriterTopologyGuard()
        self._pivot_guard = AntiRerunPivotGuard(
            patience_cap=config.patience_cap,
            min_delta=config.min_delta,
        )
        self._task_ledger = task_ledger if task_ledger is not None else TaskLedger()
        self._progress_ledger = ProgressLedger(
            stall_limit=config.stall_limit,
            pivot_guard=self._pivot_guard,
        )
        self._stage_gate = ChainOfEnvironmentsGate(dict(config.capability_floors))
        self._routines: dict[str, HandoffRoutine] = (
            dict(routines) if routines is not None else build_standard_swarm_routines()
        )

        self._forced_pivots_triggered = 0
        self._blocked_parallel_writers = 0
        self._blocked_contaminated_reviewers = 0
        self._facts_promoted_count = 0
        self._handoff_history: list[dict[str, Any]] = []

    @property
    def config(self) -> SwarmRunConfig:
        return self._config

    @property
    def topology_guard(self) -> SingleWriterTopologyGuard:
        return self._topology_guard

    @property
    def pivot_guard(self) -> AntiRerunPivotGuard:
        return self._pivot_guard

    @property
    def task_ledger(self) -> TaskLedger:
        return self._task_ledger

    @property
    def progress_ledger(self) -> ProgressLedger:
        return self._progress_ledger

    @property
    def stage_gate(self) -> ChainOfEnvironmentsGate:
        return self._stage_gate

    @property
    def routines(self) -> dict[str, HandoffRoutine]:
        return dict(self._routines)

    @property
    def forced_pivots_triggered(self) -> int:
        return self._forced_pivots_triggered

    @property
    def blocked_parallel_writers(self) -> int:
        return self._blocked_parallel_writers

    @property
    def blocked_contaminated_reviewers(self) -> int:
        return self._blocked_contaminated_reviewers

    @property
    def facts_promoted_count(self) -> int:
        return self._facts_promoted_count

    @property
    def handoff_history(self) -> tuple[dict[str, Any], ...]:
        return tuple(self._handoff_history)

    def acquire_agent(self, lease: AgentLease) -> tuple[bool, str]:
        """Acquire a topology lease without crashing on guard denials.

        Catches `ValueError` from `SingleWriterTopologyGuard`, increments
        `blocked_parallel_writers` or `blocked_contaminated_reviewers` when
        applicable, and returns `(False, reason)`.
        """
        try:
            self._topology_guard.acquire_lease(lease)
        except ValueError as exc:
            reason = str(exc)
            if isinstance(lease, AgentLease):
                if lease.mode == "single_writer" and "concurrent single_writer" in reason:
                    self._blocked_parallel_writers += 1
                elif lease.mode == "clean_context_reviewer" and lease.shared_coder_context:
                    self._blocked_contaminated_reviewers += 1
            return False, reason
        return True, f"lease acquired for {lease.agent_id!r} ({lease.mode})"

    def release_agent(self, agent_id: str) -> None:
        """Release an active topology lease."""
        self._topology_guard.release_lease(agent_id)

    def handoff(
        self,
        from_routine: HandoffRoutine,
        to_routine: HandoffRoutine,
    ) -> tuple[bool, str]:
        """Validate and record a typed routine handoff transition."""
        verdict = validate_handoff(from_routine, to_routine)
        self._handoff_history.append(
            {
                "allowed": verdict.allowed,
                "from_routine_id": verdict.from_routine_id,
                "to_routine_id": verdict.to_routine_id,
                "target_mode": verdict.target_mode,
                "reason": verdict.reason,
            }
        )
        return verdict.allowed, verdict.reason

    def record_iteration(
        self,
        owner: str,
        attempt: AttemptRecord,
        made_progress: bool,
        summary: str,
    ) -> dict[str, Any]:
        """Record an inner-loop step in `ProgressLedger` and `AntiRerunPivotGuard`."""
        result = self._progress_ledger.record_step(
            owner=owner,
            made_progress=made_progress,
            summary=summary,
            attempt=attempt,
        )
        pivot_decision = result.get("pivot_decision")
        if (
            isinstance(pivot_decision, dict)
            and pivot_decision.get("action") == "force_structural_pivot"
        ):
            self._forced_pivots_triggered += 1
        return result

    def promote_fact(self, guess: str, evidence_digest: str) -> None:
        """Promote a verified educated guess into `TaskLedger.given_facts`."""
        self._task_ledger.promote_guess_to_fact(guess, evidence_digest)
        self._facts_promoted_count += 1

    def replan(self, new_plan: list[str], reason: str) -> int:
        """Apply an outer-loop replan and acknowledge it in `ProgressLedger`."""
        revision = self._task_ledger.apply_outer_loop_replan(new_plan, reason)
        self._progress_ledger.acknowledge_replan()
        return revision

    def finalize(self, artifact: StageHandoffArtifact) -> SwarmProofBundle:
        """Evaluate the final stage gate artifact and seal a `SwarmProofBundle`."""
        verdict = self._stage_gate.evaluate(artifact)
        status: SwarmStatus = "passed" if verdict.passed else "blocked_stage_gate"
        failed_floors: dict[str, list[float]] = {
            cap_name: [float(bounds[0]), float(bounds[1])]
            for cap_name, bounds in sorted(verdict.failed_floors.items())
        }

        payload: dict[str, Any] = {
            "run_id": self._config.run_id,
            "status": status,
            "total_steps": len(self._progress_ledger.steps),
            "forced_pivots_triggered": self._forced_pivots_triggered,
            "rerun_to_pivot_ratio": round(self._pivot_guard.rerun_to_pivot_ratio, 6),
            "blocked_parallel_writers": self._blocked_parallel_writers,
            "blocked_contaminated_reviewers": self._blocked_contaminated_reviewers,
            "facts_promoted_count": self._facts_promoted_count,
            "task_ledger_revision": self._task_ledger.revision,
            "stage_gate_passed": verdict.passed,
            "failed_floors": failed_floors,
            "evidence_class": EVIDENCE_CLASS,
        }
        bundle_sha256 = canonical_json_sha256(payload)
        return SwarmProofBundle(
            **payload,
            bundle_sha256=bundle_sha256,
        )
