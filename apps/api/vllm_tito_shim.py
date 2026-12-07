"""Authenticated TITO contract shim for the native vLLM token-in/token-out API."""

from __future__ import annotations

from contextlib import asynccontextmanager
from dataclasses import dataclass, field
import asyncio
import hashlib
import hmac
import json
import logging
import math
import os
import re
import time
from typing import Any
from urllib.parse import urljoin

import httpx
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from packages.core.database import tito_provider_calls
from .tito_body_limit import RequestBodyLimitMiddleware
from .tito_provider_store import ProviderCallAmbiguous, ProviderCallConflict, TitoProviderCallStore

MAX_REQUEST_BYTES = 2_097_152
MAX_PROVIDER_RESPONSE_BYTES = 1_048_576
MAX_TOKEN_COUNT = 131_072
MAX_OUTPUT_TOKEN_COUNT = 2_048
REQUEST_ID = re.compile(r"^tito_[A-Za-z0-9_-]{8,64}$")
logger = logging.getLogger(__name__)


class ProviderCallReviewInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    disposition: str = Field(pattern=r"^(provider_not_dispatched|provider_copy_deleted)$")


@dataclass(frozen=True)
class VllmShimSettings:
    database_url: str = ""
    environment: str = "development"
    upstream_url: str = ""
    upstream_api_key: str = ""
    shim_api_key: str = ""
    model: str = ""
    tokenizer_revision: str = ""
    sampling_checkpoint: str = ""
    retention_days: dict[str, int] = field(default_factory=dict)
    operator_keys: dict[str, str] = field(default_factory=dict)
    startup_timeout_seconds: int = 180

    @classmethod
    def from_environment(cls) -> "VllmShimSettings":
        try:
            retention_days = json.loads(os.getenv("TITO_PROVIDER_RETENTION_DAYS", "{}"))
        except json.JSONDecodeError as exc:
            raise RuntimeError("TITO_PROVIDER_RETENTION_DAYS must be a JSON tenant-to-days object") from exc
        try:
            operator_keys = json.loads(os.getenv("TITO_SHIM_OPERATOR_KEYS", "{}"))
        except json.JSONDecodeError as exc:
            raise RuntimeError("TITO_SHIM_OPERATOR_KEYS must be a JSON operator-to-token object") from exc
        return cls(
            database_url=os.getenv("DATABASE_URL", ""),
            environment=os.getenv("AGENT_ENV", "development").strip().lower(),
            upstream_url=os.getenv("TITO_VLLM_UPSTREAM_URL", ""),
            upstream_api_key=os.getenv("TITO_VLLM_API_KEY", ""),
            shim_api_key=os.getenv("TITO_SHIM_API_KEY", ""),
            model=os.getenv("TITO_MODEL", ""),
            tokenizer_revision=os.getenv("TITO_TOKENIZER_REVISION", ""),
            sampling_checkpoint=os.getenv("TITO_SAMPLING_CHECKPOINT", ""),
            retention_days=retention_days if isinstance(retention_days, dict) else {},
            operator_keys=operator_keys if isinstance(operator_keys, dict) else {},
            startup_timeout_seconds=int(os.getenv("TITO_SHIM_STARTUP_TIMEOUT_SECONDS", "180")),
        )

    def validate(self) -> None:
        if not self.database_url:
            raise RuntimeError("DATABASE_URL is required for the durable TITO shim")
        if self.environment in {"staging", "production"}:
            if not self.database_url.startswith("postgresql+asyncpg://"):
                raise RuntimeError("Staging and production TITO shim require PostgreSQL")
            if not self.upstream_api_key:
                raise RuntimeError("Staging and production TITO shim require TITO_VLLM_API_KEY")
        if not self.upstream_url.startswith("https://"):
            raise RuntimeError("TITO_VLLM_UPSTREAM_URL must use HTTPS")
        if len(self.shim_api_key) < 32:
            raise RuntimeError("TITO_SHIM_API_KEY must contain at least 32 characters")
        if not all((self.model, self.tokenizer_revision, self.sampling_checkpoint)):
            raise RuntimeError("Pinned model, tokenizer revision, and sampling checkpoint are required")
        if not self.retention_days or any(
            not isinstance(tenant, str)
            or not tenant
            or type(days) is not int
            or days < 1
            or days > 3650
            for tenant, days in self.retention_days.items()
        ):
            raise RuntimeError("TITO_PROVIDER_RETENTION_DAYS must set 1–3650 days for each configured tenant")
        if any(not isinstance(name, str) or not name.strip() or not isinstance(token, str) or len(token) < 32
               for name, token in self.operator_keys.items()):
            raise RuntimeError("TITO_SHIM_OPERATOR_KEYS must map named operators to tokens of at least 32 characters")
        operator_tokens = list(self.operator_keys.values())
        if (len(operator_tokens) != len(set(operator_tokens))
                or self.shim_api_key in operator_tokens
                or (self.upstream_api_key and self.upstream_api_key in operator_tokens)):
            raise RuntimeError("TITO shim, operator, and upstream credentials must be unique")
        if self.environment in {"staging", "production"} and not self.operator_keys:
            raise RuntimeError("Staging and production require TITO_SHIM_OPERATOR_KEYS")
        if type(self.startup_timeout_seconds) is not int or not 1 <= self.startup_timeout_seconds <= 600:
            raise RuntimeError("TITO_SHIM_STARTUP_TIMEOUT_SECONDS must be between 1 and 600")


