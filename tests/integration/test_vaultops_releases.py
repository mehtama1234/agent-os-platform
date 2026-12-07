import asyncio
import json
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from apps.api import vaultops_releases
from apps.api.main import create_app
from tests.support.training_consent import install_synthetic_training_grants

ROUTING = "/v1/vaultops/routing"
SHADOW = "/v1/vaultops/shadow"
DATA = Path(__file__).resolve().parents[2] / "apps/web/public/shadow"


@pytest.fixture
def pilot(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "VAULTOPS_RELEASE_OPERATORS", '{"demo":["Alex"],"other":["Alex"]}'
    )
    monkeypatch.setenv("AGENT_PURPOSE_GRANTORS", '{"demo":["Alex"]}')
    monkeypatch.setenv("AGENT_POLICY", "mock")
    monkeypatch.setenv("AGENT_TRAINER", "offline")
    with TestClient(
        create_app(
            "sqlite+aiosqlite:///" + (tmp_path / "release.db").as_posix(),
            {"demo": {"Alex": "manager", "Sam": "reader"}, "other": {"Alex": "other"}},
        )
    ) as client:
        client.headers["Authorization"] = "Bearer manager"
        install_synthetic_training_grants(client)
        yield client


def reviewed(client, suffix, *, open_duplicate=False, claim_suffix=None):
    snapshots = {
        key: json.loads((DATA / (key + ".json")).read_bytes())
        for key in ("tickets", "billing")
    }
    for export in snapshots.values():
        for row in export["records"]:
            if open_duplicate and "ticket_id" in row and row["charge_id"] == "ch_401":
                row["status"] = "open"
            for key in ("ticket_id", "refund_id", "charge_id", "claim_id"):
                if row.get(key):
                    row[key] += (
                        claim_suffix
                        if key == "claim_id" and claim_suffix is not None
                        else suffix
                    )
    cases = client.post(SHADOW + "/reconcile", json=snapshots).json()["cases"]
    for case in cases:
        expected = (
            "matched"
            if case["charge_id"].startswith(("ch_401", "ch_403"))
            else "review"
        )
        response = client.post(
            f"{SHADOW}/cases/{case['case_id']}/decisions",
            json=dict(
                snapshots=snapshots,
                expected_revision=0,
                evidence_hash=case["evidence_hash"],
                operator="Alex",
                reason="Compared the two exports",
                decision="review_complete",
                expected_disposition=expected,
            ),
        )
        assert response.is_success, response.text
    return snapshots


def train(client, preview=None, product="citedesk"):
    run = client.post(
        "/v1/runs",
        json=dict(
            product=product,
            tenant_id="demo",
            task="Read the filing",
            clarify_first=False,
        ),
    ).json()
    body = dict(
        tenant_id="demo",
        base_model="mock-policy-v1",
        algorithm="sft_masked",
        source_run_ids=[run["run_id"]],
    )
    response = client.post("/v1/rl/jobs", json=body | {"vaultops_evaluation": preview})
    assert response.is_success, response.text
    return body, response.json()


def evaluation(job, snapshots):
    return dict(request_id=uuid4().hex, job_id=job["job_id"], snapshots=snapshots)


def change(action, target, revision):
    return dict(
        action=action,
        target_id=target,
        expected_revision=revision,
        request_id=uuid4().hex,
        reason="Operator release decision",
    )


@pytest.mark.parametrize("environment", ["staging", "production"])
def test_hosted_vaultops_model_scoring_and_promotion_fail_closed_without_consent(
    tmp_path, monkeypatch, environment
):
    monkeypatch.setenv("AGENT_ENV", environment)
    monkeypatch.setenv("AGENT_POLICY", "mock")
    monkeypatch.setenv("AGENT_TRAINER", "offline")
    monkeypatch.setenv("VAULTOPS_RELEASE_OPERATORS", '{"demo":["Alex"]}')
    manager = "m" * 40
    reader = "r" * 40
    app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / f"{environment}-consent.db").as_posix(),
        {"demo": {"Alex": manager, "Sam": reader}},
    )
    with TestClient(app) as client:
        client.headers["Authorization"] = "Bearer " + manager
        snapshots = {
            key: json.loads((DATA / (key + ".json")).read_bytes())
            for key in ("tickets", "billing")
        }
        for export in snapshots.values():
            export["tenant_id"] = "demo"

        scored = client.post(
            ROUTING + "/evaluations",
            json={"request_id": "a" * 32, "job_id": "b" * 32, "snapshots": snapshots},
        )
        promoted = client.post(
            ROUTING + "/changes",
            json=change("promote", "b" * 32, 0) | {"request_id": "c" * 32},
        )
        assert scored.status_code == 503
        assert promoted.status_code == 503

        state = vaultops_releases.empty_state()
        state["stack"].append(
            {
                "job_id": "b" * 32,
                "checkpoint_id": "checkpoint-saved-before-gate",
                "sources": [],
                "evaluation_id": "d" * 32,
            }
        )
        client.portal.call(
            client.app.state.journal.create,
            "demo",
            vaultops_releases.KEY,
            state,
        )
        prediction = client.post(ROUTING + "/predict", json=snapshots)
        assert prediction.status_code == 503
        assert "consent grant" in prediction.json()["detail"]


