# ADR-227: Bind cleanup start events to persisted withdrawals

## Status

Accepted

## Context

ADR-226 requires a `finished` event to match a start event. The database still
allowed a runtime role to create an isolated `started` event for a target that
had never been withdrawn. Such an event could create misleading interrupted
history and weaken the claim that cleanup attempts are part of the withdrawal
lifecycle.

## Decision

The SQLite and PostgreSQL cleanup-event insert guard also requires each start
to reference an existing withdrawal for the same tenant and target: a purpose
grant withdrawal for `purpose_grant`, or a source-family withdrawal for
`source_family`. Withdrawal and start remain in the caller's transaction, so
the guard permits the legitimate atomic flow and blocks standalone targets.
Owner history and restore validation remain responsible for checking digests
and historical records that predate or bypass the guard.

## Acceptance criteria

1. A start for an unwithdrawn grant or family is rejected by the database.
2. Starts created atomically by grant and source-family withdrawal remain valid.
3. PostgreSQL tenant RLS still hides attempts across tenants and rejects
   cross-tenant writes.
4. Restore verification continues identifying legacy malformed events.

## Validation

SQLite purpose-consent and migration tests pass. PostgreSQL 17 migration,
tenant-isolation, withdrawal-ledger, restore, and offboarding tests pass against
an isolated database. The full repository suite passes with 460 passed and 2
skipped; runtime-schema and retention-inventory audits pass.
