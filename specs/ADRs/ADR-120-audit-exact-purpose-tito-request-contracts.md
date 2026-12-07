# ADR-120: Audit exact-purpose TITO request contract schemas

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-053, ADR-055, ADR-116, ADR-115

## Context

Exact-purpose TITO capture and upstream-ingest requests are validated by live
Pydantic models while clients rely on the checked-in OpenAPI contract. Route
coverage audits confirm endpoints and response policies, but they do not ensure
the accepted request shapes, array bounds, numeric ranges, or payload limits
match between those two schemas. A contract that lags runtime validation can
misstate what receives a purpose digest or persisted capture.

## Decision

CI compares the checked-in and live OpenAPI component schemas for
`RecordTurnRequest`, `IngestUpstreamRequest`, `CompletionPrepareRequest`, and
`CompletionRequest`. It recursively ignores generated `title` metadata and
normalizes OpenAPI 3.0 `nullable: true` to the equivalent OpenAPI 3.1 union.
All validation constraints and required fields remain part of the equality
check. Expand the audited set when new exact-purpose TITO request models are
introduced.

## Consequences

- TITO token bounds, strict nonnegative token IDs, aligned probability/mask
  constraints, bounded identifiers, and canonical ingest payload limit cannot
  silently drift between runtime and the published contract across capture and
  provider completion.
- Cross-field array alignment is described in the OpenAPI field metadata; the
  request model validator remains the enforcing control because OpenAPI cannot
  express equal lengths across these arrays.
- Schema changes must update the checked-in contract in the same change.
- This is repository contract evidence; it does not establish hosted deployment,
  provider qualification, source authority, or external deletion.
