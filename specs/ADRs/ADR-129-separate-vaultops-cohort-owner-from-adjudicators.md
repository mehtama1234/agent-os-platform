# ADR-129: Separate VaultOps cohort owner from adjudicators

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-076, ADR-123, ADR-128

## Context

VaultOps already required a distinct coordinator and source-coverage owner, and
finance adjudicators were distinct from enrollment, sealing, and routing
reviewers. It did not prevent the source-coverage owner from also entering
routing judgments or independent finance outcomes for that cohort. Hosted
finance adjudication also relied on the study being sealed without rechecking
that its snapshot-bound source-coverage attestation remained valid.

## Decision

Reject routing judgments by the attested source-coverage owner. Reject a
source-coverage attestation when that identity already appears in the cohort's
routing history. For finance evidence and outcomes, require a valid
snapshot-bound source-coverage attestation in hosted environments and reject
the coverage owner as finance adjudicator. Invalid stored attestations fail
closed for these adjudication operations.

## Consequences

The cohort selection/source-coverage attestation role is separated from routing
and finance adjudication at the application boundary. These identity checks do
not prove distinct legal persons, organizational independence, blinding, or
freedom from conflicts; the M5 evidence packet still needs independent review.
