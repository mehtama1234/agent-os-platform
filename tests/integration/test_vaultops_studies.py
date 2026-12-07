import json
import base64
import asyncio
import hashlib
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from sqlalchemy import insert, select
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError

from apps.api.main import create_app
from apps.api.purpose_consent import PurposeConsentLedger
from apps.api.shadow_reviews import events
from apps.api.vaultops_studies import (
    missing_study_grants,
    purge_expired_studies,
    source_bindings,
    study_routes,
)
from apps.api.telemetry import PilotTelemetry, study_telemetry_legacy
from packages.core.database import Journal, records, set_tenant_context
from packages.products.vaultops.shadow import ShadowInput
from packages.products.vaultops.study import summarize
from packages.plane3_flywheel.vaultops_receipts import (
    VaultOpsReceiptStore,
    receipt_digest,
    vaultops_adjudication_receipts,
    vaultops_adjudication_tombstones,
)
from scripts.purge_vaultops_retention import run_purge


SAMPLES = Path(__file__).resolve().parents[2] / "apps/web/public/shadow"
ROOT = "/v1/vaultops/studies"


def sample(name):
    return json.loads((SAMPLES / (name + ".json")).read_bytes())


def test_blind_cohort_comparison(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "VAULTOPS_STUDY_REVIEWERS", '{"demo":["Judge","Peer"],"beta":["Other"]}'
    )
    access = {
        "demo": {"Coord": "coord", "Judge": "judge", "Peer": "peer"},
        "beta": {"Coord": "beta", "Other": "other"},
    }
    app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / "pilot.db").as_posix(), access
    )
    snapshots = {k: sample(k) for k in ("tickets", "billing")}
    originals = deepcopy(snapshots)
    study_id = "a" * 32
    url = ROOT + "/" + study_id
    enrollment = dict(
        study_id=study_id, snapshots=snapshots, protocol=sample("study-protocol")
    )

    async def persisted():
        async with app.state.journal.engine.connect() as conn:
            return (await conn.execute(select(records.c.document))).scalars().all()

    with TestClient(app) as c:

        def role(key):
            c.headers["Authorization"] = "Bearer " + key

        assert c.get(ROOT).status_code == 401
        role("coord")
        assert c.get("/v1/session").json()["study_role"] == "coordinator"
        assert c.post(ROOT, json=enrollment).status_code == 201
        _, stored_study = asyncio.run(
            app.state.journal.load("demo", "blind-study-" + study_id)
        )
        assert stored_study["source_bindings"] == source_bindings(
            ShadowInput.model_validate(snapshots)
        )
        header = c.post(ROOT, json=enrollment).json()
        assert header == dict(
            study_id=study_id, status="open", revision=0, enrolled=4, reviewed=0
        )
        assert (
            c.post(
                ROOT,
                json=enrollment
                | {"protocol": enrollment["protocol"] | {"workflow": "different"}},
            ).status_code
            == 409
        )
        assert c.get(url + "/results").status_code == 409
        assert c.post(url + "/evidence", json=snapshots).status_code == 403
        role("beta")
        assert c.get(ROOT).json()["studies"] == []
        assert c.get(url).status_code == 404
        role("judge")
        assert c.get("/v1/session").json()["study_role"] == "reviewer"
        assert (
            c.post("/v1/vaultops/shadow/reconcile", json=snapshots).status_code == 403
        )
        assert c.post(ROOT, json=enrollment).status_code == 403
        altered = deepcopy(snapshots)
        altered["tickets"]["records"][0]["summary"] += " updated"
        assert c.post(url + "/evidence", json=altered).status_code == 409
        resp = c.post(url + "/evidence", json=snapshots)
        assert resp.status_code == 200, resp.text
        assert resp.headers["cache-control"] == "no-store"
        assert "synthetic-log" not in resp.text
        cases = {r["reference"]: r for r in resp.json()["cases"]}
        for row in cases.values():
            assert set(row) == {
                "case_id",
                "evidence_hash",
                "merchant_id",
                "reference",
                "tickets",
                "refunds",
                "editable",
                "own_judgment",
                "revision",
            }
            assert row["editable"] and row["own_judgment"] is None

        def judgment(ref, routing):
            case = cases[ref]
            return dict(
                case_id=case["case_id"],
                evidence_hash=case["evidence_hash"],
                expected_revision=0,
                routing=routing,
                reason="Compared source evidence",
            )

        body = judgment("ch_402", "uncertain")
        first = c.post(url + "/judgments", json=body).json()
        assert first["actor"] == "Judge"
        assert c.post(url + "/judgments", json=body).json() == first
        correction = body | {
            "expected_revision": 1,
            "routing": "review",
            "reason": "No completed refund",
        }
        role("peer")
        assert c.post(url + "/judgments", json=correction).status_code == 409
        other = c.post(url + "/evidence", json=snapshots).json()["cases"]
        assert all(r["own_judgment"] is None for r in other)
        role("judge")
        changed = c.post(url + "/judgments", json=correction).json()
        assert changed["revision"] == 2
        assert (
            c.post(url + "/judgments", json=judgment("ch_401", "matched")).status_code
            == 200
        )
        assert (
            c.post(url + "/judgments", json=judgment("ch_403", "uncertain")).status_code
            == 200
        )
        role("coord")
        seal = dict(expected_revision=4, reason="Predeclared review window closed")
        assert (
            c.post(url + "/seal", json=seal | {"expected_revision": 0}).status_code
            == 409
        )
        sealed = c.post(url + "/seal", json=seal)
        assert sealed.status_code == 200 and sealed.json()["reviewed"] == 3
        assert c.post(url + "/seal", json=seal).json() == sealed.json()
        report = c.get(url + "/results").json()
        stats = report["overall"]
        assert [
            stats[k]
            for k in ("enrolled", "paired", "pending", "uncertain", "missing_incumbent")
        ] == [4, 2, 1, 1, 2]
        assert stats["incumbent"]["fn"] == stats["vaultops"]["fp"] == 1
        assert stats["incumbent"]["mcc"] == stats["vaultops"]["mcc"] == 0
        assert stats["vaultops"]["recall"]["value"] == 1
        assert stats["time"]["saved_seconds"] == 50 and stats["timed_exceptions"] == 1
        assert report["merchants"]["acme"] == stats
        assert report["enrolled_by"] == report["sealed_by"] == "Coord"
        row = next(x for x in report["cases"] if x["reference"] == "ch_402")
        assert row["history"] == [first, changed]
        role("judge")
        assert c.get(url + "/results").status_code == 403
        assert c.post(url + "/judgments", json=correction).json() == changed
        assert (
            c.post(
                url + "/judgments", json=correction | {"expected_revision": 2}
            ).status_code
            == 409
        )
        stored = json.dumps(c.portal.call(persisted))
        assert all(t["summary"] not in stored for t in snapshots["tickets"]["records"])
        assert snapshots == originals


