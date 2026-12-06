# ADR-078: Prevent caching VaultOps study responses

## Status

Accepted

## Context

VaultOps study responses can contain support and billing evidence, routing
judgments, finance outcomes, and their receipt digests. Study dependencies set
`Cache-Control: no-store` on ordinary success paths, but the shared middleware
did not cover the complete study route prefix, and the response contract did
not declare the header for each response. A handled authorization, retention,
validation, or conflict response could therefore have different cache behavior
from the corresponding successful operation.

## Decision

- Apply `Cache-Control: no-store` in the shared HTTP middleware to every
  `/v1/vaultops/studies` response, including handled errors and the hosted
  purpose-gate response.
- Declare the header for all study route success statuses and common
  authorization, validation, conflict, retention, and hosted-hold responses in
  the generated API and checked-in OpenAPI contract.
- Preserve the existing role separation, exact purpose checks, and hosted
  `503` hold.

## Consequences

- Study evidence and adjudication responses cannot be stored by compliant
  HTTP caches.
- This is a response privacy control only. It does not authenticate source
  evidence or clear partner authorization, hosted readiness, retention, or
  deletion gates.
