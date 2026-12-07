# ADR-181: Reconcile retention inventory in both directions

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-156, ADR-180

## Context

The CI retention-inventory audit required every registered tenant table to
appear in the operator inventory, but ignored identifiers in the inventory that
no longer resolved to a registered table. A renamed or removed store could
therefore leave a stale inventory entry that appeared to describe an active
retention control.

## Decision

The audit now compares the two sets in both directions. It fails when a tenant
table is missing from the inventory or when an inventory identifier does not
exist among registered tenant tables. Existing row-shape requirements and
immutable-delete-guard coverage remain part of the same check.

## Consequences

Schema changes must update the operational inventory without leaving stale
table references. This is repository-level documentation and CI consistency;
it does not verify hosted retention settings or prove deletion behavior.
