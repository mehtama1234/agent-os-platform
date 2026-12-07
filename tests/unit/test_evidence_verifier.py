from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import insert
from sqlalchemy.ext.asyncio import create_async_engine

from packages.core.database import (
    forgeproof_bundle_tombstones,
    forgeproof_bundles,
    records,
    scottystudio_run_tombstones,
    source_family_members,
    source_family_registrations,
)
from packages.products.forgeproof.pilot_cage import (
    CURATED_TASKS,
    ForgeProofPilotCage,
    PROOF_SCHEMA_VERSION,
)
from packages.plane3_flywheel.evidence_verifier import TrajectoryEvidenceVerifier
from packages.plane3_flywheel.vaultops_receipts import (
    vaultops_adjudication_receipts,
    vaultops_adjudication_tombstones,
)
from packages.plane3_flywheel.trajectory_manifest import (
    PRODUCTS,
    ProductEvidenceReference,
    TrajectoryCosts,
    TrajectoryManifest,
)


async def _create_evidence_tables(connection):
    await connection.run_sync(records.create)
    await connection.run_sync(vaultops_adjudication_receipts.create)
    await connection.run_sync(forgeproof_bundles.create)
    await connection.run_sync(forgeproof_bundle_tombstones.create)
    await connection.run_sync(vaultops_adjudication_tombstones.create)
    await connection.run_sync(scottystudio_run_tombstones.create)
    await connection.run_sync(source_family_registrations.create)
    await connection.run_sync(source_family_members.create)
    await connection.execute(insert(source_family_registrations).values(
        tenant_id="tenant-a",
        source_family_id="family-1",
        authority_ref="synthetic-test-fixture",
        authority_sha256="a" * 64,
        registered_by="fixture-operator",
        registered_at="2026-12-05T00:00:00+00:00",
        registration_sha256="b" * 64,
        initial_members_json=[],
    ))
    await connection.execute(insert(source_family_members).values(
        tenant_id="tenant-a",
        source_family_id="family-1",
        product="forgeproof",
        record_id="synthetic-forgeproof-source",
        record_digest="f" * 64,
        record_version="v1",
        source_ref="synthetic-source",
        source_sha256="f" * 64,
    ))


def _forgeproof_bundle(*, tenant_id="tenant-a", source_family_id="family-1", passed=True):
    task = next(iter(CURATED_TASKS.values()))
    diff = "--- buggy.py\n+++ candidate.py\n@@ -1 +1 @@\n+return fixed\n"
    diff_lines = 1
    proof = {
        "bundle_id": "fpb-synthetic-1",
        "proof_schema_version": PROOF_SCHEMA_VERSION,
        "tenant_id": tenant_id,
        "source_family_id": source_family_id,
        "source_ref": "synthetic-source",
        "source_sha256": "f" * 64,
        "purpose_grant_bindings": [
            {
                "grant_id": "1" * 32,
                "purpose": "evaluation",
                "source_ref": "synthetic-source",
                "source_sha256": "f" * 64,
            },
            {
                "grant_id": "2" * 32,
                "purpose": "retention",
                "source_ref": "synthetic-source",
                "source_sha256": "f" * 64,
            },
        ],
        "task_id": task["task_id"],
        "verified": passed,
        "reproduced": passed,
        "locked_tests_passed": passed,
        "tamper_detected": not passed,
        "diff_lines": diff_lines,
        "max_diff_lines": task["max_diff_lines"],
        "diff": diff,
        "test_sha256": task["test_sha256"],
        "retention_until": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat(),
    }
    proof["proof_sha256"] = ForgeProofPilotCage._compute_proof_sha256(
        tenant_id=tenant_id,
        task_id=task["task_id"],
        test_sha256=task["test_sha256"],
        diff=diff,
        diff_lines=diff_lines,
        max_diff_lines=task["max_diff_lines"],
        reproduced=passed,
        locked_tests_passed=passed,
        tamper_detected=not passed,
        source_family_id=source_family_id,
        purpose_grant_bindings=proof["purpose_grant_bindings"],
        proof_schema_version=PROOF_SCHEMA_VERSION,
    )
    return proof


