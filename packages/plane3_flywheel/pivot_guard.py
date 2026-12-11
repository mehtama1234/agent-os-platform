"""Plane 3 Anti-Rerun Pivot Guard & Chain-of-Environments Stage-Gate Contract (ADR-265).

Directly addresses two failure modes documented in Mini-Frontier-Lab (arXiv:2612.17333v1):
  1. The 5:1 rerun trap: repeatedly tweaking the same stalled hypothesis family
     instead of forcing a structural pivot with fresh context.
  2. Full-loop silent capability collapse (e.g., 0/2,349 terminal tasks):
     promoting a stage checkpoint without verified SHA-256 provenance, structured
     handoff notes, and per-capability minimum floors.

All telemetry unconditionally pins ADR-238 repository-local honesty boundaries.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import re
from typing import Any, Literal

from packages.plane3_flywheel.promotion_gate import HOSTED_RELEASE_AUTHORIZED

EVIDENCE_CLASS = "repository_local_only"
EXTERNAL_M5_ACCEPTANCE = "not_established"

_SHA256_HEX_RE = re.compile(r"^[0-9a-fA-F]{64}$")


def _validate_non_empty_str(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")
    return value


def _validate_finite_float(value: Any, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{field_name} must be a finite float, got {value!r}")
    return float(value)


def _validate_non_negative_int(value: Any, field_name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{field_name} must be a non-negative int, got {value!r}")
    return value


@dataclass(frozen=True)
class AttemptRecord:
    """Single candidate evaluation attempt recorded against a hypothesis family."""

    hypothesis_family: str
    candidate_id: str
    metric_score: float
    tokens_spent: int
    note: str = ""

    def __post_init__(self) -> None:
        _validate_non_empty_str(self.hypothesis_family, "hypothesis_family")
        _validate_non_empty_str(self.candidate_id, "candidate_id")
        _validate_finite_float(self.metric_score, "metric_score")
        _validate_non_negative_int(self.tokens_spent, "tokens_spent")
        if not isinstance(self.note, str):
            raise ValueError("note must be a string")


@dataclass(frozen=True)
class PivotDecision:
    """Deterministic decision returned after recording an iteration attempt."""

    action: Literal["allow_iteration", "force_structural_pivot"]
    blocked_family: str | None
    consecutive_stalled_reruns: int
    rerun_to_pivot_ratio: float
    total_tokens_spent: int
    fresh_context_required: bool
    reason: str


class AntiRerunPivotGuard:
    """Fail-closed patience guard that blocks stalled same-family reruns.

    Tracks per-family best scores, consecutive stalled reruns, same-family
    reruns, and structural pivots. Once a hypothesis family hits `patience_cap`
    consecutive stalled reruns (improvement `< min_delta`), the family is
    blocked and a structural pivot with fresh context is required.
    """

    def __init__(self, *, patience_cap: int = 2, min_delta: float = 0.005) -> None:
        if isinstance(patience_cap, bool) or not isinstance(patience_cap, int) or patience_cap < 1:
            raise ValueError(f"patience_cap must be an int >= 1, got {patience_cap!r}")
        validated_delta = _validate_finite_float(min_delta, "min_delta")
        if validated_delta < 0.0:
            raise ValueError(f"min_delta must be >= 0.0, got {min_delta!r}")

        self._patience_cap = patience_cap
        self._min_delta = validated_delta
        self._history: list[AttemptRecord] = []
        self._best_score_by_family: dict[str, float] = {}
        self._blocked_families: set[str] = set()
        self._last_family: str | None = None
        self._consecutive_stalled_reruns: int = 0
        self._same_family_reruns: int = 0
        self._structural_pivots: int = 0
        self._total_tokens_spent: int = 0

    @property
    def patience_cap(self) -> int:
        return self._patience_cap

    @property
    def min_delta(self) -> float:
        return self._min_delta

    @property
    def history(self) -> tuple[AttemptRecord, ...]:
        return tuple(self._history)

    @property
    def best_score_by_family(self) -> dict[str, float]:
        return dict(self._best_score_by_family)

    @property
    def consecutive_stalled_reruns(self) -> int:
        return self._consecutive_stalled_reruns

    @property
    def same_family_reruns(self) -> int:
        return self._same_family_reruns

    @property
    def structural_pivots(self) -> int:
        return self._structural_pivots

    @property
    def rerun_to_pivot_ratio(self) -> float:
        return self._same_family_reruns / max(1, self._structural_pivots)

    @property
    def total_tokens_spent(self) -> int:
        return self._total_tokens_spent

    @property
    def blocked_families(self) -> frozenset[str]:
        return frozenset(self._blocked_families)

    def can_run_family(self, hypothesis_family: str) -> bool:
        """Return False if `hypothesis_family` is blocked by a forced structural pivot."""
        _validate_non_empty_str(hypothesis_family, "hypothesis_family")
        return hypothesis_family not in self._blocked_families

    def record_attempt(self, attempt: AttemptRecord) -> PivotDecision:
        """Record an attempt and decide whether to allow iteration or force a pivot."""
        if not isinstance(attempt, AttemptRecord):
            raise ValueError("attempt must be an AttemptRecord instance")

        family = attempt.hypothesis_family
        self._history.append(attempt)
        self._total_tokens_spent += attempt.tokens_spent

        if family in self._blocked_families:
            if self._last_family == family:
                self._same_family_reruns += 1
            self._consecutive_stalled_reruns += 1
            self._last_family = family
            return PivotDecision(
                action="force_structural_pivot",
                blocked_family=family,
                consecutive_stalled_reruns=self._consecutive_stalled_reruns,
                rerun_to_pivot_ratio=self.rerun_to_pivot_ratio,
                total_tokens_spent=self._total_tokens_spent,
                fresh_context_required=True,
                reason=(
                    f"hypothesis family {family!r} is already blocked; "
                    "structural pivot with fresh context required"
                ),
            )

        if self._last_family is None:
            self._best_score_by_family[family] = attempt.metric_score
            self._consecutive_stalled_reruns = 0
            self._last_family = family
            return PivotDecision(
                action="allow_iteration",
                blocked_family=None,
                consecutive_stalled_reruns=self._consecutive_stalled_reruns,
                rerun_to_pivot_ratio=self.rerun_to_pivot_ratio,
                total_tokens_spent=self._total_tokens_spent,
                fresh_context_required=False,
                reason=f"recorded baseline attempt for hypothesis family {family!r}",
            )

        if family != self._last_family:
            self._structural_pivots += 1
            self._consecutive_stalled_reruns = 0
            previous_best = self._best_score_by_family.get(family)
            if previous_best is None or attempt.metric_score >= previous_best + self._min_delta:
                self._best_score_by_family[family] = attempt.metric_score
            self._last_family = family
            return PivotDecision(
                action="allow_iteration",
                blocked_family=None,
                consecutive_stalled_reruns=self._consecutive_stalled_reruns,
                rerun_to_pivot_ratio=self.rerun_to_pivot_ratio,
                total_tokens_spent=self._total_tokens_spent,
                fresh_context_required=False,
                reason=f"structural pivot to hypothesis family {family!r} accepted",
            )

        # Same-family rerun
        self._same_family_reruns += 1
        previous_best = self._best_score_by_family[family]
        improvement = attempt.metric_score - previous_best

        if improvement >= self._min_delta:
            self._best_score_by_family[family] = attempt.metric_score
            self._consecutive_stalled_reruns = 0
            return PivotDecision(
                action="allow_iteration",
                blocked_family=None,
                consecutive_stalled_reruns=self._consecutive_stalled_reruns,
                rerun_to_pivot_ratio=self.rerun_to_pivot_ratio,
                total_tokens_spent=self._total_tokens_spent,
                fresh_context_required=False,
                reason=(
                    f"genuine improvement (+{improvement:.4f} >= {self._min_delta:.4f}) "
                    f"in family {family!r}; stall counter reset"
                ),
            )

        self._consecutive_stalled_reruns += 1
        if self._consecutive_stalled_reruns >= self._patience_cap:
            self._blocked_families.add(family)
            return PivotDecision(
                action="force_structural_pivot",
                blocked_family=family,
                consecutive_stalled_reruns=self._consecutive_stalled_reruns,
                rerun_to_pivot_ratio=self.rerun_to_pivot_ratio,
                total_tokens_spent=self._total_tokens_spent,
                fresh_context_required=True,
                reason=(
                    f"family {family!r} reached patience cap ({self._patience_cap}) "
                    f"stalled reruns (delta={improvement:.4f} < {self._min_delta:.4f}); "
                    "blocking family and requiring structural pivot with fresh context"
                ),
            )

        return PivotDecision(
            action="allow_iteration",
            blocked_family=None,
            consecutive_stalled_reruns=self._consecutive_stalled_reruns,
            rerun_to_pivot_ratio=self.rerun_to_pivot_ratio,
            total_tokens_spent=self._total_tokens_spent,
            fresh_context_required=False,
            reason=(
                f"stalled rerun {self._consecutive_stalled_reruns}/{self._patience_cap} "
                f"in family {family!r} (delta={improvement:.4f} < {self._min_delta:.4f})"
            ),
        )

    def summary(self) -> dict[str, Any]:
        """Return deterministic JSON-serializable telemetry for this guard."""
        return {
            "evidence_class": EVIDENCE_CLASS,
            "external_m5_acceptance": EXTERNAL_M5_ACCEPTANCE,
            "hosted_release_authorized": HOSTED_RELEASE_AUTHORIZED,
            "patience_cap": self._patience_cap,
            "min_delta": self._min_delta,
            "total_attempts": len(self._history),
            "total_tokens_spent": self._total_tokens_spent,
            "same_family_reruns": self._same_family_reruns,
            "structural_pivots": self._structural_pivots,
            "rerun_to_pivot_ratio": self.rerun_to_pivot_ratio,
            "consecutive_stalled_reruns": self._consecutive_stalled_reruns,
            "blocked_families": sorted(self._blocked_families),
            "best_score_by_family": dict(sorted(self._best_score_by_family.items())),
        }


@dataclass(frozen=True)
class StageHandoffArtifact:
    """Checkpoint + structured notes artifact passed between pipeline stages."""

    stage_id: str
    checkpoint_digest: str
    notes: str
    capability_scores: dict[str, float]

    def __post_init__(self) -> None:
        _validate_non_empty_str(self.stage_id, "stage_id")
        if not isinstance(self.checkpoint_digest, str):
            raise ValueError("checkpoint_digest must be a string")
        if not isinstance(self.notes, str):
            raise ValueError("notes must be a string")
        if not isinstance(self.capability_scores, dict):
            raise ValueError("capability_scores must be a dict[str, float]")
        for cap_name, score in self.capability_scores.items():
            _validate_non_empty_str(cap_name, "capability_scores key")
            _validate_finite_float(score, f"capability_scores[{cap_name!r}]")


@dataclass(frozen=True)
class StageGateVerdict:
    """Fail-closed verdict returned by `ChainOfEnvironmentsGate`."""

    passed: bool
    stage_id: str
    failed_floors: dict[str, tuple[float, float]]
    reason: str


class ChainOfEnvironmentsGate:
    """Enforces checkpoint digest, structured notes, and capability floors across stages."""

    def __init__(self, capability_floors: dict[str, float]) -> None:
        if not isinstance(capability_floors, dict):
            raise ValueError("capability_floors must be a dict[str, float]")
        validated: dict[str, float] = {}
        for cap_name, floor in capability_floors.items():
            _validate_non_empty_str(cap_name, "capability_floors key")
            validated[cap_name] = _validate_finite_float(
                floor, f"capability_floors[{cap_name!r}]"
            )
        self._capability_floors = validated

    @property
    def capability_floors(self) -> dict[str, float]:
        return dict(self._capability_floors)

    def evaluate(self, artifact: StageHandoffArtifact) -> StageGateVerdict:
        """Validate a stage handoff artifact against digest, notes, and floor contracts."""
        if not isinstance(artifact, StageHandoffArtifact):
            raise ValueError("artifact must be a StageHandoffArtifact instance")

        reasons: list[str] = []
        failed_floors: dict[str, tuple[float, float]] = {}

        if not _SHA256_HEX_RE.match(artifact.checkpoint_digest):
            reasons.append("invalid_checkpoint_digest: must be 64-character hex SHA-256")

        if not artifact.notes.strip():
            reasons.append("empty_handoff_notes: structured notes are required")

        for cap_name in sorted(self._capability_floors):
            required_floor = self._capability_floors[cap_name]
            if cap_name not in artifact.capability_scores:
                failed_floors[cap_name] = (0.0, required_floor)
                reasons.append(
                    f"missing_capability_score:{cap_name} (required >= {required_floor:.4f})"
                )
                continue

            observed = float(artifact.capability_scores[cap_name])
            if observed < required_floor:
                failed_floors[cap_name] = (observed, required_floor)
                reasons.append(
                    f"capability_below_floor:{cap_name} ({observed:.4f} < {required_floor:.4f})"
                )

        if reasons:
            return StageGateVerdict(
                passed=False,
                stage_id=artifact.stage_id,
                failed_floors=failed_floors,
                reason="; ".join(reasons),
            )

        return StageGateVerdict(
            passed=True,
            stage_id=artifact.stage_id,
            failed_floors={},
            reason=(
                f"stage {artifact.stage_id!r} passed: valid SHA-256 checkpoint, "
                "structured notes, and all capability floors satisfied"
            ),
        )
