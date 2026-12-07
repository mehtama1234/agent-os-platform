import asyncio
import json
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml
from sqlalchemy import select
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator

from apps.api.main import create_app
from apps.api.shadow_reviews import events, purge_review_events_for_grant
from packages.core.database import set_tenant_context
from packages.products.vaultops.shadow import ShadowInput, source_export_sha256

BASE = "/v1/vaultops/shadow"
SAMPLES = Path(__file__).resolve().parents[2] / "apps/web/public/shadow"


def load_samples():
    return {
        key: json.loads((SAMPLES / f"{key}.json").read_bytes())
        for key in ("tickets", "billing")
    }


def test_shadow_openapi_contract_covers_the_pilot_lifecycle(tmp_path):
    root = Path(__file__).resolve().parents[2]
    contract = yaml.safe_load((root / "specs/contracts/openapi.yaml").read_bytes())
    app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / "contract.db").as_posix(),
        {"demo": {"Alex": "alex-key"}},
    )
    live = app.openapi()
    prefixes = (BASE + "/", "/v1/vaultops/routing/", "/v1/vaultops/studies")
    routes = {path for path in live["paths"] if path.startswith(prefixes)}
    assert routes == {path for path in contract["paths"] if path.startswith(prefixes)}

    def without_titles(value):
        if isinstance(value, list):
            return [without_titles(item) for item in value]
        if isinstance(value, dict):
            return {k: without_titles(v) for k, v in value.items() if k != "title"}
        return value

    def verify_refs(value, seen):
        if isinstance(value, dict):
            if "$ref" in value and value["$ref"] not in seen:
                ref = value["$ref"]
                seen.add(ref)
                if not ref.startswith("#/components/schemas/"):
                    return
                name = ref.removeprefix("#/components/schemas/")
                model = contract["components"]["schemas"][name]
                assert without_titles(model) == without_titles(
                    live["components"]["schemas"][name]
                )
                verify_refs(model, seen)
            for child in value.values():
                verify_refs(child, seen)
        elif isinstance(value, list):
            for child in value:
                verify_refs(child, seen)

    seen = set()
    for path in routes:
        assert without_titles(contract["paths"][path]) == without_titles(
            live["paths"][path]
        )
        verify_refs(contract["paths"][path], seen)
    for scheme in ("TenantAuthorization", "TenantSession"):
        assert (
            contract["components"]["securitySchemes"][scheme]
            == live["components"]["securitySchemes"][scheme]
        )

    def validate(message, payload):
        schema = message["content"]["application/json"]["schema"]
        Draft202012Validator(
            {**schema, "components": contract["components"]},
            format_checker=Draft202012Validator.FORMAT_CHECKER,
        ).validate(payload)

    report_op = contract["paths"][BASE + "/reconcile"]["post"]
    decision_op = contract["paths"][BASE + "/cases/{case_id}/decisions"]["post"]
    audit_op = contract["paths"][BASE + "/audit"]["get"]
    snapshots = load_samples()
    with TestClient(app) as client:
        denied = client.get(BASE + "/audit")
        assert denied.status_code == 401
        validate(audit_op["responses"]["401"], denied.json())
        client.headers["Authorization"] = "Bearer alex-key"
        assert client.post("/v1/session").status_code == 200
        del client.headers["Authorization"]
        validate(report_op["requestBody"], snapshots)
        report = client.post(BASE + "/reconcile", json=snapshots)
        assert (
            report.status_code == 200 and report.headers["Cache-Control"] == "no-store"
        )
        validate(report_op["responses"]["200"], report.json())
        case = report.json()["cases"][0]
        body = dict(
            snapshots=snapshots,
            expected_revision=0,
            evidence_hash=case["evidence_hash"],
            operator="Alex",
            decision="follow_up",
            expected_disposition="review",
            reason="Confirm whether both tickets refer to one obligation.",
        )
        validate(decision_op["requestBody"], body)
        entry = client.post(
            BASE + "/cases/" + case["case_id"] + "/decisions", json=body
        )
        assert entry.status_code == 200
        validate(decision_op["responses"]["200"], entry.json())
        history = client.get(BASE + "/audit", params={"case_id": case["case_id"]})
        assert history.json()["entries"] == [entry.json()]
        validate(audit_op["responses"]["200"], history.json())
        scored = client.post(BASE + "/reconcile", json=snapshots).json()
        assert scored["scorecard"]["agreed"] == 1
        validate(report_op["responses"]["200"], scored)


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
        assert client.get("/v1/platform/slo").json()["review_queue_depth"] == 2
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
            agreed=0, wrong=0, needs_review=4, scored=0, total=4, routing_metrics=None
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
        assert score["routing_metrics"]["macro_mcc"] == -0.5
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


