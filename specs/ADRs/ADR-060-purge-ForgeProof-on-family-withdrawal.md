# ADR-060: Purge ForgeProof bundles on source-family withdrawal

- **Status:** Accepted
- **Date:** 2026-12-05
- **Related:** ADR-014, ADR-032, ADR-050, ADR-059

## Context

ForgeProof bundles already carried the source-family ID and wrote immutable
retention tombstones when their payloads were deleted. Family withdrawal made
trajectory verification fail, but an active exact evaluation/retention grant
still allowed the ForgeProof payload to remain readable or be recreated.

## Decision

Allow bundle deletion when either the exact evaluation/retention grant is
withdrawn, retention has expired, or the tenant source-family registry has a
withdrawal for the bundle's family. The delete trigger writes a
`source_family_withdrawn` tombstone with the family ID and proof digest. The
source-family API purges all matching ForgeProof bundles after the registry
withdrawal commits and reports the purged count. Bundle creation locks the
registered family row on PostgreSQL and rechecks withdrawal before insert, so
it serializes with the withdrawal transaction. Local SQLite tests exercise the
same lifecycle.

## Consequences

- Source-family withdrawal removes linked ForgeProof bundles even when their
  individual purpose grants remain active.
- Integrity verification reports the retained proof digest as revoked with
  reason `forgeproof_source_family_withdrawn`.
- This local tombstone is not evidence of external sandbox, provider, backup,
  or export deletion; those gates remain open.

## Verification

Synthetic API coverage stores CiteDesk and ForgeProof evidence under one
registered family, withdraws it, verifies both purge counts, checks the
ForgeProof family tombstone, and confirms a new ForgeProof run is rejected.
