# ADR-023: Durable Cross-Product Trajectory Integrity Index

- **Status:** Accepted (repo-only implementation)
- **Date:** 2026-12-05
- **Related:** ADR-018, ADR-019, ADR-020, ADR-021, ADR-022, ADR-031

## Context

The trajectory integrity endpoint can recheck persisted evidence for ScottyStudio,
ForgeProof, CiteDesk, and VaultOps, but its report is transient. Operators cannot
retain a stable snapshot of exactly which manifest and product records were checked,
which verifier identity ran, or when. The M3 governed loop needs an auditable index
before any later evaluation or training work can be considered.

## Decision

Add a tenant-scoped immutable receipt store and authenticated API operations to
generate and retrieve receipts. Receipt creation loads the persisted manifest and
runs the existing server-side verifier. It accepts no submitted check results and
fails closed unless all four current product records match. The receipt binds the
canonical manifest digest, all four opaque record references and claimed digests and
versions, shared source-family lineage, reduced verifier results, verifier/schema
identity, and check time. A canonical receipt digest detects accidental or privileged
storage alteration.

Retrieval validates the stored receipt digest and reruns current checks. It reports
`currently_verified: false` after revocation, manifest drift, a changed or missing
product record, or a changed verifier result. The historical receipt remains an
immutable snapshot; it is not refreshed or silently upgraded. PostgreSQL forced RLS
and SQLite tenant filters enforce tenant isolation. Database triggers prevent
receipt updates and pre-expiry deletion. ADR-031 defines manifest-bound expiry;
after expiry, the supported owner purge deletes the receipt and appends a minimal
immutable tombstone containing only the random receipt ID, receipt digest, and
purge time.

Only safe metadata and verifier result codes are stored. Raw source/document text,
claims, prompt data, and provider payloads remain outside this index. Receipt
retention follows the underlying trajectory evidence lifecycle. Expired receipts
are not returned even before the scheduled purge; rows with missing or malformed
deadlines remain unavailable and require owner review.

## Consequences and limits

- The index is software evidence of record identity at a check time. It is not proof
  of external authority, semantic cross-product causality, legal consent, or truth.
- A submitted trajectory manifest is a proposal only. Client-declared consent
  timestamps and `independently_verified` flags cannot establish eligibility;
  local accounting reports keep the verified denominator at zero until a
  server-side verification context is implemented.
- Evaluation eligibility, training eligibility, model scoring, and hosted
  staging/production data routes remain disabled.
- The index is local/test only and uses synthetic fixtures. External evidence and
  partner qualification remain separate gates.
- A receipt may be historically valid but no longer current. Consumers must require
  both `receipt_integrity_valid` and `currently_verified` for a fresh identity check;
  neither field authorizes data use.

## Acceptance

Four-product synthetic receipt creation, digest verification, changed/revoked
evidence invalidation, fail-closed incomplete evidence, SQLite tenant isolation,
PostgreSQL forced-RLS and immutability, and persistent ineligibility are covered by
automated tests. The published OpenAPI contract documents create and retrieve
operations. The M3 roadmap remains incomplete until external authority, consent,
retention/deletion, and independent partner evidence gates are satisfied.
