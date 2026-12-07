# ADR-158: Require operational retention inventory fields

- **Status:** Accepted
- **Date:** 2026-12-06
- **Decision owners:** Platform engineering

## Context

ADR-156 made the retention inventory fail when a tenant-scoped table or
immutable-delete-guarded store was missing. A table name alone does not tell an
operator what data persists, how it is retained or revoked, or what owner
action is required before partner data can be accepted. An incomplete row
could therefore satisfy the automated inventory check while remaining
operationally unusable.

## Decision

Extend `scripts.audit_retention_inventory` to require every store row to have
the expected four columns: store, persistent data, retention/revocation
behavior, and owner action. Reject malformed column counts and empty
operational fields. Keep the
existing checks for all tenant tables and immutable-delete guards.

This is a documentation-completeness control. It does not verify that the
described code path works, that an owner has performed the action, or that
external copies have been deleted.

## Consequences

CI now rejects a new store entry that only names its table or omits one of the
operational descriptions. Human review remains necessary to validate accuracy,
provider evidence, owner approvals, and hosted retention or restore exercises.