def test_sealed_independent_adjudication_receipt_is_grant_bound_and_tenant_scoped(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("VAULTOPS_STUDY_REVIEWERS", '{"demo":["Judge"],"beta":["Other"]}')
    monkeypatch.setenv("AGENT_PURPOSE_GRANTORS", '{"demo":["Coord"]}')
    monkeypatch.setenv("PURPOSE_CONSENT_USE_RETENTION_DAYS", '{"demo":365,"beta":365}')
    monkeypatch.setenv("FORGEPROOF_RETENTION_DAYS", '{"demo":30}')
    monkeypatch.setenv("PRODUCT_ARTIFACT_RETENTION_DAYS", '{"demo":30}')
    monkeypatch.setenv("CITEDESK_ARTIFACT_KEY", base64.urlsafe_b64encode(b"e" * 32).decode())
    db_url = "sqlite+aiosqlite:///" + (tmp_path / "receipts.db").as_posix()
    app = create_app(
        db_url,
        {
            "demo": {"Coord": "coord", "Judge": "judge"},
            "beta": {"Coord": "beta-coord", "Other": "other"},
        },
    )
    snapshots = {key: sample(key) for key in ("tickets", "billing")}
    study_id = "f" * 32
    bindings = source_bindings(ShadowInput.model_validate(snapshots))
    family_id = sample("study-protocol")["cohort_ref"]

    with TestClient(app) as client:
        client.headers["Authorization"] = "Bearer coord"
        from functools import partial
        client.portal.call(partial(
            app.state.source_family_registry.authorize_sources,
            "demo",
            family_id,
            authority_ref="synthetic-owner-authority",
            authority_sha256="e" * 64,
            authorized_by="coord",
            sources=bindings,
        ))
        grant_ids = {}
        for binding in bindings:
            for purpose in ("evaluation", "retention"):
                grant_id = hashlib.sha256(
                    f"{purpose}:{binding['source_ref']}".encode()
                ).hexdigest()[:32]
                response = client.post(
                    "/v1/consents/grants",
                    json={
                        "grant_id": grant_id,
                        "purpose": purpose,
                        "source_ref": binding["source_ref"],
                        "source_sha256": binding["source_sha256"],
                        "agreement_ref": "synthetic-study-authority",
                        "expires_at": (datetime.now(timezone.utc) + timedelta(days=120)).isoformat(),
                    },
                )
                assert response.status_code == 201, response.text
                grant_ids[purpose, binding["source_ref"]] = grant_id

        enrollment = {
            "study_id": study_id,
            "snapshots": snapshots,
            "protocol": sample("study-protocol"),
        }
        enrolled = client.post(ROOT, json=enrollment)
        assert enrolled.status_code == 201, enrolled.text

        client.headers["Authorization"] = "Bearer judge"
        evidence_response = client.post(ROOT + "/" + study_id + "/evidence", json=snapshots)
        assert evidence_response.status_code == 200, evidence_response.text
        case = next(row for row in evidence_response.json()["cases"] if row["reference"] == "ch_401")
        assert "vaultops" not in case and "incumbent" not in case
        judgment = {
            "case_id": case["case_id"],
            "evidence_hash": case["evidence_hash"],
            "expected_revision": 0,
            "routing": "matched",
            "reason": "Synthetic independent finance review",
        }
        recorded = client.post(ROOT + "/" + study_id + "/judgments", json=judgment)
        assert recorded.status_code == 200, recorded.text

        client.headers["Authorization"] = "Bearer coord"
        sealed = client.post(
            ROOT + "/" + study_id + "/seal",
            json={"expected_revision": 1, "reason": "Synthetic review window closed"},
        )
        assert sealed.status_code == 200, sealed.text
        report = client.get(ROOT + "/" + study_id + "/results")
        assert report.status_code == 200, report.text
        receipt = next(
            row["adjudication_receipt"]
            for row in report.json()["cases"]
            if row["case_id"] == case["case_id"]
        )
        assert receipt["record_id"] == f"{study_id}/{case['case_id']}"
        assert receipt["version"] == "vaultops-adjudication.v1"
        stored_receipt = asyncio.run(
            app.state.vaultops_adjudication_receipts.get(
                "demo", study_id, case["case_id"]
            )
        )
        assert stored_receipt["receipt"]["reviewer"] == "Judge"
        assert stored_receipt["receipt"]["enrolled_by"] == "Coord"
        assert stored_receipt["receipt"]["sealed_by"] == "Coord"

        async def tamper_stored_receipt():
            async with app.state.journal.engine.begin() as connection:
                await set_tenant_context(connection, "demo")
                await connection.execute(
                    update(vaultops_adjudication_receipts)
                    .where(
                        vaultops_adjudication_receipts.c.tenant_id == "demo",
                        vaultops_adjudication_receipts.c.study_id == study_id,
                        vaultops_adjudication_receipts.c.case_id == case["case_id"],
                    )
                    .values(receipt_sha256="e" * 64)
                )

        with pytest.raises(IntegrityError):
            asyncio.run(tamper_stored_receipt())

        family = receipt["source_family_id"]

        # Build the remaining product records through their real local/test APIs so
        # the cross-product receipt exercises each current verifier.
        run_response = client.post(
            "/v1/runs",
            json={
                "tenant_id": "demo",
                "product": "scottystudio",
                "task": "Create a synthetic persisted run",
                "clarify_first": True,
            },
        )
        assert run_response.status_code == 201, run_response.text
        run_id = run_response.json()["run_id"]
        database_path = app.state.journal.engine.url.database
        import sqlite3
        with sqlite3.connect(database_path) as connection:
            revision, raw_document = connection.execute(
                "SELECT revision, document FROM run_journal WHERE tenant = ? AND id = ?",
                ("demo", run_id),
            ).fetchone()
        run_document = json.loads(raw_document)
        run_digest = hashlib.sha256(
            json.dumps(run_document, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        ).hexdigest()

        task = client.get("/v1/forgeproof/pilot/tasks").json()["tasks"][0]
        proof_source = bindings[0]
        proof_response = client.post(
            "/v1/forgeproof/pilot/verify",
            json={
                "task_id": task["task_id"],
                "candidate_code": task["clean_fix_code"],
                "source_family_id": family,
                "source_ref": proof_source["source_ref"],
                "source_sha256": proof_source["source_sha256"],
                "evaluation_grant_id": grant_ids[("evaluation", proof_source["source_ref"])],
                "retention_grant_id": grant_ids[("retention", proof_source["source_ref"])],
            },
        )
        assert proof_response.status_code == 200, proof_response.text
        proof = proof_response.json()

        docs = [{
            "doc_id": "synthetic-policy-v1",
            "text": "Synthetic return period is fourteen days.",
            "effective_from": "2026-01-01T00:00:00Z",
            "effective_until": "2027-01-01T00:00:00Z",
        }]
        claims = [{
            "claim": "Returns are accepted for fourteen days.",
            "citations": [{
                "doc_id": docs[0]["doc_id"],
                "sha256": hashlib.sha256(docs[0]["text"].encode()).hexdigest(),
                "span": docs[0]["text"],
            }],
        }]
        source_ref = "trajectory-synthetic-source"
        evidence_retention_until = (datetime.now(timezone.utc) + timedelta(days=20)).isoformat()
        prepared = client.post(
            "/v1/citedesk/pilot/evidence/prepare",
            json={
                "source_ref": source_ref,
                "source_family_id": family,
                "as_of": "2026-06-01T00:00:00Z",
                "documents": docs,
                "claims": claims,
                "retention_until": evidence_retention_until,
            },
        )
        assert prepared.status_code == 200, prepared.text
        client.portal.call(partial(
            app.state.source_family_registry.authorize_sources,
            "demo",
            family,
            authority_ref="synthetic-owner-authority",
            authority_sha256="e" * 64,
            authorized_by="coord",
            sources=[{
                "source_ref": source_ref,
                "source_sha256": prepared.json()["source_documents_sha256"],
            }],
        ))
        authorized_family = client.portal.call(
            app.state.source_family_registry.get, "demo", family
        )
        assert authorized_family["source_authorization_status"] == "verified"
        assert {
            "source_ref": source_ref,
            "source_sha256": prepared.json()["source_documents_sha256"],
        } in authorized_family["source_authorization"]["sources"]
        citedesk_grants = []
        for purpose in ("evaluation", "retention"):
            grant_id = hashlib.sha256(f"{purpose}:{source_ref}".encode()).hexdigest()[:32]
            grant = client.post("/v1/consents/grants", json={
                "grant_id": grant_id,
                "purpose": purpose,
                "source_ref": source_ref,
                "source_sha256": prepared.json()["source_sha256"],
                "agreement_ref": "synthetic-only",
                "expires_at": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(),
            })
            assert grant.status_code == 201, grant.text
            citedesk_grants.append(grant_id)
        citedesk_response = client.post("/v1/citedesk/pilot/evidence", json={
            "source_ref": source_ref,
            "source_family_id": family,
            "as_of": "2026-06-01T00:00:00Z",
            "documents": docs,
            "claims": claims,
            "evaluation_grant_id": citedesk_grants[0],
            "retention_grant_id": citedesk_grants[1],
            "retention_until": evidence_retention_until,
        })
        assert citedesk_response.status_code == 200, citedesk_response.text
        citedesk = citedesk_response.json()
        product_references = {
            "scottystudio": (run_id, run_digest, f"run_journal:{revision}"),
            "forgeproof": (proof["bundle_id"], proof["proof_sha256"], proof["proof_schema_version"]),
            "citedesk": (citedesk["evidence_id"], citedesk["receipt_sha256"], citedesk["schema_version"]),
            "vaultops": (receipt["record_id"], receipt["digest"], receipt["version"]),
        }
        family_members = []
        for product, (record_id, digest, version) in product_references.items():
            if product == "forgeproof":
                source_ref = proof["source_ref"]
                source_sha256 = proof["source_sha256"]
            elif product == "citedesk":
                source_ref = "trajectory-synthetic-source"
                source_sha256 = prepared.json()["source_documents_sha256"]
            else:
                source_ref = source_sha256 = None
            family_members.append(
                {
                    "product": product,
                    "record_id": record_id,
                    "record_digest": digest,
                    "record_version": version,
                    "source_ref": source_ref,
                    "source_sha256": source_sha256,
                }
            )
        family_members.extend(
            {
                "product": "vaultops",
                "record_id": f"study-source-{hashlib.sha256(binding['source_ref'].encode()).hexdigest()[:24]}",
                "record_digest": binding["source_sha256"],
                "record_version": "vaultops-source.v1",
                "source_ref": binding["source_ref"],
                "source_sha256": binding["source_sha256"],
            }
            for binding in bindings
        )
        asyncio.run(
            app.state.source_family_registry.register(
                "demo",
                family,
                authority_ref="synthetic-owner-authority",
                authority_sha256="e" * 64,
                registered_by="coord",
                members=family_members,
            )
        )
        vaultops_receipt_before_withdrawal = asyncio.run(
            app.state.vaultops_adjudication_receipts.get(
                "demo", study_id, receipt["record_id"].split("/")[1]
            )
        )
        assert vaultops_receipt_before_withdrawal is not None

        def manifest(trajectory_id, *, receipt_digest_value=None):
            refs = []
            for product in ("forgeproof", "vaultops", "citedesk", "scottystudio"):
                record_id, digest, version = product_references[product]
                if product == "vaultops" and receipt_digest_value:
                    digest = receipt_digest_value
                refs.append(
                    {
                        "product": product,
                        "record_id": record_id,
                        "digest": digest,
                        "version": version,
                        "source_family_id": family,
                        # Caller assertions are deliberately false and are not trusted.
                        "independently_verified": False,
                    }
                )
            return {
                "tenant_id": "demo",
                "trajectory_id": trajectory_id,
                "task_family": "synthetic-refund-study",
                "source_family_id": family,
                "evidence": refs,
                "authority_grant_ref": "synthetic-grant",
                "policy_ref": "synthetic-policy",
                "model_checkpoint": "synthetic-model",
                "tokenizer_revision": "synthetic-tokenizer",
                "tito_qualified": False,
                "sandbox_image_digest": "sha256:" + "b" * 64,
                "verifier_version": "test",
                "proposed_action_ref": "synthetic-action",
                "disposition": "resolved",
                "independently_adjudicated": False,
                "retention_until": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(),
                "consents": [],
                "costs": {
                    "inference_usd": 0,
                    "sandbox_usd": 0,
                    "storage_usd": 0,
                    "connector_usd": 0,
                    "human_review_usd": 0,
                },
            }

        accepted = client.post("/v1/trajectories", json=manifest("receipt-check"))
        assert accepted.status_code == 201, accepted.text
        integrity = client.get("/v1/trajectories/receipt-check/integrity")
        assert integrity.status_code == 200, integrity.text
        verified = integrity.json()
        vaultops_check = next(
            check for check in verified["record_integrity_checks"]
            if check["product"] == "vaultops"
        )
        assert vaultops_check["record_integrity_status"] == "matched"
        assert vaultops_check["independent_adjudication_status"] == "verified"
        assert verified["vaultops_adjudication_verified"] is True
        assert (
            verified["source_family_resolution"]["status"]
            == "verified_records_match"
        ), verified["source_family_resolution"]
        assert verified["source_family_resolution"]["member_records_resolved"] is True
        assert verified["source_family_resolution"]["external_provenance_verified"] is False
        assert verified["evaluation_eligible"] is False
        assert verified["training_eligible"] is False

        saved_receipt = client.post(
            "/v1/trajectories/receipt-check/integrity/receipts"
        )
        assert saved_receipt.status_code == 201, saved_receipt.text
        saved = saved_receipt.json()
        assert saved["receipt_integrity_valid"] is True
        assert saved["currently_verified"] is True
        assert saved["eligible_for_evaluation"] is False
        assert saved["eligible_for_training"] is False
        encoded_receipt = json.dumps(saved["receipt"], sort_keys=True)
        assert "Refund cap" not in encoded_receipt
        assert "reason" not in encoded_receipt
        assert len(saved["receipt"]["evidence_references"]) == 4
        receipt_id = saved["receipt_id"]
        assert client.get(
            f"/v1/trajectories/receipt-check/integrity/receipts/{receipt_id}"
        ).json()["currently_verified"] is True
        client.headers["Authorization"] = "Bearer beta-coord"
        assert client.get(
            f"/v1/trajectories/receipt-check/integrity/receipts/{receipt_id}"
        ).status_code == 404
        client.headers["Authorization"] = "Bearer coord"

        tampered = client.post(
            "/v1/trajectories",
            json=manifest("receipt-tampered", receipt_digest_value="c" * 64),
        )
        assert tampered.status_code == 201, tampered.text
        mismatched = client.get("/v1/trajectories/receipt-tampered/integrity").json()
        vaultops_mismatch = next(
            check for check in mismatched["record_integrity_checks"]
            if check["product"] == "vaultops"
        )
        assert vaultops_mismatch["record_integrity_status"] == "mismatch"
        assert mismatched["evaluation_eligible"] is False

        import apps.api.purpose_consent as purpose_consent_module

        with monkeypatch.context() as patch:
            patch.setattr(
                purpose_consent_module,
                "utc_now",
                lambda: datetime.now(timezone.utc) + timedelta(days=121),
            )
            expired_grant = client.get(
                "/v1/trajectories/receipt-check/integrity"
            ).json()
            expired_check = next(
                check for check in expired_grant["record_integrity_checks"]
                if check["product"] == "vaultops"
            )
            assert expired_check["record_integrity_status"] == "revoked"

        client.headers["Authorization"] = "Bearer beta-coord"
        assert client.get("/v1/trajectories/receipt-check/integrity").status_code == 404
        assert client.post("/v1/trajectories", json=manifest("wrong-tenant")).status_code == 403

        client.headers["Authorization"] = "Bearer coord"

        withdrawn_grant = grant_ids["evaluation", bindings[0]["source_ref"]]
        withdrawn = client.post(
            f"/v1/consents/grants/{withdrawn_grant}/withdraw",
            json={"reason": "Synthetic revocation check"},
        )
        assert withdrawn.status_code == 200
        revoked = client.get("/v1/trajectories/receipt-check/integrity").json()
        vaultops_revoked = next(
            check for check in revoked["record_integrity_checks"]
            if check["product"] == "vaultops"
        )
        assert vaultops_revoked["record_integrity_status"] == "revoked"
        assert revoked["evaluation_eligible"] is False
        citedesk_withdrawn = client.post(
            f"/v1/consents/grants/{citedesk_grants[0]}/withdraw",
            json={"reason": "Synthetic CiteDesk source withdrawal"},
        )
        assert citedesk_withdrawn.status_code == 200, citedesk_withdrawn.text
        citedesk_revoked = client.get(
            "/v1/trajectories/receipt-check/integrity"
        ).json()
        citedesk_check = next(
            check for check in citedesk_revoked["record_integrity_checks"]
            if check["product"] == "citedesk"
        )
        assert citedesk_check["record_integrity_status"] == "revoked"
        assert citedesk_revoked["evaluation_eligible"] is False
        invalidated_receipt = client.get(
            f"/v1/trajectories/receipt-check/integrity/receipts/{receipt_id}"
        )
        assert invalidated_receipt.status_code == 200
        assert invalidated_receipt.json()["currently_verified"] is False
        assert invalidated_receipt.json()["eligible_for_training"] is False
        with sqlite3.connect(database_path) as connection:
            raw_receipt = connection.execute(
                "SELECT receipt_json FROM trajectory_integrity_receipts WHERE tenant_id = ? AND receipt_id = ?",
                ("demo", receipt_id),
            ).fetchone()[0]
            tampered_payload = json.loads(raw_receipt)
            tampered_payload["checked_at"] = "tampered-time"
            connection.execute(
                "DROP TRIGGER trajectory_integrity_receipts_immutable_update"
            )
            connection.execute(
                "UPDATE trajectory_integrity_receipts SET receipt_json = ? WHERE tenant_id = ? AND receipt_id = ?",
                (json.dumps(tampered_payload), "demo", receipt_id),
            )
        tampered_index_receipt = client.get(
            f"/v1/trajectories/receipt-check/integrity/receipts/{receipt_id}"
        )
        assert tampered_index_receipt.status_code == 200
        assert tampered_index_receipt.json()["receipt_integrity_valid"] is False
        assert tampered_index_receipt.json()["currently_verified"] is False

        family_withdrawn = client.post(
            f"/v1/source-families/{family}/withdraw",
            json={"reason": "synthetic source family withdrawal rehearsal"},
        )
        assert family_withdrawn.status_code == 200, family_withdrawn.text
        assert family_withdrawn.json()["vaultops_studies_purged"] == 0
        family_purge = family_withdrawn.json()
        assert family_purge["withdrawal_cleanup_status"] == "complete"
        assert family_withdrawn.json()["scottystudio_runs_purged"] == 1
        assert family_withdrawn.json()["trajectory_integrity_receipts_purged"] == 1
        assert client.get(f"{ROOT}/{study_id}").status_code == 404
        assert asyncio.run(app.state.journal.load("demo", run_id)) is None
        with pytest.raises(IntegrityError, match="ScottyStudio run ID is tombstoned"):
            asyncio.run(app.state.journal.create(
                "demo", run_id, {"run": {"product": "scottystudio", "run_id": run_id}}
            ))
        assert client.post(ROOT, json=enrollment).status_code == 410
        with pytest.raises(PermissionError, match="source family has been withdrawn"):
            asyncio.run(
                app.state.vaultops_adjudication_receipts.issue(
                    "demo",
                    study_id,
                    receipt["record_id"].split("/")[1],
                    vaultops_receipt_before_withdrawal["receipt"],
                )
            )
        family_revoked = client.get("/v1/trajectories/receipt-check/integrity").json()
        assert family_revoked["source_family_resolution"]["status"] == "revoked"
        family_revoked_vaultops = next(
            check for check in family_revoked["record_integrity_checks"]
            if check["product"] == "vaultops"
        )
        assert family_revoked_vaultops["record_integrity_status"] == "revoked"
        assert family_revoked_vaultops["reason"] == "vaultops_source_family_withdrawn"
        family_revoked_scotty = next(
            check for check in family_revoked["record_integrity_checks"]
            if check["product"] == "scottystudio"
        )
        assert family_revoked_scotty["record_integrity_status"] == "revoked"
        assert family_revoked_scotty["reason"] == "scottystudio_source_family_withdrawn"
        assert client.get(
            f"/v1/trajectories/receipt-check/integrity/receipts/{receipt_id}"
        ).status_code == 404

        assert asyncio.run(
            app.state.journal.load("demo", "blind-study-" + study_id)
        ) is None
        assert asyncio.run(
            app.state.vaultops_adjudication_receipts.get("demo", study_id, case["case_id"])
        ) is None
        with sqlite3.connect(database_path) as connection:
            tombstone = connection.execute(
                "SELECT purge_reason, source_family_id FROM vaultops_adjudication_tombstones "
                "WHERE tenant_id = ? AND study_id = ? AND case_id = ?",
                ("demo", study_id, case["case_id"]),
            ).fetchone()
        assert tombstone in {
            ("source_family_withdrawn", family),
            ("consent_invalid", family),
        }
        with sqlite3.connect(database_path) as connection:
            integrity_tombstone = connection.execute(
                "SELECT receipt_sha256 FROM trajectory_integrity_receipt_tombstones "
                "WHERE tenant_id = ? AND receipt_id = ?",
                ("demo", receipt_id),
            ).fetchone()
        assert integrity_tombstone is not None


def test_incomplete_timing_and_uncertain_labels_stay_out_of_paired_estimates():
    row = dict(
        judgment="review",
        incumbent="review",
        vaultops="matched",
        incumbent_time={"support_seconds": 0, "finance_seconds": 0},
        vaultops_time=None,
    )
    unknown = row | {"judgment": "uncertain", "incumbent": None}
    stats = summarize([row, unknown, row | {"judgment": None}])
    assert stats["enrolled"] == 3 and stats["paired"] == 1
    assert stats["paired_exceptions"] == 1 and stats["time"] is None
    assert stats["vaultops"]["precision"] is None
    timed = summarize(
        [row | {"vaultops_time": {"support_seconds": 0, "finance_seconds": 30}}]
    )
    assert timed["time"]["saved_seconds"] == -30 and timed["time"]["reduction"] is None
    assert summarize([unknown])["vaultops"] is None


def test_reviewer_identity_must_have_a_dedicated_credential(monkeypatch):
    monkeypatch.setenv("VAULTOPS_STUDY_REVIEWERS", '{"alpha":["Reviewer"]}')
    with pytest.raises(ValueError, match="distinct named"):
        create_app(access={"alpha": {"Reviewer": "same"}, "beta": "same"})


def test_reassigning_credentials_preserves_prior_exposure(tmp_path, monkeypatch):
    database = "sqlite+aiosqlite:///" + (tmp_path / "prior.db").as_posix()
    access = {"demo": {"Owner": "owner", "Alex": "alex", "Sam": "sam"}}
    snapshots = {k: sample(k) for k in ("tickets", "billing")}
    study_id = "b" * 32
    evidence = f"{ROOT}/{study_id}/evidence"
    monkeypatch.setenv("VAULTOPS_STUDY_REVIEWERS", '{"demo":["Sam"]}')
    with TestClient(create_app(database, access)) as c:
        c.headers["Authorization"] = "Bearer alex"
        shadow = "/v1/vaultops/shadow"
        case = c.post(shadow + "/reconcile", json=snapshots).json()["cases"][0]
        review = dict(
            snapshots=snapshots,
            evidence_hash=case["evidence_hash"],
            expected_revision=0,
            operator="Alex",
            decision="follow_up",
            expected_disposition="review",
            reason="Inspected the visible findings",
        )
        assert c.post(
            shadow + "/cases/" + case["case_id"] + "/decisions", json=review
        ).is_success
        c.headers["Authorization"] = "Bearer owner"
        assert c.post(
            ROOT,
            json=dict(
                study_id=study_id,
                snapshots=snapshots,
                protocol=sample("study-protocol"),
            ),
        ).is_success
    monkeypatch.setenv("VAULTOPS_STUDY_REVIEWERS", '{"demo":["Alex","Owner","Sam"]}')
    with TestClient(create_app(database, access)) as c:
        for credential in ("alex", "owner"):
            c.headers["Authorization"] = "Bearer " + credential
            assert c.post(evidence, json=snapshots).status_code == 403
        c.headers["Authorization"] = "Bearer sam"
        assert c.post(evidence, json=snapshots).is_success


def test_derived_export_and_telemetry_are_coordinator_only(tmp_path, monkeypatch):
    monkeypatch.setenv("VAULTOPS_STUDY_REVIEWERS", '{"demo":["Judge"]}')
    access = {"demo": {"Coord": "coord", "Judge": "judge"}}
    database = "sqlite+aiosqlite:///" + (tmp_path / "export.db").as_posix()
    app = create_app(database, access)
    snapshots = {k: sample(k) for k in ("tickets", "billing")}
    study_id = "c" * 32
    retained_study_id = "e" * 32
    enrollment = dict(
        study_id=study_id, snapshots=snapshots, protocol=sample("study-protocol")
    )
    with TestClient(app) as c:
        c.headers["Authorization"] = "Bearer coord"
        assert c.post(ROOT, json=enrollment).is_success
        retained_enrollment = dict(enrollment, study_id=retained_study_id)
        assert c.post(ROOT, json=retained_enrollment).is_success
        assert c.post(
            ROOT + "/" + study_id + "/seal",
            json={
                "expected_revision": 0,
                "reason": "Window closed for export",
            },
        ).is_success
        export = c.get(ROOT + "/" + study_id + "/export")
        assert export.is_success
        payload = export.json()
        assert payload["export_sha256"] and payload["retention_until"]
        assert "tickets" not in export.text and "refunds" not in export.text
        metrics = c.get(ROOT + "/" + study_id + "/telemetry")
        assert metrics.is_success
        assert metrics.json()["enrollments"] == 1
        c.headers["Authorization"] = "Bearer judge"
        assert c.get(ROOT + "/" + study_id + "/export").status_code == 403
        assert c.get(ROOT + "/" + study_id + "/telemetry").status_code == 403

    # Per-study counters survive restarts and are cascade-deleted with their study.
    with TestClient(create_app(database, access)) as restarted:
        restarted.headers["Authorization"] = "Bearer coord"
        metrics = restarted.get(ROOT + "/" + study_id + "/telemetry")
        assert metrics.is_success
        assert metrics.json() == {
            "enrollments": 1,
            "evidence_opened": 0,
            "judgments_recorded": 0,
            "seals": 1,
            "exports": 1,
            "rejections": 0,
        }
        second_metrics = restarted.get(ROOT + "/" + retained_study_id + "/telemetry")
        assert second_metrics.is_success and second_metrics.json()["enrollments"] == 1
        purged = asyncio.run(purge_expired_studies(
            restarted.app.state.journal,
            "demo",
            now=datetime.now(timezone.utc) + timedelta(days=400),
            apply=True,
        ))
        assert purged["deleted"] == 2
        assert restarted.get(ROOT + "/" + study_id + "/telemetry").status_code == 404
        assert restarted.get(ROOT + "/" + retained_study_id + "/telemetry").status_code == 404
        persisted_telemetry = PilotTelemetry(restarted.app.state.journal.engine)
        assert asyncio.run(persisted_telemetry.snapshot("demo", study_id))["enrollments"] == 0
        assert asyncio.run(persisted_telemetry.snapshot("demo", retained_study_id))["enrollments"] == 0


def test_production_requires_explicit_tenant_credentials(monkeypatch):
    monkeypatch.setenv("AGENT_ENV", "production")
    monkeypatch.delenv("AGENT_TENANT_KEYS", raising=False)
    with pytest.raises(ValueError, match="required in production"):
        create_app()


def test_expired_study_is_not_reopenable(tmp_path, monkeypatch):
    monkeypatch.setenv("VAULTOPS_STUDY_REVIEWERS", '{"demo":["Judge"]}')
    app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / "expired.db").as_posix(),
        {"demo": {"Coord": "coord", "Judge": "judge"}},
    )
    snapshots = {k: sample(k) for k in ("tickets", "billing")}
    study_id = "d" * 32
    enrollment = dict(
        study_id=study_id, snapshots=snapshots, protocol=sample("study-protocol")
    )
    with TestClient(app) as c:
        c.headers["Authorization"] = "Bearer coord"
        assert c.post(ROOT, json=enrollment).is_success
        revision, study = asyncio.run(
            app.state.journal.load("demo", "blind-study-" + study_id)
        )
        study["retention_until"] = "2000-01-01T00:00:00+00:00"
        asyncio.run(
            app.state.journal.save("demo", "blind-study-" + study_id, revision, study)
        )
        assert c.get(ROOT + "/" + study_id).status_code == 410
        assert asyncio.run(
            app.state.journal.load("demo", "blind-study-" + study_id)
        ) is None


