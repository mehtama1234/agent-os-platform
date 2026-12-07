# ADR-079: Bind Closed-Loop runs to exact purpose grants

## Status

Accepted; repository implementation complete, hosted routes remain held pending lifecycle evidence

## Context

The Closed-Loop API accepts a source-family ID and the orchestrator checks that
the family is registered and not withdrawn. That binds the cycle to a
tenant-level owner claim, but does not authorize the exact cycle input for
evaluation and retention. The stored payload contains cycle results and
identifiers, while the route can execute a VaultOps refund workflow before it
persists the cycle. Family withdrawal and product-artifact retention do not
replace exact-purpose consent for that operation.

## Decision

- Bind the exact VaultOps support and billing export references and digests to
  two source entries in the registered family, alongside its VaultOps cohort
  record. Require active `evaluation` and `retention` grants for each source,
  and bind their grant IDs to the canonical per-run request digest and durable
  execution intent.
- The family registry represents this as one base member per product plus two
  additional VaultOps source members, as specified by ADR-109.
- Commit the intent before provider dispatch. Revalidate the source family and
  grants before persisting a result; if authority changes after dispatch, keep
  the outcome under operator review and prohibit replay.
- Revalidate family membership and grants on cycle reads. Grant or family
  withdrawal purges completed cycles to immutable digest tombstones and moves
  in-flight intents to review. Retention and PostgreSQL restore quarantine
  apply the same lineage and expiry checks; unresolved restore candidates keep
  application access closed. Malformed persisted grant expiries fail closed as
  unavailable lineage instead of raising during cycle revalidation.
- Keep synthetic local operation separate from hosted authorization. The
  hosted hold remains until external owner authority, database/restore,
  operator-recovery, and partner evidence are reviewed.

## Consequences

- Source-family registration remains provenance metadata and cannot stand in
  for exact evaluation or retention consent.
- The repository implements the request-time and lifecycle authorization
  boundary, but this does not qualify hosted provider behavior, partner
  authority, or live write permission.
- Hosted Closed-Loop routes remain held pending external and operational
  evidence; the software implementation alone cannot release them.
