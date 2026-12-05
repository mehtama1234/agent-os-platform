# ADR-056: Gate TITO run reads on active exact-source grants

- **Status:** Accepted
- **Date:** 2026-12-05
- **Related:** ADR-019, ADR-054, ADR-055

## Context

Exact grants on new completion, capture, and ingest writes do not protect
previously stored payloads from read after a grant expires or is withdrawn.
Legacy unbound rows also remain in local databases for owner review. Hosted TITO
routes stay held, but local run summaries and detail reads previously returned
payloads without rechecking their bindings.

## Decision

Before either `/v1/tito/runs` read returns a run or derived telemetry, validate
every turn's exact `inference`, `provider_processing`, and `retention` bindings
against the tenant ledger. Each binding must match the turn's source reference
and digest and resolve to an active ledger record of the same purpose. Reject a
detail read with `403` and `Cache-Control: no-store` when any turn is unbound,
malformed, mismatched, expired, or withdrawn. Omit such runs from list results
and report only `excluded_unavailable_run_count`; never return their IDs or
payloads. Apply the same validation to process-local and durable turns.

Do not synthesize lineage for legacy rows. They remain in the owner retention
review inventory, and the route family remains at `503` in staging and
production.

## Consequences

- Grant expiry and withdrawal stop local reads even if a purge sweep has not
  run yet.
- A run requires active grants for every turn before its aggregate telemetry is
  readable. The turn sequence must start at zero and be complete; partial runs
  are neither returned nor reused for cache-stitching writes.
- This check does not delete local data, provider copies, backups, logs, or
  exports. ADR-054 remains responsible for application payload cleanup.

## Verification

Synthetic tests cover active reads, withdrawn-grant denial, no-store errors,
list exclusion without identifiers, durable restart behavior, and the hosted
503 matrix.
