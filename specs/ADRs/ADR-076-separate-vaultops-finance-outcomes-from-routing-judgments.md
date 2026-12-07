# ADR-076: Separate VaultOps finance outcomes from routing judgments

## Status

Accepted

## Context

The existing VaultOps study workflow records blind operator routing judgments
(`matched`, `review`, or `uncertain`) and mints immutable receipts for those
judgments. M5 requires a different fact: an independent finance adjudicator's
outcome against an authoritative billing source (`verified`, `unresolved`,
`reversed`, or `not_verified`). Treating a routing judgment receipt as a
financial outcome would conflate a product prediction with its ground truth.

## Decision

- Persist finance outcome adjudications as a separate immutable artifact and
  receipt family. Bind each record to the tenant, sealed study revision,
  snapshot digest, case ID/evidence digest, outcome, named adjudicator, exact
  source/evidence digests, retention deadline, and current exact evaluation and
  retention grants.
- Configure finance adjudicators separately from routing reviewers. A finance
  adjudicator must not be the study enroller/sealer or have recorded a routing
  judgment in the study. The adjudication operation returns no model or routing
  predictions to that actor.
- Accept one outcome per eligible case. Repeated identical submissions are
  idempotent; changed submissions conflict and require a new study protocol.
  Store only evidence references/digests, never source documents or notes.
- Purge outcome payloads on retention expiry, grant invalidation, source-family
  withdrawal, study deletion, and tenant offboarding. Preserve a digest-only,
  immutable tombstone; tombstones do not prove external deletion.
- Export outcome receipt references beside the study report so the M5 cost
  ledger can cite the actual finance adjudication artifact. The economics
  calculator remains operator-attested and does not independently validate
  those receipts.
- Keep all hosted study routes fail-closed until exact-purpose, owner,
  retention, provider, and external deletion evidence is complete.

## Implementation status

The repository now has separate finance adjudicator configuration and API
routes, a digest-bound PostgreSQL/SQLite receipt store, retention and
withdrawal tombstones, tenant offboarding integration, and restored-backup
quarantine handling. The OpenAPI contract is synchronized. Receipt issuance
locks and revalidates the exact evaluation and retention grant rows in the
receipt transaction, so a concurrent grant withdrawal serializes with
issuance. Migration/restore lifecycle verification and independent review
remain outstanding; this is not evidence that the path is ready for a partner
study. Purpose-grant withdrawal and the owner retention sweep tombstone both
receipt families that bind an inactive grant, even when another active grant
keeps the study itself available; study reports omit receipts whose exact
bound grants are inactive. Malformed receipt lineage is purged conservatively;
the withdrawal response returns a review count and digest of opaque
study/case keys. Hosted routes remain fail-closed.

The inactive-grant purge also verifies each stored receipt digest before
classifying it. A digest-corrupt receipt with an otherwise active grant is
reported for owner review and retained until its retention/consent disposition
is resolved; it is not silently treated as valid or erased early. A corrupt
receipt whose grant is already inactive remains eligible for conservative
tombstone purge and is included in the review digest.

ADR-077 adds a local M5 economics handoff check. It joins every sealed export
case to exactly one active finance receipt and requires the protected cost
ledger's outcome and `adjudication_ref` to match that receipt. It also checks
the API export's content digest and the ledger's study/snapshot binding. The
handoff is local consistency evidence only; it does not authenticate the
export, validate source authority or adjudicator independence, or establish
complete sampling and cost evidence.

## Consequences

- Routing performance and financial outcome are separately represented and can
  be compared without treating model agreement as truth.
- Synthetic receipt verification establishes software behavior only. It does
  not establish source authority, adjudicator independence outside configured
  identity controls, complete cohort selection, or partner outcomes.
- The new store is included in the tenant-scoped schema, restore quarantine,
  retention purge, source-family withdrawal, and tenant offboarding. Hosted use
  remains blocked pending owner-operated verification and external evidence.