def test_release_rejects_reuse_rubber_stamp_and_unauthorized_operators(pilot):
    preview = reviewed(pilot, "-preview")
    _, job = train(pilot, preview)

    def submit(snapshots, **kwargs):
        return pilot.post(
            ROUTING + "/evaluations", json=evaluation(job, snapshots), **kwargs
        )

    assert (
        submit(preview, headers={"Authorization": "Bearer reader"}).status_code == 403
    )
    assert submit(preview, headers={"Authorization": "Bearer other"}).status_code == 404
    assert submit(preview).status_code == 409
    assert (
        submit(reviewed(pilot, "-sibling", claim_suffix="-preview")).status_code == 409
    )
    clean = reviewed(pilot, "-release")
    result = submit(clean)
    assert result.is_success, result.text
    result = result.json()
    assert (
        result["status"] == "rejected" and result["candidate"]["constant_predictions"]
    )
    assert submit(clean).status_code == 409
    assert (
        pilot.post(
            ROUTING + "/changes", json=change("promote", result["evaluation_id"], 0)
        ).status_code
        == 409
    )
    assert pilot.post(ROUTING + "/predict", json=clean).json()["source"] == "rules"


def test_pre_registry_comparisons_exclude_prior_merchants(pilot):
    preview = reviewed(pilot, "-legacy")
    body, job = train(pilot)
    cases = pilot.post(SHADOW + "/reconcile", json=preview).json()["cases"]
    legacy = {
        "vaultops_evaluation": {
            "status": "scored",
            "manifest": [
                {
                    "case_id": c["case_id"],
                    "evidence_hash": c["evidence_hash"],
                    "expected": c["latest_decision"]["expected_disposition"],
                }
                for c in cases
            ],
        }
    }
    pilot.portal.call(pilot.app.state.journal.create, "demo", "job-legacy", legacy)
    request = evaluation(job, reviewed(pilot, "-prospective"))
    result = pilot.post(ROUTING + "/evaluations", json=request)
    assert (
        result.status_code == 409
        and "before family tracking" in result.json()["detail"]
    )
    backfill = pilot.post(
        "/v1/rl/jobs",
        json=body | {"source_run_ids": [], "vaultops_evaluation": preview},
    )
    assert backfill.is_success and backfill.json()["checkpoint"] is None
    retried = pilot.post(ROUTING + "/evaluations", json=request)
    assert retried.is_success and retried.json()["status"] == "rejected"
    assert (
        pilot.post(ROUTING + "/evaluations", json=evaluation(job, preview)).status_code
        == 409
    )


