# ADR-046: Retry Dependent Split Retention from Trajectory Tombstones

**Status:** Accepted (repository implementation)

## Context

Trajectory retention scrubs manifests and their dependent grouped splits in
separate compare-and-swap transactions. If an attempt commits a manifest
tombstone but stops before scrubbing the split, the prior candidate selection
ignored the already-purged manifest on retry. The split could therefore remain
indefinitely.

## Decision

Keep using the preserved tenant/trajectory IDs on manifest tombstone rows as
retry work markers. Each retention run includes those IDs when scanning for
active split memberships, so a subsequent run can tombstone dependent splits
even when the manifest payload is already gone. Existing split compare-and-swap
and no-reuse behavior remain in place. The purge report exposes the split
candidate and completion counts in dry-run/apply modes.

This repairs retry discovery after a partial application. It does not claim
cross-store atomicity or external-copy deletion; hosted partner routes remain
held pending the full lifecycle and authority gates.

## Verification

Synthetic SQLite integration coverage seeds the partial-purge state (manifest
tombstone plus active dependent split), verifies dry-run is read-only, then
verifies apply scrubs the split and a later read hides it. Existing PostgreSQL
tenant-persistence CI also runs trajectory retention tests.
