# ADR-064: Purge trajectory manifests and splits on source-family withdrawal

## Status

Accepted

## Context

Source-family withdrawal already invalidates grouped split reads and blocks new
splits that reference a withdrawn family. The underlying manifest and split
payloads still retain product references, assignments, and lineage metadata.
Read-time invalidation alone leaves those derived records at rest.

## Decision

When a registered family is withdrawn, the API scrubs matching trajectory
manifests and every frozen split containing that family. The records retain their
tenant-scoped IDs and `purged_at` marker, replace the payload with `{}`, and
replace the original content digest with a stable tombstone digest. Existing
revocation audit records remain. Replays of the same IDs are rejected.

Malformed or legacy payloads without sufficient source-family lineage are not
guessed or erased. The withdrawal response reports minimized review counts and
candidate ID digests. New manifest and split writes lock registered family rows
and reject committed withdrawals, serializing writes against family withdrawal.

## Consequences

- Manifest and split reads return unavailable after withdrawal because the
  payload is removed rather than merely marked invalid.
- A split is purged as a whole if it contains the withdrawn family in either
  partition, preserving no assignments derived from the withdrawn cohort.
- The API returns per-store purge counts and lineage-review summaries without
  exposing record IDs.
- Application tombstones do not prove deletion from backups, exports, logs, or
  provider copies. Those M3 gates remain open.
