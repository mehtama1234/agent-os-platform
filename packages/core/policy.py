"""A byte-token deterministic policy and a fail-closed boundary for hosted inference."""

import json
import os
from typing import Protocol

import httpx

from .schemas import CaptureLineage, TITOTurn


class Policy(Protocol):
    async def sample(
        self, messages: list[dict], action: str, *, tenant_id: str
    ) -> TITOTurn: ...


class MockPolicy:
    model_id = "mock-policy-v1"
    lineage = CaptureLineage(
        provider="mock",
        base_checkpoint=model_id,
        tokenizer_revision="utf8-bytes-v1",
        behavior_checkpoint=model_id,
    )

    async def sample(self, messages, action, *, tenant_id):
        # These bytes ARE the mock vocabulary. Its distribution is a point mass.
        prompt = json.dumps(
            messages, ensure_ascii=False, separators=(",", ":")
        ).encode()
        output = action.encode()
        return TITOTurn(
            policy_version=0,
            lineage=self.lineage,
            prompt_token_ids=list(prompt),
            output_token_ids=list(output),
            sampling_logprobs=[0.0] * len(output),
            action_loss_mask=[1] * len(output),
        )

    async def complete(self, messages, *, tenant_id, offline_reply):
        return offline_reply, await self.sample(
            messages, offline_reply, tenant_id=tenant_id
        )


class HostedPolicy:
    """Native chat APIs require a deployment-side TITO capture extension."""

    def __init__(self, provider):
        self.provider = provider
        prefix = provider.upper()
        self.url = os.environ[prefix + "_TITO_URL"]
        self.model_id = os.environ[prefix + "_MODEL"]
        self.key = os.environ[prefix + "_API_KEY"]
        if not self.url.startswith("https://"):
            raise ValueError("Hosted inference requires HTTPS")

    async def sample(self, messages, action, *, tenant_id):
        instruction = {
            "role": "user",
            "content": "Choose the next scoped action. Available action: " + action,
        }
        selected, turn = await self.complete(
            messages + [instruction], tenant_id=tenant_id, offline_reply=action
        )
        if selected.strip() != action:
            raise ValueError("Policy selected an unavailable action")
        return turn

    async def complete(self, messages, *, tenant_id, offline_reply):
        # The runtime's skill disclosures have no provider tool-call ID.
        messages = [
            {"role": "user", "content": "Skill observation:\n" + m["content"]}
            if m["role"] == "tool"
            else m
            for m in messages
        ]
        if self.provider == "anthropic":
            headers = {"x-api-key": self.key, "anthropic-version": "2023-06-01"}
            body = {
                "system": messages[0]["content"],
                "messages": messages[1:],
                "model": self.model_id,
                "max_tokens": 128,
            }
        else:
            headers = {"Authorization": "Bearer " + self.key}
            body = {
                "model": self.model_id,
                "messages": messages,
                "logprobs": True,
            }
        headers["X-Agent-Tenant-ID"] = tenant_id
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(self.url, headers=headers, json=body)
            response.raise_for_status()
        data = response.json()
        turn = TITOTurn.model_validate(data["tito"])
        if turn.lineage is not None and turn.lineage.provider != self.provider:
            raise ValueError(
                "Capture provider differs from the configured inference provider"
            )
        selected = (
            data["content"][0]["text"]
            if self.provider == "anthropic"
            else data["choices"][0]["message"]["content"]
        )
        return selected, turn


def get_policy():
    provider = os.getenv("AGENT_POLICY", "mock")
    if provider == "mock":
        return MockPolicy()
    if provider in {"openai", "anthropic", "deepseek"}:
        return HostedPolicy(provider)
    raise ValueError("Unknown inference provider")