def _manifest_with_forgeproof(bundle, **reference_changes):
    manifest = _manifest()
    references = [
        reference.model_copy(update={
            "record_id": bundle["bundle_id"],
            "digest": bundle["proof_sha256"],
            "version": bundle["proof_schema_version"],
            "source_family_id": bundle["source_family_id"],
            **reference_changes,
        })
        if reference.product == "forgeproof" else reference
        for reference in manifest.evidence
    ]
    return manifest.model_copy(update={"evidence": references})


def _manifest(*, tenant_id="tenant-a", record_id="run-1", digest=None, version="run_journal:3"):
    source_family_id = "family-1"
    references = []
    for product in sorted(PRODUCTS):
        references.append(ProductEvidenceReference(
            product=product,
            record_id=record_id if product == "scottystudio" else f"{product}-record",
            digest=digest or "a" * 64,
            version=version if product == "scottystudio" else "v1",
            source_family_id=source_family_id,
            independently_verified=True,
        ))
    return TrajectoryManifest(
        tenant_id=tenant_id,
        trajectory_id="trajectory-1",
        task_family="test-family",
        source_family_id=source_family_id,
        evidence=references,
        authority_grant_ref="grant-1",
        policy_ref="policy-1",
        model_checkpoint="model-1",
        tokenizer_revision="tokenizer-1",
        tito_qualified=True,
        sandbox_image_digest="sha256:" + "b" * 64,
        verifier_version="verifier-1",
        proposed_action_ref="action-1",
        disposition="resolved",
        independently_adjudicated=True,
        retention_until="2030-01-01T00:00:00+00:00",
        costs=TrajectoryCosts(
            inference_usd=1, sandbox_usd=0, storage_usd=0,
            connector_usd=0, human_review_usd=0,
        ),
    )


