# ADR-169: Quarantine inconsistent ForgeProof rows during restore

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-160, ADR-162, ADR-168

## Context

The restore verifier checked ForgeProof family and grant lineage but did not
compare an active bundle's payload with its persisted row identity or recompute
its canonical proof digest. A corrupt bundle could remain on the restored
target, be hidden by the runtime read guard, and escape the protected restore
review report.

## Decision

For active family-linked ForgeProof rows, restore quarantine applies the same
row/payload, current task/test digest, status, diff-line, and proof-digest
integrity validator used by runtime reads. Any mismatch is included in the
ForgeProof lineage-review digest and keeps restore custody unresolved. A row
whose family is already withdrawn may still be purged by exact tenant, bundle,
proof digest, source-family ID, and payload compare-and-delete; the database
trigger records the family-withdrawal tombstone.

Restore rows without sufficient identity columns remain review-required while
active. Missing data in old fixtures is not treated as a clean restore result.

## Consequences

An active restored ForgeProof bundle cannot pass custody merely because runtime
reads hide it. Review candidates remain digest-only in the protected report;
no source text or agreement content is added to repository evidence.
