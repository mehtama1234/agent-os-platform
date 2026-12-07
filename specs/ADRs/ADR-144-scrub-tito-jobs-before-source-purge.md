# ADR-144: Scrub TITO jobs before source retention purge

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-116, ADR-140

## Context

The owner retention command purged expired TITO turns and source manifests
before revalidating and scrubbing dependent training jobs and local release
artifacts. If downstream cleanup then needed review or failed, source deletion
had already occurred while derived state could remain.

## Decision

Run the governed TITO job and release revalidation/scrub before any TITO turn,
grant-bound turn, or training-source manifest purge. The revalidation also
identifies jobs whose manifest retention deadline or configured capture-turn
retention horizon has elapsed. In apply mode, if dependent cleanup reports
`review_required`, hold all TITO source and turn deletions for that tenant and
report `blocked_by_training_job_review`. Dry-run continues to report candidates
without mutating either jobs or source payloads.

## Consequences

Successful cleanup tombstones derived job state and releases before underlying
TITO payload deletion. An unresolved reviewer, lineage, or cleanup failure
preserves source material for review. This does not prove deletion of external
provider responses, checkpoints, backups, or logs; hosted routes remain held.
