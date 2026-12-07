# ADR-204: Audit retention deadline guards in CI

## Status

Accepted

## Context

The retention inventory audit checks that every tenant table and immutable
delete-guarded store is represented in the operational inventory. ADR-202 and
ADR-203 also rely on storage-level checks to reject missing or malformed
deadlines. Without a guard-contract check, a later migration edit could remove
those clauses while the table inventory continued to pass.

## Decision

Extend `scripts.audit_retention_inventory` to require the PostgreSQL
purpose-use timestamp cast, SQLite purpose-use parse guard, and the
PostgreSQL/SQLite purpose-bound-run non-null and parseable expiry conditions.
The audit remains static and does not execute migration DDL or database deletes.

## Consequences

CI now catches accidental removal of these fail-closed deadline clauses while
keeping the inventory check independent of database services. This is a source
contract check, not proof that a hosted database has applied the migrations.

## Validation

The retention inventory audit, static compilation, and `git diff --check` pass.
Tests were not run.
