# ADR-164: Snapshot M4 receipt inputs before hashing

- **Status:** Accepted
- **Date:** 2026-12-06
- **Decision owners:** Platform engineering

## Context

The M4 receipt builder calculated an evidence digest over stage results and
external gate descriptions. It retained caller-owned nested objects and only
shallow-copied the gate dictionaries. Mutating an input after receipt creation
could therefore change the returned report without updating its digest, or
contaminate the module-level gate definitions for later reports.

## Decision

Copy the Alembic head list and deep-copy the stage records and external gate
inventory into the report before calculating its evidence digest. The report
digest therefore binds a stable snapshot of the inputs supplied to the builder.

## Consequences

Changes to caller-owned stage records or nested gate fields after report
creation no longer alter the report contents. The runbook documents this
snapshot behavior. This remains local software evidence and does not establish
hosted field readiness.
