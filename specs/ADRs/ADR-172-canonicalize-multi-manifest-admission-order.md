# ADR-172: Canonicalize multi-manifest admission order

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-118, ADR-171

## Context

One TITO job may admit several immutable source manifests in one transaction.
Admission locks each stored manifest and source-family registration before
processing its turns and grants. If two equivalent requests supplied the same
manifests in different orders, each transaction could hold one family's rows
while waiting for the other's, causing a lock cycle.

## Decision

After validating tenant scope and unique manifest IDs, admission sorts
manifests by `(source_family_id, manifest_id)` before digesting and acquiring
their locks. Each manifest's ordered turn sequence is preserved because turn
order is part of the training input. Exact grant rows remain locked in sorted
grant-ID order within each manifest, and the final authorization timestamp is
taken only after those grants are locked.

## Consequences

Equivalent source sets acquire manifest and family rows in the same order,
reducing deadlock risk without changing within-manifest training order. The
canonical manifest list is part of the admission binding digest. This does not
open hosted TITO or RL routes or establish provider qualification.