def test_purpose_withdrawal_redacts_exactly_bound_shadow_review_event(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("AGENT_ENV", "development")
    monkeypatch.setenv("AGENT_PURPOSE_GRANTORS", '{"demo":["Owner"]}')
    token = "demo-owner-token-with-sufficient-length"
    app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / "review-withdrawal.db").as_posix(),
        {"demo": {"Owner": token}},
    )
    snapshots = load_samples()
    parsed = ShadowInput.model_validate(snapshots)
    export = parsed.tickets
    source_sha256 = source_export_sha256(export)
    grant_id = "a" * 32
    headers = {"Authorization": "Bearer " + token}

    with TestClient(app) as client:
        grant = client.post(
            "/v1/consents/grants",
            headers=headers,
            json={
                "grant_id": grant_id,
                "purpose": "evaluation",
                "source_ref": export.source,
                "source_sha256": source_sha256,
                "agreement_ref": "synthetic-agreement",
                "expires_at": (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(),
            },
        )
        assert grant.status_code == 201
        client.headers["Authorization"] = "Bearer " + token
        report = client.post(BASE + "/reconcile", json=snapshots)
        assert report.status_code == 200, report.text
        case = report.json()["cases"][0]
        decision = client.post(
            BASE + "/cases/" + case["case_id"] + "/decisions",
            json={
                "snapshots": snapshots,
                "expected_revision": 0,
                "evidence_hash": case["evidence_hash"],
                "operator": "Owner",
                "decision": "follow_up",
                "reason": "Synthetic withdrawal test",
                "expected_disposition": "review",
            },
        )
        assert decision.status_code == 200, decision.text

        legacy_case_id = "f" * 64

        async def add_unbound_legacy_event():
            async with app.state.journal.engine.begin() as conn:
                await set_tenant_context(conn, "demo")
                await conn.execute(
                    events.insert().values(
                        tenant="demo",
                        case_id=legacy_case_id,
                        revision=1,
                        event={
                            "tickets_source": export.source,
                            "billing_source": "legacy-billing-ref",
                            "recorded_at": datetime.now(timezone.utc).isoformat(),
                        },
                    )
                )

        asyncio.run(add_unbound_legacy_event())

        dry_run = asyncio.run(
            purge_review_events_for_grant(
                app.state.journal.engine,
                "demo",
                grant_id=grant_id,
                source_ref=export.source,
                source_sha256=source_sha256,
            )
        )
        assert dry_run["candidate_count"] == 1
        assert dry_run["purged_count"] == 0
        assert dry_run["unbound_legacy_review_count"] == 1
        still_visible = client.get(
            BASE + "/audit", params={"case_id": case["case_id"]}
        )
        assert still_visible.json()["entries"][0]["reason"] == "Synthetic withdrawal test"

        withdrawn = client.post(
            f"/v1/consents/grants/{grant_id}/withdraw",
            headers=headers,
            json={"reason": "Synthetic withdrawal test"},
        )
        assert withdrawn.status_code == 202, withdrawn.text
        assert withdrawn.headers["x-review-events-needs-review"] == "1"

        history = client.get(BASE + "/audit", params={"case_id": case["case_id"]})
        assert history.json()["entries"] == []
        tombstone = history.json()["tombstones"][0]
        assert tombstone["format"] == "vaultops-review-event-tombstone/v1"
        assert tombstone["purge_reason"] == "purpose_grant_withdrawn"
        assert tombstone["source_sha256"] == source_sha256
        assert not {
            "ticket_ids", "refund_ids", "decision", "reason", "source_bindings"
        } & set(tombstone)
        current = client.post(BASE + "/reconcile", json=snapshots).json()["cases"][0]
        assert current["latest_decision"] is None
        assert current["revision"] == 1

        async def legacy_event_remains():
            async with app.state.journal.engine.connect() as conn:
                await set_tenant_context(conn, "demo")
                return await conn.scalar(
                    select(events.c.event).where(
                        events.c.tenant == "demo",
                        events.c.case_id == legacy_case_id,
                    )
                )

        assert asyncio.run(legacy_event_remains())["tickets_source"] == export.source
