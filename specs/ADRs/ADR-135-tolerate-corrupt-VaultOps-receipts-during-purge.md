# ADR-135: Tolerate corrupt VaultOps receipt payloads during purge

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-043, ADR-076, ADR-133

## Context

VaultOps receipt retention, withdrawal, and study deletion paths preserve
digest-only tombstones. Several paths read `source_family_id` and
`receipt_version` with mapping access before deleting the payload. A corrupt
JSON scalar or a malformed metadata field could raise during cleanup and leave
the receipt and study undeleted, even when an owner-authorized purge was
required.

## Decision

Use one fail-safe extractor for tombstone lineage metadata. Accept only mapping
payloads, a non-empty trimmed UTF-8 source-family identifier without NUL bytes
within the store's bound, and the two supported receipt versions. For malformed
payloads or fields, write empty minimized lineage strings while retaining a
stored receipt digest only when it verifies against the payload. If the stored
digest is malformed or mismatched, derive a valid SHA-256 from the serialized
payload for the tombstone. In the inactive-grant dry-run/apply path, classify
malformed lineage or digest mismatches for owner review; cleanup of an
explicitly inactive receipt can still tombstone and delete it. Never infer a
family ID or receipt version from malformed content.

## Consequences

Corrupt receipt JSON no longer blocks an authorized purge transaction, and the
tombstone stores a payload-matching digest without copying unbounded or malformed
metadata. An empty source-family/version marker indicates that the original
binding could not be safely retained. A derived digest supports no-reuse and
identifies the serialized payload; it does not recover provenance
or verify external deletion. Receipt reads convert non-canonical or invalid
Unicode payloads into an integrity conflict rather than leaking an encoding
exception. Source-family withdrawal accounting counts every
receipt actually removed when deleting a matching study, including corrupt
rows; orphan receipt-only cleanup still requires a receipt that identifies the
withdrawn family.
