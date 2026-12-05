# ADR-069: Audit the hosted purpose-gate route matrix

## Status

Accepted

## Context

The hosted purpose middleware intentionally returns 503 for APIs that can read,
accept, derive, or persist partner data until exact-purpose controls are proven
for those paths. Its path matcher had lived inside the app factory and the
existing tests covered only a small sample of protected routes. A new route
could therefore be added beneath a data-bearing router without an explicit
matrix test or documented safe-control exception.

## Decision

Keep the hosted path policy in a pure, testable route classifier used by the
middleware. Build the route matrix from the actual registered FastAPI routes and
exercise each method/path pair in staging with tenant authentication. Protected
operations must return 503 with `Cache-Control: no-store`. Exact exceptions are
the fixed, checked-in CiteDesk synthetic corpus read and the query-preparation
and exact-grant-controlled query routes defined by ADR-070. Both CiteDesk
read/query responses are tenant-authenticated and `no-store`. The write-safe
trajectory revocation, VaultOps kill switch, and RL-job interruption remain
available. The same route-specific rules apply in local development, while
staging and production stay equivalent and fail closed for every other route in
the protected data-bearing namespaces.

## Consequences

- Adding a route to a protected namespace automatically adds it to the matrix.
- A route or method policy change requires updating the exception or coverage
  expectation alongside its exact-purpose controls.
- The static CiteDesk corpus is synthetic fixture content; this exception does
  not apply to requests containing user-supplied questions, claims, or documents.
- Query preparation and exact request-time evaluation authorization are defined
  and tested by ADR-070.
- This proves application policy coverage only. It does not qualify live
  consent, hosted operations, partner authority, or external deletion.
- No hosted gate is relaxed by this decision.
