"""Unit & HTTP tests for production pooling, request correlation, security headers, and rate limiting."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from apps.api.main import create_app
from apps.api.production_middleware import parse_rate_limit_rpm, sanitize_request_id
from packages.core.database import postgres_pool_options


def test_postgres_pool_options_defaults_and_overrides(monkeypatch):
    for key in (
        "AGENT_DB_POOL_SIZE",
        "AGENT_DB_MAX_OVERFLOW",
        "AGENT_DB_POOL_TIMEOUT",
        "AGENT_DB_POOL_RECYCLE",
    ):
        monkeypatch.delenv(key, raising=False)
    opts = postgres_pool_options()
    assert opts["pool_pre_ping"] is True
    assert opts["pool_size"] == 10
    assert opts["max_overflow"] == 20
    assert opts["pool_timeout"] == 30
    assert opts["pool_recycle"] == 1800

    monkeypatch.setenv("AGENT_DB_POOL_SIZE", "25")
    monkeypatch.setenv("AGENT_DB_MAX_OVERFLOW", "40")
    custom = postgres_pool_options()
    assert custom["pool_size"] == 25
    assert custom["max_overflow"] == 40

    monkeypatch.setenv("AGENT_DB_POOL_SIZE", "0")
    with pytest.raises(ValueError, match="AGENT_DB_POOL_SIZE"):
        postgres_pool_options()


def test_request_id_sanitization():
    assert sanitize_request_id("req-abc_123.45") == "req-abc_123.45"
    # CRLF / injection characters are replaced with a fresh 32-char hex UUID
    generated = sanitize_request_id("bad\r\nid with spaces")
    assert len(generated) == 32
    assert generated.isalnum()


def test_parse_rate_limit_rpm_bounds():
    assert parse_rate_limit_rpm("") == 0
    assert parse_rate_limit_rpm("0") == 0
    assert parse_rate_limit_rpm("600") == 600
    with pytest.raises(ValueError, match="AGENT_RATE_LIMIT_RPM"):
        parse_rate_limit_rpm("-1")
    with pytest.raises(ValueError, match="AGENT_RATE_LIMIT_RPM"):
        parse_rate_limit_rpm("not-an-int")


def test_correlation_security_headers_and_modular_health_router(tmp_path):
    db_url = f"sqlite+aiosqlite:///{(tmp_path / 'hardening.sqlite3').as_posix()}"
    app = create_app(url=db_url)
    with TestClient(app) as client:
        r = client.get("/healthz", headers={"X-Request-ID": "trace-health-001"})
        assert r.status_code == 200
        assert r.json() == {"status": "ok", "environment": "development"}
        assert r.headers["X-Request-ID"] == "trace-health-001"
        assert r.headers["X-Content-Type-Options"] == "nosniff"
        assert r.headers["X-Frame-Options"] == "DENY"
        assert r.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"

        ready = client.get("/readyz")
        assert ready.status_code == 200
        assert ready.json() == {"status": "ready", "environment": "development"}
        assert len(ready.headers["X-Request-ID"]) == 32


def test_tenant_rate_limit_enforces_429_and_exempts_probes(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_RATE_LIMIT_RPM", "2")
    db_url = f"sqlite+aiosqlite:///{(tmp_path / 'ratelimit.sqlite3').as_posix()}"
    app = create_app(url=db_url)
    with TestClient(app) as client:
        # First 2 calls to /v1/session succeed
        assert client.get("/v1/session").status_code == 200
        assert client.get("/v1/session").status_code == 200
        # 3rd call hits 429 with Retry-After and Cache-Control: no-store
        throttled = client.get("/v1/session")
        assert throttled.status_code == 429
        assert int(throttled.headers["Retry-After"]) >= 1
        assert throttled.headers["Cache-Control"] == "no-store"
        # Probes remain exempt even when client is rate-limited
        assert client.get("/healthz").status_code == 200
        assert client.get("/readyz").status_code == 200


def test_run_api_validates_pool_scale_budget_for_multi_worker(monkeypatch):
    from scripts.run_api import build_uvicorn_argv

    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://app:secret@db:5432/agent_os")
    monkeypatch.setenv("AGENT_WORKERS", "4")
    monkeypatch.setenv("AGENT_DB_POOL_SIZE", "10")
    monkeypatch.setenv("AGENT_DB_MAX_OVERFLOW", "10")
    monkeypatch.setenv("AGENT_DB_MAX_CONNECTIONS", "100")
    monkeypatch.setenv("AGENT_DB_RESERVED_CONNECTIONS", "10")
    argv = build_uvicorn_argv()
    assert "--workers" in argv and "4" in argv

    # Exceeding DB max_connections fails closed before spawning workers
    monkeypatch.setenv("AGENT_WORKERS", "8")
    with pytest.raises(ValueError, match="exceeds"):
        build_uvicorn_argv()
