# ADR-054: Purge TITO payloads on grant invalidation

- **Status:** Accepted
- **Date:** 2026-12-05
- **Related:** ADR-019, ADR-047, ADR-053, ADR-055

## Context

ADR-053 binds TITO completion dispatch to exact `inference`,
`provider_processing`, and `retention` grants and records those bindings with
the durable turn. Grant checks block future dispatch and cached retries after
withdrawal, but the token and provider response payloads already stored in the
application database also need a deletion path.

## Decision

The purpose-grant withdrawal route immediately scrubs TITO turn payloads bound
to a withdrawn inference, provider-processing, or retention grant. The
tenant-scoped owner retention command also detects inactive or expired grants
and purges matching turns in dry-run/apply mode. Before deletion, each of the
three bindings must resolve to a ledger record with matching purpose, source
reference, and digest. The purge rechecks the current stored row under tenant
context, then atomically replaces its payload with `{}`, marks the turn and
completion intent purged, and clears any successful local provider response
payload linked through the exact upstream request ID.

The turn key, completion request hash, and upstream request identity remain as
no-resample tombstones. Reports expose counts and hashes of affected keys only.
Unbound, partial, malformed, or mismatched lineage is listed for owner review
and left untouched. At this decision's adoption, caller-asserted
`/v1/tito/turns` and `/v1/tito/ingest` records were not grant-bound; ADR-055
closes the new-write gap. Legacy rows remain review-only.

## Consequences

- A grant withdrawal removes matching local turn and provider-response payloads
  before the withdrawal request returns.
- Expired grants are covered by the owner-run retention purge; the dry run is
  read-only and apply preserves no-resample identities.
- This does not delete upstream provider copies, backups, logs, or exports.
  Legacy unbound capture/ingest rows still require owner review and remain
  closed for hosted use.

## Verification

Unit and integration tests verify dry-run/apply behavior, exact binding checks,
tenant scoping, immediate withdrawal cleanup, linked provider response
scrubbing, no-resample tombstones, unbound-row review, and OpenAPI/hosted-gate
parity. Fixtures are synthetic.
