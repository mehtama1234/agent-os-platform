# ADR-254: Multi-Product TITO Verifier Outcome Adapters (ForgeProof & CiteDesk)

- Status: Accepted
- Date: 2026-12-07

## Context

Plane 3 TITO training manifests (`packages/plane3_flywheel/tito_training.py`)
currently resolve verifier-backed outcome receipts only for VaultOps finance
outcomes (`TitoTrainingOutcomeReference` and `resolve_vaultops_finance_outcome`),
even though `TitoSourceFamilyMemberReference` already models source-family
lineage across multiple products (`forgeproof`, `vaultops`, `citedesk`,
`scottystudio`).

To prepare multi-product verifier outcome resolution without weakening tenant
isolation, source-family revocation guarantees, or hosted route gates, Plane 3
needs standalone, fail-closed repository-owned outcome adapters for ForgeProof
verification bundles (`packages/products/forgeproof/pilot_cage.py`) and
CiteDesk provenance dossiers (`packages/products/citedesk/provenance.py`).

## Decision

Add `packages/plane3_flywheel/product_outcome_adapters.py` with:

1. `VerifiedProductOutcome` (frozen dataclass):
   - Carries `product` (`Literal["forgeproof", "citedesk"]`), `tenant_id`,
     `record_id`, `source_family_id`, `verified`, deterministic
     `outcome_digest`, machine-readable `reason`, and explicit provenance
     boundaries `evidence_class = "repository_local_only"` and
     `external_qualification = "not_established"`.
2. `resolve_forgeproof_outcome(...)`:
   - Enforces fail-closed checks: tenant match against `expected_tenant_id`,
     non-empty `bundle_id`, lowercase 64-hex `proof_sha256`,
     `source_family_id` match against `expected_source_family_id` and absence
     from `withdrawn_family_ids`, `tamper_detected is False`,
     `verified is True`, `reproduced is True`, `locked_tests_passed is True`,
     and integer `0 <= diff_lines <= max_diff_lines`.
   - Computes a deterministic SHA-256 `outcome_digest` over canonical JSON of
     `(product, tenant_id, bundle_id, source_family_id, proof_sha256)`.
3. `resolve_citedesk_outcome(...)`:
   - Enforces fail-closed checks: tenant match against `expected_tenant_id`,
     non-empty `dossier_id`, lowercase 64-hex `policy_sha256`,
     `source_family_id` match against `expected_source_family_id` and absence
     from `withdrawn_family_ids`, `all_claims_grounded is True`, and exact
     integer `unsupported_claims == 0`.
   - Computes a deterministic SHA-256 `outcome_digest` over canonical JSON of
     `(product, tenant_id, dossier_id, source_family_id, policy_sha256)`.
4. `MultiProductOutcomeResolver`:
   - Dispatches strictly by `product` (`"forgeproof"` or `"citedesk"`) and
     rejects any unknown product fail-closed by raising
     `UnsupportedProductError` (`ValueError`).

## Non-Goals and Scope Boundaries

- These are **repository-owned verifier adapters only**
  (`evidence_class = "repository_local_only"`).
- They do **NOT** unhold hosted TITO or RL routes, alter hosted `503` gates, or
  modify `packages/plane3_flywheel/tito_training.py`.
- They do **NOT** establish external provider qualification
  (`external_qualification = "not_established"`).

## Consequences

ForgeProof and CiteDesk verification artifacts can be normalized into
deterministic, tenant-bound, revocation-aware `VerifiedProductOutcome` records
locally with zero impact on existing VaultOps TITO manifests or held hosted
routes. Unit tests in `tests/unit/test_product_outcome_adapters.py` verify
valid resolutions, deterministic digests, cross-tenant rejection,
withdrawn-family rejection, tampered ForgeProof bundle rejection, ungrounded
CiteDesk claim rejection, and fail-closed unknown product rejection.
