"""Unit tests for ADR-258 trace-guided GEPA Pareto prompt evolution engine."""

from __future__ import annotations

import hashlib

import pytest

from packages.plane3_flywheel.gepa_evolver import (
    MAX_DIAGNOSTIC_NOTE_CHARS,
    MAX_REFLECTION_RULES,
    PromptCandidate,
    TraceFailureSlice,
    compute_instruction_sha256,
    compute_pareto_frontier,
    evolve_and_gate_candidate,
    is_pareto_dominated,
    reflect_and_propose,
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


def _make_candidate(
    candidate_id: str,
    scores: dict[str, float],
    text: str = "Follow verified tool contracts.",
    parent_id: str | None = None,
) -> PromptCandidate:
    return PromptCandidate(
        candidate_id=candidate_id,
        parent_id=parent_id,
        instruction_text=text,
        slice_scores=scores,
        instruction_sha256=compute_instruction_sha256(text),
    )


def test_pareto_frontier_preserves_complementary_specialists_and_filters_dominated() -> None:
    sql_specialist = _make_candidate(
        "cand_sql_spec",
        {"sql_reasoning": 0.95, "tool_recovery": 0.65, "citation_format": 0.75},
    )
    recovery_specialist = _make_candidate(
        "cand_recovery_spec",
        {"sql_reasoning": 0.70, "tool_recovery": 0.96, "citation_format": 0.75},
    )
    balanced = _make_candidate(
        "cand_balanced",
        {"sql_reasoning": 0.85, "tool_recovery": 0.85, "citation_format": 0.85},
    )
    strictly_dominated = _make_candidate(
        "cand_dominated",
        {"sql_reasoning": 0.80, "tool_recovery": 0.80, "citation_format": 0.85},
    )
    strictly_dominated_by_sql = _make_candidate(
        "cand_dominated_sql",
        {"sql_reasoning": 0.90, "tool_recovery": 0.60, "citation_format": 0.70},
    )

    pool = [
        sql_specialist,
        recovery_specialist,
        balanced,
        strictly_dominated,
        strictly_dominated_by_sql,
    ]

    assert is_pareto_dominated(sql_specialist, pool) is False
    assert is_pareto_dominated(recovery_specialist, pool) is False
    assert is_pareto_dominated(balanced, pool) is False
    assert is_pareto_dominated(strictly_dominated, pool) is True
    assert is_pareto_dominated(strictly_dominated_by_sql, pool) is True

    frontier = compute_pareto_frontier(pool)
    assert [c.candidate_id for c in frontier] == [
        "cand_sql_spec",
        "cand_recovery_spec",
        "cand_balanced",
    ]


def test_reflect_and_propose_is_deterministic_bounded_and_hashes_instruction() -> None:
    parent = _make_candidate(
        "prompt_v1",
        {"slice_a": 0.75, "slice_b": 0.80},
        text="You are a careful engineering assistant.",
    )
    failures_order_1 = [
        TraceFailureSlice(
            slice_id="slice_b",
            error_family="schema_error",
            diagnostic_note="Validate JSON keys before emitting tool payloads.",
        ),
        TraceFailureSlice(
            slice_id="slice_a",
            error_family="terminal_crash",
            diagnostic_note="Check exit status and avoid unguarded shell pipes.",
        ),
    ]
    failures_order_2 = list(reversed(failures_order_1))

    proposal_1 = reflect_and_propose(parent, failures_order_1)
    proposal_2 = reflect_and_propose(parent, failures_order_2)

    assert proposal_1.candidate_id == proposal_2.candidate_id
    assert proposal_1.parent_id == "prompt_v1"
    assert proposal_1.instruction_text == proposal_2.instruction_text
    assert proposal_1.instruction_sha256 == proposal_2.instruction_sha256
    assert proposal_1.instruction_sha256 == hashlib.sha256(
        proposal_1.instruction_text.encode("utf-8")
    ).hexdigest()
    assert "[GEPA_REFLECTION_RULES]" in proposal_1.instruction_text
    assert "schema_error" in proposal_1.instruction_text
    assert "terminal_crash" in proposal_1.instruction_text
    assert "Validate JSON keys before emitting tool payloads." in proposal_1.instruction_text

    # Verify rule count and note length bounds.
    many_failures = [
        TraceFailureSlice(
            slice_id=f"slice_{i:02d}",
            error_family="ux_friction",
            diagnostic_note="x" * (MAX_DIAGNOSTIC_NOTE_CHARS + 100),
        )
        for i in range(MAX_REFLECTION_RULES + 5)
    ]
    bounded = reflect_and_propose(parent, many_failures)
    rule_lines = [
        line for line in bounded.instruction_text.splitlines() if line.startswith("- [")
    ]
    assert len(rule_lines) == MAX_REFLECTION_RULES
    assert all(line.endswith("...") for line in rule_lines)


def test_rejects_pareto_dominated_candidate_even_when_adr253_gate_passes() -> None:
    parent = _make_candidate("prompt_base", {"slice_a": 0.90, "slice_b": 0.90})
    pool = [parent]
    failures = [
        TraceFailureSlice(
            slice_id="slice_a",
            error_family="schema_error",
            diagnostic_note="Always include required schema fields.",
        )
    ]
    trial_outcomes = [[True, True, True, True, True] for _ in range(10)]
    pyramid_inputs = _calibrated_pyramid_inputs()

    result = evolve_and_gate_candidate(
        parent=parent,
        pool=pool,
        failure_slices=failures,
        candidate_slice_scores={"slice_a": 0.90, "slice_b": 0.85},
        trial_outcomes=trial_outcomes,
        k=5,
        regressions=0,
        **pyramid_inputs,  # type: ignore[arg-type]
    )

    assert result["on_pareto_frontier"] is False
    assert result["promotion_gate"]["promotion_allowed"] is True
    assert result["admitted"] is False
    assert "pareto_dominated" in result["blocking_reasons"]
    assert result["evidence_class"] == "repository_local_only"
    assert result["external_m5_acceptance"] == "not_established"
    assert result["hosted_release_authorized"] is False


def test_rejects_non_dominated_candidate_failing_pass_power_k() -> None:
    parent = _make_candidate("prompt_base", {"slice_a": 0.80, "slice_b": 0.80})
    pool = [parent]
    failures = [
        TraceFailureSlice(
            slice_id="slice_a",
            error_family="terminal_crash",
            diagnostic_note="Avoid unhandled non-zero return codes.",
        )
    ]
    # High pass@5 (1.0) but low pass^5 (0.20 < 0.80).
    trial_outcomes = [
        [True, True, True, True, True],
        [True, True, True, True, True],
        [True, True, True, True, False],
        [True, True, False, True, True],
        [True, False, True, True, True],
        [False, True, True, True, True],
        [True, True, False, True, False],
        [True, False, True, False, True],
        [False, True, True, False, True],
        [True, False, False, True, True],
    ]
    pyramid_inputs = _calibrated_pyramid_inputs()

    result = evolve_and_gate_candidate(
        parent=parent,
        pool=pool,
        failure_slices=failures,
        candidate_slice_scores={"slice_a": 0.92, "slice_b": 0.82},
        trial_outcomes=trial_outcomes,
        k=5,
        regressions=0,
        **pyramid_inputs,  # type: ignore[arg-type]
    )

    assert result["on_pareto_frontier"] is True
    assert result["promotion_gate"]["promotion_allowed"] is False
    assert result["admitted"] is False
    assert result["blocking_reasons"] == ["pass_power_k_below_threshold"]
    assert result["evidence_class"] == "repository_local_only"
    assert result["external_m5_acceptance"] == "not_established"
    assert result["hosted_release_authorized"] is False


def test_rejects_non_dominated_candidate_with_rubber_stamp_judge() -> None:
    parent = _make_candidate("prompt_base", {"slice_a": 0.80, "slice_b": 0.80})
    pool = [parent]
    failures = [
        TraceFailureSlice(
            slice_id="slice_b",
            error_family="ux_friction",
            diagnostic_note="Summarize errors with actionable next steps.",
        )
    ]
    trial_outcomes = [[True, True, True] for _ in range(10)]
    judge_labels = [
        "terminal_crash",
        "ux_friction",
        "clean",
        "clean",
        "clean",
        "clean",
        "clean",
        "clean",
        "clean",
        "clean",
    ]
    actual_defects = [True, True, False, False, False, False, False, False, False, False]
    tier1_flags = [True, False, False, False, False, False, False, False, False, False]
    rubber_stamp_predictions = ["clean"] * len(judge_labels)

    result = evolve_and_gate_candidate(
        parent=parent,
        pool=pool,
        failure_slices=failures,
        candidate_slice_scores={"slice_a": 0.88, "slice_b": 0.91},
        trial_outcomes=trial_outcomes,
        k=3,
        tier1_flags=tier1_flags,
        judge_predictions=rubber_stamp_predictions,
        judge_labels=judge_labels,
        error_families=ERROR_FAMILIES,
        human_reviewed_indices=[1],
        actual_defects=actual_defects,
        regressions=0,
    )

    assert result["on_pareto_frontier"] is True
    assert result["promotion_gate"]["judge_calibrated"] is False
    assert result["promotion_gate"]["promotion_allowed"] is False
    assert result["admitted"] is False
    assert result["blocking_reasons"] == ["judge_uncalibrated"]
    assert result["evidence_class"] == "repository_local_only"
    assert result["external_m5_acceptance"] == "not_established"
    assert result["hosted_release_authorized"] is False


def test_rejects_non_dominated_candidate_with_regressions() -> None:
    parent = _make_candidate("prompt_base", {"slice_a": 0.80, "slice_b": 0.80})
    pool = [parent]
    failures = [
        TraceFailureSlice(
            slice_id="slice_a",
            error_family="schema_error",
            diagnostic_note="Enforce strict output schema.",
        )
    ]
    trial_outcomes = [[True, True, True] for _ in range(10)]
    pyramid_inputs = _calibrated_pyramid_inputs()

    result = evolve_and_gate_candidate(
        parent=parent,
        pool=pool,
        failure_slices=failures,
        candidate_slice_scores={"slice_a": 0.93, "slice_b": 0.85},
        trial_outcomes=trial_outcomes,
        k=3,
        regressions=1,
        **pyramid_inputs,  # type: ignore[arg-type]
    )

    assert result["on_pareto_frontier"] is True
    assert result["promotion_gate"]["promotion_allowed"] is False
    assert result["admitted"] is False
    assert result["blocking_reasons"] == ["regressions_detected"]
    assert result["evidence_class"] == "repository_local_only"
    assert result["external_m5_acceptance"] == "not_established"
    assert result["hosted_release_authorized"] is False


def test_admits_non_dominated_candidate_passing_all_adr253_gates_with_honesty_labels() -> None:
    parent = _make_candidate("prompt_base", {"slice_a": 0.78, "slice_b": 0.85})
    specialist = _make_candidate("prompt_spec_b", {"slice_a": 0.70, "slice_b": 0.94})
    pool = [parent, specialist]
    failures = [
        TraceFailureSlice(
            slice_id="slice_a",
            error_family="schema_error",
            diagnostic_note="Validate output fields against schema before returning.",
        )
    ]
    # 9 of 10 tasks pass all 5 consecutive trials (pass^5 = 0.90 >= 0.80).
    trial_outcomes = [[True, True, True, True, True] for _ in range(9)] + [
        [True, True, True, True, False]
    ]
    pyramid_inputs = _calibrated_pyramid_inputs()

    result = evolve_and_gate_candidate(
        parent=parent,
        pool=pool,
        failure_slices=failures,
        candidate_slice_scores={"slice_a": 0.92, "slice_b": 0.87},
        trial_outcomes=trial_outcomes,
        k=5,
        regressions=0,
        **pyramid_inputs,  # type: ignore[arg-type]
    )

    assert result["parent_id"] == "prompt_base"
    assert result["on_pareto_frontier"] is True
    assert result["candidate_id"] in result["pareto_frontier_ids"]
    assert "prompt_spec_b" in result["pareto_frontier_ids"]
    assert "prompt_base" not in result["pareto_frontier_ids"]
    assert result["promotion_gate"]["promotion_allowed"] is True
    assert result["blocking_reasons"] == []
    assert result["admitted"] is True
    assert result["evidence_class"] == "repository_local_only"
    assert result["external_m5_acceptance"] == "not_established"
    assert result["hosted_release_authorized"] is False


def test_rejects_invalid_inputs_fail_closed() -> None:
    with pytest.raises(ValueError):
        TraceFailureSlice(slice_id="", error_family="schema_error", diagnostic_note="note")
    with pytest.raises(ValueError):
        PromptCandidate(
            candidate_id="cand_bad",
            parent_id=None,
            instruction_text="valid",
            slice_scores={"slice_a": float("nan")},
            instruction_sha256="abc",
        )
    parent = _make_candidate("prompt_base", {"slice_a": 0.8})
    with pytest.raises(ValueError):
        reflect_and_propose(parent, [])
