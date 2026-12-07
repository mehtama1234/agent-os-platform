# ADR-137: Document VaultOps routing-score intervals

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-007, ADR-126, ADR-134

## Context

VaultOps routing precision and recall already include two-sided 95% Wilson
score intervals and a denominator-specific `n`. The API schema and M5 report
instructions did not explain the interval or distinguish it from calibration,
paired significance, or independent finance outcomes. Consumers could
over-interpret a small-cohort routing score.

## Decision

Document each rate as observed routing precision/recall with a two-sided 95%
Wilson score interval and its metric-specific denominator. Constrain all rate
endpoints to `[0, 1]` and `n` to a strict positive integer. State that the
interval quantifies sampling uncertainty in agreement with final operator
judgments only; it is not a probability calibration measure, paired test, or
finance outcome.

## Consequences

The API and report template communicate the existing uncertainty calculation
without expanding its claim. The estimate remains subject to the cohort's
operator-attested sampling and does not independently establish partner value.
