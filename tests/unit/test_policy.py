import asyncio
import json

import httpx
import pytest

from packages.core.policy import MockPolicy, get_policy
from packages.core.schemas import Skill
from packages.plane3_flywheel.harness_optimizer import ablate, optimize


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
    assert result.lineage is None and result.policy_version is None
    authorized["lineage"] = dict(
        provider=provider,
        base_checkpoint="base@a",
        tokenizer_revision="vocab@b",
        behavior_checkpoint="weights@c",
    )
    with pytest.raises(ValueError, match="sampling|sampled"):
        asyncio.run(policy.sample(messages, "review", tenant_id="tenant-a"))
    authorized["policy_version"] = 2
    captured = asyncio.run(policy.sample(messages, "review", tenant_id="tenant-a"))
    assert (
        captured.lineage.behavior_checkpoint == "weights@c"
        and captured.policy_version == 2
    )
    authorized["lineage"]["provider"] = "mock"
    with pytest.raises(ValueError, match="provider"):
        asyncio.run(policy.sample(messages, "review", tenant_id="tenant-a"))
    del payload["tito"]
    with pytest.raises(KeyError):
        asyncio.run(policy.sample(messages, "review", tenant_id="tenant-a"))


def test_tinker_allocation_requires_matching_deployment_pins(monkeypatch):
    from packages.plane3_flywheel import tinker_adapter

    origin = MockPolicy.lineage.model_copy(
        update={"provider": "deepseek", "base_checkpoint": "pinned-base"}
    )
    monkeypatch.setenv("AGENT_TRAINER", "tinker")
    monkeypatch.setenv("TINKER_BASE_CHECKPOINT", origin.base_checkpoint)
    monkeypatch.setenv("TINKER_TOKENIZER_REVISION", "different")
    allocations = []
    monkeypatch.setattr(tinker_adapter, "TinkerLearner", allocations.append)
    with pytest.raises(ValueError):
        tinker_adapter.learner_for("serving-alias", origin)
    assert allocations == []
    monkeypatch.setenv("TINKER_TOKENIZER_REVISION", origin.tokenizer_revision)
    tinker_adapter.learner_for("serving-alias", origin)
    assert allocations == ["pinned-base"]


def test_harness_promotion_requires_supported_strict_improvement():
    truth = [["terminal"], ["data"], []]
    baseline = [[], [], []]
    report = ablate(["terminal", "data"], "terminal", truth, baseline, truth)
    assert report["promote"] and report["delta_mcc"] == 1
    assert not ablate(["terminal", "data"], "terminal", truth, truth, truth)["promote"]
    assert not ablate(
        ["terminal", "data", "missing"], "terminal", truth, baseline, truth
    )["promote"]


def test_harness_proposal_uses_fixed_trigger_examples():
    skill = Skill(
        slug="review",
        name="Patch review",
        description="Verify a patch",
        body_markdown="Inspect.",
        positive_triggers=["verify a patch"],
        near_miss_triggers=["refund a charge"],
    )

    async def evaluate(source, candidate):
        truth = [["terminal"], ["data"], []]
        return dict(
            families=["terminal", "data"],
            terminal_family="terminal",
            ground_truth=truth,
            baseline=[[], [], []],
            candidate=truth,
        )

    async def improve(candidate):
        candidate.body_markdown = "Inspect and verify."
        return candidate

    async def erase_checks(candidate):
        candidate.near_miss_triggers.clear()
        return candidate

    promoted, report = asyncio.run(optimize(skill, improve, evaluate))
    assert report["promote"] and promoted.body_markdown != skill.body_markdown
    with pytest.raises(ValueError, match="trigger evaluation cases"):
        asyncio.run(optimize(skill, erase_checks, evaluate))
    assert skill.near_miss_triggers == ["refund a charge"]
    incomplete = skill.model_copy(update={"near_miss_triggers": []})
    retained, report = asyncio.run(optimize(incomplete, improve, evaluate))
    assert (
        retained == incomplete
        and not report["promote"]
        and not report["trigger_support"]
    )
