# ADR-040: Hosted VaultOps write purpose gate

## Status

Accepted for implementation in the M3 purpose-gate phase.

## Context

VaultOps write-intent reads can expose charge and claim lineage. Refund execution
accepts source identifiers directly, and reconciliation can act on a prior
provider intent. Neither operation is bound to an exact tenant source digest and
purpose grant. A configured live provider adapter alone is not partner authority.

## Decision

In staging and production, fail closed on the VaultOps write-intent, execute,
reconcile, chaos, and reset routes until exact source-purpose authorization and
revocation fanout are enforced. Keep the tenant-scoped kill-switch GET and PUT
available to authenticated named operators so they can stop dispatch during the
hold. Document the hosted 503 responses in the API contract. Do not alter the
development simulation behavior.

## Consequences

Hosted read and write behavior remains unavailable even if a provider adapter is
configured; the current API has no verified source-grant binding for these
operations. Operators retain the durable stop control. The hold can be narrowed
only after positive, negative, tenant-isolation, and withdrawal tests prove the
exact scope, and after partner authority is present. This ADR does not qualify a
live adapter or authorize real refunds.

## Verification

Staging and production route-matrix tests require authentication and then verify
that data and mutation routes fail with 503. Separate positive tests verify both
kill-switch operations remain available to an authenticated named operator. The
live OpenAPI schema and checked-in contract both advertise 503 for held routes.

The M3 route-matrix test now enumerates every registered operation in the
customer-data product families, checks the live and checked-in 503 contracts,
and sends authenticated hosted requests through the gate. It retains explicit
exceptions for source revocation, tenant kill switches, and training-job
interrupts. The sweep also caught and fixed a missing hosted 503 in the ForgeProof
task-list contract.
