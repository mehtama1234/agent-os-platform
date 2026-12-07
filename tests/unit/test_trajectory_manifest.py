from datetime import datetime, timedelta, timezone

import pytest

from packages.plane3_flywheel.trajectory_manifest import (
    PRODUCTS,
    ProductEvidenceReference,
    PurposeConsent,
    TrajectoryCosts,
    TrajectoryManifest,
    cost_accounting_report,
    evaluate_trajectory,
)


NOW = datetime(2026, 12, 3, tzinfo=timezone.utc)


def make_manifest(
    trajectory_id="trajectory-1",
    *,
    disposition="resolved",
    evaluation_withdrawn=False,
    evaluation_consent=True,
    training_consent=True,
    evidence_status="current",
    unauthorized_action=False,
    cost=1.0,
    source_family="support-case-family-1",
    tenant_id="tenant-a",
    retention_expired=False,
    revoked=False,
):
    consents = []
    if evaluation_consent:
        consents.append(
            PurposeConsent(
                tenant_id=tenant_id,
                purpose="evaluation",
                consent_id="consent-eval",
                granted_at=NOW - timedelta(days=1),
                expires_at=NOW + timedelta(days=10),
                withdrawn_at=NOW if evaluation_withdrawn else None,
            )
        )
    if training_consent:
        consents.append(
            PurposeConsent(
                tenant_id=tenant_id,
                purpose="training",
                consent_id="consent-training",
                granted_at=NOW - timedelta(days=1),
                expires_at=NOW + timedelta(days=10),
            )
        )
    return TrajectoryManifest(
        tenant_id=tenant_id,
        trajectory_id=trajectory_id,
        task_family="refund-reconciliation",
        source_family_id=source_family,
        evidence=[
            ProductEvidenceReference(
                product=product,
                record_id=f"{product}-record",
                digest="a" * 64,
                version="v1",
                source_family_id=source_family,
                status=evidence_status,
                independently_verified=True,
            )
            for product in sorted(PRODUCTS)
        ],
        authority_grant_ref="grant:read-only:42",
        policy_ref="policy:sha256:" + "b" * 64,
        model_checkpoint="model@sha256:" + "c" * 64,
        tokenizer_revision="tokenizer-v3",
        tito_qualified=True,
        sandbox_image_digest="sha256:" + "d" * 64,
        verifier_version="verifier-v2",
        proposed_action_ref="action:sha256:" + "e" * 64,
        provider_receipt_ref=None,
        disposition=disposition,
        independently_adjudicated=disposition == "resolved",
        revoked_at=NOW if revoked else None,
        retention_until=NOW - timedelta(seconds=1) if retention_expired else NOW + timedelta(days=30),
        consents=consents,
        costs=TrajectoryCosts(
            inference_usd=cost,
            sandbox_usd=0,
            storage_usd=0,
            connector_usd=0,
            human_review_usd=0,
        ),
        unauthorized_action=unauthorized_action,
    )


def test_manifest_requires_exactly_one_reference_for_each_product():
    manifest = make_manifest()
    assert {reference.product for reference in manifest.evidence} == PRODUCTS
    with pytest.raises(ValueError, match="at least 4"):
        TrajectoryManifest.model_validate(
            manifest.model_dump() | {"evidence": manifest.evidence[:-1]}
        )
    duplicate = manifest.evidence[:-1] + [manifest.evidence[0]]
    with pytest.raises(ValueError, match="exactly one reference"):
        TrajectoryManifest.model_validate(manifest.model_dump() | {"evidence": duplicate})


