# ADR-091: Retain VaultOps routing history with an owner-approved horizon

## Status

Accepted for local implementation; hosted operation remains gated.

## Context

VaultOps routing state contains operator event chronology and request IDs used
to make change requests idempotent and prevent reuse. Retaining all chronology
indefinitely conflicts with tenant data-minimization requirements. Deleting old
events without a durable reuse marker would allow an old request ID to be
submitted again after the history row disappeared.

## Decision

- Add a separate `--vaultops-routing-history-retention-days TENANT=DAYS`
  owner setting. It is opt-in, tenant-specific, and supports 1 through 36500
  days. The command remains dry-run by default.
- Apply removes only events whose timezone-aware `at` timestamp is older than
  the configured cutoff. It retains only SHA-256 hashes of their request IDs in
  routing state, so a later request with the same ID is rejected.
- The active routing stack is never changed by this purge. Malformed state,
  timestamps, or request IDs are retained and reported for review; any malformed
  event prevents apply for that tenant's history state.
- Reports expose counts and a digest of candidate hashes, never raw IDs.
- The account owner must approve and evidence the horizon. Hosted routes remain
  fail-closed until the existing production evidence gates are met.

## Consequences

- Chronology and associated event details older than the owner-approved horizon
  are intentionally unavailable in application state after purge.
- Hash-only tombstones preserve request-ID no-reuse behavior without retaining
  the original IDs or event payloads.
- The tombstone set grows with the number of distinct purged request IDs. Full
  tenant offboarding remains responsible for removing it.
- This local control does not prove deletion from backups, logs, exports, or
  other external copies and does not satisfy any hosted or partner evidence
  gate by itself.
