# ADR-068: Quarantine withdrawn-family product artifacts on restore

## Status

Accepted

## Context

The controlled PostgreSQL restore quarantine already invalidates withdrawn-family
trajectory manifests, grouped splits, integrity receipts, and dependent training
artifacts. A backup taken before a family withdrawal could still restore
CiteDesk's encrypted evidence ciphertext or ForgeProof's proof bundle, despite
the withdrawal record being present in the same restored database.

## Decision

During restore quarantine, enumerate CiteDesk evidence and ForgeProof bundles
bound to withdrawn tenant/source-family pairs. Dry-run reports candidate counts
and digests of candidate IDs. Apply compare-and-updates CiteDesk rows using
tenant, evidence ID, source-family ID, and receipt digest; it nulls ciphertext
and records `source_family_withdrawn`. Apply deletes ForgeProof bundles only when
tenant, bundle ID, proof digest, and payload source-family binding still match;
the database trigger creates the immutable family-withdrawal tombstone. Apply
verifies CiteDesk ciphertext is absent and exact ForgeProof tombstones exist. A
CiteDesk purge marker conflicting with remaining ciphertext is unresolved
lineage and blocks access release.

## Consequences

- Restore of an older snapshot cannot revive local CiteDesk or ForgeProof
  payloads for a source family whose withdrawal is present in the restored
  database.
- Recovery reports contain counts and digests, not evidence identifiers.
- Source and restored tenant fingerprints exclude the exact CiteDesk evidence
  rows scrubbed and ForgeProof bundle/tombstone rows transformed by quarantine.
- Provider copies, logs, exports, and other product stores remain separate
  deletion and reconciliation gates; this does not establish hosted restore
  evidence.
