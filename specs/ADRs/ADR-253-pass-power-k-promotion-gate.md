# ADR-253: Enforce pass^k and 3-tier evaluation pyramid promotion gate in Plane 3

- Status: Accepted
- Date: 2026-12-07

## Context

ADR-250 introduced `packages/plane2_verification/reliability.py` to separate
best-of-`k` capability bounds (`pass@k`) from consecutive-run production
reliability (`pass^k`) and to audit Tier 2 LLM-as-Judge pipelines via
terminal-exclusion Macro-MCC inside a 3-tier evaluation pyramid.

However, Plane 3 flywheel promotion decisions still lacked a single fail-closed
promotion gate combining all four production-readiness invariants: consecutive-run
reliability (`pass^k`), Tier 2 judge calibration, zero held-out regressions, and
combined trusted defect recall. Without this gate, a candidate with high
`pass@k` (`>= 0.99`) but low consecutive-run `pass^k`, or a candidate graded by
a rubber-stamp judge with high raw accuracy on imbalanced data, could appear
ready for promotion.

## Decision

Add `packages/plane3_flywheel/promotion_gate.py` implementing a fail-closed
Plane 3 promotion gate built directly on Plane 2 verification primitives:

1. **Explicit threshold contract (`PromotionThresholds`):** Define a validated,
   immutable threshold dataclass defaulting to `min_pass_power_k = 0.80`,
   `min_judge_mcc = 0.60`, `max_regressions = 0`, and `min_defect_recall = 0.85`.
   Invalid ranges, non-finite numbers, or boolean-typed numeric arguments fail
   closed with `ValueError`.
2. **Four-gate promotion readiness (`evaluate_promotion_readiness`):** Delegate
   trial-matrix scoring to `evaluate_trial_matrix` and tiered defect auditing to
   `evaluate_three_tier_pyramid`, collecting explicit `blocking_reasons` for
   every violated invariant:
   - `"pass_power_k_below_threshold"` when `pass_power_k < min_pass_power_k`
     (even when `pass_at_k >= 0.99`).
   - `"judge_uncalibrated"` when the Tier 2 judge emits constant/rubber-stamp
     predictions or scores `macro_mcc < min_judge_mcc`.
   - `"regressions_detected"` when `regressions > max_regressions`.
   - `"defect_recall_below_threshold"` when trusted defect recall across
     Tier 1, calibrated Tier 2, and escalated Tier 3 human review falls below
     `min_defect_recall`.
   Set `promotion_allowed = (len(blocking_reasons) == 0)`.
3. **ADR-238 honesty boundary parity:** Every promotion gate report—whether
   blocked or allowed—unconditionally pins:
   - `"evidence_class": "repository_local_only"`
   - `"external_m5_acceptance": "not_established"`
   - `"hosted_release_authorized": False`

## Consequences

Plane 3 candidates cannot pass promotion readiness on high `pass@k` alone, on
rubber-stamp LLM judge accuracy, on regressed held-out cases, or on insufficient
defect recall. Unit tests in `tests/unit/test_promotion_gate.py` verify each
blocking reason, invalid-input rejection, and the passing path. Passing this
gate establishes repository-local promotion readiness only; it does not
authorize hosted release or establish external M5 acceptance.
