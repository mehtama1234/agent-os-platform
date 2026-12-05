# ADR-065: Invalidate training artifacts on source-family withdrawal

## Status

Accepted

## Context

Training jobs retain source manifests, rollouts, holdouts, scores, and checkpoint
metadata derived from source runs. Family withdrawal purged direct product and
trajectory records, but did not yet cascade to jobs whose source IDs appeared in
the registered family or linked trajectory set.

## Decision

Before scrubbing trajectory manifests, the withdrawal route gathers registered
member record IDs and active trajectory IDs, then uses the existing revocation
path to tombstone every matching training job and dependent release artifact.
The scrub writes immutable training invalidation events, removes application-side
job payloads, and retains only digest-level bindings. The response reports the
number of jobs scrubbed. External checkpoint deletion remains `not_verified`.

The operation runs before manifest scrubbing so an interrupted fanout can be
retried from the still-present lineage. Job scrubbing is idempotent, and a retry
repeats the complete fanout after the family withdrawal record is committed.

## Consequences

- Source-family withdrawal invalidates derived local training and release state
  for both registered product records and linked trajectories.
- Existing provider deletion worklists identify external checkpoints; this ADR
  does not claim provider-side deletion.
- Hosted purpose routes remain fail-closed pending external evidence and review.
