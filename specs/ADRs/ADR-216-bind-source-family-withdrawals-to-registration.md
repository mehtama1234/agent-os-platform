# ADR-216: Bind source-family withdrawals to registration

## Status

Accepted

## Context

The source-family coordinator computes withdrawal evidence from the immutable
registration digest and includes that digest in the withdrawal receipt. The
withdrawal table and its migration had no corresponding column, so a family
withdrawal failed at the database boundary and downstream retention fanout
could not complete.

## Decision

Persist `registration_sha256` on each source-family withdrawal. Backfill
existing receipts from their tenant-scoped registration before enforcing the
new binding. PostgreSQL stores a non-null, 64-character digest with a check
constraint. SQLite uses a rejecting insert trigger because rebuilding its
append-only receipt table would invalidate other tables' retention triggers.

## Consequences

New withdrawal receipts are tied to the exact registration version. Existing
withdrawals retain their lineage through migration. The SQLite runtime and
PostgreSQL migration now agree on the required receipt value and validation.

## Validation

A temporary SQLite migration rehearsal upgraded from `d8a2f6c419b0`, inserted
an existing registration and withdrawal, then verified the digest backfill
and rejection of a missing registration digest at `e31c6a9b4d20`. PostgreSQL
migration execution has not been rehearsed in this environment.
