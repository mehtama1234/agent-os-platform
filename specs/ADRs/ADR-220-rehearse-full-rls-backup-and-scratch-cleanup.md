# ADR-220: Rehearse full-RLS backup and scratch cleanup

## Status

Accepted

## Context

The PostgreSQL restore verifier was only exercised through mocks. Running it
against a migrated PostgreSQL 17 database with synthetic tenant rows exposed
three integration defects: trigger inventory checked operation timing too
loosely, restore quarantine expected obsolete report fields for purpose-bound
runs, and cleanup could leave its uniquely named scratch database behind when
sessions remained connected. A role without `BYPASSRLS` also cannot create a
complete `pg_dump` archive from forced-RLS tables.

## Decision

- Match inventory triggers by enabled state, row-level operation, and timing;
  check tombstone and immutable update/delete guards against their actual
  separate events.
- Aggregate purpose-bound-run quarantine from the report's current lineage,
  purge, and compare-and-delete fields.
- Force-drop only the verifier's generated scratch database during cleanup.
- Require operations to provide a source identity capable of reading all
  forced-RLS tenant rows and an admin identity able to terminate scratch
  sessions and create/drop the isolated restore database. These are separate
  from the restricted runtime identity.

## Consequences

The verifier now passes a full local PostgreSQL 17 dump, restore, quarantine,
RLS, tenant fingerprint, and runtime check using two synthetic tenants and all
54 inventoried forced-RLS tables. This is repository-owned synthetic evidence;
it does not establish that any hosted provider grants the required backup/admin
privileges or that an account owner approved their use. Managed PostgreSQL
privileges must be checked by the account owner before a hosted restore gate can
pass.
