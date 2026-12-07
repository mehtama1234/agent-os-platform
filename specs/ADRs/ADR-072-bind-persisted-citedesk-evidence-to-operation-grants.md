# ADR-072: Bind persisted CiteDesk evidence to exact operation grants

## Status

Accepted

## Context

CiteDesk evidence preparation and storage previously bound evaluation and
retention grants only to the normalized source-document digest. The persisted
operation also consumes claims, a temporal cutoff, source-family identity, and
the requested retention deadline. Reusing a document-only grant could therefore
authorize a materially different evidence artifact.

## Decision

Preparation now requires the complete evidence operation and returns a
canonical digest covering source reference, source-family ID, normalized
documents, claims, normalized `as_of`, and normalized `retention_until`. The
separate `source_documents_sha256` remains the source-lineage digest. New
encrypted evidence records store both values; evaluation and retention grants
must match the operation digest. A record's read path rechecks those exact
grants and the independent verifier recomputes both digests before accepting
the evidence.

Every persistence attempt records minimized use receipts for both grants, with
the operation digest and the configured per-tenant audit retention deadline.
The encrypted evidence schema advances to v2. Existing v1 rows have no
operation binding and are not served: access or the owner inactive-grant sweep
purges them to `legacy_snapshot_unbound` tombstones. The migration adds the
nullable digest field to preserve those tombstones and updates immutability
guards so the digest cannot be rewritten during purge.

After inserting a new artifact, the store rechecks both grants and tombstones
the artifact before returning if a grant was withdrawn or expired during the
write. Evidence reads also check source-family withdrawal state and purge the
ciphertext before returning it, covering the interval between the registry's
withdrawal commit and its fanout cleanup.

The persisted-evidence create and read routes remain held. ADR-112 separately
releases `/evidence/prepare` as an authenticated, no-store digest-preparation
operation; it does not persist evidence or record purpose use. This ADR
establishes exact local authorization and audit semantics; it does not qualify
source authority, account retention decisions, customer data, external-copy
deletion, or hosted persisted-evidence operation. Hosted release of those
persisted routes requires the independent external gates already listed in the
platform goal.

## Consequences

- Changing claims, `as_of`, source-family identity, documents, or retention
  deadline invalidates both purpose grants.
- The source-family registry continues to bind the source-document digest;
  operation authorization and source lineage retain distinct digests.
- Synthetic persistence, mutation, revocation, and trajectory-verifier tests
  prove software behavior only.
