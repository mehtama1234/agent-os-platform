"""Exact-source training grant enforcement and derived checkpoint invalidation."""

from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
from uuid import uuid4

import pytest
import yaml
from fastapi.testclient import TestClient

from apps.api.main import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_POLICY", "mock")
    monkeypatch.setenv("AGENT_SANDBOX", "fixture")
    monkeypatch.setenv("AGENT_TRAINER", "offline")
    monkeypatch.setenv("AGENT_PURPOSE_GRANTORS", '{"tenant-a":["Owner"]}')
    token = "tenant-a-owner-token-long-enough"
    app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / "training-purpose.sqlite3").as_posix(),
        {"tenant-a": {"Owner": token}},
    )
    with TestClient(app, headers={"Authorization": "Bearer " + token}) as test_client:
        yield test_client


def source_and_digest(client):
    created = client.post(
        "/v1/runs",
        json={
            "tenant_id": "tenant-a",
            "product": "citedesk",
            "task": "Check this synthetic filing",
            "clarify_first": False,
        },
    )
    assert created.status_code == 201, created.text
    run_id = created.json()["run_id"]
    source = client.get(f"/v1/runs/{run_id}").json()
    assert source["proof"]["verified"]
    assert len(source["training_source_sha256"]) == 64
    return run_id, source["training_source_sha256"]


def grant(client, run_id, source_sha256):
    return client.post(
        "/v1/consents/grants",
        json={
            "grant_id": uuid4().hex,
            "purpose": "training",
            "source_ref": run_id,
            "source_sha256": source_sha256,
            "agreement_ref": "synthetic-training-purpose",
            "expires_at": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat(),
        },
    )


def train(client, run_id):
    return client.post(
        "/v1/rl/jobs",
        json={
            "tenant_id": "tenant-a",
            "base_model": "mock-policy-v1",
            "algorithm": "sft_masked",
            "source_run_ids": [run_id],
        },
    )


def test_training_rejects_missing_and_wrong_digest_grants(client):
    run_id, source_sha256 = source_and_digest(client)
    missing = train(client, run_id)
    assert missing.status_code == 409
    assert "exact source digest" in missing.json()["detail"]

    assert grant(client, run_id, "0" * 64).status_code == 201
    mismatch = train(client, run_id)
    assert mismatch.status_code == 409

    assert grant(client, run_id, source_sha256).status_code == 201
    valid = train(client, run_id)
    assert valid.status_code == 201, valid.text
    job = valid.json()
    assert job["checkpoint"]
    assert job["source_manifest"][0]["source_sha256"] == source_sha256
    assert job["source_manifest"][0]["training_grant_id"]