def test_retention_purge_dry_run_apply_and_tenant_scope(tmp_path):
    db_url = "sqlite+aiosqlite:///" + (tmp_path / "purge.db").as_posix()
    app = create_app(db_url, {"demo": "coord", "beta": "beta"})
    with TestClient(app):
        asyncio.run(
            app.state.journal.create(
                "demo", "blind-study-expired", {"retention_until": "2000-01-01T00:00:00+00:00"}
            )
        )
        asyncio.run(
            app.state.journal.create(
                "demo", "blind-study-invalid", {"status": "open"}
            )
        )
        asyncio.run(
            app.state.journal.create("demo", "blind-study-malformed", [])
        )
        asyncio.run(
            app.state.journal.create(
                "beta", "blind-study-expired", {"retention_until": "2000-01-01T00:00:00+00:00"}
            )
        )

        preview = asyncio.run(
            purge_expired_studies(app.state.journal, "demo", apply=False)
        )
        assert preview["mode"] == "dry_run"
        assert preview["expired_candidates"] == 1
        assert len(preview["candidate_study_ids_sha256"]) == 64
        assert preview["deleted"] == 0
        assert preview["invalid_or_missing_deadline"] == 2
        operator_report = asyncio.run(
            run_purge(db_url, ["demo"], apply=False)
        )
        assert operator_report["status"] == "review_required"
        assert asyncio.run(
            app.state.journal.load("demo", "blind-study-expired")
        ) is not None

        applied = asyncio.run(
            purge_expired_studies(app.state.journal, "demo", apply=True)
        )
        assert applied["deleted"] == 1
        assert len(applied["deleted_study_ids_sha256"]) == 64
        assert asyncio.run(
            app.state.journal.load("demo", "blind-study-expired")
        ) is None
        assert asyncio.run(
            app.state.journal.load("beta", "blind-study-expired")
        ) is not None


