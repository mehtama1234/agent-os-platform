# ADR-020: Production-Shaped PostgreSQL Restore Rehearsal

- **Status:** Accepted
- **Date:** 2026-12-04
- **Related:** ADR-016, ADR-012, ADR-013, ADR-019

## Context

The shared PostgreSQL schema and tenant RLS are migration-backed, and the repository has a utility that creates a custom-format `pg_dump`, restores it into a disposable database, then drops that database. A successful `pg_restore` alone does not prove that the restored schema is at the expected Alembic head, representative application records survived, the restricted runtime role can serve the restored database, or tenant isolation still holds after restore. The current evidence also does not exercise the application’s real run journal and product/plane tables as a recovery set.

## Decision

Extend the repository's backup verification into a production-shaped, read-only application recovery rehearsal. Run it only against an explicitly selected PostgreSQL source on the same cluster as an admin URL and a restricted application URL. The rehearsal creates a mode-0600 logical archive, restores it to a uniquely named scratch database, and verifies:

1. The restored Alembic revision equals the repository's migration head.
2. The restored database retains the required shared application table inventory and forced RLS policies for every tenant-owned table.
3. For each explicitly selected tenant, canonical row counts and digests match across the restored tenant-owned tables, without printing row contents.
4. The restricted application role connects to the restored database, passes the same schema/readiness checks as startup, sees the selected tenant's records, and cannot read or write another tenant's rows.
5. Representative state from the journal, closed-loop, ForgeProof, Fast Loop, VaultOps, TITO, purpose ledger, trajectory/split, and recovery-control stores is intact. Recovery/idempotency records remain evidence only; the rehearsal never dispatches provider or sandbox work.
6. Runtime `CONNECT` is revoked from both `PUBLIC` and the application role before restore, source ACLs are not restored, and the role remains blocked while restored jobs are reconciled against grants, trajectory revocations, invalidation events, release state, and legacy unbound checkpoints. Ineligible job payloads are replaced with tombstones before runtime access is granted.
7. While runtime access remains blocked, active grouped splits are checked against the restored source-family withdrawal ledger. Structurally invalid split manifests are a hard failure; splits containing withdrawn families are counted and reported by a digest of split IDs so the released application can return `invalidated_by_revocation` without rewriting immutable split evidence.
8. The restricted role receives only the schema/table/sequence privileges provisioned by `db_migrate.py` after the lifecycle scan passes. The scratch database is dropped on every success or failure path. A cleanup failure is a hard failure and reports the scratch identifier for operator cleanup.

The repository CI fixture is synthetic and disposable. It provisions two tenant identities, migrates the shared schema, writes representative records, runs the archive/restore rehearsal, and verifies both tenants with the restricted role. The general operator command accepts explicit tenant IDs and emits only table names, row counts, digests, schema revision, archive checksum/size, and timings. It never copies raw records into a report. ADR-037 adds an optional mode-0600 protected manifest outside the repository with tenant IDs, per-tenant fingerprint digests/counts, archive identity, schema revision, RLS/runtime-role checks, and restore-quarantine counts; the manifest marks external deletion and backup custody unverified.

## Limits

This proves a logical dump/restore, a training-job purge/reconciliation gate before runtime access, and application-role/RLS behavior on the selected PostgreSQL version. The purge runs only in the disposable scratch restore; it does not apply to a real restored service. Operators must keep a real restored service stopped and run the approved tenant lifecycle purge against that restored target before enabling it. It does not prove point-in-time recovery, hosted-provider backup retention, encrypted offsite archive custody, disaster recovery across regions, recovery time/objectives, external provider state, or deletion of copies held outside PostgreSQL. Those remain separate operational and provider qualifications. Never use customer data in the CI rehearsal.

## Consequences

- Backup validation becomes an executable application recovery contract rather than a `pg_restore` smoke test.
- Operator runs require a source URL with read access to the selected tenants, a restricted runtime URL, and same-cluster database-creation rights for the admin URL.
- The rehearsal exports a repeatable source snapshot and holds access-share locks so row writes continue while DDL cannot invalidate the schema view.
- Source ACLs are not copied into the scratch database. The restricted runtime grants are applied only after the lifecycle gate passes; `--no-owner` remains in place so restore ownership does not depend on the source role.

## Acceptance gates

1. A green disposable PostgreSQL rehearsal preserves representative records from the shared application stores and reports matching per-tenant digests.
2. The restored schema is at the code migration head, every tenant-owned table has forced RLS, and the restricted runtime role is not owner, superuser, or `BYPASSRLS`.
3. Cross-tenant read/write attempts fail after restore, while correct-tenant reads and readiness checks pass.
4. Test coverage proves runtime access stays quarantined until lifecycle reconciliation, source-family split verification, and recovery checks pass; expired grants and legacy checkpoint payloads are scrubbed; and scratch cleanup succeeds after normal operation and is attempted after dump, create, restore, and verification failures.
5. Full offline acceptance/integration tests, dry-run smoke, frontend build, and E2E remain green.
6. Documentation states the operator procedure and recovery limits without claiming hosted/PITR readiness.
