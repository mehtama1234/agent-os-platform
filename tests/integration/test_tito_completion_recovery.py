from __future__ import annotations

import asyncio
import json

import httpx
from fastapi.testclient import TestClient

from apps.api.main import create_app
from apps.api.tito_gateway import reset_gateway
from apps.api.tito_proxy import HttpTitoProxy, ProviderIdentity
from packages.plane2_verification.tito_gateway import InferenceCapabilities


def _adapter(attempts: list[str]) -> tuple[HttpTitoProxy, httpx.AsyncClient]:
    capabilities = InferenceCapabilities(
        exact_prompt_token_ids=True,
        exact_sampled_token_ids=True,
        aligned_sampling_logprobs=True,
        request_id=True,
        idempotent_request_retries=True,
        tokenizer_revision="tokenizer-v1",
    )

    def handle(request: httpx.Request) -> httpx.Response:
        request_id = request.headers["X-Request-ID"]
        attempts.append(request_id)
        body = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "id": request_id,
                "model": "model-v1",
                "tokenizer_revision": "tokenizer-v1",
                "prompt_token_ids": body["prompt_token_ids"],
                "usage": {"prompt_tokens": 2, "completion_tokens": 1},
                "choices": [{"finish_reason": "stop", "token_ids": [3], "sampling_logprobs": [-0.2]}],
            },
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handle))
    proxy = HttpTitoProxy("https://provider.example", client=client)
    proxy.identity = ProviderIdentity("test-provider", "model-v1", "tokenizer-v1", "model-v1")
    proxy.capabilities = capabilities
    reset_gateway(
        provider="test-provider",
        base_checkpoint="model-v1",
        sampling_checkpoint="model-v1",
        tokenizer_revision="tokenizer-v1",
        capabilities=capabilities,
    )
    return proxy, client


def test_completion_retry_reuses_durable_upstream_identity_after_restart(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_ENV", "test")
    monkeypatch.setenv("AGENT_POLICY", "mock")
    monkeypatch.setenv("AGENT_SANDBOX", "fixture")
    monkeypatch.setenv("AGENT_TRAINER", "offline")
    url = "sqlite+aiosqlite:///" + (tmp_path / "completion-retry.sqlite3").as_posix()
    access = {"tenant-a": "tenant-a-token-1234567890"}
    body = {
        "run_id": "completion-retry-run",
        "turn_index": 0,
        "policy_version": 1,
        "prompt_token_ids": [1, 2],
        "sampling_params": {"temperature": 0},
    }

    attempts: list[str] = []
    clients: list[httpx.AsyncClient] = []
    app = create_app(url=url, access=access)
    with TestClient(app) as client:
        proxy, upstream_client = _adapter(attempts)
        clients.append(upstream_client)
        client.app.state.tito_proxy = proxy
        first = client.post(
            "/v1/tito/completions",
            headers={"Authorization": "Bearer tenant-a-token-1234567890"},
            json=body,
        )
        assert first.status_code == 200, first.text
        same_process_retry = client.post(
            "/v1/tito/completions",
            headers={"Authorization": "Bearer tenant-a-token-1234567890"},
            json=body,
        )
        assert same_process_retry.status_code == 200
        assert same_process_retry.json()["request_id"] == first.json()["request_id"]
        assert len(attempts) == 1

    attempts_after_restart: list[str] = []
    restarted_app = create_app(url=url, access=access)
    with TestClient(restarted_app) as client:
        proxy, upstream_client = _adapter(attempts_after_restart)
        clients.append(upstream_client)
        client.app.state.tito_proxy = proxy
        replay = client.post(
            "/v1/tito/completions",
            headers={"Authorization": "Bearer tenant-a-token-1234567890"},
            json=body,
        )
        assert replay.status_code == 200, replay.text
        assert replay.json()["request_id"] == first.json()["request_id"]
        assert attempts_after_restart == []
        changed = client.post(
            "/v1/tito/completions",
            headers={"Authorization": "Bearer tenant-a-token-1234567890"},
            json=body | {"sampling_params": {"temperature": 0.5}},
        )
        assert changed.status_code == 409
    async def close_clients():
        for upstream_client in clients:
            await upstream_client.aclose()

    asyncio.run(close_clients())


def test_provider_error_body_is_redacted_from_client_response(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_ENV", "test")
    monkeypatch.setenv("AGENT_POLICY", "mock")
    monkeypatch.setenv("AGENT_SANDBOX", "fixture")
    monkeypatch.setenv("AGENT_TRAINER", "offline")
    url = "sqlite+aiosqlite:///" + (tmp_path / "provider-error.sqlite3").as_posix()
    access = {"tenant-a": "tenant-a-token-1234567890"}
    leaked_value = "provider-private-response-secret"
    attempts = 0

    def handle(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(
            500,
            json={"error": f"upstream failed with {leaked_value}"},
            request=request,
        )

    upstream = httpx.AsyncClient(transport=httpx.MockTransport(handle))
    proxy = HttpTitoProxy("https://provider.example", client=upstream)
    proxy.identity = ProviderIdentity(
        "test-provider", "model-v1", "tokenizer-v1", "model-v1"
    )
    proxy.capabilities = InferenceCapabilities(
        exact_prompt_token_ids=True,
        exact_sampled_token_ids=True,
        aligned_sampling_logprobs=True,
        request_id=True,
        idempotent_request_retries=True,
        tokenizer_revision="tokenizer-v1",
    )
    reset_gateway(
        provider="test-provider",
        base_checkpoint="model-v1",
        sampling_checkpoint="model-v1",
        tokenizer_revision="tokenizer-v1",
        capabilities=proxy.capabilities,
    )

    app = create_app(url=url, access=access)
    try:
        with TestClient(app) as client:
            client.app.state.tito_proxy = proxy
            response = client.post(
                "/v1/tito/completions",
                headers={"Authorization": "Bearer tenant-a-token-1234567890"},
                json={
                    "run_id": "provider-error-run",
                    "turn_index": 0,
                    "policy_version": 1,
                    "prompt_token_ids": [1, 2],
                    "sampling_params": {"temperature": 0},
                },
            )
        assert response.status_code == 502
        assert leaked_value not in response.text
        assert "Trusted inference provider request failed" in response.text
        assert attempts == 1
    finally:
        asyncio.run(upstream.aclose())
