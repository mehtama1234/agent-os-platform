# ADR-130: Preserve VaultOps attester separation across re-attestation

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-128, ADR-129

## Context

A source-coverage owner could submit a replacement attestation while a study was
open. ADR-129 separated the current attester from reviewers, the coordinator,
and finance adjudication, but a former attester could regain those roles after a
replacement was recorded.

## Decision

Treat all recorded source-coverage attesters as cohort owners for separation
checks, not only the current attester. Historical records must have the expected
shape, bounded opaque identities, and valid lowercase digest strings; malformed
history fails closed. Re-attestation remains possible, but no prior attester can
later seal, review, or finance-adjudicate that cohort.

## Consequences

Role separation persists across attestation replacement. This is an application
identity control; it does not prove that configured identities map to different
people or organizations.
