# ADR-055: Exact purpose grants for TITO capture and ingest

- **Status:** Accepted
- **Date:** 2026-12-05
- **Related:** ADR-019, ADR-053, ADR-054

## Context

ADR-053 protects provider dispatch, and ADR-054 removes locally stored payloads
when a bound grant is withdrawn or expires. The local `/v1/tito/turns` and
`/v1/tito/ingest` routes still accepted caller-asserted payloads without those
bindings, leaving new rows outside request-time authorization and cleanup.

## Decision

Add `/v1/tito/turns/prepare` and `/v1/tito/ingest/prepare` to compute a canonical
digest over the normalized operation and payload without persisting TITO data.
Each corresponding write requires separate active `inference`,
`provider_processing`, and `retention` grants bound to the tenant, opaque source
reference, and exact digest. Successful rows retain those bindings and identify
the source digest; responses use `Cache-Control: no-store`. Grant checks happen
before loading prior turns or mutating the TITO store. Changing any request field
requires new grants. Withdrawal and owner-run expiry cleanup use ADR-054's
exact-ledger verification and no-resample tombstones.

Keep every TITO route, including both prepare routes, at `503` in staging and
production. The prepare route produces a digest only; it does not validate the
external agreement or provide a customer data path. Do not infer bindings for
legacy rows that predate this decision; leave them in minimized owner review.

## Consequences

- New local synthetic capture and ingest writes are traceable to three exact
  purpose grants and participate in application-side revocation cleanup.
- Existing unbound records remain review-only. Provider copies, backups, logs,
  and exports need separate deletion evidence.
- Repository checks do not qualify an external provider or authorize hosted
  collection.

## Verification

Synthetic tests cover preparation, all three exact grant checks, digest mismatch
rejection, tenant isolation, withdrawal fanout, OpenAPI parity, and the staging
and production 503 matrix. These checks establish software behavior only.