def test_release_activation_retry_rollback_and_source_withdrawal(pilot, monkeypatch):
    # Exercise a context-sensitive sampler through the same frozen-checkpoint boundary as hosted inference.
    # The real offline learner's constant predictions must never reach this path.
    body, job = train(pilot)
    counter = 0

    async def reader(stored):
        assert (
            stored["checkpoint"]["checkpoint_id"] == job["checkpoint"]["checkpoint_id"]
        )
        nonlocal counter
        counter += 1
        if counter == 1:
            raise TimeoutError()

        async def score(ids):
            prompt = bytes(ids[:-1]).decode()
            facts = json.loads(prompt.splitlines()[1])
            match = facts["tickets"] > 0 and facts["refund_states"] == {"succeeded": 1}
            return [None] * (len(ids) - 1) + [
                -0.1 if (ids[-1] == ord("B")) == match else -2.0
            ]

        return lambda text: list(text.encode()), score

    monkeypatch.setattr(vaultops_releases, "open_checkpoint", reader)

    def release(suffix, rev):
        batch = reviewed(pilot, suffix)
        request = evaluation(job, batch)
        response = pilot.post(ROUTING + "/evaluations", json=request)
        if rev == 0:
            assert response.status_code == 503
            assert (
                pilot.get(ROUTING + "/evaluations/" + request["request_id"]).json()[
                    "status"
                ]
                == "pending"
            )
            response = pilot.post(ROUTING + "/evaluations", json=request)
        assert response.is_success, response.text
        proof = response.json()
        assert proof["status"] == "eligible" and proof["candidate"]["macro_mcc"] == 1.0
        assert pilot.post(ROUTING + "/evaluations", json=request).json() == proof
        cmd = change("promote", proof["evaluation_id"], rev)
        state = pilot.post(ROUTING + "/changes", json=cmd)
        assert state.is_success, state.text
        assert pilot.post(ROUTING + "/changes", json=cmd).json() == state.json()
        assert (
            pilot.post(
                ROUTING + "/changes", json=cmd | {"reason": "different"}
            ).status_code
            == 409
        )
        return batch, proof

    batch, first = release("-one", 0)
    prediction = pilot.post(ROUTING + "/predict", json=batch).json()
    assert prediction["source"] == "checkpoint" and len(prediction["traces"]) == 4, prediction
    report = pilot.post(SHADOW + "/reconcile", json=batch).json()
    assert report["review_count"] == 0
    assert any(
        prediction["decisions"][c["case_id"]] != c["disposition"]
        for c in report["cases"]
    )
    assert (
        pilot.get(ROUTING + "/state", headers={"Authorization": "Bearer other"}).json()[
            "stack"
        ]
        == []
    )
    stale = change("rollback", first["evaluation_id"], 0)
    assert pilot.post(ROUTING + "/changes", json=stale).status_code == 409
    started, resume = Event(), Event()

    async def delayed(stored):
        started.set()
        assert await asyncio.to_thread(resume.wait, 30)
        return await reader(stored)

    with monkeypatch.context() as patch, ThreadPoolExecutor(1) as workers:
        patch.setattr(vaultops_releases, "open_checkpoint", delayed)
        in_flight = workers.submit(pilot.post, ROUTING + "/predict", json=batch)
        try:
            assert started.wait(30)
            assert (
                pilot.post(
                    ROUTING + "/changes", json=stale | {"expected_revision": 1}
                ).json()["stack"]
                == []
            )
        finally:
            resume.set()
        assert in_flight.result().json()["reason"] == "release_changed"
    assert pilot.post(ROUTING + "/predict", json=batch).json()["source"] == "rules"
    batch, _ = release("-two", 2)
    case = pilot.post(SHADOW + "/reconcile", json=batch).json()["cases"][0]
    correction = dict(
        snapshots=batch,
        expected_revision=case["revision"],
        evidence_hash=case["evidence_hash"],
        operator="Alex",
        reason="Reopened after audit",
        decision="follow_up",
        expected_disposition="uncertain",
    )
    assert pilot.post(
        f"{SHADOW}/cases/{case['case_id']}/decisions", json=correction
    ).is_success
    assert (
        pilot.post(ROUTING + "/predict", json=batch).json()["reason"]
        == "release_reviews_changed"
    )
    retired = pilot.post(
        ROUTING + "/changes", json=change("revoke_source", body["source_run_ids"][0], 3)
    )
    assert retired.is_success and retired.json()["stack"] == []
    assert retired.json()["history"][-1]["actor"] == "Alex"
    stored_state = pilot.portal.call(
        pilot.app.state.journal.load, "demo", "vaultops-routing-state"
    )
    assert stored_state is None or stored_state[0] == stored_state[1].get("revision"), stored_state
    assert pilot.post("/v1/rl/jobs", json=body).status_code == 409
    assert pilot.get("/v1/rl/jobs/" + job["job_id"]).json()["checkpoint"] is None
    assert (
        pilot.post(ROUTING + "/evaluations", json=evaluation(job, batch)).status_code
        == 409
    )