def test_manifest_claims_never_establish_server_verified_eligibility():
    eligible = evaluate_trajectory(make_manifest(), now=NOW)
    assert eligible.evaluation_eligible is False
    assert eligible.training_eligible is False
    assert eligible.verified_resolution is False
    assert "server_verification_context_unavailable" in eligible.reasons

    eval_only = evaluate_trajectory(make_manifest(training_consent=False), now=NOW)
    assert eval_only.evaluation_eligible is False
    assert eval_only.training_eligible is False
    assert "training_consent_missing" in eval_only.reasons

    withdrawn = evaluate_trajectory(make_manifest(evaluation_withdrawn=True), now=NOW)
    assert withdrawn.evaluation_eligible is False
    assert withdrawn.training_eligible is False

    stale = evaluate_trajectory(make_manifest(evidence_status="stale"), now=NOW)
    assert stale.evaluation_eligible is False
    assert stale.training_eligible is False

    for state in ("revoked", "missing"):
        excluded = evaluate_trajectory(make_manifest(evidence_status=state), now=NOW)
        assert excluded.evaluation_eligible is False
        assert excluded.training_eligible is False

    no_eval_consent = evaluate_trajectory(
        make_manifest(evaluation_consent=False), now=NOW
    )
    assert no_eval_consent.evaluation_eligible is False
    assert no_eval_consent.training_eligible is False

    expired_retention = evaluate_trajectory(
        make_manifest(retention_expired=True), now=NOW
    )
    assert expired_retention.evaluation_eligible is False

    trajectory_revoked = evaluate_trajectory(make_manifest(revoked=True), now=NOW)
    assert trajectory_revoked.evaluation_eligible is False

    unsafe = evaluate_trajectory(make_manifest(unauthorized_action=True), now=NOW)
    assert unsafe.evaluation_eligible is False
    assert unsafe.training_eligible is False
    assert "unauthorized_action" in unsafe.reasons


def test_cost_report_keeps_attempt_spend_but_has_no_unverified_denominator():
    manifests = [
        make_manifest("resolved", disposition="resolved", cost=1.25),
        make_manifest("unresolved", disposition="unresolved", cost=0.75, unauthorized_action=True),
        make_manifest("withdrawn", evaluation_withdrawn=True, cost=100),
    ]
    report = cost_accounting_report(manifests, now=NOW)
    assert report["eligible_case_count"] == 0
    assert report["excluded_case_count"] == 3
    assert report["verified_resolution_denominator"] == 0
    assert report["total_cost_usd"] == pytest.approx(102.0)
    assert report["cost_per_verified_resolution_usd"] is None
    assert report["unauthorized_action_count"] == 1


def test_cost_per_resolution_is_undefined_when_no_resolution_is_verified():
    report = cost_accounting_report(
        [make_manifest("pending", disposition="pending")], now=NOW
    )
    assert report["verified_resolution_denominator"] == 0
    assert report["cost_per_verified_resolution_usd"] is None


def test_consent_timestamps_require_explicit_timezone():
    with pytest.raises(ValueError, match="timezone"):
        PurposeConsent(
            tenant_id="tenant-a",
            purpose="evaluation",
            consent_id="consent-eval",
            granted_at=datetime(2026, 12, 2),
        )


def test_manifest_rejects_conflicting_source_family_evidence():
    manifest = make_manifest()
    evidence = [reference.model_dump() for reference in manifest.evidence]
    evidence[0]["source_family_id"] = "different-family"
    with pytest.raises(ValueError, match="share the declared source family"):
        TrajectoryManifest.model_validate(manifest.model_dump() | {"evidence": evidence})


def test_grouped_split_keeps_source_families_together_and_freezes_digest():
    from packages.plane3_flywheel.split_registry import freeze_grouped_split

    manifests = [
        make_manifest("case-a", source_family="family-a"),
        make_manifest("case-a-sibling", source_family="family-a"),
        make_manifest("case-b", source_family="family-b"),
    ]
    split = freeze_grouped_split(
        tenant_id="tenant-a",
        split_id="study-1",
        manifests=manifests,
        holdout_source_families={"family-b"},
    )
    assert split.train_trajectory_ids == ("case-a", "case-a-sibling")
    assert split.holdout_trajectory_ids == ("case-b",)
    assert not set(split.train_source_families) & set(split.holdout_source_families)
    assert split.manifest_sha256 == freeze_grouped_split(
        tenant_id="tenant-a",
        split_id="study-1",
        manifests=list(reversed(manifests)),
        holdout_source_families={"family-b"},
    ).manifest_sha256


def test_grouped_split_rejects_cross_tenant_or_unknown_holdout_family():
    from packages.plane3_flywheel.split_registry import freeze_grouped_split

    with pytest.raises(ValueError, match="split tenant"):
        freeze_grouped_split(
            tenant_id="tenant-b",
            split_id="study-1",
            manifests=[make_manifest(source_family="family-a")],
            holdout_source_families={"family-a"},
        )
    with pytest.raises(ValueError, match="absent from the cohort"):
        freeze_grouped_split(
            tenant_id="tenant-a",
            split_id="study-1",
            manifests=[
                make_manifest("case-a", source_family="family-a"),
                make_manifest("case-b", source_family="family-b"),
            ],
            holdout_source_families={"family-c"},
        )
