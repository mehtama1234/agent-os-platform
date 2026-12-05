import asyncio
import hashlib
import hmac
import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import httpx
import pytest
from sqlalchemy.ext.asyncio import create_async_engine

from apps.api.runtime_config import (
    validate_forgeproof_retention_days,
    validate_product_artifact_retention_days,
    validate_slo_alert_webhooks,
    validate_slo_thresholds,
)
from apps.api.service_slo_alerts import (
    ServiceSloAlertDispatcher,
    slo_alert_outbox,
    slo_alert_state,
)
from apps.api.service_telemetry import (
    ServiceTelemetry,
    evaluate_slo,
    service_request_telemetry,
    vaultops_operational_health,
)


def test_slo_threshold_evaluation_reports_only_configured_violations():
    snapshot = {
        "server_error_rate": 0.1,
        "mean_duration_ms": 1500,
        "last_observed_minute": None,
    }
    evaluation = evaluate_slo(
        snapshot,
        {
            "max_server_error_rate": 0.05,
            "max_mean_duration_ms": 1000,
            "max_metric_age_minutes": 2,
        },
    )
    assert evaluation["state"] == "firing"
    assert {item["metric"] for item in evaluation["violations"]} == {
        "server_error_rate",
        "mean_duration_ms",
        "telemetry_age_minutes",
    }
    assert evaluate_slo(snapshot, {}) == {"state": "unconfigured", "violations": []}


def test_slo_threshold_configuration_is_tenant_bound_and_validated():
    validate_slo_thresholds(
        {
            "alpha": {
                "max_server_error_rate": 0.02,
                "max_import_age_seconds": 3600,
                "max_review_queue_depth": 20,
                "max_oldest_review_age_seconds": 86400,
            }
        },
        {"alpha", "beta"},
    )
    validate_slo_thresholds({"alpha": {"max_server_error_rate": 0}}, {"alpha"})
    with pytest.raises(ValueError, match="unknown tenant"):
        validate_slo_thresholds({"other": {"max_server_error_rate": 0.02}}, {"alpha"})
    with pytest.raises(ValueError, match="invalid value"):
        validate_slo_thresholds({"alpha": {"max_server_error_rate": 2}}, {"alpha"})


def test_forgeproof_retention_configuration_is_explicit_and_tenant_bound():
    validate_forgeproof_retention_days({"alpha": 365}, {"alpha", "beta"})
    validate_forgeproof_retention_days({}, {"alpha"})
    with pytest.raises(ValueError, match="unknown tenant"):
        validate_forgeproof_retention_days({"other": 30}, {"alpha"})
    with pytest.raises(ValueError, match="integer days"):
        validate_forgeproof_retention_days({"alpha": True}, {"alpha"})
    with pytest.raises(ValueError, match="1 to 36500"):
        validate_forgeproof_retention_days({"alpha": 0}, {"alpha"})


def test_product_artifact_retention_configuration_is_tenant_bound():
    validate_product_artifact_retention_days({"alpha": 90}, {"alpha", "beta"})
    validate_product_artifact_retention_days({}, {"alpha"})
    with pytest.raises(ValueError, match="unknown tenant"):
        validate_product_artifact_retention_days({"other": 30}, {"alpha"})
    with pytest.raises(ValueError, match="integer days"):
        validate_product_artifact_retention_days({"alpha": True}, {"alpha"})
    with pytest.raises(ValueError, match="1 to 36500"):
        validate_product_artifact_retention_days({"alpha": 0}, {"alpha"})


def test_import_and_review_queue_freshness_are_persisted_and_alertable(tmp_path):
    async def scenario():
        engine = create_async_engine("sqlite+aiosqlite:///" + str(tmp_path / "freshness.db"))
        async with engine.begin() as connection:
            await connection.run_sync(service_request_telemetry.create)
            await connection.run_sync(vaultops_operational_health.create)
        telemetry = ServiceTelemetry(engine)
        now = datetime.now(timezone.utc)
        snapshots = SimpleNamespace(
            tickets=SimpleNamespace(exported_at=now - timedelta(minutes=5)),
            billing=SimpleNamespace(exported_at=now - timedelta(minutes=8)),
        )
        cases = [
            {
                "queue_state": "review",
                "tickets": [SimpleNamespace(updated_at=now - timedelta(hours=2))],
                "refunds": [],
            },
            {"queue_state": "reviewed", "tickets": [], "refunds": []},
        ]
        try:
            recorded = await telemetry.record_import_queue_snapshot("alpha", snapshots, cases)
            assert recorded["review_queue_depth"] == 1
            assert 470 <= recorded["import_age_seconds"] <= 490
            snapshot = await telemetry.snapshot("alpha")
            assert 470 <= snapshot["import_age_seconds"] <= 490
            assert 7100 <= snapshot["oldest_review_age_seconds"] <= 7300
            assert snapshot["review_queue_depth"] == 1
            evaluation = evaluate_slo(
                snapshot,
                {
                    "max_import_age_seconds": 300,
                    "max_review_queue_depth": 0,
                    "max_oldest_review_age_seconds": 3600,
                },
            )
            assert evaluation["state"] == "firing"
            assert {item["metric"] for item in evaluation["violations"]} == {
                "import_age_seconds",
                "review_queue_depth",
                "oldest_review_age_seconds",
            }
            async with engine.begin() as connection:
                await connection.execute(
                    vaultops_operational_health.update()
                    .where(vaultops_operational_health.c.tenant_id == "alpha")
                    .values(recorded_at=(now - timedelta(days=31)).isoformat())
                )
            assert await telemetry.purge_expired("alpha") == 1
            assert (await telemetry.operational_snapshot("alpha"))["import_age_seconds"] is None
            assert (await telemetry.operational_snapshot("beta"))["import_age_seconds"] is None
        finally:
            await engine.dispose()

    asyncio.run(scenario())


