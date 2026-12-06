# ADR-104: Include offline DDL rendering in the M4 rehearsal

## Status

Accepted for repository-only M4 evidence.

## Context

ADRs-100 and -101 made fresh SQLite and PostgreSQL migration DDL renderable
without live database credentials. The protected M4 rehearsal checked Alembic
head identity and a live synthetic restore path, but did not capture whether
the offline schema scripts still rendered after a code change.

## Decision

- Run fresh SQLite and PostgreSQL Alembic SQL rendering as separate stages of
  `scripts.run_m4_synthetic_rehearsal`.
- Use the rehearsal's credential-stripped subprocess environment.
- Store only each command and output digest, stage status, and timing in the
  protected rehearsal receipt; do not embed the generated DDL in the receipt.

## Consequences

The synthetic rehearsal now detects migration-chain rendering failures in both
supported offline dialects and binds those outcomes to the reviewed commit and
schema head. This does not execute the DDL, qualify a live migration, prove
RLS behavior, or replace the PostgreSQL restore rehearsal.
