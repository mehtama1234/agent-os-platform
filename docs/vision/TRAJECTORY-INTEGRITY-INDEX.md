# Trajectory Integrity Index (ADR-023)

The integrity index makes a point-in-time record of the existing four-product
trajectory checks. It is an audit artifact for local/test and CI workflows; a receipt
does not admit evidence into scoring, evaluation, or training.

## API

- `POST /v1/trajectories/{trajectory_id}/integrity/receipts` loads the tenant's stored
  manifest and runs all current server-side product verifiers. The request has no
  client-supplied report. The API returns `409` if any product is missing, stale,
  revoked, expired, withdrawn, mismatched, or unavailable.
- `GET /v1/trajectories/{trajectory_id}/integrity/receipts/{receipt_id}` checks the
  stored receipt digest and reruns current checks. `receipt_integrity_valid` means
  the historical snapshot is intact. `currently_verified` means the current evidence
  still matches that snapshot. Revocation, missing or changed records, or an altered
  manifest sets `currently_verified` to false.

Both operations require tenant authentication and use the hosted trajectory gate:
staging and production continue to return `503`. PostgreSQL forced RLS and
SQLite tenant filters scope records. Database triggers reject update and deletion.

## Receipt contents and retention

Receipts contain canonical manifest and record digests, opaque record identifiers,
versions, product-level verifier status codes, source-family identity, verifier and
schema versions, and check time. The index excludes source/document text, claims,
review explanations, prompts, and provider payloads. A verifier reason is a bounded
code, not user-supplied text.

Receipts are immutable and currently have no expiry or purge operation. Until a
retention horizon and compatible archival or cryptographic-erasure policy are
defined, this index is limited to synthetic local/test data. Retrieval is a current
record-identity check only; external authority, semantic linkage, legal consent, and
authorization remain independent gates.
