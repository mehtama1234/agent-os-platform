"""Production HTTP observability, security headers, and per-tenant bulkhead middleware (ADR-271/272).

Designed for horizontal multi-replica deployments behind TLS-terminating load balancers:
- Propagates or generates a sanitized `X-Request-ID` on every request and response.
- Attaches baseline browser/API security headers without interfering with Guide or SPA assets.
- Optionally emits redacted structured JSON access logs (`AGENT_STRUCTURED_LOGS=1` or staging/prod).
- Enforces per-tenant + global concurrency & sliding-window rate limits backed by
  `packages.core.scalability.TenantConcurrencyBulkhead` while keeping `/healthz` and `/readyz` exempt.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import time
import uuid
from typing import Callable

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from packages.core.scalability import TenantConcurrencyBulkhead

logger = logging.getLogger("agent_os.http")

_SAFE_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
_EXEMPT_PROBES = frozenset({"/healthz", "/readyz"})


def sanitize_request_id(raw: str | None) -> str:
    if raw and _SAFE_REQUEST_ID_RE.fullmatch(raw.strip()):
        return raw.strip()
    return uuid.uuid4().hex


def parse_rate_limit_rpm(raw: str | None = None) -> int:
    val = (raw if raw is not None else os.getenv("AGENT_RATE_LIMIT_RPM", "0")).strip()
    if not val:
        return 0
    try:
        rpm = int(val)
    except ValueError as exc:
        raise ValueError("AGENT_RATE_LIMIT_RPM must be a non-negative integer") from exc
    if not 0 <= rpm <= 100_000:
        raise ValueError("AGENT_RATE_LIMIT_RPM must be between 0 and 100000")
    return rpm


def parse_bulkhead_limits() -> tuple[int, int]:
    """Read optional per-tenant and global in-flight concurrency caps from env."""
    def _int_env(name: str, default: int, lo: int, hi: int) -> int:
        raw = os.getenv(name, "").strip()
        if not raw:
            return default
        try:
            val = int(raw)
        except ValueError as exc:
            raise ValueError(f"{name} must be an integer") from exc
        if not lo <= val <= hi:
            raise ValueError(f"{name} must be between {lo} and {hi}")
        return val

    per_tenant = _int_env("AGENT_MAX_INFLIGHT_PER_TENANT", 16, 1, 1000)
    global_cap = _int_env("AGENT_MAX_GLOBAL_INFLIGHT", max(64, per_tenant), per_tenant, 10000)
    return per_tenant, global_cap


class RequestCorrelationAndSecurityMiddleware(BaseHTTPMiddleware):
    """Attach X-Request-ID, security headers, and optional structured JSON access logs."""

    def __init__(self, app, *, environment: str = "development", structured_logs: bool | None = None):
        super().__init__(app)
        self.environment = environment
        if structured_logs is None:
            flag = os.getenv("AGENT_STRUCTURED_LOGS", "").strip().lower()
            self.structured_logs = flag in {"1", "true", "yes"} or environment in {"staging", "production"}
        else:
            self.structured_logs = structured_logs

    async def dispatch(self, request: Request, call_next: Callable):
        request_id = sanitize_request_id(request.headers.get("x-request-id"))
        request.state.request_id = request_id
        started = time.perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            response.headers["X-Request-ID"] = request_id
            response.headers.setdefault("X-Content-Type-Options", "nosniff")
            response.headers.setdefault("X-Frame-Options", "DENY")
            response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
            response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
            return response
        finally:
            if self.structured_logs:
                elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
                tenant_id = getattr(request.state, "tenant_id", None)
                route = getattr(request.scope.get("route"), "path", request.url.path)
                logger.info(
                    json.dumps(
                        {
                            "event": "http_request",
                            "request_id": request_id,
                            "environment": self.environment,
                            "method": request.method,
                            "route": route,
                            "status": status_code,
                            "duration_ms": elapsed_ms,
                            "tenant_id": tenant_id,
                        },
                        separators=(",", ":"),
                    )
                )


class TenantBulkheadMiddleware(BaseHTTPMiddleware):
    """Fail-closed per-tenant + global concurrency & sliding-window rate bulkhead (ADR-271).

    Enabled when `rpm > 0` (via `AGENT_RATE_LIMIT_RPM`). Health/readiness probes are always exempt.
    """

    def __init__(
        self,
        app,
        *,
        rpm: int = 0,
        max_inflight_per_tenant: int | None = None,
        max_global_inflight: int | None = None,
    ):
        super().__init__(app)
        self.rpm = rpm
        if rpm > 0:
            default_tenant, default_global = parse_bulkhead_limits()
            self.bulkhead: TenantConcurrencyBulkhead | None = TenantConcurrencyBulkhead(
                max_inflight_per_tenant=max_inflight_per_tenant or default_tenant,
                max_global_inflight=max_global_inflight or default_global,
                max_requests_per_minute_per_tenant=rpm,
            )
        else:
            self.bulkhead = None

    def _bucket_key(self, request: Request) -> str:
        auth = request.headers.get("authorization") or ""
        if auth.startswith("Bearer ") and len(auth) > 7:
            digest = hashlib.sha256(auth[7:].encode("utf-8")).hexdigest()[:16]
            return f"tok:{digest}"
        client = request.client.host if request.client else "unknown"
        return f"ip:{client}"

    async def dispatch(self, request: Request, call_next: Callable):
        if self.bulkhead is None or request.url.path in _EXEMPT_PROBES:
            return await call_next(request)
        key = self._bucket_key(request)
        decision = self.bulkhead.try_acquire(key)
        if not decision.allowed:
            retry_after = max(1, int(decision.retry_after_seconds) + (1 if decision.retry_after_seconds % 1 else 0))
            status_code = 429 if decision.reason == "tenant_rate_limit_exceeded" else 503
            return JSONResponse(
                status_code=status_code,
                content={"detail": f"Request throttled ({decision.reason}); retry after backoff."},
                headers={
                    "Retry-After": str(retry_after),
                    "Cache-Control": "no-store",
                },
            )
        try:
            return await call_next(request)
        finally:
            self.bulkhead.release(key)


# Backwards-compatible alias
TenantRateLimitMiddleware = TenantBulkheadMiddleware