def test_legacy_shadow_event_purge_uses_tenant_specific_retention_and_dry_run(
    tmp_path,
):
    db_url = "sqlite+aiosqlite:///" + (tmp_path / "review-purge.db").as_posix()
    app = create_app(db_url, {"demo": "coord", "beta": "beta"})
    now = datetime.now(timezone.utc)
    with TestClient(app):
        async def seed():
            async with app.state.journal.engine.begin() as conn:
                for tenant_id, case_id, recorded_at in (
                    ("demo", "expired-case", now - timedelta(days=90)),
                    ("demo", "recent-case", now - timedelta(days=2)),
                    ("demo", "malformed-case", "not-a-date"),
                    ("beta", "other-tenant-case", now - timedelta(days=90)),
                ):
                    await set_tenant_context(conn, tenant_id)
                    stamp = (
                        recorded_at.isoformat()
                        if isinstance(recorded_at, datetime)
                        else recorded_at
                    )
                    await conn.execute(
                        insert(events).values(
                            tenant=tenant_id,
                            case_id=case_id,
                            revision=1,
                            event={"recorded_at": stamp, "reason": "fixture"},
                        )
                    )

        asyncio.run(seed())
        unconfigured = asyncio.run(run_purge(db_url, ["demo"], apply=False))
        assert unconfigured["status"] == "review_required"
        assert unconfigured["status_applies_to_scope_only"] is True
        assert "upstream provider systems, backups, logs, and operator exports" in unconfigured[
            "excluded_scope"
        ]
        assert any(
            "local provider-call response payloads" in item
            for item in unconfigured["scope"]
        )
        assert (
            unconfigured["tenants"][0]["legacy_shadow_audit"]["status"]
            == "not_configured"
        )

        preview = asyncio.run(
            run_purge(
                db_url,
                ["demo"],
                apply=False,
                review_event_retention_days={"demo": 30},
            )
        )
        audit_preview = preview["tenants"][0]["legacy_shadow_audit"]
        assert audit_preview["mode"] == "dry_run"
        assert audit_preview["candidate_count"] == 1
        assert audit_preview["invalid_or_missing_recorded_at"] == 1
        assert audit_preview["deleted"] == 0

        applied = asyncio.run(
            run_purge(
                db_url,
                ["demo"],
                apply=True,
                review_event_retention_days={"demo": 30},
            )
        )
        audit_result = applied["tenants"][0]["legacy_shadow_audit"]
        assert audit_result["deleted"] == 1
        assert len(audit_result["deleted_ids_sha256"]) == 64

        async def case_ids(tenant_id):
            async with app.state.journal.engine.connect() as conn:
                await set_tenant_context(conn, tenant_id)
                result = await conn.execute(
                    select(events.c.case_id).where(events.c.tenant == tenant_id)
                )
                return set(result.scalars().all())

        assert asyncio.run(case_ids("demo")) == {"recent-case", "malformed-case"}
        assert asyncio.run(case_ids("beta")) == {"other-tenant-case"}


