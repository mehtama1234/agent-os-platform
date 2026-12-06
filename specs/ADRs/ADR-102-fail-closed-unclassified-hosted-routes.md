# ADR-102: Fail closed on unclassified hosted API routes

## Status

Accepted for staging and production.

## Context

The hosted purpose gate held data-bearing route prefixes and a few exact
operations, but returned `false` for any path outside those groups. A newly
registered API operation could therefore be hosted-accessible before the route
matrix classified its data and purpose behavior.

## Decision

- Default every staging and production operation to the hosted hold.
- Keep explicit exceptions for the checked-in synthetic CiteDesk fixture, the
  three exact-grant CiteDesk operations and their non-persistent prepare
  routes, and the named tenant/control routes in
  `HOSTED_ROUTE_CONTROL_ALLOWLIST`.
- Preserve the dynamic revoke and interrupt exceptions only for their
  single-record POST paths. Other operations under those prefixes remain held.
- Keep the route-matrix verifier responsible for ensuring every OpenAPI
  operation is classified in the contract and receives the expected runtime
  response.

## Consequences

Adding an API route cannot silently expose it in staging or production. The
route must be explicitly reviewed and added to an appropriate exception, or it
remains held. This does not claim that an allowlisted exact-purpose route has
external authority, provider qualification, or customer-data approval.