def test_withdrawal_immediately_invalidates_dependent_checkpoint(client):
    run_id, source_sha256 = source_and_digest(client)
    grant_response = grant(client, run_id, source_sha256)
    assert grant_response.status_code == 201
    grant_id = grant_response.json()["grant_id"]
    trained = train(client, run_id)
    assert trained.status_code == 201, trained.text
    job = trained.json()
    assert job["checkpoint"]

    from apps.api.vaultops_releases import KEY as release_state_key, empty_state

    evaluation_id = uuid4().hex
    release_ref = {
        "job_id": job["job_id"],
        "checkpoint_id": job["checkpoint"]["checkpoint_id"],
        "sources": [run_id],
        "evaluation_id": evaluation_id,
    }
    release_state = empty_state()
    # The release state document must match the revision stored in run_journal.
    release_state["revision"] = 0
    release_state["stack"] = [release_ref]
    release_state["history"] = [{
        "request_id": uuid4().hex,
        "expected_revision": 3,
        "action": "promote",
        "target_id": evaluation_id,
        "reason": "synthetic",
        "actor": "Owner",
        "at": datetime.now(timezone.utc).isoformat(),
        "intent": "a" * 64,
        "active": evaluation_id,
    }]
    evaluation = {
        "evaluation_id": evaluation_id,
        "status": "eligible",
        "reference": release_ref,
        "incumbent": None,
        "suite": {"manifest": [{"case_id": "synthetic", "evidence_hash": "private"}]},
        "decisions": {"synthetic": {"prompt": "sensitive derived content"}},
    }
    with client.app.state.training_invalidations.database.connect("tenant-a") as connection:
        connection.execute(
            "INSERT INTO run_journal (tenant, id, revision, document) VALUES (?, ?, ?, ?)",
            ("tenant-a", release_state_key, 0, json.dumps(release_state)),
        )
        connection.execute(
            "INSERT INTO run_journal (tenant, id, revision, document) VALUES (?, ?, ?, ?)",
            ("tenant-a", "release-" + evaluation_id, 0, json.dumps(evaluation)),
        )

    withdrawn = client.post(
        f"/v1/consents/grants/{grant_id}/withdraw",
        json={"reason": "Synthetic withdrawal rehearsal"},
    )
    assert withdrawn.status_code == 200, withdrawn.text
    assert withdrawn.json()["status"] == "withdrawn"
    visible = client.get(f"/v1/rl/jobs/{job['job_id']}").json()
    assert visible["availability"] == "revoked"
    assert visible["checkpoint"] is None
    assert visible["invalidation_events"][0]["reason"] == "purpose_grant_withdrawn"
    with client.app.state.training_invalidations.database.connect("tenant-a") as connection:
        stored = connection.execute(
            "SELECT document FROM run_journal WHERE tenant = ? AND id = ?",
            ("tenant-a", "job-" + job["job_id"]),
        ).fetchone()
    stored_job = stored["document"]
    if isinstance(stored_job, str):
        stored_job = json.loads(stored_job)
    assert stored_job["payload_purged"] is True
    assert stored_job["application_payload_erased"] is True
    assert stored_job["source_bindings_sha256"]
    assert stored_job["checkpoint"] is None
    assert stored_job["external_checkpoint_deletion"] == "not_verified"
    assert "source_manifest" not in stored_job
    assert "rollouts" not in stored_job
    with client.app.state.training_invalidations.database.connect("tenant-a") as connection:
        state_row = connection.execute(
            "SELECT document FROM run_journal WHERE tenant = ? AND id = ?",
            ("tenant-a", release_state_key),
        ).fetchone()
        evaluation_row = connection.execute(
            "SELECT document FROM run_journal WHERE tenant = ? AND id = ?",
            ("tenant-a", "release-" + evaluation_id),
        ).fetchone()
    stored_state = state_row["document"]
    stored_evaluation = evaluation_row["document"]
    if isinstance(stored_state, str):
        stored_state = json.loads(stored_state)
    if isinstance(stored_evaluation, str):
        stored_evaluation = json.loads(stored_evaluation)
    assert stored_state["stack"] == []
    assert stored_state["invalidations"][0]["evaluation_id"] == evaluation_id
    assert stored_state["history"][0]["target_redacted"] is True
    assert run_id not in json.dumps(stored_state)
    assert stored_evaluation["payload_purged"] is True
    assert "decisions" not in stored_evaluation
    assert stored_evaluation["external_checkpoint_deletion"] == "not_verified"
    worklist = client.app.state.training_invalidations.provider_checkpoint_deletion_worklist(
        "tenant-a"
    )
    assert worklist["external_deletion_verified"] is False
    assert worklist["unresolved_checkpoint_job_count"] == 0
    assert len(worklist["entries"]) == 1
    worklist_entry = worklist["entries"][0]
    assert worklist_entry["checkpoint_id"] == job["checkpoint"]["checkpoint_id"]
    assert worklist_entry["affected_job_ids"] == [job["job_id"]]
    assert worklist_entry["external_deletion_status"] == "not_verified"
    assert run_id not in json.dumps(worklist)
    assert train(client, run_id).status_code == 409
    with pytest.raises(Exception, match="training invalidation records are immutable"):
        with client.app.state.training_invalidations.database.connect("tenant-a") as connection:
            connection.execute(
                "UPDATE training_invalidations SET reason = ? WHERE tenant_id = ? AND job_id = ?",
                ("rewritten", "tenant-a", job["job_id"]),
            )


def test_expired_training_grant_invalidates_checkpoint(client, monkeypatch):
    run_id, source_sha256 = source_and_digest(client)
    created = grant(client, run_id, source_sha256)
    assert created.status_code == 201
    job = train(client, run_id).json()
    assert job["checkpoint"]

    import apps.api.purpose_consent as purpose_consent

    real_now = purpose_consent.utc_now
    monkeypatch.setattr(
        purpose_consent,
        "utc_now",
        lambda: real_now() + timedelta(days=2),
    )
    visible = client.get(f"/v1/rl/jobs/{job['job_id']}").json()
    assert visible["availability"] == "revoked"
    assert visible["checkpoint"] is None
    assert visible["invalidation_events"][0]["reason"] == "grant_expired"
    with client.app.state.training_invalidations.database.connect("tenant-a") as connection:
        stored = connection.execute(
            "SELECT document FROM run_journal WHERE tenant = ? AND id = ?",
            ("tenant-a", "job-" + job["job_id"]),
        ).fetchone()["document"]
    if isinstance(stored, str):
        stored = json.loads(stored)
    assert stored["payload_purged"] is True
    assert train(client, run_id).status_code == 409


