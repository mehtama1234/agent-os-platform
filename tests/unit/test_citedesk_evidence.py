from __future__ import annotations

import base64
from datetime import datetime, timedelta, timezone
import hashlib
import json
import secrets

import pytest
from sqlalchemy import insert, select, text

from apps.api.citedesk_evidence import (
    CITEDESK_EVIDENCE_VERSION,
    CiteDeskEvidenceStore,
    evidence_authorization_digest,
    source_snapshot_digest,
)
from apps.api.purpose_consent import PurposeConsentLedger
from packages.core.database import Journal, citedesk_evidence
from packages.plane3_flywheel.evidence_verifier import TrajectoryEvidenceVerifier
from packages.plane3_flywheel.source_family_registry import SourceFamilyRegistry
from packages.plane3_flywheel.trajectory_manifest import (
    PRODUCTS,
    ProductEvidenceReference,
    TrajectoryCosts,
    TrajectoryManifest,
)


KEY = base64.urlsafe_b64encode(b"k" * 32).decode()
DOCS = [{
    "doc_id": "policy-v7",
    "text": "Refund cap is $75 for qualifying delivery claims.",
    "effective_from": "2026-01-01T00:00:00Z",
    "effective_until": "2027-01-01T00:00:00Z",
    "topic": "refund-cap",
}]
CLAIMS = [{
    "claim": "Refund cap is $75.",
    "citations": [{
        "doc_id": "policy-v7",
        "sha256": __import__("hashlib").sha256(DOCS[0]["text"].encode()).hexdigest(),
        "span": DOCS[0]["text"],
    }],
}]
AS_OF = "2026-12-01T00:00:00Z"
RETENTION_UNTIL = (datetime.now(timezone.utc) + timedelta(days=20)).isoformat()


async def _store(tmp_path):
    url = "sqlite+aiosqlite:///" + str(tmp_path / "citedesk-evidence.db")
    journal = Journal(url)
    await journal.open()
    consents = PurposeConsentLedger(url, retention_days={"tenant-a": 365})
    family_registry = SourceFamilyRegistry(journal.engine)
    source_digest = source_snapshot_digest(DOCS)
    await family_registry.register(
        "tenant-a",
        "source-family-7",
        authority_ref="synthetic-fixture",
        authority_sha256="d" * 64,
        registered_by="synthetic-operator",
        members=[
            {
                "product": product,
                "record_id": f"{product}-record",
                "record_digest": "a" * 64,
                "record_version": "v1",
                "source_ref": "source-family-7" if product == "citedesk" else None,
                "source_sha256": source_digest if product == "citedesk" else None,
            }
            for product in ("forgeproof", "vaultops", "citedesk", "scottystudio")
        ],
    )
    digest = evidence_authorization_digest(
        source_ref="source-family-7", source_family_id="source-family-7",
        as_of=AS_OF, documents=DOCS, claims=CLAIMS,
        retention_until=RETENTION_UNTIL,
    )
    expires = datetime.now(timezone.utc) + timedelta(days=60)
    grant_ids = []
    for purpose in ("evaluation", "retention"):
        grant_id = secrets.token_hex(16)
        consents.create("tenant-a", "synthetic-operator", {
            "grant_id": grant_id,
            "purpose": purpose,
            "source_ref": "source-family-7",
            "source_sha256": digest,
            "agreement_ref": "synthetic-fixture-only",
            "expires_at": expires,
        })
        grant_ids.append(grant_id)
    store = CiteDeskEvidenceStore(url, KEY, consents)
    return journal, consents, store, grant_ids


def _put(store, grant_ids, *, tenant="tenant-a", as_of=AS_OF):
    return store.put(
        tenant,
        source_ref="source-family-7",
        source_family_id="source-family-7",
        documents=DOCS,
        claims=CLAIMS,
        as_of=as_of,
        evaluation_grant_id=grant_ids[0],
        retention_grant_id=grant_ids[1],
        retention_until=RETENTION_UNTIL,
        authorization_sha256=evidence_authorization_digest(
            source_ref="source-family-7", source_family_id="source-family-7",
            as_of=as_of, documents=DOCS, claims=CLAIMS,
            retention_until=RETENTION_UNTIL,
        ),
    )


