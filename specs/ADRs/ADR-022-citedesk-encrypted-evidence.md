# ADR-022: Encrypted CiteDesk Source Evidence in the Governed Trajectory

**Status:** Accepted for repo-owned synthetic implementation  
**Date:** 5 December 2026

## Context

CiteDesk resolves temporal source revisions and verifies claims against verbatim spans, but its corpus and results were transient. A trajectory reference could therefore name a digest without a persisted source artifact that the server could recover and check. Persisting raw source text without a defined privacy boundary, exact-purpose grants, retention, and deletion would expand the risk surface and contradict the data-retention roadmap.

## Decision

Add a versioned CiteDesk evidence record in the shared database. The caller first obtains the canonical source-snapshot digest, then must provide active tenant-scoped `evaluation` and `retention` grants bound to the exact source reference and digest. The evidence writer verifies claim grounding and that each cited source revision is effective at the declared case time. It encrypts source documents, claims, and verification results with AES-256-GCM; tenant, evidence ID, and schema version are authenticated as associated data. Plaintext source content is never stored in the relational row. The record binds source family, source digest, grant IDs, temporal identity, receipt digest, and retention deadline.

Trajectory verification loads the tenant-scoped ciphertext only while both exact-source grants remain active and retention has not expired. It decrypts, recomputes the source and receipt digests, reruns verbatim and temporal grounding checks, and compares the declared source-family binding. Any missing, malformed, tampered, stale, purged, expired, withdrawn, cross-tenant, or mismatched artifact fails closed. The citation result may be integrity-matched while semantic grounding failed; those statuses are reported separately.

Purpose withdrawal immediately clears matching CiteDesk ciphertext and leaves an immutable-identity tombstone. Operators may also purge one artifact or run a tenant-scoped expiry/inactive-grant purge. PostgreSQL uses forced RLS; SQLite uses tenant-filtered repository methods and test parity. Artifact encryption keys are supplied outside the repository. Losing the configured key makes remaining ciphertext unrecoverable.

## Consequences and limits

- The source document, claim text, and verified spans are recoverable only within the encrypted artifact boundary and only under active exact-purpose grants.
- The receipt proves that this application stored and rechecked this content. It does not establish external source authenticity, legal authority, cross-product semantic identity, independent adjudication, or customer outcome.
- At this ADR's adoption, hosted CiteDesk routes remained at 503. Later decisions ADR-070/071/092/112/113 release only exact-purpose query/policy/grounding routes, their non-persistent preparation routes, evidence digest preparation, and tenant-authenticated local purge/retention cleanup. Persisted-evidence create/read and unclassified product operations remain held. Training and evaluation eligibility remain false. Software fixtures are synthetic and do not authorize partner data.
- Key rotation and external key-management integration, provider/backup deletion, and full tenant-erasure fanout remain operational work. The operator must retain the configured key for as long as encrypted artifacts remain.

## Acceptance evidence

1. Exact evaluation and retention grants are checked at write and read; grant withdrawal immediately purges ciphertext.
2. AES-GCM tenant/version binding rejects ciphertext moved between tenants or altered in storage.
3. The verifier recomputes source and receipt digests, temporal eligibility, claim grounding, and source-family linkage from persisted records.
4. SQLite and PostgreSQL tests cover tenant isolation, purpose failures, tampering, expiry/withdrawal, and artifact tombstones.
5. A matching CiteDesk record does not make a trajectory independently verified, evaluation eligible, or training eligible.
