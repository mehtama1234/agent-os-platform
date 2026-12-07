# ADR-075: Bind TITO completion intents to exact purpose grants

## Status

Accepted

## Context

TITO completion idempotency bound the tenant, run, turn, prompt, and sampling
request, while purpose grant IDs were checked only at the API boundary. A retry
could reuse a durable request under a different set of grants. A provider
completion that returned after withdrawal could also race the asynchronous
payload purge.

## Decision

- Persist the exact inference, provider-processing, and retention grant bindings
  on each new TITO completion intent. A retry must present the same binding set
  or fail with an idempotency conflict; old unbound intents are not rebound.
- Lock and validate the exact, unexpired grants when the completion intent is
  created and again in the final durable turn transaction. Direct capture uses
  the same final transaction check. Purpose withdrawal locks the same grant
  row, serializing it against those persistence boundaries.
- If a provider completion returns after a grant is inactive, do not persist
  its turn. Clear a successful local provider response, tombstone the completion
  request against replay, and return an unavailable result.
- If a completion returns a settled but contract-invalid response, clear the
  local successful response and tombstone its request identity. Keep transport
  failures pending because the provider outcome may be ambiguous.
- When a turn is scrubbed for withdrawal or expiry, clear the durable intent's
  grant bindings while preserving its request hash and upstream no-replay
  identity.
- During grant withdrawal, report pending completion count and a digest of
  candidate run/turn keys plus a minimized cleanup status. Return HTTP 202 while
  cleanup is `review_required`; retrying the idempotent withdrawal rechecks it.
  Keep cleanup under review until operations settle and local cache state is
  reconciled.
- On retry, if a pending completion's provider call is already `succeeded`,
  scrub the response and tombstone the request. If the provider call is
  `dispatching` or absent, leave it pending. Keep `ambiguous` and
  operator-abandoned calls bound to the pending intent and report them on every
  retry until resolved, so the review worklist cannot disappear after one
  withdrawal attempt.
- Resolve an abandoned call only after one named operator records the
  abandonment and a distinct named operator submits an evidence digest and
  disposition (`provider_not_dispatched` or `provider_copy_deleted`). The
  one-time review fields identify the reviewer, digest, disposition, and time.
  This clears local pending cleanup on the next idempotent withdrawal retry;
  the response explicitly keeps `external_deletion_verified` false. The
  disposition and digest are operator review records, not proof that external
  provider copies, backups, logs, or exports were deleted.
- Provide an owner-run mode-0600 worklist export for pending run, turn, request,
  and provider-call states. Keep exact identifiers out of withdrawal responses;
  the API returns only counts and candidate-key digests.
- Preserve unbound historical and synthetic local rows for retention review;
  this does not make them available to governed hosted reads.
- Keep hosted TITO routes held pending owner authority, approved retention,
  qualified provider behavior, and external provider deletion evidence.

## Consequences

- A durable TITO result cannot be relabeled with another grant set, and a late
  local completion cannot persist after its exact grants are revoked.
- Pending remote work remains an explicit, minimized recovery item. This does
  not cancel a provider request already in flight or prove provider-side
  deletion; hosted readiness still requires separate evidence.
