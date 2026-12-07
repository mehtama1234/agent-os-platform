# ADR-184: Audit exact-purpose route handler authorization

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-069, ADR-072, ADR-115

## Context

The hosted route matrix checked that an exact-purpose route appeared in the
allowlist and OpenAPI contract, but that did not establish that its handler
actually invoked an exact-purpose authorization path. A future allowlist edit
could therefore release a route whose handler had lost its authorization call.

## Decision

The route audit parses the CiteDesk route declarations and requires every
exact-purpose hosted route handler to visibly call `authorize_query` or
`authorized_documents`. The audit fails closed when the route declaration or
authorization call cannot be found. Existing hosted route classifications and
runtime controls are unchanged.

## Consequences

Staging and production route audits now detect allowlist-only CiteDesk
releases. This is a source-level structural check: it does not prove runtime
behavior or replace exact-purpose grant, snapshot, and tenant authorization
checks. Those remain enforced by the handler and consent store.
