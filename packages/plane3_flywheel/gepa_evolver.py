"""Plane 3 trace-guided GEPA Pareto prompt evolution engine gated by ADR-253 (ADR-258).

Combines deterministic, trace-guided reflective prompt mutation with exact
multi-objective Pareto frontier filtering over task slices and the ADR-253
fail-closed promotion gate (`pass^k` + 3-tier evaluation pyramid with
terminal-exclusion Macro-MCC).

A proposed prompt candidate is admitted if and only if:
  1. It is Pareto non-dominated over task slices against the active pool
     (preventing a fix on one slice from silently regressing another).
  2. It passes all four ADR-253 promotion-gate invariants (`pass^k`,
     calibrated Tier 2 LLM-as-Judge Macro-MCC, zero held-out regressions,
     and combined trusted defect recall).

All reports unconditionally pin ADR-238 repository-local honesty boundaries.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import math
import re
from typing import Any

from packages.plane3_flywheel.pivot_guard import (
    AntiRerunPivotGuard,
    AttemptRecord,
    PivotDecision,
)
from packages.plane3_flywheel.promotion_gate import (
    HOSTED_RELEASE_AUTHORIZED,
    PromotionThresholds,
    evaluate_promotion_readiness,
)

EVIDENCE_CLASS = "repository_local_only"
EXTERNAL_M5_ACCEPTANCE = "not_established"

MAX_REFLECTION_RULES = 8
MAX_DIAGNOSTIC_NOTE_CHARS = 240
_WHITESPACE_RE = re.compile(r"\s+")


def compute_instruction_sha256(instruction_text: str) -> str:
    """Return the lowercase SHA-256 hex digest of an instruction string."""
    if not isinstance(instruction_text, str) or not instruction_text.strip():
        raise ValueError("instruction_text must be a non-empty string")
    return hashlib.sha256(instruction_text.encode("utf-8")).hexdigest()


def _validate_non_empty_str(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")
    return value


def _validate_slice_scores(slice_scores: dict[str, float], *, allow_empty: bool = False) -> None:
    if not isinstance(slice_scores, dict):
        raise ValueError("slice_scores must be a dict[str, float]")
    if not allow_empty and not slice_scores:
        raise ValueError("slice_scores must be non-empty")
    for slice_id, score in slice_scores.items():
        if not isinstance(slice_id, str) or not slice_id.strip():
            raise ValueError(f"slice_scores key must be a non-empty string, got {slice_id!r}")
        if (
            isinstance(score, bool)
            or not isinstance(score, (int, float))
            or not math.isfinite(score)
        ):
            raise ValueError(
                f"slice_scores[{slice_id!r}] must be a finite float, got {score!r}"
            )


@dataclass(frozen=True)
class TraceFailureSlice:
    """Structured failure diagnostic extracted from a trace slice."""

    slice_id: str
    error_family: str
    diagnostic_note: str

    def __post_init__(self) -> None:
        _validate_non_empty_str(self.slice_id, "slice_id")
        _validate_non_empty_str(self.error_family, "error_family")
        _validate_non_empty_str(self.diagnostic_note, "diagnostic_note")


@dataclass(frozen=True)
class PromptCandidate:
    """Versioned prompt candidate with per-slice scores and content digest."""

    candidate_id: str
    parent_id: str | None
    instruction_text: str
    slice_scores: dict[str, float]
    instruction_sha256: str = ""

    def __post_init__(self) -> None:
        _validate_non_empty_str(self.candidate_id, "candidate_id")
        if self.parent_id is not None:
            _validate_non_empty_str(self.parent_id, "parent_id")
        _validate_non_empty_str(self.instruction_text, "instruction_text")
        _validate_slice_scores(self.slice_scores, allow_empty=True)
        expected_digest = compute_instruction_sha256(self.instruction_text)
        if not self.instruction_sha256:
            object.__setattr__(self, "instruction_sha256", expected_digest)
        elif not isinstance(self.instruction_sha256, str) or not self.instruction_sha256.strip():
            raise ValueError("instruction_sha256 must be a non-empty string")


def _dominates(other: PromptCandidate, candidate: PromptCandidate) -> bool:
    """Return True iff `other` Pareto-dominates `candidate` over all task slices.

    Higher slice scores are better: `other` dominates `candidate` iff
    `other[s] >= candidate[s]` for every slice `s` in the union of their slice
    keys and `other[s] > candidate[s]` for at least one slice `s`.
    """
    all_slices = set(candidate.slice_scores) | set(other.slice_scores)
    if not all_slices:
        return False

    strictly_better = False
    for slice_id in all_slices:
        other_score = float(other.slice_scores.get(slice_id, 0.0))
        cand_score = float(candidate.slice_scores.get(slice_id, 0.0))
        if other_score < cand_score:
            return False
        if other_score > cand_score:
            strictly_better = True
    return strictly_better


def is_pareto_dominated(candidate: PromptCandidate, pool: list[PromptCandidate]) -> bool:
    """Return True if any candidate in `pool` strictly Pareto-dominates `candidate`."""
    if not isinstance(candidate, PromptCandidate):
        raise ValueError("candidate must be a PromptCandidate instance")
    if not isinstance(pool, list) or any(not isinstance(item, PromptCandidate) for item in pool):
        raise ValueError("pool must be a list of PromptCandidate instances")

    for other in pool:
        if other is candidate or other.candidate_id == candidate.candidate_id:
            continue
        if _dominates(other, candidate):
            return True
    return False


def compute_pareto_frontier(pool: list[PromptCandidate]) -> list[PromptCandidate]:
    """Return all Pareto non-dominated candidates in `pool`, preserving order."""
    if not isinstance(pool, list) or any(not isinstance(item, PromptCandidate) for item in pool):
        raise ValueError("pool must be a list of PromptCandidate instances")
    return [candidate for candidate in pool if not is_pareto_dominated(candidate, pool)]


def _normalize_note(note: str) -> str:
    collapsed = _WHITESPACE_RE.sub(" ", note.strip())
    if len(collapsed) > MAX_DIAGNOSTIC_NOTE_CHARS:
        return collapsed[: MAX_DIAGNOSTIC_NOTE_CHARS - 3].rstrip() + "..."
    return collapsed


def reflect_and_propose(
    parent: PromptCandidate,
    failure_slices: list[TraceFailureSlice],
) -> PromptCandidate:
    """Deterministically mutate `parent` by appending bounded rules for trace failures."""
    if not isinstance(parent, PromptCandidate):
        raise ValueError("parent must be a PromptCandidate instance")
    if (
        not isinstance(failure_slices, list)
        or not failure_slices
        or any(not isinstance(item, TraceFailureSlice) for item in failure_slices)
    ):
        raise ValueError("failure_slices must be a non-empty list of TraceFailureSlice instances")

    canonical_entries = sorted(
        {
            (
                item.slice_id.strip(),
                item.error_family.strip(),
                _normalize_note(item.diagnostic_note),
            )
            for item in failure_slices
        }
    )[:MAX_REFLECTION_RULES]

    rule_lines = [
        f"- [{slice_id}] ({error_family}): Guard against {error_family}; {note}"
        for slice_id, error_family, note in canonical_entries
    ]
    reflection_block = "[GEPA_REFLECTION_RULES]\n" + "\n".join(rule_lines)
    new_instruction_text = f"{parent.instruction_text.rstrip()}\n\n{reflection_block}"
    digest = compute_instruction_sha256(new_instruction_text)
    candidate_id = f"{parent.candidate_id}__gepa_{digest[:12]}"

    return PromptCandidate(
        candidate_id=candidate_id,
        parent_id=parent.candidate_id,
        instruction_text=new_instruction_text,
        slice_scores={},
        instruction_sha256=digest,
    )


def check_pivot_guard(
    pivot_guard: AntiRerunPivotGuard,
    *,
    hypothesis_family: str,
    candidate: PromptCandidate,
    tokens_spent: int = 0,
    metric_score: float | None = None,
    note: str = "",
) -> PivotDecision:
    """Record a GEPA candidate against an `AntiRerunPivotGuard` and return its decision."""
    if not isinstance(pivot_guard, AntiRerunPivotGuard):
        raise ValueError("pivot_guard must be an AntiRerunPivotGuard instance")
    if not isinstance(candidate, PromptCandidate):
        raise ValueError("candidate must be a PromptCandidate instance")

    if metric_score is None:
        if not candidate.slice_scores:
            raise ValueError("metric_score must be provided when candidate.slice_scores is empty")
        score = sum(float(v) for v in candidate.slice_scores.values()) / len(candidate.slice_scores)
    else:
        score = float(metric_score)

    attempt = AttemptRecord(
        hypothesis_family=hypothesis_family,
        candidate_id=candidate.candidate_id,
        metric_score=score,
        tokens_spent=tokens_spent,
        note=note,
    )
    return pivot_guard.record_attempt(attempt)


def evolve_and_gate_candidate(
    *,
    parent: PromptCandidate,
    pool: list[PromptCandidate],
    failure_slices: list[TraceFailureSlice],
    candidate_slice_scores: dict[str, float],
    trial_outcomes: list[list[bool]],
    k: int,
    tier1_flags: list[bool],
    judge_predictions: list[str],
    judge_labels: list[str],
    error_families: list[str],
    human_reviewed_indices: list[int],
    actual_defects: list[bool],
    regressions: int = 0,
    thresholds: PromotionThresholds | None = None,
    pivot_guard: AntiRerunPivotGuard | None = None,
    hypothesis_family: str | None = None,
    tokens_spent: int = 0,
) -> dict[str, Any]:
    """Propose a GEPA prompt mutation, verify Pareto non-dominance, and run ADR-253 gating."""
    _validate_slice_scores(candidate_slice_scores, allow_empty=False)

    proposed = reflect_and_propose(parent, failure_slices)
    candidate = PromptCandidate(
        candidate_id=proposed.candidate_id,
        parent_id=proposed.parent_id,
        instruction_text=proposed.instruction_text,
        slice_scores=dict(candidate_slice_scores),
        instruction_sha256=proposed.instruction_sha256,
    )

    on_pareto_frontier = not is_pareto_dominated(candidate, pool)
    frontier_with_candidate = compute_pareto_frontier([*pool, candidate])

    gate = evaluate_promotion_readiness(
        candidate_id=candidate.candidate_id,
        trial_outcomes=trial_outcomes,
        k=k,
        tier1_flags=tier1_flags,
        judge_predictions=judge_predictions,
        judge_labels=judge_labels,
        error_families=error_families,
        human_reviewed_indices=human_reviewed_indices,
        actual_defects=actual_defects,
        regressions=regressions,
        thresholds=thresholds,
    )

    blocking_reasons: list[str] = []
    if not on_pareto_frontier:
        blocking_reasons.append("pareto_dominated")
    blocking_reasons.extend(gate["blocking_reasons"])

    pivot_decision: PivotDecision | None = None
    if pivot_guard is not None:
        family = hypothesis_family if hypothesis_family is not None else parent.candidate_id
        pivot_decision = check_pivot_guard(
            pivot_guard,
            hypothesis_family=family,
            candidate=candidate,
            tokens_spent=tokens_spent,
        )
        if pivot_decision.action == "force_structural_pivot":
            blocking_reasons.append("structural_pivot_required")

    admitted = (
        on_pareto_frontier
        and bool(gate["promotion_allowed"])
        and (pivot_decision is None or pivot_decision.action == "allow_iteration")
    )

    result: dict[str, Any] = {
        "candidate_id": candidate.candidate_id,
        "parent_id": candidate.parent_id,
        "instruction_sha256": candidate.instruction_sha256,
        "candidate": asdict(candidate),
        "on_pareto_frontier": on_pareto_frontier,
        "pareto_frontier_ids": [item.candidate_id for item in frontier_with_candidate],
        "promotion_gate": gate,
        "blocking_reasons": blocking_reasons,
        "admitted": admitted,
        "evidence_class": EVIDENCE_CLASS,
        "external_m5_acceptance": EXTERNAL_M5_ACCEPTANCE,
        "hosted_release_authorized": HOSTED_RELEASE_AUTHORIZED,
    }
    if pivot_decision is not None:
        result["pivot_decision"] = asdict(pivot_decision)
    return result
