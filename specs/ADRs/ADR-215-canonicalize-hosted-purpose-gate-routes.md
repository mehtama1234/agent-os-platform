# ADR-215: Canonicalize hosted purpose-gate routes

## Status

Accepted

## Context

The hosted purpose gate runs in HTTP middleware before FastAPI resolves a
parameterized route. It therefore sees concrete paths such as
`/v1/consents/grants/<grant-id>`, while the explicit control policy and audited
route matrix use templates such as `/v1/consents/grants/{grant_id}`. Treating
those concrete paths as unclassified fails closed with 503 even for authorized
control operations. The same blanket fallback intercepted public deployment
liveness and readiness probes before they could return their tenant-free
responses.

## Decision

Before purpose classification, match concrete paths against parameterized
templates in the explicit hosted route classifications and evaluate the
canonical template. Keep `/healthz` and `/readyz` public for GET requests; they
expose only process and dependency health and are required by deployment
probes. Preserve the fail-closed default for all other unclassified hosted
paths.

## Consequences

Parameterized authorization, revocation, and control routes now follow the
same policy that the static route audit reviews. Deployment probes remain
available without tenant credentials. New application routes continue to be
held until explicitly classified.

## Validation

`python scripts/audit_hosted_route_matrix.py --environment production` reports
96 live operations, 96 contract operations, and no findings. The dry-run pilot
smoke passes its liveness, tenant isolation, and auth checks. The full pytest
and Playwright suites still have failures under review;
no live provider or hosted deployment evidence is claimed.
