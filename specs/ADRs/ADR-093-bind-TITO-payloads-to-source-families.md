# ADR-093: Bind family-linked TITO payloads to source-family withdrawal

## Status

Accepted for local implementation; hosted TITO routes remain held.

## Context

TITO completion and capture payloads already bind their exact inference,
provider-processing, and retention grants. The source-family withdrawal fanout
did not include TITO turns or completion intents, so a family-linked turn could
remain readable or be cached after its family was withdrawn.

## Decision

- Add optional `source_family_id` to TITO completion, turn-capture, and upstream
  ingest requests. When supplied, resolve it to an active tenant registration
  containing the same opaque source reference.
- Include the source-family ID and immutable registration digest in the
  canonical TITO request digest and each purpose-grant binding. Preparation and
  execution therefore use the same family snapshot.
- At durable request/turn persistence, lock and recheck the family registration
  and withdrawal record alongside the three exact purpose grants. This
  serializes writes against family withdrawal.
- Recheck the family on TITO run reads. On family withdrawal, scrub bound turn
  payloads and successful provider response caches while retaining the request
  identity tombstone. Mark dispatching/ambiguous provider calls unresolved so a
  late response cannot be cached; an operator must reconcile them through the
  existing distinct-reviewer path.
- Keep unlinked local synthetic TITO behavior available. Do not relax the
  staging/production TITO route hold.

## Consequences

- A family-linked request cannot reuse a grant made for another family
  registration or after the family has been withdrawn.
- Family withdrawal reports minimized TITO candidate/purge counts and a digest
  of internal turn keys. Unresolved provider dispatch remains review-required.
- The family registry remains an owner attestation. This change does not prove
  external authority, delete provider-side copies, qualify an inference
  provider, or enable hosted TITO routes.
