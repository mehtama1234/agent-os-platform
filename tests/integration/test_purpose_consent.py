"""Purpose-grant ledger API and tenant scoping tests."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from apps.api.main import create_app


@pytest.fixture
def consent_client(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_ENV", "staging")
    monkeypatch.setenv(
        "AGENT_PURPOSE_GRANTORS",
        '{"tenant-a":["Owner"],"tenant-b":["OwnerB"]}',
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
    record = created.json()
    assert record["status"] == "active"
    assert record["source_sha256"] == "b" * 64
    assert "raw_records" not in record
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
