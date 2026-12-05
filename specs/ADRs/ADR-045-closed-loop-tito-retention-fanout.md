# ADR-045: Closed-Loop TITO Retention Fanout

**Status:** Accepted (repository implementation)

## Context

Closed-Loop cycles capture TITO turns with `run_id == cycle_id`. Product artifact
retention previously tombstoned and deleted the cycle while leaving durable TITO
turn payloads, completion intents, and provider response payloads readable. That
breaks source-to-derived-artifact deletion even though the source artifact itself
has expired.

## Decision

When an expired Closed-Loop cycle is purged, the retention transaction also:

1. Replaces matching unpurged tenant TITO turn payloads with `{}` and sets
   `purged_at`, preserving their unique run/turn keys.
2. Marks matching completion request intents purged, preserving the no-resample
   identity and request hash.
3. Marks linked successful provider calls `expired`, clears their response
   payloads, and updates their timestamp, retaining non-payload operational
   metadata and making the no-resample state explicit.

All cleanup is tenant-scoped and commits or rolls back with the cycle tombstone
and delete. Fast-Loop patch retention has no TITO run relationship and is
unchanged. This does not establish deletion from external providers, backups, or
copies outside this database.

## Verification

Synthetic SQLite integration coverage verifies dry-run remains read-only, purge
scrubs the TITO turn and provider response payloads, completion intent is
tombstoned, and cycle/patch no-reuse protections still hold. Hosted PostgreSQL
verification remains part of CI; no external deletion evidence is claimed.
