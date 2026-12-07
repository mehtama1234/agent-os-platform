# ADR-036: Export a Protected Provider Checkpoint Worklist

**Status:** Implemented as an owner aid; provider deletion remains unverified.

## Context

Training revocation now preserves immutable application invalidation evidence and
marks remote checkpoint deletion unverified. Operators still need a safe way to
identify which checkpoint references require provider-side review without
reopening scrubbed training payloads or copying source data into a spreadsheet.

## Decision

- Build a tenant-scoped worklist from `training_invalidations`, grouping by
  checkpoint ID and retaining only affected job IDs and bounded invalidation
  reason codes.
- Keep the provider unresolved for the owner to map. Do not infer provider
  account, deletion support, retention behavior, or deletion status from an
  opaque checkpoint ID.
- Export only to a new mode-0600 file outside the repository. Print counts and a
  digest, never checkpoint IDs, to stdout.
- Mark every item `not_verified` and the manifest `external_deletion_verified: false`.

## Consequences and limits

The worklist makes a provider-account cleanup review actionable without claiming
that cleanup occurred. The account owner/provider administrator must map each
checkpoint to its provider project, confirm retention/deletion behavior, perform
or schedule deletion, and retain a reviewable receipt or status. Provider
snapshots, backups, logs, and exports remain separate evidence obligations.
