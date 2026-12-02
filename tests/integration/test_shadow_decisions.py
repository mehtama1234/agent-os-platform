import json
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path

from fastapi.testclient import TestClient

from apps.api.main import create_app

BASE = "/v1/vaultops/shadow"
SAMPLES = Path(__file__).resolve().parents[2] / "apps/web/public/shadow"


def load_samples():
    return {
        key: json.loads((SAMPLES / f"{key}.json").read_bytes())
        for key in ("tickets", "billing")
    }


def test_named_reviewer_cannot_attribute_a_decision_to_a_colleague(tmp_path):
    app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / "named.db").as_posix(),
        {"demo": {"Alex": "alex-key", "Sam": "sam-key"}},
    )
    with TestClient(app) as client:
        client.headers["Authorization"] = "Bearer alex-key"
        assert client.get("/v1/session").json()["operator"] == "Alex"
        snapshots = load_samples()
        case = client.post(BASE + "/reconcile", json=snapshots).json()["cases"][0]
        body = dict(
            snapshots=snapshots,
            expected_revision=0,
            evidence_hash=case["evidence_hash"],
            operator="Sam",
            decision="follow_up",
            reason="Ask billing to verify.",
        )
        path = BASE + "/cases/" + case["case_id"] + "/decisions"
        assert client.post(path, json=body).status_code == 403
        entry = client.post(path, json=body | {"operator": "Alex"}).json()
        assert entry["operator_source"] == "credential" and entry["operator"] == "Alex"


def test_persistent_case_decisions(tmp_path):
    url = "sqlite+aiosqlite:///" + (tmp_path / "reviews.db").as_posix()
    access = {"demo": "one", "other": "two"}
    snapshots = load_samples()
    original = deepcopy(snapshots)
    with TestClient(create_app(url, access)) as client:
        assert client.get(BASE + "/audit").status_code == 401
        client.headers["Authorization"] = "Bearer one"

        def report():
            return client.post(BASE + "/reconcile", json=snapshots).json()

        first = report()["cases"][0]
        path = BASE + "/cases/" + first["case_id"] + "/decisions"
        body = dict(
            snapshots=snapshots,
            expected_revision=0,
            evidence_hash=first["evidence_hash"],
            operator="Alex",
            decision="review_complete",
            reason="Billing confirmed one payment for both tickets.",
        )
        assert client.post(path, json=body | {"reason": "   "}).status_code == 422
        assert (
            client.post(path, json=body | {"evidence_hash": "0" * 64}).status_code
            == 409
        )
        with ThreadPoolExecutor(2) as workers:
            responses = list(
                workers.map(lambda _: client.post(path, json=body), range(2))
            )
        assert [r.status_code for r in responses] == [200, 200]
        assert responses[0].json() == responses[1].json()
        assert (
            client.post(path, json=body | {"reason": "Different verdict"}).status_code
            == 409
        )
        current = report()
        assert (
            current["review_count"] == 2
            and current["cases"][0]["queue_state"] == "reviewed"
        )
        assert current["cases"][0]["disposition"] == "review"
        assert current["scorecard"]["scored"] == 0
        assert "no routing assessment" in current["cases"][0]["assessment"]["detail"]
        assert snapshots == original
        matched = next(c for c in current["cases"] if c["queue_state"] == "matched")
        assert (
            client.post(
                BASE + "/cases/" + matched["case_id"] + "/decisions",
                json=body | {"evidence_hash": matched["evidence_hash"]},
            ).status_code
            == 409
        )
        snapshots["tickets"]["records"][0]["summary"] = (
            "Customer supplied a different reference"
        )
        changed = report()
        assert (
            changed["review_count"] == 3
            and changed["cases"][0]["latest_decision"]["revision"] == 1
        )
        revised = body | {
            "expected_revision": 1,
            "decision": "follow_up",
            "evidence_hash": changed["cases"][0]["evidence_hash"],
            "reason": "Verify new reference",
        }
        assert client.post(path, json=revised).status_code == 200
        assert report()["review_count"] == 3
        client.headers["Authorization"] = "Bearer two"
        assert client.post(path, json=revised).status_code == 403
        assert client.get(BASE + "/audit").json()["entries"] == []
    with TestClient(create_app(url, access)) as reopened:
        reopened.headers["Authorization"] = "Bearer one"
        entries = reopened.get(
            BASE + "/audit", params={"case_id": first["case_id"]}
        ).json()["entries"]
        assert [e["revision"] for e in entries] == [2, 1]
        assert entries[0]["reason"] == "Verify new reference"
        assert (
            entries[1]["ticket_ids"]
            and entries[1]["operator"] == "Alex"
            and entries[1]["recorded_at"]
        )


def test_pilot_scores_latest_assessment_for_current_evidence_only(tmp_path):
    snapshots = load_samples()
    original = deepcopy(snapshots)
    db = "sqlite+aiosqlite:///" + (tmp_path / "scores.db").as_posix()
    access = {"demo": "one", "other": "two"}
    with TestClient(create_app(db, access)) as client:
        client.headers["Authorization"] = "Bearer one"

        def report():
            response = client.post(BASE + "/reconcile", json=snapshots)
            assert response.status_code == 200
            return response.json()

        def record(case, assessment, action):
            body = dict(
                snapshots=snapshots,
                expected_revision=case["revision"],
                evidence_hash=case["evidence_hash"],
                operator="Alex",
                expected_disposition=assessment,
                decision=action,
                reason="Verified against the original claim.",
            )
            path = BASE + "/cases/" + case["case_id"] + "/decisions"
            entry = client.post(path, json=body)
            assert entry.status_code == 200
            assert entry.json()["vaultops_disposition"] == case["disposition"]
            assert client.post(path, json=body).json() == entry.json()
            assert (
                client.post(
                    path, json=body | {"expected_disposition": None}
                ).status_code
                == 409
            )

        first = report()
        assert first["scorecard"] == dict(
            agreed=0, wrong=0, needs_review=4, scored=0, total=4, calibration=None
        )
        flagged = [c for c in first["cases"] if c["disposition"] == "review"]
        matched = next(c for c in first["cases"] if c["disposition"] == "matched")
        record(flagged[0], "review", "review_complete")
        record(flagged[1], "matched", "review_complete")
        record(flagged[2], "uncertain", "follow_up")
        record(matched, "review", "follow_up")
        current = report()
        score = current["scorecard"]
        assert (
            score["agreed"],
            score["wrong"],
            score["needs_review"],
            score["scored"],
        ) == (1, 2, 1, 3)
        assert score["calibration"]["macro_mcc"] == -0.5
        missed = next(c for c in current["cases"] if c["case_id"] == matched["case_id"])
        assert missed["queue_state"] == "review"
        assert missed["assessment"]["detail"] == "Missed exception."
        assert any(
            c["assessment"]["detail"] == "Unnecessary flag." for c in current["cases"]
        )
        record(missed, "matched", "review_complete")
        assert report()["scorecard"]["agreed"] == 2
        assert report()["scorecard"]["scored"] == 3
        assert snapshots == original
        snapshots["tickets"]["records"][0]["summary"] += " Updated evidence."
        revised = report()
        assert revised["scorecard"]["scored"] == 2
        assert any(
            "Evidence changed" in c["assessment"]["detail"] for c in revised["cases"]
        )

        client.headers["Authorization"] = "Bearer two"
        for export in snapshots.values():
            export["tenant_id"] = "other"
        assert report()["scorecard"] == first["scorecard"]
