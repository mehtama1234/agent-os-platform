# ADR-026: Quarantine Restored Training Jobs Before Runtime Access

- **Status:** Accepted (repo-only restore rehearsal control)
- **Date:** 2026-12-05
- **Related:** ADR-020, ADR-024, ADR-025

## Context

A logical restore can reintroduce a job payload whose exact training grant has
expired or been withdrawn, whose source was revoked, or whose checkpoint was
invalidated. The API may scrub such a job when it is read, but that requires the
runtime role to connect first. Restore verification previously granted that
access before it checked the lifecycle state.

## Decision

The disposable restore rehearsal now revokes database `CONNECT` from `PUBLIC` and
the runtime role before restore. It uses `pg_restore --no-acl`, repeats the
revocation after restore, then scans restored job records against purpose grants,
withdrawals and expiries, trajectory revocations, immutable invalidation events,
VaultOps release revocations, and legacy checkpoint lineage. Any ineligible or
unbound checkpoint payload fails closed while the runtime role remains blocked.

After the scan passes, the rehearsal grants the runtime role `CONNECT` and the
table/sequence access used by `scripts/db_migrate.py`; it explicitly leaves the
role unable to modify Alembic state. The role then runs the existing readiness,
tenant fingerprint, cross-tenant and RLS write checks. The scratch database is
dropped on success and all failures.

## Limits

This is a safety gate, not a purge. If an ineligible job is found, the rehearsal
aborts and drops its disposable database. For a real recovery, operators must
keep the restored service unavailable and run the approved tenant-scoped purge
before enabling runtime access. The scan covers the training-job bindings and
revocation records listed above; it does not establish deletion in remote model
providers, backups, logs, product stores, or exports, and it is not a general
four-product retention worker. Hosted data routes remain fail-closed pending the
broader lifecycle and account-owner evidence.

## Acceptance

Unit coverage verifies that the application role remains blocked until the
lifecycle scan succeeds and that an unbound legacy checkpoint fails closed. The
PostgreSQL 17 restore CI job must pass schema/RLS, runtime-role, lifecycle scan,
and cleanup checks. No customer data or external provider is used.
