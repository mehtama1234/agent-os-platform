# ADR-161: Quarantine withdrawn ScottyStudio runs on restore

- **Status:** Accepted
- **Date:** 2026-12-06
- **Decision owners:** Platform engineering

## Context

Source-family withdrawal normally tombstones and removes exact registered
ScottyStudio run-journal records. That fanout spans multiple cleanup steps.
Restore quarantine reconciled the other source-family product stores but did
not inspect ScottyStudio run-journal members. A restored database containing a
withdrawal marker and an interrupted ScottyStudio cleanup could therefore
retain that run payload.

## Decision

During PostgreSQL restore quarantine, inspect registered ScottyStudio members
for withdrawn families. If the run-journal row matches the registered product,
run ID, canonical digest, and revision identity, insert the immutable
`source_family_withdrawn` tombstone and compare-and-delete the exact row in the
same transaction. Accept an already absent record only when its tombstone
matches the registered family, digest, version, and purge reason. Treat missing
tombstones, mismatches, malformed records, and contradictory live-row/tombstone
pairs as review-required; apply mode must keep restore blocked. Report candidate,
purged, and review counts with minimized identity digests.

## Consequences

The restore path now repairs interrupted local withdrawal fanout for
ScottyStudio and holds inconsistent records for owner review. This does not
prove external-copy deletion or hosted restore qualification. The source and
restore fingerprint comparison excludes the exact run IDs transformed by this
quarantine, and the protected recovery manifest records that exclusion.
