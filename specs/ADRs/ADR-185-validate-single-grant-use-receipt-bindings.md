# ADR-185: Validate single-grant use receipt bindings

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-069, ADR-072, ADR-117, ADR-184

## Context

The bundle authorization path validated the grant IDs, operation, and snapshot
digest before recording use receipts. The single-grant path relied on its
callers for those input shapes, leaving the ledger boundary less strict than
the multi-grant path.

## Decision

Before opening a database transaction, single-grant use recording now rejects
malformed grant IDs, unsupported purpose labels, empty or oversized source and
operation identifiers, and non-lowercase-hex source or snapshot digests. It
continues to validate the exact active grant and source-family state in the
transaction before inserting a minimized receipt. When family binding is
supplied, the product identifier must be a supported scalar value before set
membership is checked.

## Consequences

Malformed receipt bindings fail closed without touching persistence. This
validates structure only; it does not authenticate the external agreement or
prove that a caller's snapshot digest represents provider data truthfully.
