"""Trusted HTTP boundary for exact-token inference providers."""

from __future__ import annotations

from dataclasses import dataclass
import json
import secrets
from typing import Any
from urllib.parse import urljoin

import httpx

from packages.plane2_verification.tito_gateway import InferenceCapabilities, TitoContractError

MAX_PROVIDER_RESPONSE_BYTES = 1_048_576
MAX_TOKEN_COUNT = 131_072


@dataclass(frozen=True)
class ProviderIdentity:
    provider: str
    model: str
    tokenizer_revision: str
    sampling_checkpoint: str


class HttpTitoProxy:
    """Adapter for a provider implementing the ADR-017 exact-token HTTP contract."""

    def __init__(self, base_url: str, api_key: str | None = None, *, client: httpx.AsyncClient | None = None):
        self.base_url = base_url.rstrip("/") + "/"
        self.api_key = api_key
        self._client = client or httpx.AsyncClient(timeout=60.0)
        self._owns_client = client is None
        self.identity: ProviderIdentity | None = None
        self.capabilities = InferenceCapabilities()

    async def close(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def negotiate(self) -> dict[str, Any]:
        payload = await self._request_json(
            "GET", urljoin(self.base_url, "v1/capabilities"), headers=self._headers()
        )
        required_text = ("provider", "model", "tokenizer_revision", "sampling_checkpoint")
        if not isinstance(payload, dict) or any(not isinstance(payload.get(k), str) or not payload[k] for k in required_text):
            raise TitoContractError("Provider capability response is missing identity metadata")
        self.identity = ProviderIdentity(**{k: payload[k] for k in required_text})
        self.capabilities = InferenceCapabilities(
            exact_prompt_token_ids=payload.get("exact_prompt_token_ids") is True,
            exact_sampled_token_ids=payload.get("exact_sampled_token_ids") is True,
            aligned_sampling_logprobs=payload.get("aligned_sampling_logprobs") is True,
            request_id=payload.get("request_id") is True,
            idempotent_request_retries=payload.get("idempotent_request_retries") is True,
            tokenizer_revision=self.identity.tokenizer_revision,
        )
        return {**self.identity.__dict__, **self.capabilities.as_dict()}

    def _headers(self, request_id: str | None = None) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        if request_id:
            headers["X-Request-ID"] = request_id
            headers["Idempotency-Key"] = request_id
        return headers

    async def _request_json(self, method: str, url: str, **kwargs) -> dict[str, Any]:
        """Read a bounded JSON response, avoiding untrusted provider body allocation."""
        async with self._client.stream(method, url, **kwargs) as response:
            response.raise_for_status()
            body = bytearray()
            async for chunk in response.aiter_bytes():
                if len(body) + len(chunk) > MAX_PROVIDER_RESPONSE_BYTES:
                    raise TitoContractError("Provider response exceeds the size limit")
                body.extend(chunk)
        try:
            payload = json.loads(body)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise TitoContractError("Provider response must be valid JSON") from exc
        if not isinstance(payload, dict):
            raise TitoContractError("Provider response must be a JSON object")
        return payload

    async def complete(self, *, prompt_token_ids: list[int], sampling_params: dict[str, Any] | None = None,
                       run_id: str, turn_index: int, policy_version: int,
                       request_id: str | None = None, tenant_id: str = "demo") -> dict[str, Any]:
        if self.identity is None:
            raise RuntimeError("Inference provider has not completed capability negotiation")
        if not self.capabilities.tito_ready:
            raise TitoContractError("Provider has not passed the exact-token TITO capability gates")
        if (
            not isinstance(prompt_token_ids, list)
            or not prompt_token_ids
            or len(prompt_token_ids) > MAX_TOKEN_COUNT
            or any(type(t) is not int or t < 0 for t in prompt_token_ids)
        ):
            raise TitoContractError(
                "prompt_token_ids must be a bounded non-empty list of non-negative integers"
            )
        request_id = request_id or ("tito_" + secrets.token_hex(16))
        if not isinstance(request_id, str) or not request_id.startswith("tito_"):
            raise TitoContractError("request_id must use the trusted proxy request-ID format")
        body = {"tenant_id": tenant_id, "model": self.identity.model, "prompt_token_ids": prompt_token_ids,
                "sampling_params": sampling_params or {}, "request_id": request_id}
        url = urljoin(self.base_url, "v1/completions")
        try:
            payload = await self._request_json(
                "POST", url, json=body, headers=self._headers(request_id)
            )
        except (httpx.TimeoutException, httpx.NetworkError):
            if not self.capabilities.idempotent_request_retries:
                raise
            payload = await self._request_json(
                "POST", url, json=body, headers=self._headers(request_id)
            )
        # Bind identity and request metadata to the proxy's own negotiated contract.
        if payload.get("id", payload.get("request_id")) != request_id:
            raise TitoContractError("Provider response request ID does not match the submitted request")
        if payload.get("tokenizer_revision") != self.identity.tokenizer_revision:
            raise TitoContractError("Provider response tokenizer revision does not match negotiation")
        if payload.get("model") != self.identity.model:
            raise TitoContractError("Provider response model does not match negotiation")
        if payload.get("prompt_token_ids") != prompt_token_ids:
            raise TitoContractError("Provider response prompt token IDs do not match the submitted prompt")
        usage = payload.get("usage")
        choices = payload.get("choices")
        if not isinstance(usage, dict) or not isinstance(choices, list) or len(choices) != 1:
            raise TitoContractError("Provider response must contain usage and exactly one completion choice")
        choice = choices[0]
        if not isinstance(choice, dict) or not isinstance(choice.get("finish_reason"), str) or not choice["finish_reason"]:
            raise TitoContractError("Provider completion choice is missing its finish reason")
        prompt_count = usage.get("prompt_tokens")
        completion_count = usage.get("completion_tokens")
        if (
            type(prompt_count) is not int
            or prompt_count != len(prompt_token_ids)
            or type(completion_count) is not int
            or completion_count < 1
        ):
            raise TitoContractError("Provider usage token counts are invalid or do not match the exact prompt")
        output_ids = payload.get("output_token_ids")
        if output_ids is None:
            output_ids = choice.get("output_token_ids", choice.get("token_ids"))
        if (
            not isinstance(output_ids, list)
            or len(output_ids) > MAX_TOKEN_COUNT
            or completion_count != len(output_ids)
        ):
            raise TitoContractError("Provider completion usage does not match the exact output token IDs")
        from apps.api.tito_gateway import get_gateway
        return get_gateway().ingest_upstream_response(
            run_id, payload, turn_index=turn_index, policy_version=policy_version, trusted_provider=True
        )
