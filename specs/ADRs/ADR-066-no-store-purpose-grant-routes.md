# ADR-066: Prevent caching purpose grant responses

## Status

Accepted

## Context

Purpose grant responses contain tenant-scoped source references, source digests,
agreement locators, expiry, and withdrawal state. The single-grant read and
withdrawal routes already returned `Cache-Control: no-store`, but grant creation
and listing did not. A cache could therefore retain consent ledger details after
the request completed.

## Decision

Apply `Cache-Control: no-store` to every response under `/v1/consents/grants`,
including authorization and validation errors. Declare the header on all success
responses in the generated API and checked-in OpenAPI contract. Preserve the
existing tenant and named-grantor authorization rules.

## Consequences

- Grant creation, listing, lookup, and withdrawal responses cannot be stored by
  compliant HTTP caches.
- OpenAPI parity and integration checks protect the response contract.
- This is a local privacy control; it does not establish partner authority,
  hosted grant correctness, or external deletion.