def _normalize_vllm_response(
    payload: dict[str, Any],
    *,
    request_id: str,
    model: str,
    tokenizer_revision: str,
    sampling_checkpoint: str,
    prompt_token_ids: list[int],
) -> dict[str, Any]:
    if payload.get("model") not in (None, model):
        raise ValueError("vLLM returned an unexpected model identity")
    if payload.get("prompt_token_ids") != prompt_token_ids:
        raise ValueError("vLLM did not echo the exact prompt token IDs")
    choices = payload.get("choices")
    usage = payload.get("usage")
    if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
        raise ValueError("vLLM must return exactly one completion choice")
    if (
        not isinstance(usage, dict)
        or type(usage.get("prompt_tokens")) is not int
        or usage.get("prompt_tokens") != len(prompt_token_ids)
    ):
        raise ValueError("vLLM prompt token usage does not match the exact prompt")
    choice = choices[0]
    output_ids = choice.get("token_ids")
    logprobs = choice.get("logprobs")
    content = logprobs.get("content") if isinstance(logprobs, dict) else None
    completion_count = usage.get("completion_tokens")
    if (
        not isinstance(output_ids, list)
        or not output_ids
        or len(output_ids) > MAX_OUTPUT_TOKEN_COUNT
        or any(type(token) is not int or token < 0 for token in output_ids)
        or type(completion_count) is not int
        or completion_count != len(output_ids)
        or not isinstance(content, list)
        or len(content) != len(output_ids)
    ):
        raise ValueError("vLLM output IDs, logprobs, and usage are incomplete or misaligned")
    sampling_logprobs: list[float] = []
    for token_id, item in zip(output_ids, content):
        if (
            not isinstance(item, dict)
            or type(item.get("token_id")) is not int
            or item.get("token_id") != token_id
        ):
            raise ValueError("vLLM sampled token IDs do not align with logprob records")
        value = item.get("logprob")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value > 0:
            raise ValueError("vLLM returned an invalid sampling logprob")
        sampling_logprobs.append(float(value))
    finish_reason = choice.get("finish_reason")
    if not isinstance(finish_reason, str) or not finish_reason:
        raise ValueError("vLLM completion is missing its finish reason")
    return {
        "id": request_id,
        "request_id": request_id,
        "model": model,
        "tokenizer_revision": tokenizer_revision,
        "sampling_checkpoint": sampling_checkpoint,
        "prompt_token_ids": list(prompt_token_ids),
        "output_token_ids": list(output_ids),
        "usage": {"prompt_tokens": len(prompt_token_ids), "completion_tokens": len(output_ids)},
        "choices": [{
            "finish_reason": finish_reason,
            "token_ids": list(output_ids),
            "sampling_logprobs": sampling_logprobs,
        }],
    }


