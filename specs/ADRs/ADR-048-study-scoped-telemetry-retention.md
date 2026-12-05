# ADR-048: Bind VaultOps telemetry to study retention

- Status: Accepted
- Date: 2026-12-05

## Context

VaultOps exposed telemetry from a per-study coordinator route, but counters were
keyed only by tenant. This mixed event totals from separate studies and left no
way to delete one study's telemetry when its retention deadline elapsed.

## Decision

New study telemetry is keyed by tenant, exact blinded study key, and event. The
database enforces a composite foreign key to the study journal row with
`ON DELETE CASCADE` on PostgreSQL. The journal's revision-checked study delete
also deletes the matching telemetry row in the same transaction, including on
SQLite where foreign-key enforcement is not enabled. The coordinator endpoint
reads only the requested study's counters. Study expiry or consent purge
therefore removes its telemetry with the study row.

Migration `54a8bc7d1e30` renames existing tenant-wide totals to
`study_telemetry_legacy`. Those totals remain unbound and are never assigned to a
study or exposed through a study endpoint. New writes go only to the study-bound
table. Migration records the adoption time for each legacy row, not the original
event time. The account owner may supply an approved per-tenant horizon to the
existing dry-run/apply retention command; it measures age from migration and
reports malformed/missing timestamps for review. No default period is invented.

## Consequences

- Per-study counters cannot be combined across tenant studies via the API.
- Study lifecycle deletion removes linked counters transactionally through the
  database relationship.
- Historical tenant aggregates remain available to controlled database
  administration, have no study lineage, and can be purged after the owner sets
  a migration-age horizon with `--legacy-study-telemetry-retention-days`.
- Test coverage verifies per-study isolation, persistence, and counter removal
  after study purge; PostgreSQL integration additionally checks RLS and forged
  cross-tenant writes when its disposable database is configured.
