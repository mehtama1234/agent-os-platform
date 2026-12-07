# ADR-103: Audit hosted route and contract parity

## Status

Accepted for repository-owned release evidence.

## Context

ADR-102 makes unclassified hosted operations fail closed, but the route set and
checked-in OpenAPI contract can still drift independently. A static read-only
audit is needed to enumerate every operation, show its staging/production
classification, and check the route's documented hold and cache behavior.

## Decision

- Add `scripts.audit_hosted_route_matrix` to compare live FastAPI OpenAPI
  operations with `specs/contracts/openapi.yaml` for staging and production.
- Require every operation to exist in both surfaces. Held operations must
  declare a `503` with `Cache-Control`; exact-purpose and prepare-only routes
  must omit the hold response and declare `no-store` success responses.
- Emit a JSON matrix with classification counts, route entries, response
  codes, and findings. Exit nonzero for any drift or missing policy evidence.
- Run the audit for both hosted environments as a stage of the M4 synthetic
  rehearsal; retain only command/output digests in that protected receipt.

## Consequences

The route inventory is reviewable on its own and becomes a reproducible M4
release-rehearsal stage. The audit checks OpenAPI metadata only; the separate
synthetic HTTP route-matrix rehearsal continues to verify runtime responses.
Neither artifact establishes external source authority or permits a held route
to be enabled.