async def _bounded_json(client: httpx.AsyncClient, url: str, *, headers: dict[str, str], body: dict[str, Any]) -> dict[str, Any]:
    async with client.stream("POST", url, headers=headers, json=body) as response:
        response.raise_for_status()
        data = bytearray()
        async for chunk in response.aiter_bytes():
            if len(data) + len(chunk) > MAX_PROVIDER_RESPONSE_BYTES:
                raise ValueError("vLLM response exceeds the configured limit")
            data.extend(chunk)
    parsed = json.loads(data)
    if not isinstance(parsed, dict):
        raise ValueError("vLLM response must be a JSON object")
    return parsed


async def _bounded_get_json(client: httpx.AsyncClient, url: str, *, headers: dict[str, str]) -> dict[str, Any]:
    async with client.stream("GET", url, headers=headers) as response:
        response.raise_for_status()
        data = bytearray()
        async for chunk in response.aiter_bytes():
            if len(data) + len(chunk) > MAX_PROVIDER_RESPONSE_BYTES:
                raise ValueError("vLLM response exceeds the configured limit")
            data.extend(chunk)
    parsed = json.loads(data)
    if not isinstance(parsed, dict):
        raise ValueError("vLLM response must be a JSON object")
    return parsed


def create_vllm_tito_shim(
    settings: VllmShimSettings | None = None,
    *,
    engine: AsyncEngine | None = None,
    http_client: httpx.AsyncClient | None = None,
    call_store: TitoProviderCallStore | None = None,
) -> FastAPI:
    config = settings or VllmShimSettings.from_environment()
    store = call_store or TitoProviderCallStore()
    owns_engine = engine is None
    owns_client = http_client is None

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        config.validate()
        app.state.engine = engine or create_async_engine(config.database_url, pool_pre_ping=True)
        app.state.http_client = http_client or httpx.AsyncClient(timeout=90.0)
        model_headers = {"Accept": "application/json"}
        if config.upstream_api_key:
            model_headers["Authorization"] = f"Bearer {config.upstream_api_key}"
        try:
            deadline = time.monotonic() + config.startup_timeout_seconds
            while True:
                try:
                    async with app.state.engine.connect() as connection:
                        await connection.execute(text("SELECT 1"))
                        await connection.execute(select(tito_provider_calls.c.request_id).limit(0))
                    break
                except Exception:
                    if time.monotonic() >= deadline:
                        raise RuntimeError("Shared PostgreSQL migration/schema is not ready for the TITO shim")
                    await asyncio.sleep(2)
            model_response = await _bounded_get_json(
                app.state.http_client,
                urljoin(config.upstream_url.rstrip("/") + "/", "v1/models"),
                headers=model_headers,
            )
            served_models = model_response.get("data")
            if not isinstance(served_models, list) or config.model not in {
                item.get("id") for item in served_models if isinstance(item, dict)
            }:
                raise RuntimeError("Configured TITO model is not exposed by the vLLM server")
        except Exception:
            if owns_client:
                await app.state.http_client.aclose()
            if owns_engine:
                await app.state.engine.dispose()
            raise
        async def retention_loop():
            while True:
                for tenant_id, days in config.retention_days.items():
                    try:
                        await store.expire_results(app.state.engine, tenant_id, days)
                    except Exception as exc:
                        logger.warning("TITO response retention failed (%s)", type(exc).__name__)
                await asyncio.sleep(3600)

        retention_task = asyncio.create_task(retention_loop())
        try:
            yield
        finally:
            retention_task.cancel()
            await asyncio.gather(retention_task, return_exceptions=True)
            if owns_client:
                await app.state.http_client.aclose()
            if owns_engine:
                await app.state.engine.dispose()

    app = FastAPI(title="TITO vLLM Compatibility Shim", lifespan=lifespan)
    app.add_middleware(
        RequestBodyLimitMiddleware,
        max_bytes=MAX_REQUEST_BYTES,
        paths=frozenset({"/v1/completions"}),
        error_detail="Request exceeds the configured limit",
    )

    @app.middleware("http")
    async def no_store_operator_state(request: Request, call_next):
        response = await call_next(request)
        if request.url.path.startswith("/v1/operator/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    def require_shim_key(request: Request) -> None:
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Unauthorized")
        supplied = auth.removeprefix("Bearer ")
        if not hmac.compare_digest(supplied, config.shim_api_key):
            raise HTTPException(status_code=401, detail="Unauthorized")

    def require_operator(request: Request) -> str:
        name = request.headers.get("X-Operator-ID", "")
        auth = request.headers.get("Authorization", "")
        supplied = auth.removeprefix("Bearer ") if auth.startswith("Bearer ") else ""
        expected = config.operator_keys.get(name, "")
        if not expected or not hmac.compare_digest(supplied, expected):
            raise HTTPException(status_code=401, detail="Named operator authentication required")
        return name

    @app.get("/v1/operator/provider-calls/{tenant_id}/{request_id}")
    async def inspect_provider_call(tenant_id: str, request_id: str, request: Request):
        require_operator(request)
        record = await store.inspect_call(request.app.state.engine, tenant_id, request_id)
        if record is None:
            raise HTTPException(status_code=404, detail="Provider call not found")
        return record

    @app.post("/v1/operator/provider-calls/{tenant_id}/{request_id}/abandon")
    async def abandon_provider_call(tenant_id: str, request_id: str, request: Request):
        operator = require_operator(request)
        try:
            body = await request.json()
        except Exception as exc:
            raise HTTPException(status_code=400, detail="JSON reason is required") from exc
        reason = body.get("reason") if isinstance(body, dict) else None
        if not isinstance(reason, str) or not reason.strip() or len(reason.strip()) > 500:
            raise HTTPException(status_code=422, detail="reason must contain 1–500 characters")
        changed = await store.abandon_call(request.app.state.engine, tenant_id, request_id,
                                            operator, reason.strip())
        if not changed:
            if await store.inspect_call(request.app.state.engine, tenant_id, request_id) is None:
                raise HTTPException(status_code=404, detail="Provider call not found")
            raise HTTPException(status_code=409, detail="Call is not ambiguous or stale; it cannot be abandoned")
        return await store.inspect_call(request.app.state.engine, tenant_id, request_id)

    @app.post("/v1/operator/provider-calls/{tenant_id}/{request_id}/review")
    async def review_provider_call(
        tenant_id: str,
        request_id: str,
        body: ProviderCallReviewInput,
        request: Request,
    ):
        operator = require_operator(request)
        try:
            changed = await store.review_abandoned_call(
                request.app.state.engine,
                tenant_id,
                request_id,
                operator,
                body.evidence_sha256,
                body.disposition,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        if not changed:
            if await store.inspect_call(request.app.state.engine, tenant_id, request_id) is None:
                raise HTTPException(status_code=404, detail="Provider call not found")
            raise HTTPException(
                status_code=409,
                detail="Call requires a distinct operator and an abandoned state before review",
            )
        return await store.inspect_call(request.app.state.engine, tenant_id, request_id)
    @app.get("/readyz")
    async def ready(request: Request):
        try:
            async with request.app.state.engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
                await connection.execute(select(tito_provider_calls.c.request_id).limit(0))
        except Exception as exc:
            raise HTTPException(status_code=503, detail="Database unavailable") from exc
        return {"ok": True}

    @app.get("/v1/capabilities")
    async def capabilities(request: Request):
        require_shim_key(request)
        return {
            "provider": "vllm-durable-shim",
            "model": config.model,
            "tokenizer_revision": config.tokenizer_revision,
            "sampling_checkpoint": config.sampling_checkpoint,
            "exact_prompt_token_ids": True,
            "exact_sampled_token_ids": True,
            "aligned_sampling_logprobs": True,
            "request_id": True,
            "idempotent_request_retries": True,
        }

    @app.post(
        "/v1/completions",
        responses={
            413: {
                "description": "Request body exceeds the configured 2 MiB limit",
                "headers": {
                    "Cache-Control": {
                        "schema": {"type": "string", "const": "no-store"}
                    }
                },
            }
        },
    )
    async def completions(request: Request):
        require_shim_key(request)
        raw = await request.body()
        if len(raw) > MAX_REQUEST_BYTES:
            raise HTTPException(status_code=413, detail="Request exceeds the configured limit")
        try:
            body = json.loads(raw)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise HTTPException(status_code=400, detail="Request must be valid JSON") from exc
        if not isinstance(body, dict):
            raise HTTPException(status_code=400, detail="Request must be a JSON object")
        tenant_id = body.get("tenant_id")
        request_id = body.get("request_id")
        prompt_ids = body.get("prompt_token_ids")
        sampling_params = body.get("sampling_params", {})
        if not isinstance(tenant_id, str) or not tenant_id:
            raise HTTPException(status_code=422, detail="tenant_id is required")
        if tenant_id not in config.retention_days:
            raise HTTPException(status_code=403, detail="Tenant is not configured for provider response retention")
        if not isinstance(request_id, str) or not REQUEST_ID.fullmatch(request_id):
            raise HTTPException(status_code=422, detail="request_id is invalid")
        if not isinstance(prompt_ids, list) or not prompt_ids or len(prompt_ids) > MAX_TOKEN_COUNT or any(
            type(token) is not int or token < 0 for token in prompt_ids
        ):
            raise HTTPException(status_code=422, detail="prompt_token_ids are invalid")
        if not isinstance(sampling_params, dict) or body.get("model") != config.model:
            raise HTTPException(status_code=422, detail="Model or sampling parameters are invalid")
        max_tokens = sampling_params.get("max_tokens")
        if type(max_tokens) is not int or not 1 <= max_tokens <= MAX_OUTPUT_TOKEN_COUNT:
            raise HTTPException(status_code=422, detail="sampling_params.max_tokens must be between 1 and 2048")
        if request.headers.get("Idempotency-Key") != request_id or request.headers.get("X-Request-ID") != request_id:
            raise HTTPException(status_code=422, detail="Request identity headers do not match the body")

        input_material = {
            "tenant_id": tenant_id,
            "model": config.model,
            "tokenizer_revision": config.tokenizer_revision,
            "sampling_checkpoint": config.sampling_checkpoint,
            "prompt_token_ids": prompt_ids,
            "sampling_params": sampling_params,
        }
        try:
            input_hash = hashlib.sha256(
                json.dumps(input_material, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
            ).hexdigest()
        except (TypeError, ValueError) as exc:
            raise HTTPException(status_code=422, detail="Sampling parameters must be finite JSON values") from exc

        async def invoke_vllm() -> dict[str, Any]:
            vllm_body = {
                "token_ids": prompt_ids,
                "sampling_params": {**sampling_params, "logprobs": 1, "n": 1},
                "output_mode": "tokens",
                "return_token_ids": True,
                "request_id": request_id,
            }
            headers = {"Accept": "application/json"}
            if config.upstream_api_key:
                headers["Authorization"] = f"Bearer {config.upstream_api_key}"
            url = urljoin(config.upstream_url.rstrip("/") + "/", "inference/v1/generate")
            raw_response = await _bounded_json(
                request.app.state.http_client, url, headers=headers, body=vllm_body
            )
            return _normalize_vllm_response(
                raw_response,
                request_id=request_id,
                model=config.model,
                tokenizer_revision=config.tokenizer_revision,
                sampling_checkpoint=config.sampling_checkpoint,
                prompt_token_ids=prompt_ids,
            )

        try:
            return await store.run_once(
                request.app.state.engine, tenant_id, request_id, input_hash, invoke_vllm
            )
        except ProviderCallConflict as exc:
            raise HTTPException(status_code=409, detail="Request ID conflicts with an earlier provider call") from exc
        except ProviderCallAmbiguous as exc:
            raise HTTPException(status_code=409, detail="Provider request is unresolved and will not be resampled") from exc
        except Exception as exc:
            raise HTTPException(status_code=502, detail="Trusted vLLM request failed or became ambiguous") from exc

    return app


app = create_vllm_tito_shim()
