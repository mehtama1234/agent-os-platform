"""Unit tests for ADR-254 multi-product TITO verifier outcome adapters."""
from __future__ import annotations

import pytest

from packages.plane3_flywheel.product_outcome_adapters import (
    MultiProductOutcomeResolver,
    UnsupportedProductError,
    VerifiedProductOutcome,
    resolve_citedesk_outcome,
    resolve_forgeproof_outcome,
)

VALID_PROOF_SHA = "a" * 64
VALID_POLICY_SHA = "b" * 64


def _valid_forgeproof_bundle(**overrides) -> dict:
    bundle = {
        "tenant_id": "tenant-alpha",
        "bundle_id": "fpb_123456abcdef",
        "source_family_id": "fam-forge-001",
        "proof_sha256": VALID_PROOF_SHA,
        "verified": True,
        "reproduced": True,
        "locked_tests_passed": True,
        "tamper_detected": False,
        "diff_lines": 4,
        "max_diff_lines": 10,
    }
    bundle.update(overrides)
    return bundle


def _valid_citedesk_dossier(**overrides) -> dict:
    dossier = {
        "tenant_id": "tenant-alpha",
        "dossier_id": "dos_987654fedcba",
        "source_family_id": "fam-cite-001",
        "policy_sha256": VALID_POLICY_SHA,
        "all_claims_grounded": True,
        "unsupported_claims": 0,
    }
    dossier.update(overrides)
    return dossier


def test_forgeproof_valid_resolution_is_deterministic_and_local_only() -> None:
    bundle = _valid_forgeproof_bundle()
    first = resolve_forgeproof_outcome(
        bundle,
        expected_tenant_id="tenant-alpha",
        expected_source_family_id="fam-forge-001",
    )
    second = resolve_forgeproof_outcome(
        bundle,
        expected_tenant_id="tenant-alpha",
        expected_source_family_id="fam-forge-001",
    )

    assert isinstance(first, VerifiedProductOutcome)
    assert first == second
    assert first.product == "forgeproof"
    assert first.tenant_id == "tenant-alpha"
    assert first.record_id == "fpb_123456abcdef"
    assert first.source_family_id == "fam-forge-001"
    assert first.verified is True
    assert len(first.outcome_digest) == 64
    assert first.reason == "verified"
    assert first.evidence_class == "repository_local_only"
    assert first.external_qualification == "not_established"


def test_citedesk_valid_resolution_is_deterministic_and_local_only() -> None:
    dossier = _valid_citedesk_dossier()
    first = resolve_citedesk_outcome(
        dossier,
        expected_tenant_id="tenant-alpha",
        expected_source_family_id="fam-cite-001",
    )
    second = resolve_citedesk_outcome(
        dossier,
        expected_tenant_id="tenant-alpha",
        expected_source_family_id="fam-cite-001",
    )

    assert isinstance(first, VerifiedProductOutcome)
    assert first == second
    assert first.product == "citedesk"
    assert first.tenant_id == "tenant-alpha"
    assert first.record_id == "dos_987654fedcba"
    assert first.source_family_id == "fam-cite-001"
    assert first.verified is True
    assert len(first.outcome_digest) == 64
    assert first.reason == "verified"
    assert first.evidence_class == "repository_local_only"
    assert first.external_qualification == "not_established"


def test_cross_tenant_rejection_for_both_products() -> None:
    fp_outcome = resolve_forgeproof_outcome(
        _valid_forgeproof_bundle(tenant_id="tenant-beta"),
        expected_tenant_id="tenant-alpha",
        expected_source_family_id="fam-forge-001",
    )
    assert fp_outcome.verified is False
    assert fp_outcome.outcome_digest == ""
    assert fp_outcome.reason == "tenant_mismatch"

    cd_outcome = resolve_citedesk_outcome(
        _valid_citedesk_dossier(tenant_id="tenant-beta"),
        expected_tenant_id="tenant-alpha",
        expected_source_family_id="fam-cite-001",
    )
    assert cd_outcome.verified is False
    assert cd_outcome.outcome_digest == ""
    assert cd_outcome.reason == "tenant_mismatch"


def test_withdrawn_source_family_rejection_for_both_products() -> None:
    fp_outcome = resolve_forgeproof_outcome(
        _valid_forgeproof_bundle(),
        expected_tenant_id="tenant-alpha",
        expected_source_family_id="fam-forge-001",
        withdrawn_family_ids={"fam-forge-001"},
    )
    assert fp_outcome.verified is False
    assert fp_outcome.outcome_digest == ""
    assert fp_outcome.reason == "source_family_withdrawn"

    cd_outcome = resolve_citedesk_outcome(
        _valid_citedesk_dossier(),
        expected_tenant_id="tenant-alpha",
        expected_source_family_id="fam-cite-001",
        withdrawn_family_ids={"fam-cite-001"},
    )
    assert cd_outcome.verified is False
    assert cd_outcome.outcome_digest == ""
    assert cd_outcome.reason == "source_family_withdrawn"


