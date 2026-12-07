# ADR-250: Adopt pass^k consecutive-run reliability and a 3-tier evaluation pyramid

- Status: Accepted
- Date: 2026-12-07

## Context

Plane 2 verification already audits multi-family error detectors with
terminal-exclusion Macro-MCC (`packages/plane2_verification/macro_mcc.py`), but
task-level evaluation still lacked a standard distinction between capability
bounds (`pass@k`) and consecutive-run production reliability (`pass^k`).
Reporting only `pass@k` hides severe instability: an agent with a 70%
per-trial success rate achieves `pass@5 ≈ 0.9976` yet succeeds five times in a
row only `pass^5 ≈ 0.1681` of the time.

At the same time, relying on 100% human review does not scale to large
evaluation batches, while uncalibrated LLM-as-Judge pipelines can silently
rubber-stamp every rollout and still appear accurate on imbalanced datasets.

## Decision

Add `packages/plane2_verification/reliability.py` to standardize consecutive-run
reliability math and a 3-tier evaluation pyramid inside Plane 2:

1. **Capability vs. consecutive-run reliability:** Provide validated
   `compute_pass_at_k` (`1 - (1 - p)^k`), `compute_pass_power_k` (`p^k`), and
   `evaluate_trial_matrix` reporting empirical `pass_at_k`, empirical
   `pass_power_k`, `mean_per_trial_rate`, and `reliability_gap = pass_at_k -
   pass_power_k`. Invalid probabilities (`NaN`, `inf`, out of `[0, 1]`) and
   non-positive `k` fail closed with `ValueError`.
2. **3-Tier Evaluation Pyramid (`evaluate_three_tier_pyramid`):**
   - **Tier 1 (Deterministic assertions):** Fast, objective code checks run on
     every case.
   - **Tier 2 (Macro-MCC-gated LLM-as-Judge):** Judge predictions are audited
     with `score_macro_mcc`. Promotion is blocked (`judge_calibrated=False`,
     `promotion_allowed=False`) whenever `macro_mcc < min_judge_mcc` or the
     judge emits constant/rubber-stamp predictions, and uncalibrated judge
     outputs are excluded from trusted defect recall.
   - **Tier 3 (Targeted human UX review):** Triggered only on escalated or
     borderline indices, reporting combined defect recall and review-cost
     savings relative to 100% human review.
3. **ADR-238 honesty boundary parity:** Every report emitted by
   `reliability.py` pins `"evidence_class": "repository_local_only"` and
   `"external_m5_acceptance": "not_established"` so local or synthetic
   reliability metrics cannot be misread as partner field acceptance.

## Consequences

Plane 2 verification exposes the reliability gap between best-of-`k` capability
and consecutive-run stability, blocks rubber-stamp judges before promotion, and
quantifies human-review cost savings from tiered escalation. Unit tests in
`tests/unit/test_reliability_pyramid.py` pin the exact math, invalid-input
rejection, Macro-MCC calibration gate, and ADR-238 evidence boundary. These
metrics remain repository-local verification signals and do not establish
hosted qualification or external M5 acceptance.
