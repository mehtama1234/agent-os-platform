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
revocation after restore, then reconciles restored job records against purpose
grants, withdrawals and expiries, trajectory revocations, immutable invalidation
events, VaultOps release revocations, and legacy checkpoint lineage. Ineligible
job payloads receive immutable invalidation events where exact bindings exist and
are compare-and-swap replaced with minimal tombstones before runtime access is
granted.

After the scan passes, the rehearsal grants the runtime role `CONNECT` and the
table/sequence access used by `scripts/db_migrate.py`; it explicitly leaves the
role unable to modify Alembic state. The role then runs the existing readiness,
tenant fingerprint, cross-tenant and RLS write checks. The scratch database is
dropped on success and all failures.

## Limits

This purge applies only to the disposable rehearsal database; it does not mutate
the source archive or a production restore target. If an update loses its revision
race, the rehearsal aborts and drops its disposable database. For a real recovery,
operators must keep the restored service unavailable and run the approved
tenant-scoped purge against that target before enabling runtime access. The scan covers the training-job bindings and
revocation records listed above; it does not establish deletion in remote model
providers, backups, logs, product stores, or exports, and it is not a general
four-product retention worker. Hosted data routes remain fail-closed pending the
broader lifecycle and account-owner evidence.

## Acceptance

Unit coverage verifies expiry detection, tombstone minimization, retained
invalidation events, and fail-closed handling for unbound legacy checkpoints. The
PostgreSQL 17 restore fixture includes a synthetic expired training grant and job;
CI must verify that the derived payload is scrubbed before runtime access and the
sanitized restore still passes schema/RLS checks. No customer data or external
provider is used.
