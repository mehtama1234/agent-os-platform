"""Plane 3 Single-Writer Topology Guard, Dual-Ledger Orchestrator & Typed Handoffs (ADR-266).

Implements three complementary orchestration invariants for reliable multi-step agents:
  1. Dual-Ledger Orchestrator (Magentic-One pattern):
     - `TaskLedger` separates verified `given_facts` from `facts_to_lookup`,
       `facts_to_derive`, and `educated_guesses`, requiring a valid 64-hex SHA-256
       evidence digest to promote any guess into a verified fact.
     - `ProgressLedger` tracks per-step progress, stall count, and optional
       `AntiRerunPivotGuard` integration (ADR-265), tripping outer-loop replanning
       when either the stall limit is reached or a structural pivot is forced.
  2. Single-Writer / Multi-Reader Topology Guard (Cognition + Anthropic convergence law):
     - At most ONE active `single_writer` lease at any time (blocks parallel-writer swarms).
     - Unlimited concurrent `read_only_researcher` leases.
     - `clean_context_reviewer` leases MUST have `shared_coder_context=False`
       (enforcing zero-shared-context independent review).
  3. Typed Handoff Routines (OpenAI Routines & Handoffs pattern):
     - `HandoffRoutine` + `validate_handoff` enforce explicit, typed routine transitions.

All telemetry unconditionally pins ADR-238 repository-local honesty boundaries.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import re
from typing import Any, Literal

from packages.plane3_flywheel.pivot_guard import (
    AntiRerunPivotGuard,
    AttemptRecord,
    PivotDecision,
)
from packages.plane3_flywheel.promotion_gate import HOSTED_RELEASE_AUTHORIZED

EVIDENCE_CLASS = "repository_local_only"
EXTERNAL_M5_ACCEPTANCE = "not_established"

AgentMode = Literal["single_writer", "read_only_researcher", "clean_context_reviewer"]
_VALID_AGENT_MODES: frozenset[str] = frozenset(
    {"single_writer", "read_only_researcher", "clean_context_reviewer"}
)
_SHA256_HEX_RE = re.compile(r"^[0-9a-fA-F]{64}$")


def _validate_non_empty_str(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")
    return value


def _validate_non_negative_int(value: Any, field_name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{field_name} must be a non-negative int, got {value!r}")
    return value


def _validate_positive_int(value: Any, field_name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{field_name} must be an int >= 1, got {value!r}")
    return value


def _validate_sha256_digest(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not _SHA256_HEX_RE.match(value):
        raise ValueError(f"{field_name} must be a 64-character hex SHA-256 digest")
    return value


def _validate_str_list(values: Any, field_name: str) -> list[str]:
    if not isinstance(values, list):
        raise ValueError(f"{field_name} must be a list[str]")
    for idx, item in enumerate(values):
        _validate_non_empty_str(item, f"{field_name}[{idx}]")
    return values


def _validate_str_tuple(values: Any, field_name: str) -> tuple[str, ...]:
    if not isinstance(values, tuple):
        raise ValueError(f"{field_name} must be a tuple[str, ...]")
    for idx, item in enumerate(values):
        _validate_non_empty_str(item, f"{field_name}[{idx}]")
    return values


def _validate_agent_mode(value: Any, field_name: str = "mode") -> AgentMode:
    if not isinstance(value, str) or value not in _VALID_AGENT_MODES:
        raise ValueError(
            f"{field_name} must be one of {sorted(_VALID_AGENT_MODES)}, got {value!r}"
        )
    return value  # type: ignore[return-value]


@dataclass
class TaskLedger:
    """Outer-loop task ledger separating verified facts from unverified guesses."""

    given_facts: list[str] = field(default_factory=list)
    facts_to_lookup: list[str] = field(default_factory=list)
    facts_to_derive: list[str] = field(default_factory=list)
    educated_guesses: list[str] = field(default_factory=list)
    plan: list[str] = field(default_factory=list)
    revision: int = 1
    verified_evidence_digests: dict[str, str] = field(default_factory=dict)
    replan_reasons: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        _validate_str_list(self.given_facts, "given_facts")
        _validate_str_list(self.facts_to_lookup, "facts_to_lookup")
        _validate_str_list(self.facts_to_derive, "facts_to_derive")
        _validate_str_list(self.educated_guesses, "educated_guesses")
        _validate_str_list(self.plan, "plan")
        _validate_positive_int(self.revision, "revision")
        if not isinstance(self.verified_evidence_digests, dict):
            raise ValueError("verified_evidence_digests must be a dict[str, str]")
        for fact, digest in self.verified_evidence_digests.items():
            _validate_non_empty_str(fact, "verified_evidence_digests key")
            _validate_sha256_digest(digest, f"verified_evidence_digests[{fact!r}]")
        if not isinstance(self.replan_reasons, list):
            raise ValueError("replan_reasons must be a list[dict[str, Any]]")

    def promote_guess_to_fact(self, guess: str, evidence_digest: str) -> None:
        """Promote an educated guess into `given_facts` with SHA-256 evidence pinning."""
        _validate_non_empty_str(guess, "guess")
        _validate_sha256_digest(evidence_digest, "evidence_digest")
        if guess not in self.educated_guesses:
            raise ValueError(
                f"guess {guess!r} is not in educated_guesses; cannot promote unknown guess"
            )

        self.educated_guesses.remove(guess)
        if guess not in self.given_facts:
            self.given_facts.append(guess)
        self.verified_evidence_digests[guess] = evidence_digest

    def apply_outer_loop_replan(self, new_plan: list[str], reason: str) -> int:
        """Increment revision, replace the active plan, and record the replan reason."""
        _validate_str_list(new_plan, "new_plan")
        if not new_plan:
            raise ValueError("new_plan must contain at least one step")
        _validate_non_empty_str(reason, "reason")

        self.revision += 1
        self.plan = list(new_plan)
        self.replan_reasons.append(
            {
                "revision": self.revision,
                "reason": reason,
                "plan_length": len(self.plan),
            }
        )
        return self.revision

    def summary(self) -> dict[str, Any]:
        """Return deterministic JSON-serializable telemetry for this task ledger."""
        return {
            "evidence_class": EVIDENCE_CLASS,
            "external_m5_acceptance": EXTERNAL_M5_ACCEPTANCE,
            "hosted_release_authorized": HOSTED_RELEASE_AUTHORIZED,
            "revision": self.revision,
            "given_facts_count": len(self.given_facts),
            "facts_to_lookup_count": len(self.facts_to_lookup),
            "facts_to_derive_count": len(self.facts_to_derive),
            "educated_guesses_count": len(self.educated_guesses),
            "plan_steps_count": len(self.plan),
            "verified_evidence_digests": dict(sorted(self.verified_evidence_digests.items())),
            "replan_reasons": list(self.replan_reasons),
        }


@dataclass(frozen=True)
class ProgressStep:
    """Immutable record of a single inner-loop execution step."""

    step_index: int
    owner: str
    made_progress: bool
    summary: str

    def __post_init__(self) -> None:
        _validate_non_negative_int(self.step_index, "step_index")
        _validate_non_empty_str(self.owner, "owner")
        if not isinstance(self.made_progress, bool):
            raise ValueError("made_progress must be a bool")
        _validate_non_empty_str(self.summary, "summary")


@dataclass
class ProgressLedger:
    """Inner-loop progress tracker with stall detection and ADR-265 pivot integration."""

    stall_limit: int = 2
    stall_count: int = 0
    active_owner: str | None = None
    replan_required: bool = False
    steps: list[ProgressStep] = field(default_factory=list)
    pivot_guard: AntiRerunPivotGuard | None = None

    def __post_init__(self) -> None:
        _validate_positive_int(self.stall_limit, "stall_limit")
        _validate_non_negative_int(self.stall_count, "stall_count")
        if self.active_owner is not None:
            _validate_non_empty_str(self.active_owner, "active_owner")
        if not isinstance(self.replan_required, bool):
            raise ValueError("replan_required must be a bool")
        if not isinstance(self.steps, list) or any(
            not isinstance(step, ProgressStep) for step in self.steps
        ):
            raise ValueError("steps must be a list[ProgressStep]")
        if self.pivot_guard is not None and not isinstance(
            self.pivot_guard, AntiRerunPivotGuard
        ):
            raise ValueError("pivot_guard must be an AntiRerunPivotGuard instance or None")

    def record_step(
        self,
        owner: str,
        made_progress: bool,
        summary: str,
        *,
        attempt: AttemptRecord | None = None,
    ) -> dict[str, Any]:
        """Record an execution step and trigger outer-loop replan on stall or forced pivot."""
        _validate_non_empty_str(owner, "owner")
        if not isinstance(made_progress, bool):
            raise ValueError("made_progress must be a bool")
        _validate_non_empty_str(summary, "summary")
        if attempt is not None and not isinstance(attempt, AttemptRecord):
            raise ValueError("attempt must be an AttemptRecord instance or None")

        step = ProgressStep(
            step_index=len(self.steps),
            owner=owner,
            made_progress=made_progress,
            summary=summary,
        )
        self.steps.append(step)
        self.active_owner = owner

        if made_progress:
            self.stall_count = 0
        else:
            self.stall_count += 1

        pivot_decision: PivotDecision | None = None
        if self.pivot_guard is not None and attempt is not None:
            pivot_decision = self.pivot_guard.record_attempt(attempt)

        trigger_reasons: list[str] = []
        if self.stall_count >= self.stall_limit:
            trigger_reasons.append("stall_limit_reached")
        if pivot_decision is not None and pivot_decision.action == "force_structural_pivot":
            trigger_reasons.append("forced_structural_pivot")

        if trigger_reasons:
            self.replan_required = True

        return {
            "evidence_class": EVIDENCE_CLASS,
            "external_m5_acceptance": EXTERNAL_M5_ACCEPTANCE,
            "hosted_release_authorized": HOSTED_RELEASE_AUTHORIZED,
            "step_index": step.step_index,
            "owner": owner,
            "made_progress": made_progress,
            "summary": summary,
            "stall_count": self.stall_count,
            "stall_limit": self.stall_limit,
            "replan_required": self.replan_required,
            "trigger_reasons": trigger_reasons,
            "pivot_decision": asdict(pivot_decision) if pivot_decision is not None else None,
        }

    def acknowledge_replan(self) -> None:
        """Reset stall counters after the outer loop applies a replan."""
        self.stall_count = 0
        self.replan_required = False

    def summary(self) -> dict[str, Any]:
        """Return deterministic JSON-serializable telemetry for this progress ledger."""
        return {
            "evidence_class": EVIDENCE_CLASS,
            "external_m5_acceptance": EXTERNAL_M5_ACCEPTANCE,
            "hosted_release_authorized": HOSTED_RELEASE_AUTHORIZED,
            "stall_limit": self.stall_limit,
            "stall_count": self.stall_count,
            "active_owner": self.active_owner,
            "replan_required": self.replan_required,
            "total_steps": len(self.steps),
            "pivot_guard": self.pivot_guard.summary() if self.pivot_guard is not None else None,
        }


@dataclass(frozen=True)
class AgentLease:
    """Typed execution lease for a writer, read-only researcher, or clean-context reviewer."""

    agent_id: str
    mode: AgentMode
    shared_coder_context: bool = False
    allowed_tools: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _validate_non_empty_str(self.agent_id, "agent_id")
        _validate_agent_mode(self.mode, "mode")
        if not isinstance(self.shared_coder_context, bool):
            raise ValueError("shared_coder_context must be a bool")
        _validate_str_tuple(self.allowed_tools, "allowed_tools")


class SingleWriterTopologyGuard:
    """Fail-closed topology guard enforcing single-writer / multi-reader / clean-review law.

    - At most ONE active `single_writer` lease at any time (blocks parallel-writer swarms).
    - Unlimited parallel `read_only_researcher` leases allowed.
    - `clean_context_reviewer` leases MUST have `shared_coder_context=False`.
    """

    def __init__(self) -> None:
        self._leases: dict[str, AgentLease] = {}

    def acquire_lease(self, lease: AgentLease) -> AgentLease:
        """Acquire a lease if it satisfies the single-writer and clean-context invariants."""
        if not isinstance(lease, AgentLease):
            raise ValueError("lease must be an AgentLease instance")

        if lease.agent_id in self._leases:
            raise ValueError(f"agent_id {lease.agent_id!r} already holds an active lease")

        if lease.mode == "single_writer":
            current_writer = self.active_writer()
            if current_writer is not None:
                raise ValueError(
                    f"concurrent single_writer lease denied for {lease.agent_id!r}: "
                    f"active writer {current_writer!r} holds the write lock; "
                    "parallel-writer swarms are blocked"
                )

        if lease.mode == "clean_context_reviewer" and lease.shared_coder_context:
            raise ValueError(
                f"clean_context_reviewer {lease.agent_id!r} must have "
                "shared_coder_context=False to preserve independent review"
            )

        self._leases[lease.agent_id] = lease
        return lease

    def release_lease(self, agent_id: str) -> None:
        """Release an active lease by `agent_id`."""
        _validate_non_empty_str(agent_id, "agent_id")
        if agent_id not in self._leases:
            raise ValueError(f"no active lease found for agent_id {agent_id!r}")
        del self._leases[agent_id]

    def active_writer(self) -> str | None:
        """Return the `agent_id` of the active `single_writer`, or None."""
        for lease in self._leases.values():
            if lease.mode == "single_writer":
                return lease.agent_id
        return None

    def active_leases(self) -> tuple[AgentLease, ...]:
        """Return all active leases sorted deterministically by `agent_id`."""
        return tuple(self._leases[agent_id] for agent_id in sorted(self._leases))

    def summary(self) -> dict[str, Any]:
        """Return deterministic JSON-serializable telemetry for active topology leases."""
        researchers = sorted(
            lease.agent_id
            for lease in self._leases.values()
            if lease.mode == "read_only_researcher"
        )
        reviewers = sorted(
            lease.agent_id
            for lease in self._leases.values()
            if lease.mode == "clean_context_reviewer"
        )
        return {
            "evidence_class": EVIDENCE_CLASS,
            "external_m5_acceptance": EXTERNAL_M5_ACCEPTANCE,
            "hosted_release_authorized": HOSTED_RELEASE_AUTHORIZED,
            "active_writer": self.active_writer(),
            "active_researchers": researchers,
            "active_reviewers": reviewers,
            "total_active_leases": len(self._leases),
        }


@dataclass(frozen=True)
class HandoffRoutine:
    """Explicitly typed routine contract (OpenAI Routines & Handoffs pattern)."""

    routine_id: str
    instructions: str
    allowed_tools: tuple[str, ...]
    target_mode: AgentMode
    next_routines: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _validate_non_empty_str(self.routine_id, "routine_id")
        _validate_non_empty_str(self.instructions, "instructions")
        _validate_str_tuple(self.allowed_tools, "allowed_tools")
        _validate_agent_mode(self.target_mode, "target_mode")
        _validate_str_tuple(self.next_routines, "next_routines")


@dataclass(frozen=True)
class HandoffVerdict:
    """Deterministic allow/deny verdict returned by `validate_handoff`."""

    allowed: bool
    from_routine_id: str
    to_routine_id: str
    target_mode: AgentMode
    reason: str


def validate_handoff(
    from_routine: HandoffRoutine,
    to_routine: HandoffRoutine,
) -> HandoffVerdict:
    """Enforce explicit typed routine transitions between `HandoffRoutine` nodes."""
    if not isinstance(from_routine, HandoffRoutine):
        raise ValueError("from_routine must be a HandoffRoutine instance")
    if not isinstance(to_routine, HandoffRoutine):
        raise ValueError("to_routine must be a HandoffRoutine instance")

    if to_routine.routine_id not in from_routine.next_routines:
        return HandoffVerdict(
            allowed=False,
            from_routine_id=from_routine.routine_id,
            to_routine_id=to_routine.routine_id,
            target_mode=to_routine.target_mode,
            reason=(
                f"transition {from_routine.routine_id!r} -> {to_routine.routine_id!r} "
                f"is not declared in next_routines={from_routine.next_routines!r}"
            ),
        )

    return HandoffVerdict(
        allowed=True,
        from_routine_id=from_routine.routine_id,
        to_routine_id=to_routine.routine_id,
        target_mode=to_routine.target_mode,
        reason=(
            f"transition {from_routine.routine_id!r} -> {to_routine.routine_id!r} "
            f"(target_mode={to_routine.target_mode!r}) allowed"
        ),
    )
