"""Purpose-grant ledger API and tenant scoping tests."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import apps.api.main as api_main
from apps.api.main import create_app, hosted_purpose_consent_required


@pytest.fixture
def consent_client(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_ENV", "staging")
    monkeypatch.setenv(
        "AGENT_PURPOSE_GRANTORS",
        '{"tenant-a":["Owner"],"tenant-b":["OwnerB"]}',
    )
    monkeypatch.setenv(
        "PURPOSE_CONSENT_USE_RETENTION_DAYS",
        '{"tenant-a":365,"tenant-b":365}',
    )
    access = {
        "tenant-a": {"Owner": "tenant-a-owner-token-long-enough"},
        "tenant-b": {
            "OwnerB": "tenant-b-owner-token-long-enough",
            "Analyst": "tenant-b-analyst-token-long-enough",
        },
    }
    app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / "purpose-consent.sqlite3").as_posix(),
        access,
    )
    with TestClient(app) as client:
        yield client


def grant_body(grant_id="a" * 32, **overrides):
    return {
        "grant_id": grant_id,
        "purpose": "evaluation",
        "source_ref": "source-batch-2026-12",
        "source_sha256": "b" * 64,
        "agreement_ref": "agreement-record-17",
        "expires_at": (datetime.now(timezone.utc) + timedelta(days=7)).isoformat(),
    } | overrides


def test_named_grantor_creates_idempotent_source_bound_grant(consent_client):
    headers = {"Authorization": "Bearer tenant-a-owner-token-long-enough"}
    body = grant_body()
    created = consent_client.post("/v1/consents/grants", headers=headers, json=body)
    assert created.status_code == 201, created.text
    assert created.headers["cache-control"] == "no-store"
    record = created.json()
    assert record["status"] == "active"
    assert record["source_sha256"] == "b" * 64
    assert "raw_records" not in record
    loaded = consent_client.get(
        f"/v1/consents/grants/{record['grant_id']}", headers=headers
    )
    assert loaded.status_code == 200
    assert loaded.headers["cache-control"] == "no-store"
    replay = consent_client.post("/v1/consents/grants", headers=headers, json=body)
    assert replay.status_code == 201
    assert replay.json() == record
    assert consent_client.app.state.purpose_consents.has_active_grant(
        "tenant-a", "evaluation", "source-batch-2026-12", "b" * 64
    )
    assert not consent_client.app.state.purpose_consents.has_active_grant(
        "tenant-a", "training", "source-batch-2026-12", "b" * 64
    )
    changed = consent_client.post(
        "/v1/consents/grants",
        headers=headers,
        json=grant_body(source_sha256="c" * 64),
    )
    assert changed.status_code == 409


def test_withdrawal_is_idempotent_and_blocks_active_grant(consent_client):
    headers = {"Authorization": "Bearer tenant-a-owner-token-long-enough"}
    body = grant_body()
    created = consent_client.post(
        "/v1/consents/grants", headers=headers, json=body
    )
    assert created.status_code == 201
    path = "/v1/consents/grants/" + "a" * 32 + "/withdraw"
    first = consent_client.post(path, headers=headers, json={"reason": "Partner withdrew"})
    assert first.status_code == 200
    record = first.json()
    assert record["status"] == "withdrawn"
    assert record["withdrawal"]["reason"] == "Partner withdrew"
    replay = consent_client.post(path, headers=headers, json={"reason": "retry"})
    assert replay.status_code == 200
    assert replay.json() == record
    grant_replay = consent_client.post("/v1/consents/grants", headers=headers, json=body)
    assert grant_replay.status_code == 201
    assert grant_replay.json()["status"] == "withdrawn"
    assert not consent_client.app.state.purpose_consents.has_active_grant(
        "tenant-a", "evaluation", "source-batch-2026-12", "b" * 64
    )
    listed = consent_client.get(
        "/v1/consents/grants",
        headers=headers,
        params={"purpose": "evaluation", "source_ref": "source-batch-2026-12"},
    )
    assert listed.status_code == 200
    assert listed.headers["cache-control"] == "no-store"
    assert listed.json()["grants"] == [record]
    ledger = consent_client.app.state.purpose_consents
    with pytest.raises(Exception, match="purpose consent records are immutable"):
        with ledger.database.connect("tenant-a") as connection:
            connection.execute(
                "UPDATE purpose_consent_withdrawals SET reason = ? "
                "WHERE tenant_id = ? AND grant_id = ?",
                ("rewritten", "tenant-a", "a" * 32),
            )
    with pytest.raises(Exception, match="purpose consent records are immutable"):
        with ledger.database.connect("tenant-a") as connection:
            connection.execute(
                "DELETE FROM purpose_consent_grants WHERE tenant_id = ? AND grant_id = ?",
                ("tenant-a", "a" * 32),
            )


def test_query_use_receipts_are_minimized_tenant_scoped_and_immutable(consent_client):
    headers = {"Authorization": "Bearer tenant-a-owner-token-long-enough"}
    grant_id = "f" * 32
    created = consent_client.post(
        "/v1/consents/grants", headers=headers, json=grant_body(grant_id)
    )
    assert created.status_code == 201, created.text
    ledger = consent_client.app.state.purpose_consents
    configured_days = ledger.retention_days.pop("tenant-a")
    assert not ledger.authorize_and_record_use(
        "tenant-a", grant_id, purpose="evaluation",
        source_ref="source-batch-2026-12", source_sha256="b" * 64,
        operation="citedesk.query", snapshot_sha256="c" * 64,
    )
    ledger.retention_days["tenant-a"] = configured_days
    assert ledger.authorize_and_record_use(
        "tenant-a", grant_id, purpose="evaluation",
        source_ref="source-batch-2026-12", source_sha256="b" * 64,
        operation="citedesk.query", snapshot_sha256="c" * 64,
    )
    uses = ledger.list_uses("tenant-a", grant_id)
    assert len(uses) == 1
    assert uses[0]["snapshot_sha256"] == "c" * 64
    assert ledger.list_uses("tenant-b", grant_id) == []
    with pytest.raises(Exception, match="purpose consent records are immutable"):
        with ledger.database.connect("tenant-a") as connection:
            connection.execute(
                "UPDATE purpose_consent_uses SET operation = ? "
                "WHERE tenant_id = ? AND use_id = ?",
                ("rewritten", "tenant-a", uses[0]["use_id"]),
            )
    with pytest.raises(Exception, match="not retention-eligible"):
        with ledger.database.connect("tenant-a") as connection:
            connection.execute(
                "DELETE FROM purpose_consent_uses WHERE tenant_id = ? AND use_id = ?",
                ("tenant-a", uses[0]["use_id"]),
            )

    expired_id = "e" * 32
    expired_deadline = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    with ledger.database.connect("tenant-a") as connection:
        connection.execute(
            "INSERT INTO purpose_consent_uses "
            "(tenant_id,use_id,grant_id,operation,snapshot_sha256,authorized_at,retention_until) "
            "VALUES (?,?,?,?,?,?,?)",
            (
                "tenant-a", expired_id, grant_id, "citedesk.query", "d" * 64,
                datetime.now(timezone.utc).isoformat(), expired_deadline,
            ),
        )
    preview = ledger.purge_expired_uses("tenant-a")
    assert preview["mode"] == "dry_run"
    assert preview["expired_candidates"] == 1
    assert preview["purged"] == 0
    purged = ledger.purge_expired_uses("tenant-a", apply=True)
    assert purged["status"] == "complete"
    assert purged["purged"] == 1
    assert len(ledger.list_uses("tenant-a", grant_id)) == 1
    with ledger.database.connect("tenant-a") as connection:
        tombstone = connection.execute(
            "SELECT snapshot_sha256 FROM purpose_consent_use_tombstones "
            "WHERE tenant_id = ? AND use_id = ?",
            ("tenant-a", expired_id),
        ).fetchone()
    assert tombstone["snapshot_sha256"] == "d" * 64
    with pytest.raises(Exception, match="purpose consent tombstones are immutable"):
        with ledger.database.connect("tenant-a") as connection:
            connection.execute(
                "DELETE FROM purpose_consent_use_tombstones "
                "WHERE tenant_id = ? AND use_id = ?",
                ("tenant-a", expired_id),
            )


def test_evaluation_withdrawal_immediately_purges_studies(consent_client, monkeypatch):
    headers = {"Authorization": "Bearer tenant-a-owner-token-long-enough"}
    body = grant_body("d" * 32, purpose="evaluation")
    created = consent_client.post("/v1/consents/grants", headers=headers, json=body)
    assert created.status_code == 201, created.text

    purges = []

    async def record_purge(journal, owner, **kwargs):
        purges.append((journal, owner, kwargs))
        return {"deleted": 1}

    monkeypatch.setattr(api_main, "purge_expired_studies", record_purge)
    response = consent_client.post(
        f"/v1/consents/grants/{'d' * 32}/withdraw",
        headers=headers,
        json={"reason": "Purpose withdrawn"},
    )
    assert response.status_code == 200, response.text
    assert len(purges) == 1
    journal, owner, kwargs = purges[0]
    assert journal is consent_client.app.state.journal
    assert owner == "tenant-a"
    assert kwargs["purpose_consents"] is consent_client.app.state.purpose_consents
    assert "receipt_store" not in kwargs
    assert kwargs["apply"] is True


def test_training_withdrawal_does_not_trigger_study_purge(consent_client, monkeypatch):
    headers = {"Authorization": "Bearer tenant-a-owner-token-long-enough"}
    body = grant_body("e" * 32, purpose="training")
    created = consent_client.post("/v1/consents/grants", headers=headers, json=body)
    assert created.status_code == 201, created.text

    purges = []

    async def record_purge(*args, **kwargs):
        purges.append((args, kwargs))
        return {}

    monkeypatch.setattr(api_main, "purge_expired_studies", record_purge)
    response = consent_client.post(
        f"/v1/consents/grants/{'e' * 32}/withdraw",
        headers=headers,
        json={"reason": "Purpose withdrawn"},
    )
    assert response.status_code == 200, response.text
    assert purges == []


def test_grants_are_tenant_scoped_and_require_configured_grantor(consent_client):
    headers_a = {"Authorization": "Bearer tenant-a-owner-token-long-enough"}
    headers_b = {"Authorization": "Bearer tenant-b-owner-token-long-enough"}
    unauthorized = consent_client.post(
        "/v1/consents/grants",
        headers={"Authorization": "Bearer unconfigured-user-token-long-enough"},
        json=grant_body(),
    )
    assert unauthorized.status_code == 401
    not_grantor = consent_client.post(
        "/v1/consents/grants",
        headers={"Authorization": "Bearer tenant-b-analyst-token-long-enough"},
        json=grant_body(),
    )
    assert not_grantor.status_code == 403
    created = consent_client.post(
        "/v1/consents/grants", headers=headers_a, json=grant_body()
    )
    assert created.status_code == 201
    hidden = consent_client.get(
        "/v1/consents/grants/" + "a" * 32, headers=headers_b
    )
    assert hidden.status_code == 404


def test_expired_grant_cannot_be_created(consent_client):
    response = consent_client.post(
        "/v1/consents/grants",
        headers={"Authorization": "Bearer tenant-a-owner-token-long-enough"},
        json=grant_body(expires_at=(datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()),
    )
    assert response.status_code == 422


def test_purpose_grantor_config_must_match_named_credentials(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_ENV", "staging")
    monkeypatch.setenv("AGENT_PURPOSE_GRANTORS", '{"tenant-a":["Missing"]}')
    with pytest.raises(ValueError, match="must name operators with tenant credentials"):
        create_app(
            "sqlite+aiosqlite:///" + (tmp_path / "bad-grantor.sqlite3").as_posix(),
            {"tenant-a": {"Owner": "tenant-a-owner-token-long-enough"}},
        )


def test_purpose_consent_openapi_contract_matches_generated_schema(tmp_path):
    import yaml

    root = Path(__file__).resolve().parents[2]
    contract = yaml.safe_load((root / "specs/contracts/openapi.yaml").read_bytes())
    app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / "consent-openapi.sqlite3").as_posix(),
        {"tenant-a": {"Owner": "tenant-a-owner-token-long-enough"}},
    )
    generated = app.openapi()

    def without_titles(value):
        if isinstance(value, list):
            return [without_titles(item) for item in value]
        if isinstance(value, dict):
            return {key: without_titles(child) for key, child in value.items() if key != "title"}
        return value

    for path in generated["paths"]:
        if path.startswith("/v1/consents/grants"):
            assert without_titles(contract["paths"][path]) == without_titles(
                generated["paths"][path]
            )
    for name in (
        "PurposeGrantInput",
        "PurposeGrantList",
        "PurposeGrantRecord",
        "PurposeGrantWithdrawal",
        "PurposeGrantWithdrawalRecord",
    ):
        assert without_titles(contract["components"]["schemas"][name]) == without_titles(
            generated["components"]["schemas"][name]
        )


def test_hosted_purpose_policy_has_narrow_citedesk_route_controls():
    corpus_route = "/v1/citedesk/pilot/corpus"
    routes = (
        ("GET", corpus_route),
        ("POST", "/v1/citedesk/pilot/query"),
        ("POST", "/v1/citedesk/pilot/query/prepare"),
        ("POST", "/v1/citedesk/pilot/policy/resolve"),
        ("POST", "/v1/citedesk/pilot/policy/resolve/prepare"),
        ("POST", "/v1/citedesk/pilot/verify"),
        ("POST", "/v1/citedesk/pilot/verify/prepare"),
    )
    for method, route in routes:
        assert not hosted_purpose_consent_required("staging", method, route)
        assert not hosted_purpose_consent_required("production", method, route)
    assert not hosted_purpose_consent_required("development", "GET", "/v1/runs")
    assert hosted_purpose_consent_required("staging", "POST", corpus_route)
    assert hosted_purpose_consent_required("staging", "GET", corpus_route + "/extra")
    assert hosted_purpose_consent_required(
        "staging", "POST", "/v1/citedesk/pilot/policy/resolve/extra"
    )