@pytest.mark.anyio
async def test_verifier_checks_only_scottystudio_persisted_record_identity(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'evidence.db'}")
    document = {
        "run": {"product": "scottystudio", "run_id": "run-1", "status": "succeeded"},
        "proof": {"summary": "fixture proof"},
    }
    digest = hashlib.sha256(json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    async with engine.begin() as connection:
        await _create_evidence_tables(connection)
        await connection.execute(insert(records).values(
            tenant="tenant-a", id="run-1", revision=3, document=document,
        ))

    result = await TrajectoryEvidenceVerifier(engine).verify(
        "tenant-a", _manifest(digest=digest)
    )
    by_product = {check["product"]: check for check in result["record_integrity_checks"]}
    assert by_product["scottystudio"]["record_integrity_status"] == "matched"
    assert by_product["scottystudio"]["digest_matches"] is True
    assert by_product["scottystudio"]["version_matches"] is True
    assert by_product["scottystudio"]["record_digest"] == digest
    assert by_product["scottystudio"]["record_version"] == "run_journal:3"
    assert by_product["forgeproof"]["record_integrity_status"] == "unavailable"
    assert by_product["vaultops"]["record_integrity_status"] == "unavailable"
    assert by_product["citedesk"]["record_integrity_status"] == "unavailable"
    assert result["independently_verified"] is False
    assert result["evaluation_eligible"] is False
    assert result["training_eligible"] is False
    assert "fixture proof" not in json.dumps(result)
    await engine.dispose()


@pytest.mark.anyio
@pytest.mark.parametrize("reference_change", [
    {"digest": "c" * 64},
    {"version": "run_journal:2"},
])
async def test_verifier_reports_digest_or_revision_mismatch(tmp_path, reference_change):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'mismatch.db'}")
    document = {"run": {"product": "scottystudio", "run_id": "run-1"}}
    digest = hashlib.sha256(json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    async with engine.begin() as connection:
        await _create_evidence_tables(connection)
        await connection.execute(insert(records).values(
            tenant="tenant-a", id="run-1", revision=3, document=document,
        ))
    kwargs = {"digest": digest, "version": "run_journal:3"} | reference_change
    result = await TrajectoryEvidenceVerifier(engine).verify("tenant-a", _manifest(**kwargs))
    scotty = next(item for item in result["record_integrity_checks"] if item["product"] == "scottystudio")
    assert scotty["record_integrity_status"] == "mismatch"
    assert result["evaluation_eligible"] is False
    assert result["training_eligible"] is False
    await engine.dispose()


@pytest.mark.anyio
async def test_verifier_tenant_filters_missing_and_wrong_product_records(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'isolation.db'}")
    document = {"run": {"product": "forgeproof", "run_id": "run-1"}}
    async with engine.begin() as connection:
        await _create_evidence_tables(connection)
        await connection.execute(insert(records).values(
            tenant="tenant-a", id="run-1", revision=3, document=document,
        ))
    verifier = TrajectoryEvidenceVerifier(engine)
    hidden = await verifier.verify("tenant-b", _manifest(tenant_id="tenant-b"))
    hidden_scotty = next(item for item in hidden["record_integrity_checks"] if item["product"] == "scottystudio")
    assert hidden_scotty["record_integrity_status"] == "unavailable"
    assert hidden_scotty["reason"] == "tenant_record_not_found"
    wrong_type = await verifier.verify("tenant-a", _manifest())
    wrong_scotty = next(item for item in wrong_type["record_integrity_checks"] if item["product"] == "scottystudio")
    assert wrong_scotty["record_integrity_status"] == "unavailable"
    assert wrong_scotty["reason"] == "record_type_mismatch"
    await engine.dispose()


@pytest.mark.anyio
async def test_verifier_matches_versioned_forgeproof_bundle_and_keeps_eligibility_closed(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'forgeproof.db'}")
    bundle = _forgeproof_bundle()
    async with engine.begin() as connection:
        await _create_evidence_tables(connection)
        await connection.execute(insert(forgeproof_bundles).values(
            bundle_id=bundle["bundle_id"],
            tenant_id=bundle["tenant_id"],
            task_id=bundle["task_id"],
            verified=1,
            proof_sha256=bundle["proof_sha256"],
            created_at="2026-12-05T00:00:00+00:00",
            retention_until=bundle["retention_until"],
            payload_json=json.dumps(bundle, sort_keys=True),
        ))

    verifier = TrajectoryEvidenceVerifier(engine)
    report = await verifier.verify("tenant-a", _manifest_with_forgeproof(bundle))
    check = next(item for item in report["record_integrity_checks"] if item["product"] == "forgeproof")
    assert check["record_integrity_status"] == "matched"
    assert check["digest_matches"] is True
    assert check["version_matches"] is True
    assert check["sandbox_outcome_status"] == "verified"
    assert check["purpose_authority_status"] == "unavailable"
    assert report["forgeproof_bundle_integrity_verified"] is True
    assert report["evaluation_eligible"] is False
    assert report["training_eligible"] is False

    hidden = await verifier.verify(
        "tenant-b",
        _manifest_with_forgeproof(bundle).model_copy(update={"tenant_id": "tenant-b"}),
    )
    hidden_check = next(item for item in hidden["record_integrity_checks"] if item["product"] == "forgeproof")
    assert hidden_check["record_integrity_status"] == "unavailable"
    assert hidden_check["reason"] == "forgeproof_bundle_not_found"
    await engine.dispose()


@pytest.mark.anyio
async def test_verifier_uses_exact_vaultops_retention_tombstone_lineage(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'vaultops-tombstone.db'}")
    study_id = "a" * 32
    case_id = "b" * 64
    digest = "c" * 64
    family_id = "synthetic-cohort"
    async with engine.begin() as connection:
        await _create_evidence_tables(connection)
        await connection.execute(insert(vaultops_adjudication_tombstones).values(
            tenant_id="tenant-a",
            study_id=study_id,
            case_id=case_id,
            receipt_sha256=digest,
            source_family_id=family_id,
            receipt_version="vaultops-adjudication.v1",
            purge_reason="retention_expired",
            purged_at="2026-12-05T00:00:00+00:00",
        ))
    manifest = _manifest()
    refs = [
        ref.model_copy(update={
            "record_id": f"{study_id}/{case_id}",
            "digest": digest,
            "version": "vaultops-adjudication.v1",
            "source_family_id": family_id,
        }) if ref.product == "vaultops" else ref
        for ref in manifest.evidence
    ]
    manifest = manifest.model_copy(update={"evidence": refs})
    verifier = TrajectoryEvidenceVerifier(
        engine, receipt_store=object(), purpose_consents=object()
    )
    report = await verifier.verify("tenant-a", manifest)
    check = next(item for item in report["record_integrity_checks"] if item["product"] == "vaultops")
    assert check["record_integrity_status"] == "expired"
    assert check["independent_adjudication_status"] == "expired"
    assert check["digest_matches"] is True
    assert check["version_matches"] is True
    mismatched = manifest.model_copy(update={
        "evidence": [
            ref.model_copy(update={"source_family_id": "other-family"})
            if ref.product == "vaultops" else ref
            for ref in manifest.evidence
        ]
    })
    mismatch_report = await verifier.verify("tenant-a", mismatched)
    mismatch = next(
        item for item in mismatch_report["record_integrity_checks"]
        if item["product"] == "vaultops"
    )
    assert mismatch["record_integrity_status"] == "mismatch"
    assert report["evaluation_eligible"] is False
    assert report["training_eligible"] is False
    await engine.dispose()


@pytest.mark.anyio
@pytest.mark.parametrize(
    "purge_reason, expected_status, expected_outcome, expected_reason",
    [
        (
            "retention_expired", "expired", "expired",
            "forgeproof_bundle_retention_expired",
        ),
        (
            "source_family_withdrawn", "revoked", "revoked",
            "forgeproof_source_family_withdrawn",
        ),
    ],
)
async def test_verifier_preserves_exact_forgeproof_retention_tombstone_lineage(
    tmp_path, purge_reason, expected_status, expected_outcome, expected_reason
):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'forgeproof-tombstone.db'}")
    bundle = _forgeproof_bundle()
    async with engine.begin() as connection:
        await _create_evidence_tables(connection)
        await connection.execute(
            insert(forgeproof_bundle_tombstones).values(
                tenant_id=bundle["tenant_id"],
                bundle_id=bundle["bundle_id"],
                proof_sha256=bundle["proof_sha256"],
                source_family_id=bundle["source_family_id"],
                purge_reason=purge_reason,
                purged_at=datetime.now(timezone.utc).isoformat(),
            )
        )

    verifier = TrajectoryEvidenceVerifier(engine)
    report = await verifier.verify(
        "tenant-a", _manifest_with_forgeproof(bundle)
    )
    check = next(
        item for item in report["record_integrity_checks"]
        if item["product"] == "forgeproof"
    )
    assert check["record_integrity_status"] == expected_status
    assert check["digest_matches"] is True
    assert check["version_matches"] is True
    assert check["sandbox_outcome_status"] == expected_outcome
    assert check["reason"] == expected_reason
    assert report["evaluation_eligible"] is False

    wrong_family = _manifest_with_forgeproof(
        bundle, source_family_id="different-family"
    )
    mismatched = await verifier.verify("tenant-a", wrong_family)
    mismatch = next(
        item for item in mismatched["record_integrity_checks"]
        if item["product"] == "forgeproof"
    )
    assert mismatch["record_integrity_status"] == "mismatch"
    await engine.dispose()