def test_provider_deletion_evidence_requires_distinct_review_and_stays_unverified(client):
    store = client.app.state.provider_deletion_evidence
    invalidations = client.app.state.training_invalidations
    invalidations.record(
        "tenant-a",
        {"job_id": uuid4().hex, "checkpoint": {"checkpoint_id": "checkpoint-for-evidence"}},
        {"run_id": "synthetic-source", "training_grant_id": uuid4().hex,
         "source_sha256": "d" * 64},
        "grant_withdrawn",
    )
    worklist = invalidations.provider_checkpoint_deletion_worklist("tenant-a")
    assert worklist["worklist_sha256"] == invalidations.provider_checkpoint_deletion_worklist(
        "tenant-a"
    )["worklist_sha256"]
    submission = uuid4().hex
    review = uuid4().hex
    evidence = store.report(
        "tenant-a", event_id=submission, actor_id="owner-1",
        checkpoint_id_sha256=hashlib.sha256(b"checkpoint-for-evidence").hexdigest(),
        worklist_sha256=worklist["worklist_sha256"],
        provider_code="provider_alpha", outcome="deleted_reported",
        evidence_sha256="c" * 64,
    )
    assert evidence == {
        "event_id": submission,
        "status": "evidence_submitted",
        "external_deletion_status": "not_verified",
    }
    with pytest.raises(ValueError, match="distinct reviewer"):
        store.review("tenant-a", event_id=review, submission_id=submission,
                     actor_id="owner-1", accepted=True, reason_code="reviewed")
    with pytest.raises(ValueError, match="lowercase SHA-256"):
        store.report(
            "tenant-a", event_id=uuid4().hex, actor_id="owner-1",
            checkpoint_id_sha256="not-a-digest", worklist_sha256=worklist["worklist_sha256"],
            provider_code="provider_alpha", outcome="deleted_reported",
            evidence_sha256="c" * 64,
        )
    with pytest.raises(ValueError, match="current tenant invalidation worklist"):
        store.report(
            "tenant-a", event_id=uuid4().hex, actor_id="owner-1",
            checkpoint_id_sha256=hashlib.sha256(b"checkpoint-for-evidence").hexdigest(),
            worklist_sha256="e" * 64, provider_code="provider_alpha",
            outcome="deleted_reported", evidence_sha256="c" * 64,
        )
    with pytest.raises(ValueError, match="not present in the current tenant worklist"):
        store.report(
            "tenant-a", event_id=uuid4().hex, actor_id="owner-1",
            checkpoint_id_sha256=hashlib.sha256(b"unrelated-checkpoint").hexdigest(),
            worklist_sha256=worklist["worklist_sha256"], provider_code="provider_alpha",
            outcome="deleted_reported", evidence_sha256="c" * 64,
        )
    result = store.review(
        "tenant-a", event_id=review, submission_id=submission,
        actor_id="reviewer-2", accepted=True, reason_code="digest_and_scope_checked",
    )
    assert result["status"] == "evidence_reviewed"
    assert result["external_deletion_status"] == "not_verified"
    with store.database.connect("tenant-a") as connection:
        rows = connection.execute(
            "SELECT event_type, actor_id, evidence_sha256 FROM provider_deletion_evidence "
            "WHERE tenant_id = ? ORDER BY event_id", ("tenant-a",)
        ).fetchall()
    assert {row["event_type"] for row in rows} == {"reported", "review_accepted"}
    assert "c" * 64 in {row["evidence_sha256"] for row in rows}
    with pytest.raises(Exception, match="provider deletion evidence is immutable"):
        with store.database.connect("tenant-a") as connection:
            connection.execute(
                "UPDATE provider_deletion_evidence SET reason_code = ? WHERE tenant_id = ?",
                ("rewritten", "tenant-a"),
            )


