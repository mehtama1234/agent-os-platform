# ADR-021: ForgeProof Evidence Integrity in M3

- **Status:** Accepted
- **Date:** 2026-12-05
- **Related:** ADR-014, ADR-016, ADR-018, ADR-019, ADR-020

## Context

The trajectory integrity endpoint can verify a persisted ScottyStudio run and VaultOps has a sealed adjudication receipt path. ForgeProof bundles are already persisted in the shared tenant database, but the trajectory verifier treats their references as unavailable. A manifest therefore cannot distinguish a real bundle from a caller-submitted digest, nor detect a changed locked test, inconsistent bundle row, tampered proof payload, or mismatched source-family reference.

The platform's governed loop requires stable lineage and server-side evidence checks before it can admit any record. Synthetic application checks can make progress without hosted sandbox access, partner records, or a legal consent decision, provided they do not imply those gates have passed.

## Decision

Give new ForgeProof bundles the version `forgeproof-proof.v1`. Bind the tenant, bundle's declared source-family ID, curated task ID, current locked-test digest, canonical diff, diff accounting, reproduction and locked-test outcomes, tamper result, and schema version into the proof digest. The source-family ID is an operator/caller-declared join key; recording and comparing it proves stored consistency only, not semantic identity across products.

The trajectory verifier checks the reference against the shared tenant-scoped `forgeproof_bundles` row and the current server-curated task catalog. It verifies:

1. The bundle ID, tenant, task, stored row digest, payload digest, and submitted reference agree.
2. The proof version is supported and the locked-test digest matches the current curated test.
3. Diff accounting and row metadata are consistent with the stored proof payload and current diff budget.
4. The declared source-family ID matches the trajectory reference.
5. The recorded sandbox outcome is represented explicitly as `verified` or `failed`; a valid record of a failed proof is never treated as a passing proof.

The verifier reports record integrity and the recorded sandbox outcome. It does not re-execute a sandbox, establish external source authenticity, prove semantic cross-product linkage, or make a trajectory independently verified. Overall evaluation and training eligibility remain false. Staging and production purpose-consent gates remain unchanged.

Legacy ForgeProof bundles without the versioned contract are not verifiable through this M3 path. No migration is required because the version and lineage fields live in the existing payload; old records remain stored subject to existing retention policy but fail closed as unsupported evidence.

## Consequences

- One product has a complete stored-record integrity path from synthetic verification through tenant-scoped persistence to trajectory integrity reporting.
- PostgreSQL RLS remains the boundary for reads; the verifier also filters by authenticated tenant in SQL.
- Proof bundle integrity is distinct from a successful candidate outcome and from independent adjudication.
- The proof bundle contains a candidate diff and currently has no general retention/erasure worker. Hosted ForgeProof access remains disabled until purpose, retention, and sandbox qualification gates are met.
- CiteDesk verification, common cross-product source-family authority, evidence deletion fanout, and overall trajectory eligibility remain open.

## Acceptance gates

1. A synthetic ForgeProof verification produces a versioned shared-store bundle that the trajectory integrity API verifies against the current curated task and locked-test digest.
2. Tampered payloads, changed task/test identity, incorrect source-family joins, unsupported versions, inconsistent metadata, and failed sandbox outcomes are reported distinctly and fail closed.
3. Tenant isolation is tested in SQLite API integration and PostgreSQL with the restricted application role and RLS.
4. Overall trajectory evaluation/training eligibility stays false and hosted purpose gates remain active.
5. The OpenAPI contract, roadmap, and retention notes describe the new field and its evidence limits.
6. Full acceptance/integration tests, PostgreSQL 17 CI, smoke, build, and E2E pass using synthetic data only.
