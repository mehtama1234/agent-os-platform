from __future__ import annotations

import httpx
import pytest

from apps.api.tito_proxy import HttpTitoProxy
from apps.api.tito_gateway import reset_gateway


CAPABILITIES = {
    "provider": "test-provider", "model": "model@sha256:abc", "tokenizer_revision": "tok-1",
    "sampling_checkpoint": "model@sha256:abc", "exact_prompt_token_ids": True,
    "exact_sampled_token_ids": True, "aligned_sampling_logprobs": True,
    "request_id": True, "idempotent_request_retries": True,
}


def response_payload(request_id: str) -> dict:
    return {
        "id": request_id, "model": "model@sha256:abc", "tokenizer_revision": "tok-1",
        "usage": {"prompt_tokens": 2, "completion_tokens": 1},
        "prompt_token_ids": [1, 2],
        "choices": [{"finish_reason": "stop", "token_ids": [3], "sampling_logprobs": [-0.2]}],
    }


@pytest.mark.anyio
async def test_proxy_negotiates_and_records_trusted_exact_token_completion():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/capabilities"):
            return httpx.Response(200, json=CAPABILITIES)
        return httpx.Response(200, json=response_payload(request.headers["X-Request-ID"]))

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    proxy = HttpTitoProxy("https://provider.example", client=client)
    reset_gateway(provider="test-provider", base_checkpoint="model@sha256:abc", tokenizer_revision="tok-1",
                  sampling_checkpoint="model@sha256:abc", capabilities=proxy.capabilities)
    await proxy.negotiate()
    reset_gateway(provider="test-provider", base_checkpoint="model@sha256:abc", tokenizer_revision="tok-1",
                  sampling_checkpoint="model@sha256:abc", capabilities=proxy.capabilities)
    result = await proxy.complete(prompt_token_ids=[1, 2], run_id="r1", turn_index=0, policy_version=1)
    assert result["tito_eligible"] is True
    assert result["capture_source"] == "trusted_provider_proxy"
    await client.aclose()


@pytest.mark.anyio
async def test_proxy_retries_transient_error_with_same_idempotency_key():
    keys: list[str] = []
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        if request.url.path.endswith("/capabilities"):
            return httpx.Response(200, json=CAPABILITIES)
        attempts += 1
        keys.append(request.headers["Idempotency-Key"])
        if attempts == 1:
            raise httpx.ReadTimeout("simulated timeout", request=request)
        return httpx.Response(200, json=response_payload(request.headers["X-Request-ID"]))

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    proxy = HttpTitoProxy("https://provider.example", client=client)
    await proxy.negotiate()
    reset_gateway(provider="test-provider", base_checkpoint="model@sha256:abc", tokenizer_revision="tok-1",
                  sampling_checkpoint="model@sha256:abc", capabilities=proxy.capabilities)
    result = await proxy.complete(
        prompt_token_ids=[1, 2], run_id="r2", turn_index=0, policy_version=1,
        request_id="tito_stable-from-durable-intent",
    )
    assert result["tito_eligible"] is True
    assert attempts == 2
    assert len(set(keys)) == 1
    assert keys[0] == "tito_stable-from-durable-intent"
    await client.aclose()


@pytest.mark.anyio
async def test_proxy_refuses_incomplete_capability_contract():
    client = httpx.AsyncClient(transport=httpx.MockTransport(
        lambda request: httpx.Response(200, json=CAPABILITIES | {"exact_sampled_token_ids": False})
    ))
    proxy = HttpTitoProxy("https://provider.example", client=client)
    await proxy.negotiate()
    with pytest.raises(ValueError, match="capability gates"):
        await proxy.complete(prompt_token_ids=[1], run_id="r3", turn_index=0, policy_version=1)
    await client.aclose()


@pytest.mark.anyio
async def test_proxy_rejects_response_with_prompt_other_than_submitted_ids():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/capabilities"):
            return httpx.Response(200, json=CAPABILITIES)
        payload = response_payload(request.headers["X-Request-ID"])
        payload["prompt_token_ids"] = [1, 999]
        return httpx.Response(200, json=payload)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    proxy = HttpTitoProxy("https://provider.example", client=client)
    await proxy.negotiate()
    reset_gateway(provider="test-provider", base_checkpoint="model@sha256:abc", tokenizer_revision="tok-1",
                  sampling_checkpoint="model@sha256:abc", capabilities=proxy.capabilities)
    with pytest.raises(ValueError, match="prompt token IDs"):
        await proxy.complete(prompt_token_ids=[1, 2], run_id="r4", turn_index=0, policy_version=1)
    await client.aclose()


@pytest.mark.anyio
async def test_proxy_rejects_provider_response_over_size_limit():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/capabilities"):
            return httpx.Response(200, json=CAPABILITIES)
        return httpx.Response(200, content=b" " * (1024 * 1024 + 1))

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    proxy = HttpTitoProxy("https://provider.example", client=client)
    await proxy.negotiate()
    reset_gateway(provider="test-provider", base_checkpoint="model@sha256:abc", tokenizer_revision="tok-1",
                  sampling_checkpoint="model@sha256:abc", capabilities=proxy.capabilities)
    with pytest.raises(ValueError, match="size limit"):
        await proxy.complete(prompt_token_ids=[1, 2], run_id="r-size", turn_index=0, policy_version=1)
    await client.aclose()


@pytest.mark.anyio
@pytest.mark.parametrize("mutation, message", [
    ("missing_finish_reason", "finish reason"),
    ("prompt_usage_mismatch", "usage token counts"),
    ("completion_usage_mismatch", "output token IDs"),
    ("multiple_choices", "exactly one completion choice"),
    ("text_only", "exact output token IDs"),
])
async def test_proxy_rejects_incomplete_completion_evidence(mutation, message):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/capabilities"):
            return httpx.Response(200, json=CAPABILITIES)
        payload = response_payload(request.headers["X-Request-ID"])
        if mutation == "missing_finish_reason":
            payload["choices"][0].pop("finish_reason")
        elif mutation == "prompt_usage_mismatch":
            payload["usage"]["prompt_tokens"] = 99
        elif mutation == "completion_usage_mismatch":
            payload["usage"]["completion_tokens"] = 2
        elif mutation == "multiple_choices":
            payload["choices"].append(payload["choices"][0].copy())
        elif mutation == "text_only":
            payload["choices"] = [{"finish_reason": "stop", "text": "invented text"}]
        return httpx.Response(200, json=payload)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    proxy = HttpTitoProxy("https://provider.example", client=client)
    await proxy.negotiate()
    reset_gateway(provider="test-provider", base_checkpoint="model@sha256:abc", tokenizer_revision="tok-1",
                  sampling_checkpoint="model@sha256:abc", capabilities=proxy.capabilities)
    with pytest.raises(ValueError, match=message):
        await proxy.complete(prompt_token_ids=[1, 2], run_id="r5", turn_index=0, policy_version=1)
    await client.aclose()
