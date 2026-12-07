# ADR-112: Release no-store CiteDesk evidence preparation

- **Status:** Accepted (repo-only route release)
- **Date:** 2026-12-06
- **Related:** ADR-069, ADR-071, ADR-072, ADR-103, ADR-110

## Context

`POST /v1/citedesk/pilot/evidence/prepare` normalizes a caller-supplied document
snapshot and computes the authorization digest needed to request the separate
evaluation and retention grants for persisted CiteDesk evidence. It does not
write the source documents, claims, evidence record, or purpose-use receipt. The
route requires tenant authentication, verifies any body tenant matches the
authenticated owner, verifies the snapshot is an active registered CiteDesk
family member, and marks every response `Cache-Control: no-store`. The storage
path enforces this same family/member rule before it writes.

The route remained under the broad staging/production `503` gate even though
the other CiteDesk preparation endpoints are available for grant preparation.
Keeping this digest-only operation closed prevented hosted users from obtaining
the exact digest needed to request the grants that authorize the later
persisted-evidence operation.

## Decision

Classify the evidence preparation endpoint as `prepare_only` in the hosted route
policy. Keep the persisted-evidence create, read, and cleanup routes under the
existing hosted hold. Publish the preparation endpoint's actual response
contract without a hosted-gate `503`; retain the tenant mismatch `403`, input
validation `422`, and no-store response header.

## Consequences

- Hosted authenticated tenants can compute the exact source and authorization
  digests required to request purpose grants only for an active registered
  source-family member.
- No persisted evidence or purpose-use receipt is created by this route.
- Persisted evidence storage and retrieval remain held pending the previously
  identified external authority, retention, and deletion qualification.
- This route release is repository policy only; it does not establish source
  authority, customer permission, or hosted deployment evidence.

## Acceptance

1. The route matrix classifies this endpoint as preparation-only in staging and
   production.
2. The OpenAPI operation remains tenant-authenticated and documents no-store,
   validation, tenant-mismatch, and family-registration responses without a
   hosted-hold `503`.
3. The endpoint continues to return only the prepared digests and counts; it
   does not persist an evidence record or purpose-use receipt.
4. Persisted-evidence create/read routes remain hosted-held; cleanup controls
   are separately covered by ADR-113.