@pytest.mark.anyio
@pytest.mark.parametrize("tamper, expected_status, expected_reason", [
    ("diff", "mismatch", "forgeproof_bundle_digest_or_metadata_mismatch"),
    ("locked_test", "stale", "forgeproof_locked_test_changed"),
])
async def test_verifier_rejects_tampered_or_stale_forgeproof_bundle(
    tmp_path, tamper, expected_status, expected_reason
):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / f'{tamper}.db'}")
    bundle = _forgeproof_bundle()
    if tamper == "diff":
        bundle["diff"] = "tampered diff"
    else:
        bundle["test_sha256"] = "c" * 64
    async with engine.begin() as connection:
        await _create_evidence_tables(connection)
        await connection.execute(insert(forgeproof_bundles).values(
            bundle_id=bundle["bundle_id"],
            tenant_id=bundle["tenant_id"],
            task_id=bundle["task_id"],
            verified=1,
            proof_sha256=_forgeproof_bundle()["proof_sha256"],
            created_at="2026-12-05T00:00:00+00:00",
            retention_until=bundle["retention_until"],
            payload_json=json.dumps(bundle, sort_keys=True),
        ))

    report = await TrajectoryEvidenceVerifier(engine).verify(
        "tenant-a", _manifest_with_forgeproof(_forgeproof_bundle())
    )
    check = next(item for item in report["record_integrity_checks"] if item["product"] == "forgeproof")
    assert check["record_integrity_status"] == expected_status
    assert check["reason"] == expected_reason
    assert report["forgeproof_bundle_integrity_verified"] is False
    assert report["training_eligible"] is False
    await engine.dispose()