@pytest.mark.anyio
async def test_citedesk_encrypted_receipt_verifies_through_trajectory(tmp_path):
    journal, consents, store, grant_ids = await _store(tmp_path)
    receipt = _put(store, grant_ids)
    record = store.load("tenant-a", receipt["evidence_id"])
    assert "Refund cap" not in record["payload_ciphertext"]
    assert record["payload"]["verification"]["verified"] is True
    assert receipt["schema_version"] == CITEDESK_EVIDENCE_VERSION
    for grant_id in grant_ids:
        uses = consents.list_uses("tenant-a", grant_id)
        assert len(uses) == 1
        assert uses[0]["operation"] == "citedesk.evidence.persist"
        assert uses[0]["snapshot_sha256"] == receipt["authorization_sha256"]

    references = [ProductEvidenceReference(
        product=product,
        record_id="placeholder" if product != "scottystudio" else "run-1",
        digest="a" * 64,
        version="v1" if product != "scottystudio" else "run_journal:1",
        source_family_id="source-family-7",
        independently_verified=True,
    ) for product in sorted(PRODUCTS)]
    refs = [
        ref.model_copy(update={
            "record_id": receipt["evidence_id"],
            "digest": receipt["receipt_sha256"],
            "version": receipt["schema_version"],
            "source_family_id": receipt["source_family_id"],
        }) if ref.product == "citedesk" else ref
        for ref in references
    ]
    manifest = TrajectoryManifest(
        tenant_id="tenant-a", trajectory_id="citedesk-trajectory",
        task_family="synthetic-citedesk", source_family_id="source-family-7",
        evidence=refs, authority_grant_ref="synthetic-grant",
        policy_ref="synthetic-policy", model_checkpoint="synthetic-model",
        tokenizer_revision="synthetic-tokenizer", tito_qualified=False,
        sandbox_image_digest="sha256:" + "b" * 64,
        verifier_version="synthetic-verifier", proposed_action_ref="synthetic-action",
        disposition="pending", independently_adjudicated=False,
        retention_until="2030-01-01T00:00:00+00:00",
        costs=TrajectoryCosts(inference_usd=0, sandbox_usd=0, storage_usd=0,
            connector_usd=0, human_review_usd=0),
    )
    report = await TrajectoryEvidenceVerifier(journal.engine, purpose_consents=consents,
        citedesk_store=store).verify("tenant-a", manifest)
    check = next(item for item in report["record_integrity_checks"] if item["product"] == "citedesk")
    assert check["record_integrity_status"] == "matched"
    assert check["claim_verification_status"] == "verified"
    assert report["citedesk_evidence_integrity_verified"] is True
    assert report["evaluation_eligible"] is False
    assert report["training_eligible"] is False
    wrong_digest_refs = [
        ref.model_copy(update={"digest": "c" * 64}) if ref.product == "citedesk" else ref
        for ref in manifest.evidence
    ]
    wrong_digest = await TrajectoryEvidenceVerifier(
        journal.engine, purpose_consents=consents, citedesk_store=store
    ).verify("tenant-a", manifest.model_copy(update={"evidence": wrong_digest_refs}))
    wrong_digest_check = next(
        item for item in wrong_digest["record_integrity_checks"] if item["product"] == "citedesk"
    )
    assert wrong_digest_check["record_integrity_status"] == "mismatch"
    other_family_refs = [
        ref.model_copy(update={"source_family_id": "other-family"})
        for ref in manifest.evidence
    ]
    other_family = await TrajectoryEvidenceVerifier(
        journal.engine, purpose_consents=consents, citedesk_store=store
    ).verify("tenant-a", manifest.model_copy(update={
        "source_family_id": "other-family", "evidence": other_family_refs,
    }))
    other_family_check = next(
        item for item in other_family["record_integrity_checks"] if item["product"] == "citedesk"
    )
    assert other_family_check["record_integrity_status"] == "mismatch"
    hidden = await TrajectoryEvidenceVerifier(journal.engine, purpose_consents=consents,
        citedesk_store=store).verify("tenant-b", manifest.model_copy(update={"tenant_id": "tenant-b"}))
    hidden_check = next(item for item in hidden["record_integrity_checks"] if item["product"] == "citedesk")
    assert hidden_check["record_integrity_status"] == "unavailable"
    await journal.engine.dispose()


