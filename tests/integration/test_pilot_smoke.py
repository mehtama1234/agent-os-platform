"""Integration tests for ADR-013 Live-Mode Pilot Smoke Harness."""
from __future__ import annotations

import json
import asyncio
import httpx

from scripts.pilot_smoke import (
    _run_live_smoke_async,
    run_dry_run_smoke,
    validate_live_env,
)


def _valid_live_env(*, provider: str = "openai") -> dict[str, str]:
    coord_token = "coord_secret_9a8b7c6d5e4f3a2b1c0d9e8f"
    rev_token = "rev_secret_1f2e3d4c5b6a798081726354"
    other_token = "other_secret_abcdef0123456789fedcba98"
    env = {
        "AGENT_ENV": "production",
        "AGENT_SANDBOX": "modal",
        "AGENT_TENANT_KEYS": json.dumps(
            {
                "acme": {
                    "alice-coord": coord_token,
                    "bob-reviewer": rev_token,
                },
                "globex": other_token,
            }
        ),
        "VAULTOPS_STUDY_REVIEWERS": json.dumps({"acme": ["bob-reviewer"]}),
        "VAULTOPS_COHORT_SOURCE_OWNERS": json.dumps({"acme": ["alice-coord"]}),
        "VAULTOPS_STUDY_RETENTION_DAYS": "90",
        "VAULTOPS_AUDIT_PAGE_SIZE": "100",
        "DATABASE_URL": "postgresql+asyncpg://agentos:super_secret_db_pass@db.internal:5432/agentos",
        "AGENT_POLICY": provider,
        "MODAL_TOKEN_ID": "ak-modal-secret-id-1234567890",
        "MODAL_TOKEN_SECRET": "as-modal-secret-val-0987654321",
        "MODAL_ENVIRONMENT": "pilot",
        "MODAL_APP": "forgeproof-pilot",
        "MODAL_IMAGE_REF": "registry.example/forgeproof@sha256:" + "a" * 64,
    }
    prefix = provider.upper()
    env[f"{prefix}_TITO_URL"] = f"https://tito.{provider}.example.com/v1/chat/completions"
    env[f"{prefix}_MODEL"] = f"{provider}-reasoning-v1"
    env[f"{prefix}_API_KEY"] = f"sk-{provider}-secret-key-xyz987654321"
    return env


def test_validate_live_env_passes_and_redacts_all_secrets():
    for provider in ("openai", "deepseek"):
        env = _valid_live_env(provider=provider)
        report = validate_live_env(env, mode="live")
        assert report["ok"] is True, report["errors"]
        assert report["checks"]["environment"]["ok"] is True
        assert report["checks"]["tenant_keys"]["ok"] is True
        assert report["checks"]["study_reviewers"]["ok"] is True
        assert report["checks"]["retention_and_audit"]["ok"] is True
        assert report["checks"]["database"]["ok"] is True
        assert report["checks"]["database"]["scheme"] == "postgresql+asyncpg"
        assert report["checks"]["policy"]["ok"] is True
        assert report["checks"]["policy"]["api_key_present"] is True
        assert report["checks"]["modal_sandbox"]["status"] == "configured_unqualified"
        assert report["checks"]["modal_sandbox"]["hosted_qualification_required"] is True

        serialized = json.dumps(report)
        secret_values = [
            "coord_secret_9a8b7c6d5e4f3a2b1c0d9e8f",
            "rev_secret_1f2e3d4c5b6a798081726354",
            "other_secret_abcdef0123456789fedcba98",
            "super_secret_db_pass",
            "ak-modal-secret-id-1234567890",
            "as-modal-secret-val-0987654321",
            env[f"{provider.upper()}_API_KEY"],
        ]
        for secret in secret_values:
            assert secret not in serialized, f"Secret leaked in report: {secret}"


def test_validate_live_env_reports_modal_configuration_without_calling_it_qualified():
    env = _valid_live_env()
    report = validate_live_env(env, mode="live")

    modal = report["checks"]["modal_sandbox"]
    assert modal["status"] == "configured_unqualified"
    assert modal["ok"] is True
    assert modal["hosted_qualification_required"] is True
    assert modal["image_ref_pinned"] is True