def test_provider_deletion_evidence_operator_routes_enforce_distinct_review(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_POLICY", "mock")
    monkeypatch.setenv("AGENT_SANDBOX", "fixture")
    monkeypatch.setenv("AGENT_TRAINER", "offline")
    owner_token = "tenant-a-owner-token-long-enough"
    reviewer_token = "tenant-a-reviewer-token-long-enough"
    app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / "provider-evidence-api.sqlite3").as_posix(),
        {"tenant-a": {"Owner": owner_token, "Reviewer": reviewer_token}},
    )
    contract = yaml.safe_load(
        (Path(__file__).resolve().parents[2] / "specs/contracts/openapi.yaml").read_bytes()
    )
    generated = app.openapi()["paths"]
    for method, path, status in (
        ("post", "/v1/operator/provider-deletion-evidence", "201"),
        ("get", "/v1/operator/provider-deletion-evidence/{submission_id}", "200"),
        ("post", "/v1/operator/provider-deletion-evidence/{submission_id}/review", "200"),
    ):
        assert "Cache-Control" in generated[path][method]["responses"][status]["headers"]
        assert "Cache-Control" in contract["paths"][path][method]["responses"][status]["headers"]
    owner_headers = {"Authorization": "Bearer " + owner_token}
    reviewer_headers = {"Authorization": "Bearer " + reviewer_token}
    with TestClient(app) as api:
        app.state.training_invalidations.record(
            "tenant-a",
            {"job_id": uuid4().hex, "checkpoint": {"checkpoint_id": "api-checkpoint"}},
            {"run_id": "api-source", "training_grant_id": uuid4().hex,
             "source_sha256": "d" * 64},
            "grant_withdrawn",
        )
        current_worklist = app.state.training_invalidations.provider_checkpoint_deletion_worklist(
            "tenant-a"
        )
        payload = {
            "checkpoint_id_sha256": hashlib.sha256(b"api-checkpoint").hexdigest(),
            "worklist_sha256": current_worklist["worklist_sha256"],
            "provider_code": "provider_alpha",
            "outcome": "deleted_reported",
            "evidence_sha256": "c" * 64,
            "reason_code": "owner_attestation",
        }
        report = api.post(
            "/v1/operator/provider-deletion-evidence",
            headers=owner_headers,
            json=payload,
        )
        assert report.status_code == 201, report.text
        assert report.headers["cache-control"] == "no-store"
        submission_id = report.json()["event_id"]
        assert report.json()["external_deletion_status"] == "not_verified"
        assert app.state.provider_deletion_evidence.get_submission(
            "tenant-a", submission_id
        ) is not None
        inspected = api.get(
            f"/v1/operator/provider-deletion-evidence/{submission_id}",
            headers=reviewer_headers,
        )
        assert inspected.status_code == 200, inspected.text
        assert inspected.headers["cache-control"] == "no-store"
        assert inspected.json()["evidence_sha256"] == "c" * 64
        review_path = f"/v1/operator/provider-deletion-evidence/{submission_id}/review"
        owner_review = api.post(
            review_path, headers=owner_headers,
            json={"accepted": True, "reason_code": "checked"},
        )
        assert owner_review.status_code == 422
        review = api.post(
            review_path, headers=reviewer_headers,
            json={"accepted": True, "reason_code": "digest_checked"},
        )
        assert review.status_code == 200, review.text
        assert review.headers["cache-control"] == "no-store"
        assert review.json() == {
            "event_id": review.json()["event_id"],
            "status": "evidence_reviewed",
            "external_deletion_status": "not_verified",
        }
        stored = api.get(
            f"/v1/operator/provider-deletion-evidence/{submission_id}",
            headers=reviewer_headers,
        ).json()
        assert stored["external_deletion_status"] == "not_verified"
        assert stored["reviews"][0]["actor_id"] == "Reviewer"
        duplicate = api.post(
            review_path, headers=reviewer_headers,
            json={"accepted": False, "reason_code": "changed_decision"},
        )
        assert duplicate.status_code == 422

    unnamed_app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / "provider-evidence-unnamed.sqlite3").as_posix(),
        {"tenant-a": owner_token},
    )
    with TestClient(unnamed_app, headers={"Authorization": "Bearer " + owner_token}) as api:
        denied = api.post("/v1/operator/provider-deletion-evidence", json=payload)
        assert denied.status_code == 403


def test_source_mutation_invalidates_bound_checkpoint(client):
    run_id, source_sha256 = source_and_digest(client)
    assert grant(client, run_id, source_sha256).status_code == 201
    job = train(client, run_id).json()
    assert job["checkpoint"]

    ledger = client.app.state.purpose_consents
    with ledger.database.connect("tenant-a") as connection:
        row = connection.execute(
            "SELECT document FROM run_journal WHERE tenant = ? AND id = ?",
            ("tenant-a", run_id),
        ).fetchone()
        document = row["document"]
        if isinstance(document, str):
            document = json.loads(document)
        document["turns"][0]["prompt_token_ids"][0] += 1
        connection.execute(
            "UPDATE run_journal SET document = ? WHERE tenant = ? AND id = ?",
            (json.dumps(document), "tenant-a", run_id),
        )

    visible = client.get(f"/v1/rl/jobs/{job['job_id']}").json()
    assert visible["availability"] == "revoked"
    assert visible["checkpoint"] is None
    assert visible["invalidation_events"][0]["reason"] == "source_changed"
    assert train(client, run_id).status_code == 409
