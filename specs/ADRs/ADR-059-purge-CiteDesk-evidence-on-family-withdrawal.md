# ADR-059: Purge CiteDesk evidence on source-family withdrawal

- **Status:** Accepted
- **Date:** 2026-12-05
- **Related:** ADR-022, ADR-050, ADR-058

## Context

CiteDesk source snapshots are encrypted and bound to evaluation and retention
grants. Withdrawing a registered source family invalidated trajectory receipt
verification, but did not erase the encrypted CiteDesk payload or prevent a new
payload from being stored under the withdrawn family ID while its purpose
grants remained active.

## Decision

Serialize CiteDesk writes against the tenant-scoped source-family registration
row. A write under a registered family checks the withdrawal ledger while
holding that row lock; if a withdrawal has committed, the write is rejected.
After the withdrawal transaction commits, the API purges all stored CiteDesk
payloads linked to that family, preserving immutable receipt metadata as
`source_family_withdrawn` tombstones, and reports the purged payload count. If a
write commits first, the subsequent withdrawal purge includes it.

Unregistered family labels retain the existing local synthetic workflow. This
software control does not prove external provider or backup deletion and does
not enable evaluation or training eligibility.

## Consequences

- Registered-family CiteDesk payloads are removed on family withdrawal, and
  retries cannot recreate them under the withdrawn family ID.
- Tenant, source digest, and grant lineage remain in the minimized tombstone.
- Other product artifact stores still require their own family-withdrawal
  purge and restore-reconciliation coverage.

## Verification

Synthetic unit coverage registers a family, stores encrypted CiteDesk evidence,
withdraws the family, purges the payload, checks retained tombstone metadata,
and rejects a subsequent write.
