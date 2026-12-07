# ADR-152: Reconcile capture-grant bindings in owner purge

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-140, ADR-147, ADR-151

## Context

The owner TITO manifest sweep checked capture grant status and expiry but did not compare active capture grants with each live turn's persisted purpose/source binding. Malformed JSON binding values could also reach set comparisons before type validation, raising an unhandled exception instead of becoming review work.

## Decision

For every live referenced capture turn, validate its exact payload digest, identity, TITO schema, purpose-grant binding shape, purpose set, unique grant identities, shared source binding, and source-family binding. Compare every available capture grant to its ledger purpose/source/digest. Inconsistent live lineage is review-required and preserved. Missing turn rows are also review-required; already-tombstoned turns are an expected retention state. The preparation and manifest-registration validators check binding value types before set operations so malformed values fail closed.

## Consequences

Owner retention verifies capture grants against the source evidence while it remains available and reports unresolved identity loss instead of silently declaring the manifest clean. The independent atomic admission transaction continues to repeat all authorization checks before training use.
