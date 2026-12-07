"""Bound raw JSON request bodies before model parsing allocates them."""

from __future__ import annotations

from collections.abc import Collection
import json
from typing import Any

MAX_TITO_BODY_BYTES = 16 * 1024 * 1024
TITO_BODY_LIMIT_PATHS = frozenset(
    {
        "/v1/tito/turns",
        "/v1/tito/turns/prepare",
        "/v1/tito/completions",
        "/v1/tito/completions/prepare",
        "/v1/tito/ingest",
        "/v1/tito/ingest/prepare",
    }
)
RL_TRAINING_BODY_LIMIT_PATHS = frozenset({"/v1/rl/jobs"})
CITEDESK_SNAPSHOT_BODY_LIMIT_PATHS = frozenset(
    {
        "/v1/citedesk/pilot/query/prepare",
        "/v1/citedesk/pilot/query",
        "/v1/citedesk/pilot/policy/resolve/prepare",
        "/v1/citedesk/pilot/policy/resolve",
        "/v1/citedesk/pilot/verify/prepare",
        "/v1/citedesk/pilot/verify",
        "/v1/citedesk/pilot/evidence/prepare",
        "/v1/citedesk/pilot/evidence",
    }
)
MODEL_INGESTION_BODY_LIMIT_PATHS = (
    TITO_BODY_LIMIT_PATHS
    | RL_TRAINING_BODY_LIMIT_PATHS
    | CITEDESK_SNAPSHOT_BODY_LIMIT_PATHS
)


class _BodyLimitExceeded(Exception):
    pass


class RequestBodyLimitMiddleware:
    """Reject oversized JSON bodies using header and streamed byte counts."""

    def __init__(
        self,
        app: Any,
        max_bytes: int = MAX_TITO_BODY_BYTES,
        paths: Collection[str] = TITO_BODY_LIMIT_PATHS,
        error_detail: str = "Request body exceeds the configured 16 MiB limit",
    ) -> None:
        self.app = app
        self.max_bytes = max_bytes
        self.paths = frozenset(paths)
        self.error_detail = error_detail

    async def __call__(self, scope, receive, send) -> None:
        if (
            scope.get("type") != "http"
            or scope.get("method") != "POST"
            or scope.get("path") not in self.paths
        ):
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", ()))
        try:
            content_length = int(headers.get(b"content-length", b""))
        except ValueError:
            content_length = 0
        if content_length > self.max_bytes:
            await self._send_too_large(send)
            return

        received = 0

        async def bounded_receive():
            nonlocal received
            message = await receive()
            if message.get("type") == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    raise _BodyLimitExceeded
            return message

        response_started = False

        async def tracked_send(message):
            nonlocal response_started
            if message.get("type") == "http.response.start":
                response_started = True
            await send(message)

        try:
            await self.app(scope, bounded_receive, tracked_send)
        except _BodyLimitExceeded:
            if response_started:
                raise
            await self._send_too_large(send)

    async def _send_too_large(self, send) -> None:
        body = json.dumps(
            {"detail": self.error_detail}, separators=(",", ":")
        ).encode("utf-8")
        await send(
            {
                "type": "http.response.start",
                "status": 413,
                "headers": [
                    (b"cache-control", b"no-store"),
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(body)).encode("ascii")),
                ],
            }
        )
        await send({"type": "http.response.body", "body": body})
