# ADR-171: Bind TITO admission time to locked grants

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-118, ADR-141, ADR-150, ADR-172

## Context

TITO job admission rechecks exact grants transactionally and inserts one
purpose-use receipt per grant. It captured the authorization timestamp before
the verifier callback and before waiting for each grant lock. A slow verifier
or lock wait could therefore make the persisted receipt timestamp predate the
actual authorization decision, including a grant expiry that occurred while
admission was in progress.

## Decision

For each manifest, admission locks every referenced grant row in ascending
grant-ID order and reads withdrawal state before making the final decision.
Only after all of those rows are locked does it capture the UTC authorization
timestamp, check every grant's intent, exact source and purpose, withdrawal,
expiry, the manifest's current retention deadline, and retention coverage,
then insert all corresponding use receipts with that timestamp. The
use-receipt retention deadline is derived from the same decision time.
Preparation checks remain advisory; this locked transaction is authoritative.

## Consequences

Verifier runtime and grant-lock waits cannot make an expired grant look current
or cause a use receipt to claim an earlier authorization time. An artifact
whose retention deadline elapsed during those waits also cannot be admitted.
The admission transaction remains atomic: any failed grant or retention check
rolls back all use receipts and the job binding. This repository change does
not open hosted TITO or RL routes or establish provider qualification.
