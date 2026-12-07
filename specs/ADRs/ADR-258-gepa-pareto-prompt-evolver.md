# ADR-258: Trace-Guided GEPA Pareto Prompt Evolution Engine Gated by ADR-253

- Status: Accepted
- Date: 2026-12-07

## Context

Plane 3's self-improvement flywheel needs a deterministic, auditable way to
evolve system instructions from observed execution trace failures without
introducing silent regressions across task slices or bypassing production
reliability gates.

Single-scalar prompt optimization suffers from two failure modes:
1. **Slice regression masking:** Optimizing a mean score allows a prompt edit
   that fixes one slice to silently degrade another slice while appearing to
   improve overall.
2. **Unverified promotion:** Even a prompt that improves slice scores can still
   exhibit low consecutive-run reliability (`pass^k`), rely on an uncalibrated
   rubber-stamp Tier 2 LLM-as-Judge, introduce held-out regressions, or miss
   defects across the 3-tier evaluation pyramid (ADR-253).

## Decision

Add `packages/plane3_flywheel/gepa_evolver.py` implementing a trace-guided
GEPA (Genetic-Pareto) prompt evolution engine directly gated by ADR-253
(`evaluate_promotion_readiness`):

1. **Structured trace failure and candidate contracts:**
   - `TraceFailureSlice(slice_id, error_family, diagnostic_note)` captures
     validated per-slice failure diagnostics.
   - `PromptCandidate(candidate_id, parent_id, instruction_text, slice_scores, instruction_sha256)`
     pins prompt lineage, per-slice scores, and the SHA-256 content digest of
     `instruction_text`.
2. **Exact multi-objective Pareto frontier (`is_pareto_dominated`, `compute_pareto_frontier`):**
   - A candidate is strictly Pareto-dominated if another pool member achieves
     greater-than-or-equal scores on every task slice and a strictly higher
     score on at least one slice.
   - Complementary slice specialists are preserved on the frontier while
     strictly dominated candidates are filtered out.
3. **Deterministic reflective mutation (`reflect_and_propose`):**
   - Canonicalizes, deduplicates, and bounds observed `TraceFailureSlice`
     diagnostics (at most `MAX_REFLECTION_RULES = 8` rules and
     `MAX_DIAGNOSTIC_NOTE_CHARS = 240` characters per note).
   - Appends a structured `[GEPA_REFLECTION_RULES]` block to the parent
     instruction and derives a stable `instruction_sha256` and deterministic
     `candidate_id`.
4. **Fail-closed Pareto + ADR-253 admission (`evolve_and_gate_candidate`):**
   - Proposes the reflective mutation, evaluates Pareto non-dominance
     (`on_pareto_frontier`), and invokes `evaluate_promotion_readiness(...)`
     from `packages/plane3_flywheel/promotion_gate.py`.
   - Sets `admitted = on_pareto_frontier and gate["promotion_allowed"]`,
     recording `"pareto_dominated"` alongside any ADR-253 `blocking_reasons`.
5. **ADR-238 honesty boundary parity:** Every evolution report—admitted or
   rejected—unconditionally pins:
   - `"evidence_class": "repository_local_only"`
   - `"external_m5_acceptance": "not_established"`
   - `"hosted_release_authorized": False`

## Consequences

Plane 3 prompt evolution cannot admit strictly dominated edits, flaky prompts
with low `pass^k`, rubber-stamp-judged candidates, or prompts with held-out
regressions, while complementary multi-slice specialists are preserved on the
Pareto frontier. Unit tests in `tests/unit/test_gepa_evolver.py` verify Pareto
filtering, deterministic reflection and SHA-256 stability, every rejection
path, and the passing admission path. Admission establishes repository-local
flywheel readiness only; it does not authorize hosted release or establish
external M5 acceptance.
