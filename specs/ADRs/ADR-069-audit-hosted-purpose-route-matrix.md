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
At the time of this ADR, every other route in the protected data-bearing
namespaces remained held until its own exact-purpose controls were reviewed
and classified. Later exceptions are recorded by the route-specific ADRs.
The write-safe trajectory revocation, VaultOps kill switch, and RL-job
interruption remain available. Staging and production use equivalent route
rules. Local development intentionally bypasses the hosted hold for synthetic
fixtures; this is not a hosted qualification.

## Consequences

- Adding a route to a protected namespace automatically adds it to the matrix.
- The audit rejects explicit classifications that refer to missing live or
  contract operations, and rejects an operation listed in more than one
  explicit class. This catches stale and conflicting allowlist entries in
  addition to uncovered routes.
- A route or method policy change requires updating the exception or coverage
  expectation alongside its exact-purpose controls.
- The static CiteDesk corpus is synthetic fixture content. Query, policy, and
  grounding operations require request-time exact-purpose authorization;
  preparation routes are non-persistent and return no-store responses. The
  query's no-grant demo exception is limited to the checked-in default question,
  default hop limit, no caller-supplied documents, and no source-family binding;
  any other query scope requires the exact evaluation grant.
- Policy and grounding grants bind the complete operation snapshot, as specified
  by ADR-071. Persisted-evidence create/read routes remain held under ADR-072/073;
  ADR-112 releases evidence digest preparation and ADR-113 releases tenant-local
  purge controls without making stored evidence readable or writable.
- This proves application policy coverage only. It does not qualify live
  consent, hosted operations, partner authority, or external deletion.
- No hosted gate is relaxed by this decision.
