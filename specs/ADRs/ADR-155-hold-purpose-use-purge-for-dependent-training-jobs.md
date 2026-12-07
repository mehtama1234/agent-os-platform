# ADR-155: Hold purpose-use receipt purge for dependent training jobs

## Status

Accepted

## Context

Purpose-use receipts are retained as exact authorization lineage for admitted
TITO training jobs. The coordinated owner retention sweep scrubs stale training
jobs and their release artifacts before deleting source lineage. The standalone
expired-receipt purge and PostgreSQL restore quarantine could otherwise delete
the receipt first, leaving a retained job with a missing lineage dependency.
The training read path fails closed in that state, but the retained derivative
would remain unnecessarily present and unavailable.
Repository-wide reference search found durable receipt-ID references only in
TITO training job source manifests; query-time CiteDesk authorization consumes
receipts synchronously and does not retain their IDs as separate durable
artifacts.

## Decision

Before deleting expired purpose-use receipts, inspect same-tenant journal jobs
for TITO sources that cite candidate receipt IDs. Hold receipt deletion when a
dependent job remains. Malformed TITO lineage also holds deletion because the
dependency cannot be ruled out safely. Return counts and SHA-256 digests of
held job identities without exposing job or receipt IDs. This applies to
dry-run reports, direct owner purge, and restore quarantine. The coordinated
retention sweep must scrub the dependent job and its releases before retrying.
Valid digest-only training-job tombstones count as already scrubbed and do not
hold receipt deletion; invalid tombstones remain review-required.
Restore quarantine validates TITO sources and scrubs ineligible jobs while
their receipts remain available, then purges expired receipts before runtime
access can be released.
An apply that sees a candidate change before its conditional delete reports
`review_required` with a digest of changed receipt identities instead of
claiming the candidate set completed.

## Consequences

Receipt purging remains tenant scoped and tombstones are created only for rows
actually deleted. A dependency or malformed-lineage hold is detected before
the delete loop and purges none of the receipt candidates for that call. If a
conditional delete detects a candidate change mid-loop, earlier successful
deletes remain represented by tombstones; the result is `review_required` and
reports the changed and purged identity digests so the owner can reconcile and
rerun. Restore quarantine keeps runtime access closed on any such change. The
guard is repository-owned; it does not establish external copy deletion or
partner evidence.
