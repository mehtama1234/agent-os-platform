# ADR-067: Prevent caching provider deletion evidence

## Status

Accepted

## Context

Provider deletion submissions and review records contain tenant-scoped
checkpoint, worklist, and evidence digests, operator identities, and review
outcomes. These records are only owner/reviewer attestations and do not verify
external deletion, but they still should not persist in intermediary caches.

## Decision

Return `Cache-Control: no-store` on all provider deletion evidence route
responses, including report, lookup, review, and error responses. Declare the
header on all success responses in generated and checked-in OpenAPI contracts.

## Consequences

- Owner evidence intake and distinct reviewer history cannot be stored by
  compliant HTTP caches.
- Tests assert the response behavior and contract header declarations.
- An accepted review continues to mean `evidence_reviewed`; it does not change
  external deletion from `not_verified`.
