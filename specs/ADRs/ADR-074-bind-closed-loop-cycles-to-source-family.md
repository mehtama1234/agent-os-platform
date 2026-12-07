# ADR-074: Bind Closed-Loop cycles to source families

## Status

Accepted

## Context

Closed-Loop cycles persist transaction identifiers, policy decisions, and
cross-product outcomes. Tenant scoping and a time-based retention tombstone
existed, but cycles had no source-family identity. A later source withdrawal
could therefore purge CiteDesk, VaultOps, trajectory, and ScottyStudio records
while leaving a derived Closed-Loop cycle readable after hosted access resumed.

## Decision

- Store an optional opaque `source_family_id` on new cycles and in their
  minimized cycle payload. Existing local synthetic callers remain compatible;
  records without the field are not assigned an inferred family.
- When a caller supplies a family ID, reject unregistered or withdrawn families
  before executing the workflow.
- Serialize cycle persistence and source-family withdrawal on the registered
  family row. Recheck that the family is active in the cycle's persistence
  transaction so a withdrawal race cannot leave a newly persisted cycle.
- During owner source-family withdrawal, compare the cycle column and payload
  binding, insert the existing immutable product-artifact tombstone, and delete
  the payload in one transaction. A withdrawal-specific delete guard allows
  this without rewriting the tenant's retention deadline. Return only counts
  and hashes. Unbound or inconsistent cycles become minimized lineage-review
  candidates.
- During PostgreSQL restore quarantine, purge matching withdrawn-family cycles
  before runtime release. Reject release when unbound or inconsistent Closed-Loop
  lineage needs owner review. Preserve cycle IDs in the product tombstone to
  prevent reuse.
- Cycle reads recheck that the stored family ID matches the row, the family is
  still registered and active, the exact VaultOps source snapshots still match
  its registered members, and every bound purpose grant remains active. This
  keeps a failed or incomplete withdrawal cleanup from making stale cycle data
  readable through the local API path.
- Keep the hosted Closed-Loop route family held. This software binding does not
  establish external source authority, purpose consent, approved retention, or
  deletion of backups and provider copies.

## Consequences

- New cycles can be revoked and tombstoned by source family; prior unbound cycles
  cannot be safely attributed and remain an explicit owner-review gate.
- The existing product-artifact tombstone table and trigger enforce atomic
  deletion and no ID reuse across SQLite and PostgreSQL.
- This closes repository lineage fanout only. It does not qualify hosted
  operations or authorize live partner data.