def test_validate_live_env_allows_modal_to_remain_disabled_and_unconfigured():
    env = _valid_live_env()
    for key in (
        "AGENT_SANDBOX",
        "MODAL_TOKEN_ID",
        "MODAL_TOKEN_SECRET",
        "MODAL_ENVIRONMENT",
        "MODAL_APP",
        "MODAL_IMAGE_REF",
    ):
        env.pop(key)

    report = validate_live_env(env, mode="live")

    assert report["ok"] is True
    assert report["checks"]["modal_sandbox"]["status"] == "not_configured"
    assert report["checks"]["modal_sandbox"]["hosted_qualification_required"] is False


def test_validate_live_env_rejects_partial_or_unpinned_modal_config():
    env = _valid_live_env()
    env["MODAL_ENVIRONMENT"] = ""
    env["MODAL_IMAGE_REF"] = "registry.example/forgeproof:latest"
    report = validate_live_env(env, mode="live")

    assert report["ok"] is False
    assert report["checks"]["modal_sandbox"]["status"] == "partial_or_invalid"
    assert report["checks"]["modal_sandbox"]["image_ref_pinned"] is False
    serialized = json.dumps(report)
    assert "ak-modal-secret-id-1234567890" not in serialized
    assert "as-modal-secret-val-0987654321" not in serialized


def test_validate_live_env_rejects_modal_backend_without_modal_settings():
    env = _valid_live_env()
    for key in (
        "MODAL_TOKEN_ID",
        "MODAL_TOKEN_SECRET",
        "MODAL_ENVIRONMENT",
        "MODAL_APP",
        "MODAL_IMAGE_REF",
    ):
        env.pop(key)

    report = validate_live_env(env, mode="live")

    assert report["ok"] is False
    assert report["checks"]["modal_sandbox"]["status"] == "partial_or_invalid"


def test_validate_live_env_rejects_weak_tokens():
    env = _valid_live_env()
    env["AGENT_TENANT_KEYS"] = json.dumps(
        {
            "acme": {
                "alice-coord": "too-short",
                "bob-reviewer": "rev_secret_1f2e3d4c5b6a798081726354",
            }
        }
    )
    report = validate_live_env(env, mode="live")
    assert report["ok"] is False
    assert report["checks"]["tenant_keys"]["ok"] is False
    assert report["checks"]["tenant_keys"]["weak_count"] == 1
    assert "too-short" not in json.dumps(report)


def test_validate_live_env_rejects_non_https_tito_url():
    env = _valid_live_env(provider="openai")
    env["OPENAI_TITO_URL"] = "http://insecure.example.com/v1/chat/completions"
    report = validate_live_env(env, mode="live")
    assert report["ok"] is False
    assert report["checks"]["policy"]["ok"] is False
    assert report["checks"]["policy"]["tito_url_https"] is False


def test_validate_live_env_rejects_missing_tenant_keys():
    env = _valid_live_env()
    env.pop("AGENT_TENANT_KEYS")
    report = validate_live_env(env, mode="live")
    assert report["ok"] is False
    assert report["checks"]["tenant_keys"]["ok"] is False


def test_validate_live_env_rejects_out_of_range_retention_days():
    env = _valid_live_env()
    env["VAULTOPS_STUDY_RETENTION_DAYS"] = "4000"
    report = validate_live_env(env, mode="live")
    assert report["ok"] is False
    assert report["checks"]["retention_and_audit"]["ok"] is False

    env_zero = _valid_live_env()
    env_zero["VAULTOPS_STUDY_RETENTION_DAYS"] = "0"
    report_zero = validate_live_env(env_zero, mode="live")
    assert report_zero["ok"] is False
    assert report_zero["checks"]["retention_and_audit"]["ok"] is False


def test_validate_live_env_rejects_duplicate_reviewer_credentials():
    shared = "shared_secret_1234567890abcdef123456"
    env = _valid_live_env()
    env["AGENT_TENANT_KEYS"] = json.dumps(
        {
            "acme": {
                "alice-coord": shared,
                "bob-reviewer": shared,
            }
        }
    )
    report = validate_live_env(env, mode="live")
    assert report["ok"] is False
    assert report["checks"]["tenant_keys"]["duplicate_count"] == 1
    assert report["checks"]["study_reviewers"]["ok"] is False
    assert shared not in json.dumps(report)


