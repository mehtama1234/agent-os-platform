# ADR-117: Fail closed on malformed purpose grant expiry

- **Status:** Accepted (repo-only ledger integrity control)
- **Date:** 2026-12-06
- **Related:** ADR-066, ADR-079, ADR-111

## Context

Purpose grant reads parse the persisted expiry before computing status. A null,
malformed, or timezone-naive expiry could raise while listing grants or
revalidating an exact-purpose operation. Such a database row is not active
authorization and must not turn a governed read into an unhandled server error.

## Decision

The purpose consent ledger classifies a grant with an invalid or timezone-naive
expiry as `invalid`, except that an existing immutable withdrawal remains the
reported state. `invalid` grants are never active and therefore cannot satisfy
any consumer's exact-purpose authorization check. The status is part of the
OpenAPI contract so owner tooling can distinguish malformed ledger state from
ordinary expiry.

## Consequences

- Malformed persisted expiry data fails closed across grant list, get, and
  consumers that require `status == active`; governed training-source
  revalidation also returns an explicit invalid-grant disposition.
- TITO retention reports dependent records with invalid grant state as
  lineage-review work, rather than silently omitting them or treating the grant
  as an ordinary expiry.
- Restore-time training quarantine tombstones local payloads with invalid grant
  lineage but preserves a review-required result and keeps runtime access closed.
- This reports repository ledger integrity only; it does not repair the stored
  row or establish an external grant.

## Acceptance

1. Missing, malformed, or timezone-naive expiry values produce `invalid` unless
   the grant is already withdrawn.
2. Invalid grants cannot authorize exact-purpose operations.
3. OpenAPI documents the additional grant status.
