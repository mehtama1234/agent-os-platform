# ADR-094: Quarantine withdrawn-family TITO payloads on restore

## Status

Accepted for local implementation; hosted TITO routes remain held.

## Context

ADR-093 binds family-linked TITO turns and provider requests to an exact source
family registration and adds source-family withdrawal cleanup. PostgreSQL
restore quarantine still accepted only the legacy four-field purpose-grant
binding, so new family-bound turns were classified as unresolved and blocked
restore even when the restored registry could prove that the family was
withdrawn.

## Decision

- Accept either the exact legacy purpose-binding shape or the ADR-093
  family-bound shape. Reject mixed or malformed binding sets into the existing
  minimized lineage-review result.
- For family-bound turns, require the payload-level family snapshot, matching
  registration digest, and exact source-reference/content-digest membership in
  the restored family registry.
- Treat a verified withdrawn family as an inactive authorization. Tombstone the
  turn, completion request, and cached provider response using the existing
  restore compare-and-scrub path. Preserve request identity and report the
  withdrawn-family candidate count.
- Keep pending dispatches, mismatched registrations, incomplete bindings, and
  orphan provider responses in `review_required`. Do not infer family authority
  or provider-side deletion.

## Consequences

- Family-withdrawal cleanup survives database restoration without requiring an
  owner to manually reconcile payloads whose withdrawal is already recorded.
- Active family-linked payloads remain subject to the existing exact purpose
  grant expiry and withdrawal checks.
- This is a local restore control. It does not establish an external copy was
  deleted, qualify hosted TITO, or release its staging/production route hold.