@pytest.mark.anyio
async def test_citedesk_rejects_ciphertext_tampering_and_purges_retention_expiry(tmp_path):
    journal, consents, store, grant_ids = await _store(tmp_path)
    receipt = _put(store, grant_ids)
    with store.database.engine.begin() as connection:
        connection.exec_driver_sql('DROP TRIGGER "citedesk_evidence_immutable_update"')
        connection.execute(text(
            "UPDATE citedesk_evidence SET payload_ciphertext='tampered' "
            "WHERE tenant_id='tenant-a' AND evidence_id=:id"
        ), {"id": receipt["evidence_id"]})
    record = store.load("tenant-a", receipt["evidence_id"])
    assert record["unavailable_reason"] == "artifact_decryption_failed"
    store.purge("tenant-a", receipt["evidence_id"])

    other = _put(store, grant_ids)
    expired = store.purge_expired(
        "tenant-a", datetime.now(timezone.utc) + timedelta(days=30)
    )
    assert expired["purged_count"] == 1
    assert expired["purged_ids_sha256"] == hashlib.sha256(
        json.dumps([other["evidence_id"]], separators=(",", ":")).encode()
    ).hexdigest()
    assert "evidence_ids" not in expired
    assert store.load("tenant-a", other["evidence_id"])["unavailable_reason"] == "retention_expired"
    await journal.engine.dispose()


@pytest.mark.anyio
async def test_citedesk_requires_exact_active_grants_and_checks_temporal_revision(tmp_path):
    journal, consents, store, grant_ids = await _store(tmp_path)
    with pytest.raises(PermissionError):
        store.put(
            "tenant-a", source_ref="other-source", source_family_id="family",
            documents=DOCS, claims=CLAIMS, as_of="2026-12-01T00:00:00Z",
            evaluation_grant_id=grant_ids[0], retention_grant_id=grant_ids[1],
            retention_until=(datetime.now(timezone.utc) + timedelta(days=20)).isoformat(),
        )
    future_as_of = "2028-01-01T00:00:00Z"
    future_digest = evidence_authorization_digest(
        source_ref="source-family-7", source_family_id="source-family-7",
        as_of=future_as_of, documents=DOCS, claims=CLAIMS,
        retention_until=RETENTION_UNTIL,
    )
    future_grants = []
    for purpose in ("evaluation", "retention"):
        grant_id = secrets.token_hex(16)
        consents.create("tenant-a", "synthetic-operator", {
            "grant_id": grant_id, "purpose": purpose,
            "source_ref": "source-family-7", "source_sha256": future_digest,
            "agreement_ref": "synthetic-fixture-only",
            "expires_at": datetime.now(timezone.utc) + timedelta(days=60),
        })
        future_grants.append(grant_id)
    receipt = _put(store, future_grants, as_of=future_as_of)
    record = store.load("tenant-a", receipt["evidence_id"])
    assert record["payload"]["verification"]["verified"] is False
    assert "source_revision_not_effective_at_as_of" in record["payload"]["verification"]["ungrounded_claims"][0]["reason"]
    await journal.engine.dispose()


@pytest.mark.anyio
async def test_citedesk_withdrawal_expiry_and_operator_purge_tombstone_ciphertext(tmp_path):
    journal, consents, store, grant_ids = await _store(tmp_path)
    receipt = _put(store, grant_ids)
    receipt2 = _put(store, grant_ids)
    assert store.purge("tenant-a", receipt2["evidence_id"])
    assert store.load("tenant-a", receipt2["evidence_id"])["payload_ciphertext"] is None
    consents.withdraw("tenant-a", "synthetic-operator", grant_ids[0], "fixture withdrawal")
    loaded = store.load("tenant-a", receipt["evidence_id"])
    assert loaded["payload_ciphertext"] is None
    assert loaded["purged_reason"] == "consent_withdrawn"
    with store.database.engine.connect() as connection:
        row = connection.execute(select(citedesk_evidence).where(
            citedesk_evidence.c.tenant_id == "tenant-a",
            citedesk_evidence.c.evidence_id == receipt["evidence_id"],
        )).mappings().one()
        assert row["receipt_sha256"] == receipt["receipt_sha256"]
        with pytest.raises(Exception, match="tombstones cannot be deleted"):
            connection.execute(text("DELETE FROM citedesk_evidence WHERE tenant_id='tenant-a'"))
    await journal.engine.dispose()