@pytest.mark.anyio
async def test_verifier_marks_intact_failed_forgeproof_run_as_failed(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'failed-proof.db'}")
    bundle = _forgeproof_bundle(passed=False)
    async with engine.begin() as connection:
        await _create_evidence_tables(connection)
        await connection.execute(insert(forgeproof_bundles).values(
            bundle_id=bundle["bundle_id"],
            tenant_id=bundle["tenant_id"],
            task_id=bundle["task_id"],
            verified=0,
            proof_sha256=bundle["proof_sha256"],
            created_at="2026-12-05T00:00:00+00:00",
            retention_until=bundle["retention_until"],
            payload_json=json.dumps(bundle, sort_keys=True),
        ))

    report = await TrajectoryEvidenceVerifier(engine).verify(
        "tenant-a", _manifest_with_forgeproof(bundle)
    )
    check = next(item for item in report["record_integrity_checks"] if item["product"] == "forgeproof")
    assert check["record_integrity_status"] == "matched"
    assert check["sandbox_outcome_status"] == "failed"
    assert check["reason"] == "forgeproof_sandbox_did_not_verify_candidate"
    assert report["forgeproof_bundle_integrity_verified"] is True
    assert report["evaluation_eligible"] is False
    assert report["training_eligible"] is False
    await engine.dispose()


@pytest.mark.anyio
@pytest.mark.parametrize(
    "deadline, expected_reason",
    [
        (None, "forgeproof_bundle_retention_missing_or_invalid"),
        ("2000-01-01T00:00:00+00:00", "forgeproof_bundle_retention_expired"),
    ],
)
async def test_verifier_fails_closed_for_missing_or_expired_forgeproof_retention(
    tmp_path, deadline, expected_reason
):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'forgeproof-expiry.db'}")
    bundle = _forgeproof_bundle()
    bundle["retention_until"] = deadline
    async with engine.begin() as connection:
        await _create_evidence_tables(connection)
        await connection.execute(insert(forgeproof_bundles).values(
            bundle_id=bundle["bundle_id"],
            tenant_id=bundle["tenant_id"],
            task_id=bundle["task_id"],
            verified=1,
            proof_sha256=bundle["proof_sha256"],
            created_at="2026-12-05T00:00:00+00:00",
            retention_until=deadline,
            payload_json=json.dumps(bundle, sort_keys=True),
        ))
    report = await TrajectoryEvidenceVerifier(engine).verify(
        "tenant-a", _manifest_with_forgeproof(bundle)
    )
    check = next(item for item in report["record_integrity_checks"] if item["product"] == "forgeproof")
    assert check["record_integrity_status"] == "unavailable"
    assert check["reason"] == expected_reason
    assert report["forgeproof_bundle_integrity_verified"] is False
    await engine.dispose()
