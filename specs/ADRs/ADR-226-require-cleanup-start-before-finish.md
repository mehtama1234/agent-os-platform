# ADR-226: Require a cleanup start before a terminal event

## Status

Accepted

## Context

ADR-225 made the owner history reader reject a validly digested orphan finish.
The application also checks for a matching start before recording completion,
but the database role could still insert a standalone `finished` row directly.
That left the append-only event table's core pairing rule dependent on one code
path.

## Decision

Add SQLite and PostgreSQL insert guards for `finished` cleanup events. Each
terminal event must match a persisted `started` event on tenant, attempt ID,
target type and ID, schema revision, start time, and running status. The
application history reader continues checking digests and pairing so older or
restored malformed rows remain review-required. The database guard does not
authenticate the operator or prove any external deletion; route authorization
and provider evidence remain separate controls.

## Acceptance criteria

1. SQLite and PostgreSQL reject a terminal event with no matching start.
2. The legitimate withdrawal start/finish flow remains valid.
3. Owner history identifies malformed restored rows rather than reporting
   them as complete.
4. Runtime schema revision matches the new Alembic head.

## Validation

SQLite migration and API tests pass. PostgreSQL 17 migration, RLS, backup/
restore, offboarding, and direct-insert guard tests pass on an isolated
database. The full repository suite passes with 459 passed and 2 skipped;
runtime schema and retention-inventory audits pass.
