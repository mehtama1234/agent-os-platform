# ADR-115: Enforce hosted route matrix in CI

- **Status:** Accepted (repo-only assurance)
- **Date:** 2026-12-06
- **Related:** ADR-069, ADR-108, ADR-110

## Context

The staging and production hosted route audit checks that every registered live
API operation has a checked-in contract classification, that response codes
and no-store headers are represented, and that exact-purpose/preparation routes
declare authorization failures. Every classified hosted exception is
tenant-authenticated, including synthetic fixtures, exact-purpose and
preparation routes, explicit controls, and dynamic trajectory-revocation/RL-
interrupt controls. Each needs a declared `401` response to distinguish
missing credentials from a successful or held operation. The audit runs as
part of the M4 synthetic
rehearsal, but CI did not invoke it as a dedicated check. A route added or
changed in a pull request should not depend on a manually launched rehearsal to
detect contract drift.

## Decision

Run `scripts.audit_hosted_route_matrix` for both staging and production in the
backend CI job. Any operation/contract mismatch or missing route requirement
fails the job. Keep the audit scoped to repository API/OpenAPI and checked-in
policy state. No-store route responses must reference a header schema whose
value is fixed to `no-store`; header presence or an example value alone is not
enough. The generated OpenAPI replaces weaker per-route cache-control metadata
with the shared fixed-value header contract. This does not probe a deployed
service or establish hosted runtime behavior.

## Consequences

- Hosted route contract drift is surfaced on every pull request and push to
  `main`.
- Every tenant-authenticated hosted exception declares a no-store `401`
  contract, including synthetic fixtures and exact-purpose/preparation routes.
- The classifier remains fail-closed for unclassified hosted routes.
- Passing CI demonstrates source-level route coverage only. It does not prove
  deployed headers, authentication behavior, account configuration, external
  authority, retention, or deletion.

## Acceptance

1. CI runs the audit once for staging and once for production.
2. A finding in either matrix fails the backend job.
3. Every classified tenant-authenticated exception, including synthetic,
   exact-purpose, preparation, explicit control, and dynamic revocation/
   interrupt routes, declares a no-store `401` response in live OpenAPI and
   the checked-in contract.
4. The M4 rehearsal continues to emit its own audit receipts for the selected
   commit; CI and rehearsal reports remain distinct evidence.
5. Both matrices reject a no-store response whose Cache-Control schema does not
   constrain its value to `no-store`.
