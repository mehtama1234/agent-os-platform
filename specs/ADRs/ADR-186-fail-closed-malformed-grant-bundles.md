# ADR-186: Fail closed on malformed grant bundles

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-117, ADR-133, ADR-185

## Context

Bundle authorization compared several untrusted Python values against sets
before validating their types. Values such as a list in the `purpose` or
`product` field could raise `TypeError` instead of returning a denied result.
Source references also lacked the ledger's 256-character boundary.

## Decision

Bundle authorization now type-checks `product` and each purpose before set
membership, requires `record_use` to be a real boolean, and bounds each source
reference to 256 characters. Existing digest, grant identity, and exact purpose
set checks remain in place.

## Consequences

Malformed bundle values fail closed before persistence instead of surfacing as
an internal error. Existing callers use validated scalar values; the new checks
also protect future callers at the ledger boundary.
