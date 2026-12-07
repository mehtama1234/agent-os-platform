# ADR-143: Fail closed on malformed checkpoint lineage

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-116, ADR-142

## Context

Published training-job reads compare stored checkpoint source lineage with the
job's admitted sources. Malformed job documents, checkpoint objects, or a
non-list/non-object lineage payload could raise an unhandled attribute error
during this comparison instead of reaching the established integrity handling
path. A document read under one job key also needs to prove its embedded job
identity matches that key.

## Decision

Validate the job document type and embedded ID, then validate checkpoint and
checkpoint-lineage container shapes before reading their fields. A malformed
job or checkpoint returns a controlled owner-review unavailable response. A
checkpoint with malformed lineage cannot match; it enters the existing
invalidation and payload-scrub path. Never infer lineage from a malformed or
absent structure.

## Consequences

Corrupt persisted metadata does not become a successful read or an unhandled
application error. Existing checkpoints with well-formed lineage are compared
using their typed source bindings. Hosted training remains held.
