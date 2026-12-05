# ADR-029: Tenant Database Offboarding

- **Status:** Accepted (database-only owner operation)
- **Date:** 2026-12-05
- **Related:** ADR-027, ADR-028

## Context

The platform has store-specific retention and restore-purge tools but no single
owner-operated path to remove one tenant's rows across the shared PostgreSQL
schema. Offboarding needs a complete, reviewable database scope while preserving
fail-closed behavior when schema ownership is unclear.

## Decision

Add `scripts.offboard_tenant` with a dry-run default and explicit `--apply`.
The command requires an exact `--confirm-tenant`, operator attestations that
writers are stopped and a recovery backup was verified, and a PostgreSQL
superuser maintenance URL. It verifies the current Alembic head and refuses to
run if public tables do not match the application metadata. It counts each
tenant-owned table, deletes rows in reverse SQLAlchemy foreign-key dependency
order in one transaction, and verifies zero matching rows remain before
commit. Its report includes per-table counts, digests, the migration revision,
and explicit external exclusions, but no data row identifiers.

Because several evidence stores intentionally have immutable delete triggers,
the operation temporarily disables only their known delete guards within the
same transaction and restores/verifies them before commit. A failure rolls back
the row deletes and trigger changes. Never run apply on a live shared service;
revoke tenant credentials and stop every database writer first.

## Scope and limitations

The operation removes tenant rows from the current modeled PostgreSQL schema.
It does not revoke secrets, stop services, delete provider or remote checkpoint
copies, remove logs/exports/object stores, or delete/expire backups. It reports
`external_cleanup_verified: false` and does not claim legal erasure. Owner
approval, retention/hold review, recovery backup evidence, and separate
verification of every external copy remain required.

## Acceptance

Unit coverage verifies exact confirmation, stopped-writer, backup, and non-empty
tenant preconditions. The PostgreSQL 17 integration rehearsal performs a dry
run and then deletes a synthetic tenant from all modeled tenant tables, verifies
no rows remain for it, and confirms the other tenant's rows are preserved.
