from __future__ import annotations

import json
from dataclasses import replace

import httpx
from fastapi.testclient import TestClient
import pytest
from sqlalchemy.ext.asyncio import create_async_engine

from apps.api.vllm_tito_shim import VllmShimSettings, create_vllm_tito_shim
from apps.api.tito_gateway import reset_gateway
from apps.api.tito_proxy import HttpTitoProxy
from packages.core.database import tito_provider_calls


def _settings(database_url: str) -> VllmShimSettings:
    return VllmShimSettings(
        database_url=database_url,
        upstream_url="https://vllm.example",
        upstream_api_key="vllm-test-key",
        shim_api_key="shim-test-key-with-more-than-thirty-two-characters",
        model="org/model@sha256:abc",
        tokenizer_revision="tokenizer@sha256:def",
        sampling_checkpoint="model@sha256:abc",
        retention_days={"tenant-a": 30},
        operator_keys={"oncall": "operator-test-key-with-more-than-thirty-two-characters"},
    )


def _vllm_response(prompt_ids: list[int]) -> dict:
    return {
        "model": "org/model@sha256:abc",
        "prompt_token_ids": prompt_ids,
        "usage": {"prompt_tokens": len(prompt_ids), "completion_tokens": 1},
        "choices": [{
            "token_ids": [31],
            "finish_reason": "stop",
            "logprobs": {"content": [{"token_id": 31, "logprob": -0.25}]},
        }],
    }


def _body(request_id: str = "tito_request_123") -> dict:
    return {
        "tenant_id": "tenant-a",
        "model": "org/model@sha256:abc",
        "prompt_token_ids": [1, 2, 3],
        "sampling_params": {"temperature": 0, "max_tokens": 32},
        "request_id": request_id,
    }


def _headers(request_id: str = "tito_request_123") -> dict[str, str]:
    return {
        "Authorization": "Bearer shim-test-key-with-more-than-thirty-two-characters",
        "X-Request-ID": request_id,
        "Idempotency-Key": request_id,
    }


def test_production_shim_fails_closed_without_postgres_and_provider_auth():
    settings = _settings("sqlite+aiosqlite:///local.db")
    with pytest.raises(RuntimeError, match="require PostgreSQL"):
        replace(settings, environment="production").validate()
    with pytest.raises(RuntimeError, match="require TITO_VLLM_API_KEY"):
        replace(
            settings,
            environment="production",
            database_url="postgresql+asyncpg://app:password@db/agent_os",
            upstream_api_key="",
        ).validate()
    collision = _settings("postgresql+asyncpg://app:password@db/agent_os")
    with pytest.raises(RuntimeError, match="credentials must be unique"):
        replace(collision, operator_keys={"oncall": collision.shim_api_key}).validate()
    with pytest.raises(RuntimeError, match="credentials must be unique"):
        replace(collision, operator_keys={
            "oncall": "operator-test-key-with-more-than-thirty-two-characters",
            "second": "operator-test-key-with-more-than-thirty-two-characters",
        }).validate()


def test_named_operator_can_inspect_and_abandon_ambiguous_call_without_payload(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'operator.db'}")
    import asyncio

    async def seed():
        async with engine.begin() as connection:
            await connection.run_sync(tito_provider_calls.create)
            from sqlalchemy import insert
            await connection.execute(insert(tito_provider_calls).values(
                tenant_id="tenant-a", request_id="tito_request_123", input_hash="a" * 64,
                status="ambiguous", response_payload={"secret": "must-not-leak"},
                created_at="2026-01-01T00:00:00+00:00", updated_at="2026-01-01T00:00:00+00:00",
            ))

    asyncio.run(seed())
    app = create_vllm_tito_shim(_settings(f"sqlite+aiosqlite:///{tmp_path / 'operator.db'}"), engine=engine,
                                http_client=httpx.AsyncClient(transport=httpx.MockTransport(
                                    lambda request: httpx.Response(200, json={"data": [{"id": "org/model@sha256:abc"}]})
                                )))
    route = "/v1/operator/provider-calls/tenant-a/tito_request_123"
    with TestClient(app) as shim:
        assert shim.get(route).status_code == 401
        headers = {"Authorization": "Bearer operator-test-key-with-more-than-thirty-two-characters", "X-Operator-ID": "oncall"}
        inspect = shim.get(route, headers=headers)
        assert inspect.status_code == 200
        assert "response_payload" not in inspect.json() and "secret" not in inspect.text
        abandoned = shim.post(route + "/abandon", headers=headers, json={"reason": "provider request was confirmed unresolved"})
        assert abandoned.status_code == 200
        assert abandoned.json()["status"] == "abandoned"
        assert abandoned.json()["resolution_operator"] == "oncall"
        assert abandoned.json()["resolution_reason"] == "provider request was confirmed unresolved"
        assert shim.post(route + "/abandon", headers=headers, json={"reason": "again"}).status_code == 409
    asyncio.run(engine.dispose())


