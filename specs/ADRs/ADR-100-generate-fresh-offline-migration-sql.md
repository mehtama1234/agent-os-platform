# ADR-100: Generate migration SQL for a fresh offline database

## Status

Accepted for offline schema review and fresh-database provisioning.

## Context

Alembic SQL output uses a mock connection and cannot introspect current tables
or constraints. The initial shared-state migration and later tenant-key repair
migrations relied on reflection, so `alembic upgrade head --sql` failed before
it could produce a reviewable schema script.

## Decision

- Treat offline SQL generation as a fresh-database path. The initial shared
  schema migration emits all of its tables without introspection and creates
  tenant-scoped primary keys for Closed-Loop cycles and ForgeProof bundles.
- Skip the later intent and pilot-key repair migrations while offline because
  the fresh baseline already has their desired tenant-scoped constraints.
- Preserve the existing online reflection and repair behavior for databases
  whose initial migrations were applied before this baseline was corrected.

## Consequences

`alembic upgrade head --sql` can produce SQLite-dialect DDL for a clean schema
review. It is not a script for upgrading an arbitrary existing database and
does not include PostgreSQL-only RLS statements when the configured offline
dialect is SQLite. Existing deployments must continue to apply Alembic online
against their actual database so the legacy repair migrations inspect and
repair the deployed schema.
