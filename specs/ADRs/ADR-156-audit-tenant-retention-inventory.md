# ADR-156: Audit tenant retention inventory coverage

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-029, ADR-140, ADR-155

## Context

The repository's tenant erasure and restore procedures use a dynamically
registered list of tenant-scoped tables. The retention inventory is maintained
separately in documentation. A table could therefore be added to the application
schema without an explicit retention, revocation, and owner-action entry. The
M3/M4 owner procedures depend on that inventory to define review scope.

## Decision

`scripts.audit_retention_inventory` compares the tenant tables registered by
`scripts.verify_postgres_backup` and the tables referenced by
`IMMUTABLE_DELETE_GUARDS` with store names in the inventory's `Store inventory`
section. Missing tables fail the command. CI runs this audit in the
backend-and-invariants job, before the acceptance and integration suite. The M4
synthetic rehearsal records it as an independent, digest-bound stage alongside
the full TITO request/OpenAPI contract audit.

The audit establishes documentation coverage only. It does not validate the
retention policy itself, prove that deletion works, or provide hosted/provider
evidence. Those remain separate M3/M4 acceptance requirements.

## Consequences

Schema additions that introduce tenant-owned persistence now require a
corresponding retention inventory entry in the same change. Reviewers can see
the affected store's data, lifecycle behavior, and owner action alongside the
code. The command is a static repository contract and does not require a
database connection or partner data.