def test_slo_webhook_configuration_requires_tenant_bound_https_and_strong_secret():
    config = {
        "alpha": {"url": "https://alerts.example.test/hook", "secret": "s" * 32}
    }
    validate_slo_alert_webhooks(
        config,
        {"alpha", "beta"},
        threshold_tenants={"alpha"},
    )
    with pytest.raises(ValueError, match="unknown tenant"):
        validate_slo_alert_webhooks({"other": {}}, {"alpha"})
    with pytest.raises(ValueError, match="HTTPS"):
        validate_slo_alert_webhooks(
            {"alpha": {"url": "http://alerts.example.test/hook", "secret": "s" * 32}},
            {"alpha"},
        )
    with pytest.raises(ValueError, match="32-512 characters"):
        validate_slo_alert_webhooks(
            {"alpha": {"url": "https://alerts.example.test/hook", "secret": "short"}},
            {"alpha"},
        )
    with pytest.raises(ValueError, match="requires configured SLO thresholds"):
        validate_slo_alert_webhooks(config, {"alpha"}, threshold_tenants=set())


def test_slo_alert_worker_delivers_transitions_once_and_retries_with_signature(tmp_path):
    async def scenario():
        engine = create_async_engine("sqlite+aiosqlite:///" + str(tmp_path / "slo.db"))
        async with engine.begin() as connection:
            await connection.run_sync(service_request_telemetry.create)
            await connection.run_sync(vaultops_operational_health.create)
            await connection.run_sync(slo_alert_state.create)
            await connection.run_sync(slo_alert_outbox.create)

        telemetry = ServiceTelemetry(engine)
        secret = "z" * 32
        attempts = []

        async def receive(request):
            attempts.append(request)
            if len(attempts) == 1:
                return httpx.Response(503)
            return httpx.Response(204)

        client = httpx.AsyncClient(transport=httpx.MockTransport(receive))
        dispatcher = ServiceSloAlertDispatcher(
            engine,
            telemetry,
            {"alpha": {"max_server_error_rate": 0.5}},
            {"alpha": {"url": "https://alerts.example.test/hook", "secret": secret}},
        )
        dispatcher._client = client
        try:
            await telemetry.record("alpha", "/private/path", 500, 100)
            await dispatcher.run_once()
            assert len(attempts) == 1
            assert attempts[0].headers["Idempotency-Key"]
            body = attempts[0].content
            expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
            assert attempts[0].headers["X-AgentOS-Signature"] == "sha256=" + expected
            event = json.loads(body)
            assert event["state"] == "firing"
            assert "/private/path" not in body.decode()
            delivery = await dispatcher.delivery_status("alpha")
            assert delivery["pending_events"] == 1
            assert delivery["last_error_code"] == "http_503"

            async with engine.begin() as connection:
                await connection.execute(
                    slo_alert_outbox.update().values(
                        next_attempt_at="2000-01-01T00:00:00+00:00"
                    )
                )
            await dispatcher.run_once()
            assert len(attempts) == 2
            await dispatcher.run_once()
            assert len(attempts) == 2

            await telemetry.record("alpha", "/another/private/path", 200, 100)
            await dispatcher.run_once()
            assert len(attempts) == 3
            assert json.loads(attempts[-1].content)["state"] == "resolved"
            assert (await dispatcher.delivery_status("alpha"))["pending_events"] == 0
            async with engine.begin() as connection:
                await connection.execute(
                    slo_alert_outbox.update().values(created_at="2000-01-01T00:00:00+00:00")
                )
            assert await dispatcher.purge_expired_events(
                "alpha", before="2020-01-01T00:00:00+00:00"
            ) == 2
        finally:
            dispatcher._client = None
            await client.aclose()
            await engine.dispose()

    asyncio.run(scenario())
