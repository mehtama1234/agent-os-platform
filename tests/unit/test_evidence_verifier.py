from __future__ import annotations

import hashlib
import json

import pytest
from sqlalchemy import insert
from sqlalchemy.ext.asyncio import create_async_engine

from packages.core.database import records
from packages.plane3_flywheel.evidence_verifier import TrajectoryEvidenceVerifier
from packages.plane3_flywheel.trajectory_manifest import (
    PRODUCTS,
    ProductEvidenceReference,
    TrajectoryCosts,
    TrajectoryManifest,
)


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
        await connection.run_sync(records.create)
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
        await connection.run_sync(records.create)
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
        await connection.run_sync(records.create)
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
