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
exercise each method/path pair in staging and production with tenant
authentication. Protected operations must return 503 with `Cache-Control:
no-store`. Hosted CiteDesk
exceptions are the fixed, checked-in synthetic corpus read, query execution
under ADR-070's exact evaluation grant, policy resolution and grounding
verification under ADR-071's full operation snapshots, and their non-persistent
preparation routes. These routes remain tenant-authenticated and `no-store`.
The write-safe trajectory revocation, VaultOps kill switch, and RL-job
interruption remain available. Staging and production use equivalent route
rules. Local development intentionally bypasses the hosted hold for synthetic
fixtures; this is not a hosted qualification. Every other route in the
protected data-bearing namespaces remains held until its own exact-purpose
controls are reviewed and classified.

## Consequences

- Adding a route to a protected namespace automatically adds it to the matrix.
- A route or method policy change requires updating the exception or coverage
  expectation alongside its exact-purpose controls.
- The static CiteDesk corpus is synthetic fixture content. Query, policy, and
  grounding operations require request-time exact-purpose authorization;
  preparation routes are non-persistent and return no-store responses.
- Policy and grounding grants bind the complete operation snapshot, as specified
  by ADR-071. Persisted CiteDesk evidence routes remain held under ADR-072/073.
- This proves application policy coverage only. It does not qualify live
  consent, hosted operations, partner authority, or external deletion.
- No hosted gate is relaxed by this decision.
