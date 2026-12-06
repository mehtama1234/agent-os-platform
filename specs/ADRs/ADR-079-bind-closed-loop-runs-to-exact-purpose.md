# ADR-079: Bind Closed-Loop runs to exact purpose grants

## Status

Accepted; implementation pending, hosted route remains held

## Context

The Closed-Loop API accepts a source-family ID and the orchestrator checks that
the family is registered and not withdrawn. That binds the cycle to a
tenant-level owner claim, but does not authorize the exact cycle input for
evaluation and retention. The stored payload contains cycle results and
identifiers, while the route can execute a VaultOps refund workflow before it
persists the cycle. Family withdrawal and product-artifact retention do not
replace exact-purpose consent for that operation.

## Decision

- Keep `/v1/platform/closed-loop` under the hosted `503` hold until the
  workflow has request-level evaluation and retention grants bound to the
  exact source snapshots and those grants are durably recorded with the cycle.
- A future implementation must bind the exact VaultOps support and billing
  export references and digests from the registered source-family members.
  Require active `evaluation` and `retention` grants for every binding. Also
  derive a canonical digest for the exact per-run input and persist it with the
  execution intent; do not put customer content in a source reference.
- Bind the persisted cycle to the exact grant IDs, purpose, source references,
  and source digests. Revalidate the bindings on reads and serialize cycle
  creation against withdrawal.
- Because Closed-Loop may dispatch a refund before its result is persisted,
  authorization must be committed with a durable execution intent before any
  provider action. A withdrawal or expiry during execution must prevent
  unauthorized result persistence, preserve no-replay identity, and surface
  ambiguous provider outcomes for operator reconciliation.
- Include grant-bound cycles in grant withdrawal fanout, retention review,
  tenant offboarding, and restore quarantine. Purges must use compare-and-delete
  and immutable digest tombstones; unresolved lineage must block restored
  application access.
- Keep synthetic local operation separate from hosted authorization. No
  exact-grant implementation may relax the hosted hold until its route and
  lifecycle matrix is reviewed.

## Consequences

- Source-family registration remains provenance metadata and cannot stand in
  for exact evaluation or retention consent.
- The workflow has an additional repository-owned readiness gate: durable
  authorization must precede its potentially mutating refund step.
- Hosted Closed-Loop execution remains unavailable until the full route,
  revocation, retention, and restore evidence exists. This decision does not
  qualify a provider, partner authority, or live write permission.
