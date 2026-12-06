# ADR-101: Render PostgreSQL migration DDL offline

## Status

Accepted for fresh-schema review, complementing ADR-100.

## Context

ADR-100 made fresh offline SQLite DDL generation work, but deployment review
needs to inspect PostgreSQL-only DDL such as forced RLS and tenant policies
without requiring a live database connection.

## Decision

- Allow Alembic offline mode to select `sqlite` or `postgresql` through the
  `offline_dialect` x-argument.
- Use a fixed placeholder PostgreSQL URL only to load the SQLAlchemy dialect;
  offline mode never opens a connection.
- Keep fresh-schema assumptions from ADR-100. Offline output is not an upgrade
  plan for a database at an existing revision.

## Consequences

`alembic -x offline_dialect=postgresql upgrade head --sql` renders PostgreSQL
DDL, including RLS statements, for review. Generated text is not executed and
does not prove that the live database accepted the DDL, that a runtime role is
restricted, or that tenant isolation works. Those remain online migration and
restore-rehearsal gates.
