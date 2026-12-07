# ADR-095: Export unresolved TITO family-withdrawal calls

## Status

Accepted for local implementation; hosted TITO routes remain held.

## Context

ADR-093 marks a family-linked completion request failed and tombstones its
payload when its provider call is still dispatching or ambiguous. The call is
kept in the existing operator abandon/review path. The protected TITO withdrawal
worklist previously selected only completion requests with `status=pending`, so
those unresolved provider calls became invisible to operators after family
withdrawal.

## Decision

- Extend the protected worklist to include pending completion requests and
  provider calls in `dispatching`, `ambiguous`, or `abandoned` without an
  independent review disposition, even when the associated completion request
  was already tombstoned.
- Allow selection by either exact purpose grant ID or source-family ID. Require
  exactly one selector and keep both selector values out of the exported
  manifest; only their SHA-256 digests are recorded.
- Accept the legacy and family-bound TITO grant-binding shapes. Malformed or
  unbound lineage remains in the worklist as `owner_review_required`.
- Version the minimized manifest as `tito-withdrawal-worklist/v2` and mark
  unresolved provider reconciliation explicitly. The manifest continues to
  report `external_outcome_verified: false`.

## Consequences

- Account owners can find the opaque request IDs needed for the existing
  two-person abandon/review route after source-family withdrawal.
- This creates no provider evidence and grants no replay authority. Actual
  provider-side deletion remains an external evidence gate.