def test_forgeproof_tampered_and_constraint_failure_rejections() -> None:
    tampered = resolve_forgeproof_outcome(
        _valid_forgeproof_bundle(tamper_detected=True),
        expected_tenant_id="tenant-alpha",
        expected_source_family_id="fam-forge-001",
    )
    assert tampered.verified is False
    assert tampered.outcome_digest == ""
    assert tampered.reason == "tamper_detected"

    over_budget = resolve_forgeproof_outcome(
        _valid_forgeproof_bundle(diff_lines=11, max_diff_lines=10),
        expected_tenant_id="tenant-alpha",
        expected_source_family_id="fam-forge-001",
    )
    assert over_budget.verified is False
    assert over_budget.outcome_digest == ""
    assert over_budget.reason == "diff_budget_exceeded"

    bad_sha = resolve_forgeproof_outcome(
        _valid_forgeproof_bundle(proof_sha256="not-a-sha256"),
        expected_tenant_id="tenant-alpha",
        expected_source_family_id="fam-forge-001",
    )
    assert bad_sha.verified is False
    assert bad_sha.outcome_digest == ""
    assert bad_sha.reason == "invalid_proof_sha256"

    failed_tests = resolve_forgeproof_outcome(
        _valid_forgeproof_bundle(locked_tests_passed=False),
        expected_tenant_id="tenant-alpha",
        expected_source_family_id="fam-forge-001",
    )
    assert failed_tests.verified is False
    assert failed_tests.reason == "locked_tests_failed"


def test_citedesk_ungrounded_and_unsupported_claim_rejections() -> None:
    ungrounded = resolve_citedesk_outcome(
        _valid_citedesk_dossier(all_claims_grounded=False),
        expected_tenant_id="tenant-alpha",
        expected_source_family_id="fam-cite-001",
    )
    assert ungrounded.verified is False
    assert ungrounded.outcome_digest == ""
    assert ungrounded.reason == "claims_not_grounded"

    unsupported = resolve_citedesk_outcome(
        _valid_citedesk_dossier(unsupported_claims=2),
        expected_tenant_id="tenant-alpha",
        expected_source_family_id="fam-cite-001",
    )
    assert unsupported.verified is False
    assert unsupported.outcome_digest == ""
    assert unsupported.reason == "unsupported_claims_present"

    bool_unsupported = resolve_citedesk_outcome(
        _valid_citedesk_dossier(unsupported_claims=False),
        expected_tenant_id="tenant-alpha",
        expected_source_family_id="fam-cite-001",
    )
    assert bool_unsupported.verified is False
    assert bool_unsupported.reason == "unsupported_claims_present"

    bad_policy_sha = resolve_citedesk_outcome(
        _valid_citedesk_dossier(policy_sha256="B" * 64),
        expected_tenant_id="tenant-alpha",
        expected_source_family_id="fam-cite-001",
    )
    assert bad_policy_sha.verified is False
    assert bad_policy_sha.reason == "invalid_policy_sha256"


def test_multi_product_resolver_dispatch_and_unknown_product_rejection() -> None:
    resolver = MultiProductOutcomeResolver(withdrawn_family_ids={"fam-revoked"})

    fp = resolver.resolve(
        "forgeproof",
        _valid_forgeproof_bundle(),
        expected_tenant_id="tenant-alpha",
        expected_source_family_id="fam-forge-001",
    )
    assert fp.verified is True
    assert fp.product == "forgeproof"

    cd = resolver.resolve(
        "citedesk",
        _valid_citedesk_dossier(),
        expected_tenant_id="tenant-alpha",
        expected_source_family_id="fam-cite-001",
    )
    assert cd.verified is True
    assert cd.product == "citedesk"

    revoked = resolver.resolve(
        "citedesk",
        _valid_citedesk_dossier(source_family_id="fam-revoked"),
        expected_tenant_id="tenant-alpha",
        expected_source_family_id="fam-revoked",
    )
    assert revoked.verified is False
    assert revoked.reason == "source_family_withdrawn"

    with pytest.raises(UnsupportedProductError, match="unknown_product"):
        resolver.resolve(
            "unknown_product",
            {},
            expected_tenant_id="tenant-alpha",
            expected_source_family_id="fam-001",
        )
