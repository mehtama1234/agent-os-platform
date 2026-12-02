import asyncio
import json

import httpx
import pytest

from packages.core.policy import get_policy
from packages.plane3_flywheel.harness_optimizer import ablate


@pytest.mark.parametrize("provider", ["openai", "anthropic", "deepseek"])
def test_hosted_capture_contract(provider, monkeypatch):
    monkeypatch.setenv("AGENT_POLICY", provider)
    for suffix, value in [
        ("MODEL", "example"),
        ("API_KEY", "unit-test-only"),
        ("TITO_URL", "https://gateway.invalid/chat"),
    ]:
        monkeypatch.setenv(provider.upper() + "_" + suffix, value)
    authorized = {
        "prompt_token_ids": [8, 8],
        "output_token_ids": [18],
        "sampling_logprobs": [-0.25],
        "action_loss_mask": [1],
    }
    payload = {
        "content": [{"text": "review"}],
        "choices": [{"message": {"content": "review"}}],
        "tito": authorized,
    }

    def handler(request):
        assert request.headers["X-Agent-Tenant-ID"] == "tenant-a"
        assert json.loads(request.content)["model"] == "example"
        assert (
            "x-api-key" if provider == "anthropic" else "authorization"
        ) in request.headers
        return httpx.Response(200, json=payload)

    client = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kwargs: client(transport=httpx.MockTransport(handler), **kwargs),
    )
    policy = get_policy()
    messages = [
        {"role": "system", "content": "rules"},
        {"role": "user", "content": "task"},
    ]
    result = asyncio.run(policy.sample(messages, "review", tenant_id="tenant-a"))
    assert result.prompt_token_ids == [8, 8] and result.output_token_ids == [18]
    del payload["tito"]
    with pytest.raises(KeyError):
        asyncio.run(policy.sample(messages, "review", tenant_id="tenant-a"))


def test_harness_promotion_requires_supported_strict_improvement():
    truth = [["terminal"], ["data"], []]
    baseline = [[], [], []]
    report = ablate(["terminal", "data"], "terminal", truth, baseline, truth)
    assert report["promote"] and report["delta_mcc"] == 1
    assert not ablate(["terminal", "data"], "terminal", truth, truth, truth)["promote"]
    assert not ablate(
        ["terminal", "data", "missing"], "terminal", truth, baseline, truth
    )["promote"]
