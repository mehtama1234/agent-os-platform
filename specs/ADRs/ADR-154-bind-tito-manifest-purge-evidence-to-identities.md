# ADR-154: Bind TITO manifest purge evidence to identities

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-147, ADR-151, ADR-153

## Context

TITO manifest purge operations returned counts but did not identify the reviewed, deleted, and unresolved sets with stable digests. An owner could not compare a dry-run candidate set with the later apply result. Expiry deletion also did not condition on the manifest authorization digest, so a concurrent row change could be hidden by count-only output.

## Decision

Each expired, inactive-grant, explicit grant-withdrawal, and family-withdrawal purge returns tenant-bound SHA-256 digests for candidate, purged, and review manifest IDs, while keeping IDs out of reports. Apply deletes condition on tenant, manifest ID, and authorization digest and aborts the transaction if exactly one row was not removed. The grant-withdrawal response exposes these digests as no-store headers; family-withdrawal results expose digest-only fields.

## Consequences

Owners can compare protected dry-run/apply evidence without placing source IDs in repository logs. Concurrent drift fails the purge transaction instead of producing a false successful count. The digests attest only to local manifest identities and deletion attempts; they do not prove deletion of capture payloads or external copies.
