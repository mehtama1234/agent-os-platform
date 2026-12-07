"""Integration tests for ADR-010 CiteDesk Policy-Provenance Pilot & VaultOps Bridge."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from apps.api.citedesk_pilot import router as citedesk_pilot_router
from packages.products.citedesk.corpus import VersionedCorpus
from packages.products.citedesk.provenance import (
    MultiHopProvenanceEngine,
    verify_claim_grounding,
)

FIXTURES = Path(__file__).resolve().parents[2] / "specs" / "fixtures"


def _make_standalone_client() -> TestClient:
    app = FastAPI()
    app.include_router(citedesk_pilot_router)
    return TestClient(app)


def test_versioned_corpus_auto_hashes_missing_sha256_and_preserves_pinned_hashes():
    raw_text = "Auto-refund cap is $50 (5000 cents) for late delivery tickets."
    pinned_sha = "a1b2c3d4e5f60000000000000000000000000000000000000000000000000001"
    corpus = VersionedCorpus(
        documents=[
            {"doc_id": "auto_hashed", "text": raw_text},
            {"doc_id": "pre_pinned", "text": "Pinned text.", "sha256": pinned_sha},
        ]
    )

    auto_doc = corpus.get("auto_hashed")
    pinned_doc = corpus.get("pre_pinned")
    assert auto_doc is not None
    assert pinned_doc is not None
    assert auto_doc.sha256 == hashlib.sha256(raw_text.encode("utf-8")).hexdigest()
    assert len(auto_doc.sha256) == 64
    assert pinned_doc.sha256 == pinned_sha


def test_two_hop_cross_reference_resolution_and_total_synthesis():
    fx = json.loads((FIXTURES / "citedesk_two_hop_corpus.json").read_text(encoding="utf-8"))
    corpus = VersionedCorpus.from_fixture(fx["documents"])
    engine = MultiHopProvenanceEngine(corpus=corpus)

    result = engine.answer_with_citations(question=fx["question"])

    assert result["hops_executed"] == 2
    assert result["total_usd_millions"] == fx["expected_total_usd_millions"]
    assert [c["doc_id"] for c in result["citations"]] == fx["required_cited_docs"]
    assert result["grounding_verdict"]["verified"] is True
    assert result["grounding_verdict"]["ungrounded_claims"] == []

    hop2 = result["hop_trace"][1]
    assert hop2["doc_id"] == "exhibit_21_4_helios"
    assert hop2["reason"] == "cross_reference"
    assert hop2["reference"] == "Exhibit 21.4"
    assert hop2["from_doc_id"] == "10k_main_note4"

    for cite in result["citations"]:
        doc = corpus.get(cite["doc_id"])
        assert doc is not None
        assert len(cite["sha256"]) == 64
        assert cite["sha256"] == doc.sha256
        assert cite["span"] in doc.text


def test_mid_case_policy_revision_boundary_dates_and_missing_window():
    corpus = VersionedCorpus(
        documents=[
            {
                "doc_id": "refund_policy_v1",
                "effective_from": "2026-01-01T00:00:00Z",
                "effective_until": "2026-06-30T23:59:59Z",
                "text": "Auto-refund cap is $50 (5000 cents) for late delivery tickets.",
            },
            {
                "doc_id": "refund_policy_v2",
                "effective_from": "2026-07-01T00:00:00Z",
                "effective_until": "2026-12-31T23:59:59Z",
                "text": "Auto-refund cap is $75 (7500 cents) for late delivery tickets.",
            },
        ]
    )
    engine = MultiHopProvenanceEngine(corpus=corpus)

    end_of_h1 = engine.resolve_governing_policy(topic="refund_cap", as_of="2026-06-30T23:59:59Z")
    start_of_h2 = engine.resolve_governing_policy(topic="refund_cap", as_of="2026-07-01T00:00:00Z")

    assert end_of_h1["doc_id"] == "refund_policy_v1"
    assert len(end_of_h1["sha256"]) == 64
    assert "$50" in end_of_h1["span"]

    assert start_of_h2["doc_id"] == "refund_policy_v2"
    assert len(start_of_h2["sha256"]) == 64
    assert "$75" in start_of_h2["span"]

    with pytest.raises(LookupError):
        engine.resolve_governing_policy(topic="refund_cap", as_of="2025-12-31T23:59:59Z")


def test_claim_grounding_rejects_ungrounded_numbers_tampered_hashes_and_non_verbatim_spans():
    fx = json.loads((FIXTURES / "citedesk_two_hop_corpus.json").read_text(encoding="utf-8"))
    corpus = VersionedCorpus.from_fixture(fx["documents"])
    exhibit = corpus.get("exhibit_21_4_helios")
    assert exhibit is not None

    # 1. Hallucinated numeric claim ($999M) attached to a real $45M span must be rejected.
    bad_num = verify_claim_grounding(
        claims=[
            {
                "claim": "Helios guarantees $999M in debt.",
                "citations": [
                    {
                        "doc_id": exhibit.doc_id,
                        "sha256": exhibit.sha256,
                        "span": exhibit.text,
                    }
                ],
            }
        ],
        corpus_docs=corpus,
    )
    assert bad_num["verified"] is False
    assert len(bad_num["ungrounded_claims"]) == 1
    assert "ungrounded_numeric_values" in bad_num["ungrounded_claims"][0]["reason"]

    # 2. Tampered SHA-256 hash must be rejected.
    bad_hash = verify_claim_grounding(
        claims=[
            {
                "claim": "Acme guarantees $45M in Helios lease obligations.",
                "citations": [
                    {
                        "doc_id": exhibit.doc_id,
                        "sha256": "0" * 64,
                        "span": exhibit.text,
                    }
                ],
            }
        ],
        corpus_docs=corpus,
    )
    assert bad_hash["verified"] is False
    assert "sha256_mismatch" in bad_hash["ungrounded_claims"][0]["reason"]

    # 3. Non-verbatim span must be rejected.
    bad_span = verify_claim_grounding(
        claims=[
            {
                "claim": "Acme guarantees $45M in Helios lease obligations.",
                "citations": [
                    {
                        "doc_id": exhibit.doc_id,
                        "sha256": exhibit.sha256,
                        "span": "Paraphrased span not verbatim in filing ($45M).",
                    }
                ],
            }
        ],
        corpus_docs=corpus,
    )
    assert bad_span["verified"] is False
    assert "span_not_verbatim" in bad_span["ungrounded_claims"][0]["reason"]

    # 4. Exact grounded claim with matching SHA-256 and verbatim span must pass.
    good = verify_claim_grounding(
        claims=[
            {
                "claim": "Acme unconditionally guarantees $45M in Helios equipment lease obligations.",
                "citations": [
                    {
                        "doc_id": exhibit.doc_id,
                        "sha256": exhibit.sha256,
                        "span": exhibit.text,
                    }
                ],
            }
        ],
        corpus_docs=corpus,
    )
    assert good["verified"] is True
    assert good["ungrounded_claims"] == []


def test_standalone_fastapi_router_endpoints():
    client = _make_standalone_client()

    corpus_res = client.get("/v1/citedesk/pilot/corpus")
    assert corpus_res.status_code == 200
    corpus_body = corpus_res.json()
    doc_ids = {d["doc_id"] for d in corpus_body["documents"]}
    assert {"10k_main_note4", "exhibit_21_4_helios", "refund_policy_v1", "refund_policy_v2"} <= doc_ids

    query_res = client.post(
        "/v1/citedesk/pilot/query",
        json={"question": corpus_body["default_question"]},
    )
    assert query_res.status_code == 200
    q_body = query_res.json()
    assert q_body["hops_executed"] >= 2
    assert q_body["total_usd_millions"] == 165
    assert q_body["grounding_verdict"]["verified"] is True

    may_res = client.post(
        "/v1/citedesk/pilot/policy/resolve",
        json={
            "topic": "refund_cap",
            "as_of": "2026-05-15T12:00:00Z",
            "case_id": "vaultops-case-001",
        },
    )
    assert may_res.status_code == 200
    assert may_res.json()["doc_id"] == "refund_policy_v1"
    assert may_res.json()["vaultops_case_id"] == "vaultops-case-001"

    aug_res = client.post(
        "/v1/citedesk/pilot/policy/resolve",
        json={
            "topic": "refund_cap",
            "as_of": "2026-08-15T12:00:00Z",
            "case_id": "vaultops-case-002",
        },
    )
    assert aug_res.status_code == 200
    assert aug_res.json()["doc_id"] == "refund_policy_v2"

    missing_res = client.post(
        "/v1/citedesk/pilot/policy/resolve",
        json={"topic": "refund_cap", "as_of": "2024-01-01T00:00:00Z"},
    )
    assert missing_res.status_code == 404

    invalid_ts_res = client.post(
        "/v1/citedesk/pilot/policy/resolve",
        json={"topic": "refund_cap", "as_of": "not-a-timestamp"},
    )
    assert invalid_ts_res.status_code == 422

    reject_res = client.post(
        "/v1/citedesk/pilot/verify",
        json={"claims": [{"claim": "Helios guarantees $999M in debt.", "citations": []}]},
    )
    assert reject_res.status_code == 200
    assert reject_res.json()["verified"] is False
    assert len(reject_res.json()["ungrounded_claims"]) == 1

    accept_res = client.post(
        "/v1/citedesk/pilot/verify",
        json={"claims": q_body["claims"]},
    )
    assert accept_res.status_code == 200
    assert accept_res.json()["verified"] is True


def test_authenticated_citedesk_encrypted_evidence_lifecycle(tmp_path, monkeypatch):
    import base64
    from datetime import datetime, timedelta, timezone
    from functools import partial
    from uuid import uuid4

    from fastapi.testclient import TestClient
    from apps.api.main import create_app
    from apps.api.citedesk_evidence import source_snapshot_digest

    monkeypatch.setenv("CITEDESK_ARTIFACT_KEY", base64.urlsafe_b64encode(b"e" * 32).decode())
    monkeypatch.setenv("AGENT_PURPOSE_GRANTORS", '{"tenant-a":["Grantor"]}')
    monkeypatch.setenv("PURPOSE_CONSENT_USE_RETENTION_DAYS", '{"tenant-a":365}')
    token = "tenant-a-token-with-sufficient-length"
    token_b = "tenant-b-token-with-sufficient-length"
    app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / "citedesk-api.sqlite3").as_posix(),
        {"tenant-a": {"Grantor": token}, "tenant-b": token_b},
    )
    documents = [{
        "doc_id": "synthetic-policy-v1",
        "text": "Refund cap is $25 for late delivery.",
        "effective_from": "2026-01-01T00:00:00Z",
        "effective_until": "2027-01-01T00:00:00Z",
    }]
    claims = [{
        "claim": "Refund cap is $25.",
        "citations": [{
            "doc_id": documents[0]["doc_id"],
            "sha256": hashlib.sha256(documents[0]["text"].encode()).hexdigest(),
            "span": documents[0]["text"],
        }],
    }]
    headers = {"Authorization": "Bearer " + token}
    with TestClient(app) as client:
        ledger = client.app.state.purpose_consents
        family_members = [
            {
                "product": product,
                "record_id": f"synthetic-family-{product}",
                "record_digest": "a" * 64,
                "record_version": "synthetic-test-v1",
                "source_ref": "synthetic-source" if product == "citedesk" else None,
                "source_sha256": (
                    source_snapshot_digest(documents) if product == "citedesk" else None
                ),
            }
            for product in ("forgeproof", "vaultops", "citedesk", "scottystudio")
        ]
        client.portal.call(partial(
            client.app.state.source_family_registry.register,
            "tenant-a",
            "synthetic-family",
            authority_ref="synthetic-owner-record",
            authority_sha256="b" * 64,
            registered_by="synthetic-owner",
            members=family_members,
        ))
        body = {
            "source_ref": "synthetic-source", "source_family_id": "synthetic-family",
            "as_of": "2026-06-01T00:00:00Z", "documents": documents, "claims": claims,
            "retention_until": (datetime.now(timezone.utc) + timedelta(days=10)).isoformat(),
        }
        prepared = client.post(
            "/v1/citedesk/pilot/evidence/prepare",
            headers=headers,
            json=body,
        )
        assert prepared.status_code == 200, prepared.text
        digest = prepared.json()["source_sha256"]
        assert prepared.json()["source_documents_sha256"]
        grant_ids = []
        for purpose in ("evaluation", "retention"):
            grant_id = uuid4().hex
            ledger.create("tenant-a", "fixture-operator", {
                "grant_id": grant_id, "purpose": purpose,
                "source_ref": "synthetic-source", "source_sha256": digest,
                "agreement_ref": "synthetic-only",
                "expires_at": datetime.now(timezone.utc) + timedelta(days=30),
            })
            grant_ids.append(grant_id)
        body["evaluation_grant_id"], body["retention_grant_id"] = grant_ids
        for field, changed_value in (
            ("as_of", "2026-06-02T00:00:00Z"),
            ("source_family_id", "other-family"),
            ("retention_until", (datetime.now(timezone.utc) + timedelta(days=9)).isoformat()),
            ("claims", [{"claim": "Changed claim.", "citations": []}]),
        ):
            changed = client.post(
                "/v1/citedesk/pilot/evidence",
                headers=headers,
                json=body | {field: changed_value},
            )
            assert changed.status_code == 403
        created = client.post("/v1/citedesk/pilot/evidence", headers=headers, json=body)
        assert created.status_code == 200, created.text
        assert created.json()["verified"] is True
        assert created.json()["authorization_sha256"] == digest
        evidence_id = created.json()["evidence_id"]
        loaded = client.get(f"/v1/citedesk/pilot/evidence/{evidence_id}", headers=headers)
        assert loaded.status_code == 200
        assert loaded.headers["Cache-Control"] == "no-store"
        assert loaded.json()["documents"][0]["doc_id"] == documents[0]["doc_id"]
        assert loaded.json()["documents"][0]["sha256"] == hashlib.sha256(
            documents[0]["text"].encode()
        ).hexdigest()
        purged = client.delete(f"/v1/citedesk/pilot/evidence/{evidence_id}", headers=headers)
        assert purged.status_code == 200
        assert client.get(f"/v1/citedesk/pilot/evidence/{evidence_id}", headers=headers).status_code == 410
        withdrawn_receipt = client.post("/v1/citedesk/pilot/evidence", headers=headers, json=body)
        assert withdrawn_receipt.status_code == 200, withdrawn_receipt.text
        withdrawn_id = withdrawn_receipt.json()["evidence_id"]
        withdrawn = client.post(
            f"/v1/consents/grants/{body['evaluation_grant_id']}/withdraw",
            headers=headers,
            json={"reason": "synthetic fixture withdrawal"},
        )
        assert withdrawn.status_code == 200, withdrawn.text
        assert client.get(f"/v1/citedesk/pilot/evidence/{withdrawn_id}", headers=headers).status_code == 410
        foreign = client.get(
            f"/v1/citedesk/pilot/evidence/{evidence_id}",
            headers={"Authorization": "Bearer " + token_b},
        )
        assert foreign.status_code == 404
