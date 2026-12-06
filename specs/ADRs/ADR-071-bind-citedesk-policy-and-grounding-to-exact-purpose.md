# ADR-071: Bind CiteDesk policy and grounding operations to exact purpose grants

## Status

Accepted

## Context

Hosted CiteDesk policy resolution and claim grounding shared an earlier purpose
hold. The local routes could accept caller-supplied documents, but their grants
were not bound to the actual policy topic, timestamp, case ID, or claim set.
Tenant authentication and a document digest alone do not authorize those exact
evaluation operations.

## Decision

Add tenant-authenticated, non-persistent preparation routes for policy
resolution and grounding verification. Each returns a canonical digest over
its operation inputs and normalized source documents. Policy digests include
topic, `as_of`, optional case ID, and documents; grounding digests include the
complete claims and documents. Supplied documents are bounded to 100 entries,
and request fields have explicit size limits. The normalized grounding claim
snapshot is capped at 2 MB before canonical hashing on both preparation and
execution paths.

Both execution routes require a tenant-scoped active evaluation grant bound to
the exact source reference and prepared digest when caller-supplied documents
are used. The grant check and minimized per-use receipt are committed
atomically. Receipts identify the tenant, grant, operation, and snapshot digest;
they exclude source text, policy inputs, claims, and results. Withdrawal or
expiry blocks the next use. Authenticated requests cannot fall back to the
default corpus without an exact grant, and responses use `Cache-Control:
no-store`.

The two preparation and execution routes are released from the hosted route
hold in staging and production under the existing exact-purpose gate. Other
CiteDesk operations retain their current gate state. OpenAPI, the checked-in
contract, and the route matrix enumerate the precise released paths.

## Consequences

- Changes to topic, date, case identity, claims, or normalized documents
  invalidate the prepared grant.
- The workflow is local and deterministic; this ADR does not authorize external
  providers, persist source material, or establish source authority.
- The change does not establish partner authority, customer-data readiness,
  external deletion, calibrated quality, or M5 outcomes. Those remain explicit
  North Star gates.
- Synthetic tests establish software behavior only. Hosted account and partner
  evidence must be gathered by their owners before the corresponding gates can
  be marked satisfied.
