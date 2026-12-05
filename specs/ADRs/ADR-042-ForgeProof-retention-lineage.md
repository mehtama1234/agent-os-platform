# ADR-042: Preserve ForgeProof source lineage in retention tombstones

## Status

Accepted for implementation in the M3 evidence-lineage phase.

## Context

ForgeProof bundles are deleted after their tenant-approved retention deadline,
and an immutable tombstone preserves the proof digest and bundle ID. The tombstone
omitted the bundle's source family, so the trajectory verifier could not
distinguish an expired matching record from a reference to an unrelated family.

## Decision

Add nullable `source_family_id` to tenant-scoped ForgeProof bundle tombstones.
The retention delete trigger copies it from the immutable bundle payload when
creating each new tombstone. The verifier recognizes a retention-expired record
only when bundle ID, proof digest, source family, and supported proof version
match the trajectory reference. A digest/family/version mismatch is a mismatch;
an older tombstone without source-family lineage remains unavailable.

## Consequences

New retention purges preserve enough minimized metadata to explain why a
cross-product reference is no longer live without retaining the proof payload.
Legacy tombstones are not backfilled because their deleted payloads cannot be
reconstructed safely. Evaluation and training remain fail-closed. The change
does not prove external-copy deletion.

## Verification

Unit tests verify expired classification for an exact tombstone and mismatch for
a different source family. SQLite retention and PostgreSQL persistence tests
verify the trigger records source family alongside the proof digest. Migration
tests exercise the schema upgrade, and tenant RLS remains enforced.
