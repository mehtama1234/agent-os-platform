"""Production HTTP observability, security headers, and per-tenant backpressure middleware.

Designed for horizontal multi-replica deployments behind TLS-terminating load balancers:
- Propagates or generates a sanitized `X-Request-ID` on every request and response.
- Attaches baseline browser/API security headers without interfering with S2S or SPA assets.
- Optionally emits redacted structured JSON access logs (`AGENT_STRUCTURED_LOGS=1` or staging/prod).
- Enforces optional per-tenant sliding-window rate limits (`AGENT_RATE_LIMIT_RPM`) while keeping
  `/healthz` and `/readyz` probes exempt so orchestrators never lose liveness visibility.
"""

from __future__ import annotations

import json
import logging
import os
import re
import time
import uuid
from collections import defaultdict, deque
from typing import Callable

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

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


class TenantRateLimitMiddleware(BaseHTTPMiddleware):
    """In-process sliding-window per-tenant/client backpressure guard.

    Enabled when `rpm > 0` (via `AGENT_RATE_LIMIT_RPM`). Health/readiness probes are always exempt.
    """

    def __init__(self, app, *, rpm: int = 0, window_seconds: float = 60.0):
        super().__init__(app)
        self.rpm = rpm
        self.window_seconds = window_seconds
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    def _bucket_key(self, request: Request) -> str:
        auth = request.headers.get("authorization") or ""
        if auth.startswith("Bearer ") and len(auth) > 7:
            # Hash-free prefix bucketing avoids logging or storing raw bearer secrets in memory keys.
            import hashlib
            digest = hashlib.sha256(auth[7:].encode("utf-8")).hexdigest()[:16]
            return f"tok:{digest}"
        client = request.client.host if request.client else "unknown"
        return f"ip:{client}"

    async def dispatch(self, request: Request, call_next: Callable):
        if self.rpm <= 0 or request.url.path in _EXEMPT_PROBES:
            return await call_next(request)
        now = time.monotonic()
        cutoff = now - self.window_seconds
        key = self._bucket_key(request)
        q = self._buckets[key]
        while q and q[0] <= cutoff:
            q.popleft()
        if len(q) >= self.rpm:
            retry_after = max(1, int(self.window_seconds - (now - q[0])) + 1)
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded; retry after backoff."},
                headers={
                    "Retry-After": str(retry_after),
                    "Cache-Control": "no-store",
                },
            )
        q.append(now)
        return await call_next(request)