def test_trajectory_revocation_invalidates_release_candidate(pilot):
    from tests.unit.test_trajectory_manifest import make_manifest

    source_request, job = train(pilot)
    source_id = source_request["source_run_ids"][0]
    family_id = "support-case-family-1"
    family = pilot.post(
        f"/v1/source-families/{family_id}",
        json={
            "authority_ref": "synthetic-owner-attestation",
            "authority_sha256": "b" * 64,
            "members": [
                {
                    "product": product,
                    "record_id": f"{product}-record",
                    "record_digest": "a" * 64,
                    "record_version": "v1",
                }
                for product in ("forgeproof", "vaultops", "citedesk", "scottystudio")
            ],
        },
    )
    assert family.status_code == 201, family.text
    proposal = make_manifest(source_id, tenant_id="demo")
    submitted = pilot.post("/v1/trajectories", json=proposal.model_dump(mode="json"))
    assert submitted.status_code == 201
    revoked = pilot.post(
        f"/v1/trajectories/{source_id}/revoke",
        json={"reason": "Partner withdrew training consent"},
    )
    assert revoked.status_code == 200
    assert pilot.get(f"/v1/rl/jobs/{job['job_id']}").json()["availability"] == "revoked"
    assert pilot.post("/v1/rl/jobs", json=source_request).status_code == 409

    snapshots = reviewed(pilot, "-revoked-source")
    assert (
        pilot.post(
            ROUTING + "/evaluations", json=evaluation(job, snapshots)
        ).status_code
        == 409
    )


def test_training_grant_withdrawal_invalidates_release_candidate(pilot):
    _, job = train(pilot)
    grant_id = job["source_manifest"][0]["training_grant_id"]
    withdrawn = pilot.post(
        f"/v1/consents/grants/{grant_id}/withdraw",
        json={"reason": "Synthetic grant withdrawal"},
    )
    assert withdrawn.status_code == 200, withdrawn.text
    assert pilot.get(f"/v1/rl/jobs/{job['job_id']}").json()["availability"] == "revoked"

    snapshots = reviewed(pilot, "-withdrawn-training-grant")
    response = pilot.post(
        ROUTING + "/evaluations", json=evaluation(job, snapshots)
    )
    assert response.status_code == 409
    assert "training source revoked" in response.json()["detail"].lower()


def test_replacement_competes_with_active_weights_and_revocation_restores_predecessor(
    pilot, monkeypatch
):
    _, first = train(pilot)
    _, second = train(pilot, product="scottystudio")
    first_weights = first["checkpoint"]["checkpoint_id"]
    assert first_weights != second["checkpoint"]["checkpoint_id"]

    async def reader(stored):
        old = stored["checkpoint"]["checkpoint_id"] == first_weights

        async def score(ids):
            facts = json.loads(bytes(ids[:-1]).decode().splitlines()[1])
            match = bool(facts["tickets"]) and facts["refund_states"] == {
                "succeeded": 1
            }
            if old and facts["open_tickets"]:
                match = False
            return [None] * (len(ids) - 1) + [
                -0.1 if (ids[-1] == ord("B")) == match else -2.0
            ]

        return lambda text: list(text.encode()), score

    monkeypatch.setattr(vaultops_releases, "open_checkpoint", reader)
    for revision, candidate in enumerate([first, second]):
        batch = reviewed(pilot, str(revision), open_duplicate=bool(revision))
        proof = pilot.post(
            ROUTING + "/evaluations", json=evaluation(candidate, batch)
        ).json()
        assert proof["status"] == "eligible"
        if revision:
            assert (
                proof["incumbent"]["job_id"] == first["job_id"]
                and proof["incumbent_decisions"]
            )
        changed = pilot.post(
            ROUTING + "/changes",
            json=change("promote", proof["evaluation_id"], revision),
        )
        assert changed.is_success, changed.text
    withdrawn = pilot.post(
        f"/v1/consents/grants/{second['source_manifest'][0]['training_grant_id']}/withdraw",
        json={"reason": "Synthetic active-release withdrawal"},
    )
    assert withdrawn.status_code == 200
    visible_state = pilot.get(ROUTING + "/state").json()
    assert [ref["job_id"] for ref in visible_state["stack"]] == [first["job_id"]]
    assert (
        pilot.post(ROUTING + "/predict", json=batch).json()["release"]["job_id"]
        == first["job_id"]
    )
    state = pilot.post(
        ROUTING + "/changes",
        json=change("revoke_checkpoint", second["job_id"], visible_state["revision"]),
    ).json()
    assert [ref["job_id"] for ref in state["stack"]] == [first["job_id"]]
    assert (
        pilot.post(ROUTING + "/predict", json=batch).json()["release"]["job_id"]
        == first["job_id"]
    )
    assert (
        pilot.get("/v1/rl/jobs/" + second["job_id"]).json()["availability"] == "revoked"
    )
