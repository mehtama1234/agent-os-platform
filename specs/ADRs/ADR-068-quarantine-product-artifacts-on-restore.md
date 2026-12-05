# ADR-068: Quarantine withdrawn-family product artifacts on restore

## Status

Accepted

## Context

The controlled PostgreSQL restore quarantine already invalidates withdrawn-family
trajectory manifests, grouped splits, integrity receipts, and dependent training
artifacts. A backup taken before a family withdrawal could still restore
CiteDesk's encrypted evidence ciphertext, ForgeProof's proof bundle, or VaultOps
adjudication receipts and linked study records, despite the withdrawal record
being present in the same restored database.

## Decision

During restore quarantine, enumerate CiteDesk evidence, ForgeProof bundles, and
VaultOps studies/receipts bound to withdrawn tenant/source-family pairs. Dry-run
reports candidate counts and digests of candidate IDs. Apply compare-and-updates CiteDesk rows using
tenant, evidence ID, source-family ID, and receipt digest; it nulls ciphertext
and records `source_family_withdrawn`. Apply deletes ForgeProof bundles only when
tenant, bundle ID, proof digest, and payload source-family binding still match;
the database trigger creates the immutable family-withdrawal tombstone. Apply
verifies CiteDesk ciphertext is absent and exact ForgeProof tombstones exist. A
VaultOps study is compare-and-deleted at its observed journal revision; its
receipts are deleted only after immutable digest/source-family/version
tombstones are inserted and verified. A CiteDesk purge marker conflicting with
remaining ciphertext or a receipt whose source binding conflicts with its
withdrawn study is unresolved lineage and blocks access release. Source/restore
fingerprints exclude only the exact rows transformed by these operations.

At live withdrawal, a scrubbed trajectory manifest keeps a versioned tombstone
with its source-family reference. The integrity endpoint may use that reference
and the tenant-scoped family registry to report revoked product checks after
payload deletion; it never reconstructs the manifest, source payload, or purged
integrity receipt. Other deleted artifact payloads remain unavailable.

## Consequences

- Restore of an older snapshot cannot revive local CiteDesk, ForgeProof, or
  VaultOps derived artifacts for a source family whose withdrawal is present in
  the restored database.
- Recovery reports contain counts and digests, not evidence identifiers.
- Source and restored tenant fingerprints exclude the exact CiteDesk evidence
  rows scrubbed, ForgeProof bundle/tombstone rows transformed, and VaultOps
  study/receipt/tombstone rows transformed by quarantine.
- Provider copies, logs, exports, and other product stores remain separate
  deletion and reconciliation gates; this does not establish hosted restore
  evidence.
