# ADR-110: Audit no-store error responses in the hosted route matrix

- Status: Accepted
- Date: 2026-12-06

## Context

The hosted route matrix required cache-control headers on successful responses
for no-store routes and on held 503 responses. It did not inspect other error
responses. Exact-purpose and preparation routes also did not have an explicit
matrix requirement for declaring their 403 authorization response.

## Decision

For every live or checked-in OpenAPI operation classified as no-store, every
declared response code must include `Cache-Control`. Exact-purpose and
preparation-only operations must declare a 403 response in both the live
OpenAPI and checked-in contract. The existing requirement that these allowed
operations not declare the held 503 response remains unchanged.

## Consequences

The hosted route audit now catches missing cache controls on error responses
and incomplete authorization response declarations. This is a contract check;
it does not verify deployed runtime headers or authorize a held route.