def test_legacy_study_telemetry_purge_uses_migration_age_and_tenant_scope(tmp_path):
    db_url = "sqlite+aiosqlite:///" + (tmp_path / "legacy-telemetry-purge.db").as_posix()
    app = create_app(db_url, {"demo": "coord", "beta": "beta"})
    now = datetime.now(timezone.utc)
    with TestClient(app):
        async def seed():
            async with app.state.journal.engine.begin() as conn:
                for tenant_id, event, migrated_at in (
                    ("demo", "enrollment", now - timedelta(days=90)),
                    ("demo", "export", now - timedelta(days=2)),
                    ("demo", "seal", None),
                    ("beta", "enrollment", now - timedelta(days=90)),
                ):
                    await set_tenant_context(conn, tenant_id)
                    await conn.execute(
                        insert(study_telemetry_legacy).values(
                            tenant_id=tenant_id,
                            event=event,
                            count=3,
                            migrated_at=(
                                migrated_at.isoformat()
                                if migrated_at is not None
                                else None
                            ),
                        )
                    )

        asyncio.run(seed())
        preview = asyncio.run(
            run_purge(
                db_url,
                ["demo"],
                apply=False,
                legacy_study_telemetry_retention_days={"demo": 30},
            )
        )["tenants"][0]["legacy_study_telemetry"]
        assert preview["mode"] == "dry_run"
        assert preview["candidate_count"] == 1
        assert preview["invalid_or_missing_migrated_at"] == 1
        assert preview["deleted"] == 0
        assert len(preview["candidate_event_ids_sha256"]) == 64

        applied = asyncio.run(
            run_purge(
                db_url,
                ["demo"],
                apply=True,
                legacy_study_telemetry_retention_days={"demo": 30},
            )
        )["tenants"][0]["legacy_study_telemetry"]
        assert applied["deleted"] == 1
        assert applied["status"] == "review_required"

        async def stored_events(tenant_id):
            async with app.state.journal.engine.connect() as conn:
                await set_tenant_context(conn, tenant_id)
                rows = await conn.execute(
                    select(study_telemetry_legacy.c.event).where(
                        study_telemetry_legacy.c.tenant_id == tenant_id
                    )
                )
                return set(rows.scalars().all())

        assert asyncio.run(stored_events("demo")) == {"export", "seal"}
        assert asyncio.run(stored_events("beta")) == {"enrollment"}