def test_validate_live_env_sqlite_rejected_in_live_but_warned_in_dry_run():
    env = _valid_live_env()
    env["DATABASE_URL"] = "sqlite+aiosqlite:///tmp/test.sqlite3"
    live_report = validate_live_env(env, mode="live")
    assert live_report["ok"] is False
    assert live_report["checks"]["database"]["ok"] is False

    dry_report = validate_live_env(env, mode="dry-run")
    assert dry_report["ok"] is True
    assert dry_report["checks"]["database"]["ok"] is True
    assert any("SQLite" in w for w in dry_report["warnings"])


def test_live_smoke_checks_database_readiness_and_reports_dependency_failure():
    class MockAsyncTransport(httpx.AsyncBaseTransport):
        def __init__(self, *, ready_status=200):
            self.ready_status = ready_status
            self.requests = []

        async def handle_async_request(self, request):
            self.requests.append(request)
            path = request.url.path
            if path == "/healthz":
                return httpx.Response(
                    200,
                    json={"status": "ok", "environment": "production"},
                    request=request,
                )
            if path == "/readyz":
                return httpx.Response(
                    self.ready_status,
                    json=(
                        {"status": "ready", "environment": "production"}
                        if self.ready_status == 200
                        else {"detail": "Database readiness check failed"}
                    ),
                    request=request,
                )
            if path == "/v1/session":
                if request.headers.get("authorization"):
                    return httpx.Response(
                        200, json={"tenant_id": "acme"}, request=request
                    )
                return httpx.Response(401, json={"detail": "unauthorized"}, request=request)
            return httpx.Response(404, request=request)

    env = _valid_live_env()
    env["PILOT_SMOKE_TOKEN"] = "coord_secret_9a8b7c6d5e4f3a2b1c0d9e8f"
    healthy_transport = MockAsyncTransport()
    healthy = asyncio.run(
        _run_live_smoke_async(
            "https://pilot.example.test", env=env, transport=healthy_transport
        )
    )
    assert healthy["ok"] is True, healthy["errors"]
    assert healthy["checks"]["readyz"]["ok"] is True
    assert healthy["checks"]["authenticated_session"]["ok"] is True
    assert any(request.url.path == "/readyz" for request in healthy_transport.requests)

    unavailable = asyncio.run(
        _run_live_smoke_async(
            "https://pilot.example.test",
            env=env,
            transport=MockAsyncTransport(ready_status=503),
        )
    )
    assert unavailable["ok"] is False
    assert unavailable["checks"]["readyz"]["status_code"] == 503
    assert any("readiness check" in error for error in unavailable["errors"])


def test_run_dry_run_smoke_end_to_end():
    report = run_dry_run_smoke()
    assert report["ok"] is True, report
    assert report["mode"] == "dry-run"
    assert report["checks"]["env_validation"]["ok"] is True
    assert report["checks"]["healthz"]["ok"] is True
    assert report["checks"]["healthz"]["environment"] == "production"
    assert report["checks"]["healthz"]["tenant_data_leaked"] is False
    assert report["checks"]["unauthenticated_session"]["ok"] is True
    assert report["checks"]["unauthenticated_session"]["status_code"] == 401
    assert report["checks"]["coordinator_session"]["ok"] is True
    assert report["checks"]["coordinator_session"]["tenant_id"] == "pilot-tenant"
    assert report["checks"]["reviewer_session"]["ok"] is True
    assert report["checks"]["reviewer_session"]["study_role"] == "reviewer"

    cl = report["checks"]["closed_loop"]
    assert cl["ok"] is True
    assert cl["may_2026"]["final_status"] == "blocked_cap_exceeded"
    assert cl["may_2026"]["total_refunded_cents"] == 0
    assert cl["aug_2026"]["final_status"] == "confirmed"
    assert cl["aug_2026"]["total_refunded_cents"] == 6000
    assert cl["aug_2026"]["extends_prev_turn"] is True
    assert cl["aug_2026"]["kv_cache_hit_ratio"] > 0.5
    assert cl["aug_2026"]["candidate_minus_baseline_nll"] < -0.1
    assert cl["aug_2026"]["holdout_mcc"] > 0.7
    assert cl["persistence_isolation"]["ok"] is True