@pytest.mark.anyio
async def test_unbound_legacy_citedesk_artifact_is_purged_on_read(tmp_path):
    journal, _consents, store, grant_ids = await _store(tmp_path)
    legacy_id = secrets.token_hex(16)
    with store._transaction("tenant-a") as connection:
        connection.execute(insert(citedesk_evidence).values(
            tenant_id="tenant-a",
            evidence_id=legacy_id,
            schema_version="citedesk-evidence.v1",
            source_ref="source-family-7",
            source_family_id="source-family-7",
            source_sha256=source_snapshot_digest(DOCS),
            authorization_sha256=None,
            receipt_sha256="a" * 64,
            evaluation_grant_id=grant_ids[0],
            retention_grant_id=grant_ids[1],
            payload_ciphertext="legacy-ciphertext",
            created_at=datetime.now(timezone.utc).isoformat(),
            retention_until=(datetime.now(timezone.utc) + timedelta(days=5)).isoformat(),
            purged_at=None,
            purged_reason=None,
        ))
    record = store.load("tenant-a", legacy_id)
    assert record["payload_ciphertext"] is None
    assert record["unavailable_reason"] == "legacy_snapshot_unbound"
    assert store.load("tenant-a", legacy_id)["purged_reason"] == "legacy_snapshot_unbound"
    await journal.engine.dispose()


@pytest.mark.anyio
async def test_withdrawal_during_evidence_insert_tombstones_before_return(tmp_path, monkeypatch):
    journal, consents, store, grant_ids = await _store(tmp_path)
    original = store._active_grant
    calls = 0

    def revoke_between_authorization_and_commit(ledger, tenant, grant_id, purpose, source_ref, digest):
        nonlocal calls
        calls += 1
        if calls == 3:
            consents.withdraw(
                tenant, "synthetic-operator", grant_id,
                "synthetic concurrent-withdrawal race",
            )
        return original(ledger, tenant, grant_id, purpose, source_ref, digest)

    monkeypatch.setattr(store, "_active_grant", revoke_between_authorization_and_commit)
    with pytest.raises(PermissionError, match="withdrawn or expired during evidence storage"):
        _put(store, grant_ids)
    with store._transaction("tenant-a") as connection:
        row = connection.execute(select(citedesk_evidence).where(
            citedesk_evidence.c.tenant_id == "tenant-a",
            citedesk_evidence.c.evaluation_grant_id == grant_ids[0],
        )).mappings().one()
    assert row["payload_ciphertext"] is None
    assert row["purged_reason"] == "consent_withdrawn"
    await journal.engine.dispose()


@pytest.mark.anyio
async def test_source_family_withdrawal_purges_citedesk_and_blocks_new_payloads(tmp_path):
    journal, consents, store, grant_ids = await _store(tmp_path)
    digest = source_snapshot_digest(DOCS)
    registry = SourceFamilyRegistry(journal.engine)
    await registry.register(
        "tenant-a", "source-family-7",
        authority_ref="synthetic-fixture",
        authority_sha256="d" * 64,
        registered_by="synthetic-operator",
        members=[
            {
                "product": product,
                "record_id": f"{product}-record",
                "record_digest": "a" * 64,
                "record_version": "v1",
                "source_ref": "source-family-7" if product == "citedesk" else None,
                "source_sha256": digest if product == "citedesk" else None,
            }
            for product in ("forgeproof", "vaultops", "citedesk", "scottystudio")
        ],
    )
    receipt = _put(store, grant_ids)

    withdrawal = await registry.withdraw(
        "tenant-a", "source-family-7", withdrawn_by="synthetic-operator",
        reason="synthetic source family withdrawal",
    )
    assert withdrawal["status"] == "withdrawn"
    loaded = store.load("tenant-a", receipt["evidence_id"])
    assert loaded["payload_ciphertext"] is None
    assert loaded["purged_reason"] == "source_family_withdrawn"
    with pytest.raises(PermissionError, match="source family has been withdrawn"):
        _put(store, grant_ids)
    await journal.engine.dispose()