def test_shim_caches_exact_vllm_response_for_identical_retries(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'shim.db'}")
    import asyncio

    async def create_table():
        async with engine.begin() as connection:
            await connection.run_sync(tito_provider_calls.create)

    asyncio.run(create_table())
    calls: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(200, json={"data": [{"id": "org/model@sha256:abc"}]})
        calls.append(request)
        body = json.loads(request.content)
        assert body["output_mode"] == "tokens"
        assert body["return_token_ids"] is True
        assert body["sampling_params"]["logprobs"] == 1
        assert body["sampling_params"]["n"] == 1
        return httpx.Response(200, json=_vllm_response(body["token_ids"]))

    client = httpx.AsyncClient(transport=httpx.MockTransport(handle))
    app = create_vllm_tito_shim(_settings(f"sqlite+aiosqlite:///{tmp_path / 'shim.db'}"), engine=engine, http_client=client)
    with TestClient(app) as shim:
        raw_key = shim.get(
            "/v1/capabilities",
            headers={"Authorization": "shim-test-key-with-more-than-thirty-two-characters"},
        )
        assert raw_key.status_code == 401
        caps = shim.get("/v1/capabilities", headers=_headers())
        assert caps.status_code == 200
        assert caps.json()["idempotent_request_retries"] is True
        first = shim.post("/v1/completions", headers=_headers(), json=_body())
        second = shim.post("/v1/completions", headers=_headers(), json=_body())
        assert first.status_code == second.status_code == 200
        assert first.json() == second.json()
        assert first.json()["output_token_ids"] == [31]
        assert first.json()["choices"][0]["sampling_logprobs"] == [-0.25]
        assert first.json()["sampling_checkpoint"] == "model@sha256:abc"
        assert len(calls) == 1
        conflicting = shim.post(
            "/v1/completions",
            headers=_headers(),
            json=_body() | {"sampling_params": {"temperature": 0.4, "max_tokens": 32}},
        )
        assert conflicting.status_code == 409
        assert len(calls) == 1
    import asyncio

    asyncio.run(client.aclose())
    asyncio.run(engine.dispose())


def test_shim_marks_lost_upstream_result_ambiguous_and_never_resamples(tmp_path):
    import asyncio

    db_path = tmp_path / "shim-ambiguous.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}")

    async def create_table():
        async with engine.begin() as connection:
            await connection.run_sync(tito_provider_calls.create)

    asyncio.run(create_table())
    calls = 0

    def handle(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        if request.method == "GET":
            return httpx.Response(200, json={"data": [{"id": "org/model@sha256:abc"}]})
        calls += 1
        return httpx.Response(500, json={"error": "provider private error"})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handle))
    app = create_vllm_tito_shim(_settings(f"sqlite+aiosqlite:///{db_path}"), engine=engine, http_client=client)
    with TestClient(app) as shim:
        first = shim.post("/v1/completions", headers=_headers(), json=_body())
        retry = shim.post("/v1/completions", headers=_headers(), json=_body())
        assert first.status_code == 502
        assert "provider private error" not in first.text
        assert retry.status_code == 409
        assert "will not be resampled" in retry.text
        assert calls == 1
    asyncio.run(client.aclose())
    asyncio.run(engine.dispose())


def test_shim_rejects_misaligned_token_logprob_evidence(tmp_path):
    import asyncio

    db_path = tmp_path / "shim-invalid.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}")

    async def create_table():
        async with engine.begin() as connection:
            await connection.run_sync(tito_provider_calls.create)

    asyncio.run(create_table())

    def handle(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(200, json={"data": [{"id": "org/model@sha256:abc"}]})
        body = json.loads(request.content)
        payload = _vllm_response(body["token_ids"])
        payload["choices"][0]["logprobs"]["content"][0]["token_id"] = 999
        return httpx.Response(200, json=payload)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handle))
    app = create_vllm_tito_shim(_settings(f"sqlite+aiosqlite:///{db_path}"), engine=engine, http_client=client)
    with TestClient(app) as shim:
        response = shim.post("/v1/completions", headers=_headers(), json=_body())
        assert response.status_code == 502
        assert "token IDs" not in response.text
    asyncio.run(client.aclose())
    asyncio.run(engine.dispose())


@pytest.mark.anyio
async def test_existing_http_tito_proxy_can_capture_through_vllm_shim(tmp_path):
    db_path = tmp_path / "proxy-shim.db"
    database_url = f"sqlite+aiosqlite:///{db_path}"
    engine = create_async_engine(database_url)
    async with engine.begin() as connection:
        await connection.run_sync(tito_provider_calls.create)

    provider_calls = 0

    def handle_provider(request: httpx.Request) -> httpx.Response:
        nonlocal provider_calls
        if request.method == "GET":
            return httpx.Response(200, json={"data": [{"id": "org/model@sha256:abc"}]})
        provider_calls += 1
        body = json.loads(request.content)
        return httpx.Response(200, json=_vllm_response(body["token_ids"]))

    provider_client = httpx.AsyncClient(transport=httpx.MockTransport(handle_provider))
    shim_app = create_vllm_tito_shim(
        _settings(database_url), engine=engine, http_client=provider_client
    )
    async with shim_app.router.lifespan_context(shim_app):
        shim_client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=shim_app), base_url="https://shim.example"
        )
        proxy = HttpTitoProxy(
            "https://shim.example", "shim-test-key-with-more-than-thirty-two-characters", client=shim_client
        )
        negotiated = await proxy.negotiate()
        reset_gateway(
            provider=negotiated["provider"],
            base_checkpoint=negotiated["model"],
            sampling_checkpoint=negotiated["sampling_checkpoint"],
            tokenizer_revision=negotiated["tokenizer_revision"],
            capabilities=proxy.capabilities,
        )
        result = await proxy.complete(
            tenant_id="tenant-a",
            prompt_token_ids=[1, 2, 3],
            sampling_params={"temperature": 0, "max_tokens": 32},
            run_id="shim-capture-run",
            turn_index=0,
            policy_version=1,
            request_id="tito_capture_request_123",
        )
        assert result["tito_eligible"] is True
        assert result["output_token_ids"] == [31]
        assert result["sampling_logprobs"] == [-0.25]
        assert provider_calls == 1
        await proxy.close()
        await shim_client.aclose()
    await provider_client.aclose()
    await engine.dispose()
