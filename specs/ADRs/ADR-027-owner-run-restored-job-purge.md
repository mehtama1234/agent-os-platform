# ADR-027: Owner-Run Purge for Restored Training Jobs

- **Status:** Accepted (repo-only operator command)
- **Date:** 2026-12-05
- **Related:** ADR-020, ADR-025, ADR-026

## Context

ADR-026 reconciles ineligible training-job payloads in the disposable PostgreSQL
restore rehearsal. Operators also need to reconcile a real restored target while
the application is still offline; the rehearsal's scratch-only purge cannot be
pointed at that target through an owner-controlled command.

## Decision

Provide `scripts.purge_restored_training_jobs` with explicit `--database` and one
or more repeated `--tenant` values. It reads its privileged connection from
`RESTORE_ADMIN_DATABASE_URL`. Without `--apply`, it performs a tenant-scoped dry
run and reports only candidate counts and a digest of candidate journal keys.

With `--apply`, require an explicit runtime role, revoke database `CONNECT` from
`PUBLIC` and every role except the maintenance account/database owner, terminate
all existing sessions to the target database, verify the migration head/runtime
role controls, and atomically scrub selected ineligible training jobs to minimal
tombstones while recording invalidation events for exact source bindings. It then
rechecks selected tenants. The command never restores runtime access, including
when the purge succeeds; a failed apply also leaves the database quarantined.

The tenant list is an explicit boundary. To re-enable a multi-tenant service, the
operator must account for every tenant and review a successful report before
performing the normal controlled access release. Never run `--apply` against a
live service or a database other than the isolated restore target.

## Limits

The command covers `run_journal` training jobs and `training_invalidations` only.
It does not delete remote checkpoints, other product/receipt stores, backups,
logs, provider copies, or exports. It does not establish legal erasure. The hosted
purpose gate remains closed until broader lifecycle coverage and external deletion
evidence are available.

## Acceptance

Unit tests cover dry-run non-mutation, tenant filter application, tombstone
minimization, and access remaining revoked after apply. The PostgreSQL 17 fixture
exercises tenant-scoped dry-run and the restore rehearsal exercises actual purge
of an expired synthetic job before runtime access is granted.
