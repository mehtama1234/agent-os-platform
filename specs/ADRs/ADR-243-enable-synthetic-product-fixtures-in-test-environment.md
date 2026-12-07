# ADR-243: Keep synthetic product fixtures usable in test mode

- Status: Accepted
- Date: 2026-12-06

## Context

The browser E2E server uses authenticated tenant fixtures, a mock policy, and a
fixture sandbox. Authentication is needed to exercise tenant isolation, but
several local product routes treated the mere presence of tenant credentials as
proof that the request was hosted. That made the test fixtures hit hosted
503 gates. Closed-Loop's deterministic preset also had no source family, while
its hosted path correctly requires exact evaluation and retention grants.

## Decision

Closed-Loop remains held for staging/production and authenticated development
traffic. In development/test, a source-free Closed-Loop run is permitted only
when both mock policy and fixture sandbox are explicitly configured. All other
source-bound runs continue to require registered source families and active
exact-purpose grants.

ForgeProof receives the per-tenant retention policy already parsed and
validated by application startup, so its verifier uses the same configuration
as the API runtime. The Playwright server explicitly sets `AGENT_ENV=test`.
Hosted staging and production routes remain fail-closed; authenticated
development traffic retains its existing hold unless it is the explicit
synthetic fixture environment.

## Consequences

Authenticated local fixtures can exercise deterministic product workflows
without changing tenant-auth checks. This exception is limited to the explicit
mock/fixture environment. Hosted deployments continue to require the platform's
purpose-bound authorization and external readiness evidence.
