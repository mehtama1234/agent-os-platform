# ADR-068: Quarantine withdrawn-family CiteDesk evidence on restore

## Status

Accepted

## Context

The controlled PostgreSQL restore quarantine already invalidates withdrawn-family
trajectory manifests, grouped splits, integrity receipts, and dependent training
artifacts. A backup taken before a family withdrawal could still restore
CiteDesk's encrypted evidence ciphertext, despite the withdrawal record being
present in the same restored database.

## Decision

During restore quarantine, enumerate CiteDesk evidence bound to a withdrawn
tenant/source-family pair. Dry-run reports candidate counts and a digest of
candidate IDs. Apply compare-and-updates each row using tenant, evidence ID,
source-family ID, and receipt digest; it nulls ciphertext and records
`source_family_withdrawn`. Apply verifies no candidate ciphertext remains. A row
whose existing purge marker conflicts with remaining ciphertext is unresolved
lineage and blocks access release.

## Consequences

- Restore of an older snapshot cannot revive local CiteDesk evidence payloads
  for a source family whose withdrawal is present in the restored database.
- Recovery reports contain counts and digests, not evidence identifiers.
- Provider copies, logs, exports, and other product stores remain separate
  deletion and reconciliation gates; this does not establish hosted restore
  evidence.