def test_retention_purge_removes_study_with_withdrawn_exact_source_grant(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("VAULTOPS_STUDY_REVIEWERS", '{"demo":["Judge"]}')
    db_url = "sqlite+aiosqlite:///" + (tmp_path / "revoked-purge.db").as_posix()
    app = create_app(db_url, {"demo": {"Coordinator": "coord", "Judge": "judge"}})
    snapshots = ShadowInput.model_validate(
        {key: sample(key) for key in ("tickets", "billing")}
    )
    bindings = source_bindings(snapshots)
    expires = datetime.now(timezone.utc) + timedelta(days=1)

    with TestClient(app):
        ledger = app.state.purpose_consents
        grant_ids = {}
        for binding_index, binding in enumerate(bindings):
            for purpose_index, purpose in enumerate(("evaluation", "retention")):
                grant_id = f"{binding_index * 2 + purpose_index + 1:032x}"
                grant_ids[binding["source_ref"], purpose] = grant_id
                ledger.create(
                    "demo",
                    "consent-admin",
                    {
                        "grant_id": grant_id,
                        "purpose": purpose,
                        "source_ref": binding["source_ref"],
                        "source_sha256": binding["source_sha256"],
                        "agreement_ref": "agreement:pilot-1",
                        "expires_at": expires,
                    },
                )
        study_key = "blind-study-revoked"
        asyncio.run(
            app.state.journal.create(
                "demo",
                study_key,
                {
                    "retention_until": expires.isoformat(),
                    "source_bindings": bindings,
                },
            )
        )
        ledger.withdraw(
            "demo",
            "consent-admin",
            grant_ids[bindings[0]["source_ref"], "evaluation"],
            "evaluation withdrawn",
        )

        preview = asyncio.run(
            purge_expired_studies(
                app.state.journal,
                "demo",
                purpose_consents=ledger,
                apply=False,
            )
        )
        assert preview["expired_candidates"] == 0
        assert preview["consent_invalid_candidates"] == 1
        assert preview["deleted"] == 0

        applied = asyncio.run(
            purge_expired_studies(
                app.state.journal,
                "demo",
                purpose_consents=ledger,
                apply=True,
            )
        )
        assert applied["consent_invalid_candidates"] == 1
        assert applied["deleted"] == 1
        assert asyncio.run(app.state.journal.load("demo", study_key)) is None


def test_vaultops_study_purge_atomically_preserves_receipt_lineage(tmp_path):
    db_url = "sqlite+aiosqlite:///" + (tmp_path / "receipt-tombstone.db").as_posix()
    journal = Journal(db_url)
    asyncio.run(journal.open())
    store = VaultOpsReceiptStore(journal.engine)
    study_id = "a" * 32
    case_id = "b" * 64
    study_key = "blind-study-" + study_id
    receipt = {
        "tenant_id": "demo",
        "study_id": study_id,
        "case_id": case_id,
        "receipt_version": "vaultops-adjudication.v1",
        "source_family_id": "cohort-synthetic",
    }
    asyncio.run(journal.create("demo", study_key, {"status": "sealed"}))

    async def persist_receipt_fixture():
        async with journal.engine.begin() as connection:
            await set_tenant_context(connection, "demo")
            await connection.execute(insert(vaultops_adjudication_receipts).values(
                tenant_id="demo",
                study_id=study_id,
                case_id=case_id,
                study_key=study_key,
                receipt_sha256=receipt_digest(receipt),
                receipt_json=receipt,
                created_at=datetime.now(timezone.utc).isoformat(),
            ))

    asyncio.run(persist_receipt_fixture())
    reference = {"digest": receipt_digest(receipt)}
    deleted = asyncio.run(
        store.purge_study_and_delete("demo", study_id, 0, reason="retention_expired")
    )
    assert deleted is True
    assert asyncio.run(journal.load("demo", study_key)) is None
    assert asyncio.run(store.get("demo", study_id, case_id)) is None

    async def read_tombstone():
        async with journal.engine.connect() as connection:
            await set_tenant_context(connection, "demo")
            return (
                await connection.execute(
                    select(vaultops_adjudication_tombstones).where(
                        vaultops_adjudication_tombstones.c.tenant_id == "demo",
                        vaultops_adjudication_tombstones.c.study_id == study_id,
                        vaultops_adjudication_tombstones.c.case_id == case_id,
                    )
                )
            ).mappings().one()

    tombstone = asyncio.run(read_tombstone())
    assert tombstone["receipt_sha256"] == reference["digest"]
    assert tombstone["source_family_id"] == "cohort-synthetic"
    assert tombstone["receipt_version"] == "vaultops-adjudication.v1"
    assert tombstone["purge_reason"] == "retention_expired"
    with pytest.raises(Exception):
        asyncio.run(store.issue("demo", study_id, case_id, receipt))

    live_study_id = "d" * 32
    live_case_id = "e" * 64
    live_receipt = receipt | {"study_id": live_study_id, "case_id": live_case_id}

    async def persist_live_fixture():
        live_key = "blind-study-" + live_study_id
        await journal.create("demo", live_key, {"status": "sealed"})
        async with journal.engine.begin() as connection:
            await set_tenant_context(connection, "demo")
            await connection.execute(insert(vaultops_adjudication_receipts).values(
                tenant_id="demo",
                study_id=live_study_id,
                case_id=live_case_id,
                study_key=live_key,
                receipt_sha256=receipt_digest(live_receipt),
                receipt_json=live_receipt,
                created_at=datetime.now(timezone.utc).isoformat(),
            ))

    asyncio.run(persist_live_fixture())
    stale_delete = asyncio.run(
        store.purge_study_and_delete(
            "demo", live_study_id, 7, reason="consent_invalid"
        )
    )
    assert stale_delete is False

    async def live_receipt_remains():
        async with journal.engine.connect() as connection:
            await set_tenant_context(connection, "demo")
            return await connection.scalar(
                select(vaultops_adjudication_receipts.c.receipt_sha256).where(
                    vaultops_adjudication_receipts.c.tenant_id == "demo",
                    vaultops_adjudication_receipts.c.study_id == live_study_id,
                    vaultops_adjudication_receipts.c.case_id == live_case_id,
                )
            )

    assert asyncio.run(live_receipt_remains()) == receipt_digest(live_receipt)
    asyncio.run(journal.engine.dispose())


def test_study_source_bindings_require_exact_evaluation_and_retention_grants(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("VAULTOPS_STUDY_REVIEWERS", '{"demo":["Judge"]}')
    db_url = "sqlite+aiosqlite:///" + (tmp_path / "grants.db").as_posix()
    app = create_app(db_url, {"demo": {"Coordinator": "coord", "Judge": "judge"}})
    snapshots = ShadowInput.model_validate(
        {key: sample(key) for key in ("tickets", "billing")}
    )
    bindings = source_bindings(snapshots)
    grants = {}
    expires = datetime.now(timezone.utc) + timedelta(days=1)

    with TestClient(app):
        ledger = app.state.purpose_consents
        for binding_index, binding in enumerate(bindings):
            for purpose_index, purpose in enumerate(("evaluation", "retention")):
                grant_id = f"{binding_index * 2 + purpose_index + 1:032x}"
                grants[binding["source_ref"], purpose] = grant_id
                ledger.create(
                    "demo",
                    "consent-admin",
                    {
                        "grant_id": grant_id,
                        "purpose": purpose,
                        "source_ref": binding["source_ref"],
                        "source_sha256": binding["source_sha256"],
                        "agreement_ref": "agreement:pilot-1",
                        "expires_at": expires,
                    },
                )

        assert missing_study_grants(ledger, "demo", bindings) == []
        mismatched = [dict(bindings[0], source_sha256="0" * 64)]
        assert len(missing_study_grants(ledger, "demo", mismatched)) == 2
        assert len(missing_study_grants(ledger, "demo", [{"source_ref": "legacy"}])) == 2

        ledger.withdraw(
            "demo",
            "consent-admin",
            grants[bindings[0]["source_ref"], "evaluation"],
            "evaluation withdrawn",
        )
        assert missing_study_grants(ledger, "demo", bindings) == [
            ("evaluation", bindings[0]["source_ref"])
        ]


def test_hosted_study_handler_requires_exact_grants_and_purges_on_withdrawal(tmp_path):
    from types import SimpleNamespace

    db_url = "sqlite+aiosqlite:///" + (tmp_path / "hosted-study.db").as_posix()
    journal = Journal(db_url)
    asyncio.run(journal.open())
    ledger = PurposeConsentLedger(db_url, {"demo": 90})
    telemetry = PilotTelemetry(journal.engine)
    runtime = SimpleNamespace(environment="staging", study_retention_days=90)

    def identify(request: Request):
        request.state.operator = "Coordinator"
        request.state.blind_reviewer = False
        return "demo"

    def tenant():
        return "demo"

    app = FastAPI()
    app.include_router(
        study_routes(
            journal,
            identify,
            tenant,
            {"demo": ["Judge"]},
            telemetry,
            runtime,
            ledger,
        )
    )
    snapshots = {key: sample(key) for key in ("tickets", "billing")}
    body = {
        "study_id": "e" * 32,
        "snapshots": snapshots,
        "protocol": sample("study-protocol"),
    }
    bindings = source_bindings(ShadowInput.model_validate(snapshots))
    from packages.plane3_flywheel.source_family_registry import SourceFamilyRegistry

    family_id = body["protocol"]["cohort_ref"]
    family_members = [
        {
            "product": product,
            "record_id": f"{product}-cohort",
            "record_digest": "c" * 64,
            "record_version": "v1",
            "source_ref": None,
            "source_sha256": None,
        }
        for product in ("forgeproof", "citedesk", "scottystudio")
    ]
    family_members.append({
        "product": "vaultops", "record_id": "vaultops-cohort",
        "record_digest": "d" * 64, "record_version": "v1",
        "source_ref": None, "source_sha256": None,
    })
    family_members.extend({
        "product": "vaultops", "record_id": f"source-{index}",
        "record_digest": binding["source_sha256"], "record_version": "v1",
        **binding,
    } for index, binding in enumerate(bindings))
    asyncio.run(SourceFamilyRegistry(journal.engine).register(
        "demo", family_id,
        authority_ref="synthetic-owner-attestation",
        authority_sha256="e" * 64,
        registered_by="Coordinator",
        members=family_members,
    ))

    with TestClient(app) as client:
        missing_grants = client.post(ROOT, json=body)
        assert missing_grants.status_code == 403, missing_grants.text
        expires = datetime.now(timezone.utc) + timedelta(days=120)
        grant_ids = {}
        for binding_index, binding in enumerate(bindings):
            for purpose_index, purpose in enumerate(("evaluation", "retention")):
                grant_id = f"{binding_index * 2 + purpose_index + 1:032x}"
                grant_ids[binding["source_ref"], purpose] = grant_id
                ledger.create(
                    "demo",
                    "consent-admin",
                    {
                        "grant_id": grant_id,
                        "purpose": purpose,
                        "source_ref": binding["source_ref"],
                        "source_sha256": binding["source_sha256"],
                        "agreement_ref": "agreement:pilot-1",
                        "expires_at": expires,
                    },
                )
        enrollment_response = client.post(ROOT, json=body)
        assert enrollment_response.status_code == 201, enrollment_response.text
        ledger.withdraw(
            "demo",
            "consent-admin",
            grant_ids[bindings[0]["source_ref"], "evaluation"],
            "evaluation withdrawn",
        )
        listing = client.get(ROOT)
        assert listing.status_code == 200
        assert listing.json()["studies"] == []
        assert asyncio.run(
            journal.load("demo", "blind-study-" + body["study_id"])
        ) is None
        assert client.get(ROOT + "/" + body["study_id"]).status_code == 404

    asyncio.run(journal.engine.dispose())


def test_api_grant_withdrawal_deletes_persisted_study_immediately(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_ENV", "development")
    monkeypatch.setenv("AGENT_PURPOSE_GRANTORS", '{"demo":["Owner"]}')
    monkeypatch.setenv("VAULTOPS_STUDY_REVIEWERS", '{"demo":["Judge"]}')
    access = {
        "demo": {
            "Owner": "owner-token-long-enough-for-staging",
            "Coordinator": "coordinator-token-long-enough",
            "Judge": "judge-token-long-enough-for-staging",
        }
    }
    app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / "withdrawal-api.db").as_posix(), access
    )
    snapshots = {key: sample(key) for key in ("tickets", "billing")}
    bindings = source_bindings(ShadowInput.model_validate(snapshots))
    study_id = "f" * 32
    body = {
        "study_id": study_id,
        "snapshots": snapshots,
        "protocol": sample("study-protocol"),
    }
    owner_headers = {"Authorization": "Bearer owner-token-long-enough-for-staging"}
    coordinator_headers = {"Authorization": "Bearer coordinator-token-long-enough"}
    withdrawn_grant_id = "1" * 32

    with TestClient(app) as client:
        for index, binding in enumerate(bindings):
            for purpose in ("evaluation", "retention"):
                grant_id = (
                    withdrawn_grant_id
                    if index == 0 and purpose == "evaluation"
                    else f"{index * 2 + (purpose == 'retention') + 2:032x}"
                )
                created = client.post(
                    "/v1/consents/grants",
                    headers=owner_headers,
                    json={
                        "grant_id": grant_id,
                        "purpose": purpose,
                        "source_ref": binding["source_ref"],
                        "source_sha256": binding["source_sha256"],
                        "agreement_ref": "synthetic-agreement",
                            "expires_at": (
                                datetime.now(timezone.utc) + timedelta(days=7)
                            ).isoformat(),
                    },
                )
                assert created.status_code == 201, created.text

        enrolled = client.post(ROOT, headers=coordinator_headers, json=body)
        assert enrolled.status_code == 201, enrolled.text
        key = "blind-study-" + study_id
        assert asyncio.run(app.state.journal.load("demo", key))[1] is not None

        withdrawn = client.post(
            f"/v1/consents/grants/{withdrawn_grant_id}/withdraw",
            headers=owner_headers,
            json={"reason": "Purpose withdrawn"},
        )
        assert withdrawn.status_code == 200, withdrawn.text
        assert asyncio.run(app.state.journal.load("demo", key)) is None
        assert (
            client.get(ROOT + "/" + study_id, headers=coordinator_headers).status_code
            == 404
        )

    asyncio.run(app.state.journal.engine.dispose())
