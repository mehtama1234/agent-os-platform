import json
import asyncio
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from sqlalchemy import insert, select

from apps.api.main import create_app
from apps.api.purpose_consent import PurposeConsentLedger
from apps.api.shadow_reviews import events
from apps.api.vaultops_studies import (
    missing_study_grants,
    purge_expired_studies,
    source_bindings,
    study_routes,
)
from apps.api.telemetry import PilotTelemetry
from packages.core.database import Journal, records, set_tenant_context
from packages.products.vaultops.shadow import ShadowInput
from packages.products.vaultops.study import summarize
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
    enrollment = dict(
        study_id=study_id, snapshots=snapshots, protocol=sample("study-protocol")
    )
    with TestClient(app) as c:
        c.headers["Authorization"] = "Bearer coord"
        assert c.post(ROOT, json=enrollment).is_success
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

    # Aggregate counters are database-backed and survive an API process restart.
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
        assert "provider-side records, backups, logs, and operator exports" in unconfigured[
            "excluded_scope"
        ]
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
    ledger = PurposeConsentLedger(db_url)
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

    with TestClient(app) as client:
        missing_grants = client.post(ROOT, json=body)
        assert missing_grants.status_code == 403, missing_grants.text
        expires = datetime.now(timezone.utc) + timedelta(days=1)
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
        assert client.post(ROOT, json=body).status_code == 201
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
