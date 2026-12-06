# ADR-090: Retain VaultOps release evaluations by tenant policy

## Status

Accepted

## Context

VaultOps routing release evaluations persist frozen review prompts, source
digests, model decisions, and score details in `run_journal`. Grant or source
revocation already scrubs these payloads, but ordinary retention had no owner
purge. A simple row deletion would also allow an evaluation ID to be reused and
could leave active routing or historical state pointing at removed evidence.

## Decision

- Add an owner-run dry-run/apply sweep using an explicit per-tenant
  `--vaultops-release-retention-days TENANT=DAYS` horizon.
- Scrub only expired `eligible` or `rejected` evaluations that are not in the
  active release stack. Preserve the row as a minimal `payload_purged` tombstone
  so the evaluation ID cannot be reused.
- Lock the tenant's routing state and expired evaluation rows for one transaction,
  compare their stored revisions, and advance the routing-state revision when
  tombstones are written. If no state row exists yet, materialize a revision so
  a concurrently loaded empty state cannot promote an evaluation after purge.
- Retain active evaluations and expired `pending` operations; report them for
  owner review. Missing or malformed creation times and malformed routing state
  also require review and are not purged.
- Redact expired evaluation IDs from routing history and invalidation references
  while preserving the event chronology and active release state.
- Keep hosted VaultOps release routes under their existing fail-closed gate.
  This local retention control does not qualify grants, external deletion, or a
  hosted purge schedule.

## Consequences

- Purge output contains per-tenant counts and ID digests, not release payloads
  or raw candidate IDs.
- An expired active release remains in place until an operator rolls it back or
  promotes another eligible evaluation; the purge reports this as
  `review_required`.
- Routing history chronology is preserved. This decision redacts references to
  purged evaluations; a separate history-retention policy may be needed if
  event metadata itself must expire.
- The artifact digest retained in the tombstone supports local audit without
  retaining the original decisions or prompts.
