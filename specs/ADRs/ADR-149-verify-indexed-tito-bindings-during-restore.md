# ADR-149: Verify indexed TITO bindings during restore

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-147, ADR-148

## Context

Runtime reads and retention purges now compare a persisted TITO manifest with its indexed tenant, identity, digest, grants, and retention deadline. PostgreSQL restore verification and restore-time quarantine compared only the embedded tenant, manifest ID, and digest. A restored row with drifted training/retention grant IDs or deadline could therefore evade the same integrity review.

## Decision

Both restore inspection and restore-time manifest quarantine load the indexed training grant, retention grant, and deadline columns and compare them with the validated manifest payload. Any mismatch joins the existing malformed-manifest review set and blocks custody/release; restore apply does not tombstone the inconsistent source as an ordinary expired or inactive record.

## Consequences

TITO row-integrity checks now agree across runtime reads, owner purges, restore inspection, and restore-time cleanup. Corrupt source rows remain preserved for owner reconciliation while serving remains blocked.
