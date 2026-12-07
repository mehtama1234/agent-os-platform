# ADR-113: Release tenant-scoped CiteDesk cleanup controls

- **Status:** Accepted (repo-only route release)
- **Date:** 2026-12-06
- **Related:** ADR-019, ADR-069, ADR-072, ADR-110, ADR-112

## Context

CiteDesk persisted-evidence create and read routes remain held in staging and
production pending external source authority, approved retention, and deletion
qualification. The same broad hold also blocked a tenant from deleting one of
its own evidence records or running the store's expiry/inactive-grant cleanup.
Both operations are tenant-scoped, return no evidence payload, and leave
digest-only tombstones. Blocking these controls would prevent hosted tenants
from exercising local withdrawal and retention cleanup while other data routes
remain unavailable.

## Decision

Add the single-record evidence delete and tenant retention-purge operations to
the hosted control allowlist. Keep authentication and tenant ownership checks,
apply the existing `/v1/citedesk/pilot` no-store policy to every response, and
document storage-configuration failures separately from hosted purpose holds.
The single-record delete returns 404 for missing/already-purged records. The
retention purge removes only records whose bound retention deadline expired or
whose exact purpose grants are inactive.

All evidence create/read routes remain held. Cleanup is limited to this
application store: it does not claim deletion from provider systems, backups,
logs, or exports, and it does not qualify external source authority or customer
retention approval.

## Consequences

- Tenant owners have a hosted, local-store path for direct purge and expired or
  inactive-grant cleanup while data access remains held.
- Responses contain only operation status and minimized counts/digests; they
  never return stored source text or claims. Cleanup does not need the artifact
  encryption key.
- Tenant deletion cannot be represented as complete external deletion. The M4
  evidence packet still needs actual provider, backup, log, and export outcomes.
- Tests and route matrices describe the routes as explicit controls, but this
  ADR does not claim hosted execution evidence.

## Acceptance

1. The hosted route policy classifies single-record delete and retention purge
   as explicit controls in staging and production.
2. OpenAPI documents no-store responses and configuration/missing-record
   outcomes rather than describing these operations as held at 503.
3. Cross-tenant access remains prevented by the authenticated tenant identity
   supplied to the evidence store.
4. Evidence creation and reads remain under the hosted hold.
