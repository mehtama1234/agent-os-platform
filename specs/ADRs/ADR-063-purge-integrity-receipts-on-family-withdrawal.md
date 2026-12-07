# ADR-063: Purge trajectory integrity receipts on source-family withdrawal

## Status

Accepted

## Context

The four-product integrity index persists a minimized verifier receipt containing
the source-family identifier, product record references, and verification results.
Reads re-run verification and mark a receipt noncurrent after source-family
withdrawal, but retaining the stored receipt leaves derived lineage after the
owner has withdrawn the family.

## Decision

Source-family withdrawal purges every integrity receipt whose immutable payload
names that family. The existing deletion trigger writes the receipt ID and digest
to the minimal immutable tombstone table. The database guard allows an unexpired
receipt deletion only when its source family has a committed withdrawal; ordinary
deletion still requires retention expiry. Tenant RLS remains enforced. The API
reports the number of receipts actually deleted, and the purge verifies tombstones
for rows it deleted.

The purge is idempotent and does not establish authority over backups, exports,
or any external copy. Those remain separate owner-operated evidence gates.

## Consequences

- Receipt reads return unavailable after family withdrawal because the payload is
  deleted; its digest-only tombstone remains for audit and ID non-reuse evidence.
- Normal retention expiry remains the only deletion path for active families.
- Family withdrawal now fans out to the persisted integrity index as well as the
  four product evidence stores.
- Hosted purpose gates remain fail-closed; this change does not verify external
  source authority or grant evaluation eligibility.
