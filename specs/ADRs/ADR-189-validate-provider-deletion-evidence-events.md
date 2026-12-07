# ADR-189: Validate provider deletion evidence events

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-038, ADR-039, ADR-180

## Context

The provider-deletion evidence API validated its request with Pydantic, but the
append-only store methods could also be called directly. Malformed IDs, labels,
or truthy non-boolean review decisions could otherwise reach the ledger or
raise during a set-membership check.

## Decision

The storage boundary now validates tenant, event, submission, and operator
identities; bounded provider and reason codes; target type and outcome; and an
exact boolean review decision before querying or writing. Tenant IDs must be
nonblank, and TITO source-family IDs use the same 256-character limit as the
API model. Existing current-worklist and distinct-reviewer checks remain in
force.

## Consequences

Malformed operator evidence events fail with a controlled validation error
before persistence. The ledger still records owner-submitted digests and a
second operator's review; it does not establish that a provider deleted data.
