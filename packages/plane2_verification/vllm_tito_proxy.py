"""Fail-closed HTTPS TITO capture proxy adapter for vLLM and SGLang completion responses."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any
from urllib.parse import urlparse

from packages.core.schemas import CaptureLineage, TITOTurn


class VllmTitoProxyError(ValueError):
    """Raised when vLLM/SGLang TITO configuration or response capture violates fail-closed rules."""


ALLOWED_PROXY_PROVIDERS = frozenset({"vllm", "sglang", "openai", "tinker"})
SCHEMA_LINEAGE_PROVIDERS = frozenset({"mock", "openai", "anthropic", "deepseek", "tinker"})


@dataclass(frozen=True)
class VllmTitoConfig:
    """Strict HTTPS-only configuration for a vLLM/SGLang TITO capture endpoint."""

    endpoint_url: str
    model_id: str
    tokenizer_revision: str
    provider: str = "vllm"
    timeout_seconds: float = 30.0

    def __post_init__(self) -> None:
        if not isinstance(self.endpoint_url, str) or not self.endpoint_url.strip():
            raise VllmTitoProxyError("endpoint_url must be a non-empty HTTPS URL")
        url = self.endpoint_url.strip()
        if any(ch.isspace() for ch in url):
            raise VllmTitoProxyError("endpoint_url must not contain whitespace")
        parsed = urlparse(url)
        if parsed.scheme != "https" or not parsed.netloc:
            raise VllmTitoProxyError(
                "endpoint_url must use https:// with a non-empty host (fail-closed HTTPS-only)"
            )
        object.__setattr__(self, "endpoint_url", url)

        if not isinstance(self.model_id, str) or not self.model_id.strip():
            raise VllmTitoProxyError("model_id must be a non-empty string")
        object.__setattr__(self, "model_id", self.model_id.strip())

        if not isinstance(self.tokenizer_revision, str) or not self.tokenizer_revision.strip():
            raise VllmTitoProxyError("tokenizer_revision must be a non-empty string")
        object.__setattr__(self, "tokenizer_revision", self.tokenizer_revision.strip())

        if not isinstance(self.provider, str) or self.provider.strip() not in ALLOWED_PROXY_PROVIDERS:
            raise VllmTitoProxyError(
                f"provider must be one of {sorted(ALLOWED_PROXY_PROVIDERS)}"
            )
        object.__setattr__(self, "provider", self.provider.strip())

        if (
            isinstance(self.timeout_seconds, bool)
            or not isinstance(self.timeout_seconds, (int, float))
            or not math.isfinite(float(self.timeout_seconds))
            or float(self.timeout_seconds) <= 0.0
            or float(self.timeout_seconds) > 300.0
        ):
            raise VllmTitoProxyError(
                "timeout_seconds must be a finite number in (0, 300]"
            )
        object.__setattr__(self, "timeout_seconds", float(self.timeout_seconds))


def _is_non_negative_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _validate_token_id_list(
    raw: Any, *, field_name: str, allow_empty: bool
) -> list[int]:
    if not isinstance(raw, list):
        raise VllmTitoProxyError(f"{field_name} must be a list of non-negative integers")
    if not allow_empty and len(raw) == 0:
        raise VllmTitoProxyError(f"{field_name} must be non-empty")
    if not all(_is_non_negative_int(tok) for tok in raw):
        raise VllmTitoProxyError(f"{field_name} must contain only non-negative integers")
    return list(raw)


def _validate_logprob_list(raw: Any) -> list[float]:
    if not isinstance(raw, list) or len(raw) == 0:
        raise VllmTitoProxyError(
            "sampling_logprobs must be a non-empty list of finite values <= 0.0"
        )
    result: list[float] = []
    for lp in raw:
        if isinstance(lp, bool) or not isinstance(lp, (int, float)):
            raise VllmTitoProxyError(
                "sampling_logprobs must contain only finite numeric values <= 0.0"
            )
        val = float(lp)
        if not math.isfinite(val) or val > 0.0:
            raise VllmTitoProxyError(
                "sampling_logprobs must contain only finite values <= 0.0"
            )
        result.append(val)
    return result


def _longest_common_prefix_len(left: list[int], right: list[int]) -> int:
    matched = 0
    for a, b in zip(left, right):
        if a != b:
            break
        matched += 1
    return matched


def _extract_primary_choice(response_json: dict[str, Any]) -> dict[str, Any] | None:
    choices = response_json.get("choices")
    if choices is None:
        return None
    if not isinstance(choices, list) or len(choices) == 0 or not isinstance(choices[0], dict):
        raise VllmTitoProxyError("choices must be a non-empty list of objects when present")
    return choices[0]


def _extract_prompt_token_ids(
    response_json: dict[str, Any], choice: dict[str, Any] | None
) -> list[int]:
    meta_info = response_json.get("meta_info")
    candidates = [
        response_json.get("prompt_token_ids"),
        choice.get("prompt_token_ids") if choice else None,
        meta_info.get("prompt_token_ids") if isinstance(meta_info, dict) else None,
    ]
    for candidate in candidates:
        if candidate is not None:
            return _validate_token_id_list(
                candidate, field_name="prompt_token_ids", allow_empty=True
            )
    raise VllmTitoProxyError(
        "missing prompt_token_ids: string-only completion logging is forbidden"
    )


def _extract_output_token_ids(
    response_json: dict[str, Any], choice: dict[str, Any] | None
) -> list[int]:
    meta_info = response_json.get("meta_info")
    candidates = [
        choice.get("token_ids") if choice else None,
        choice.get("output_token_ids") if choice else None,
        response_json.get("output_token_ids"),
        meta_info.get("output_token_ids") if isinstance(meta_info, dict) else None,
    ]
    for candidate in candidates:
        if candidate is not None:
            return _validate_token_id_list(
                candidate, field_name="output_token_ids", allow_empty=False
            )
    if isinstance(meta_info, dict) and isinstance(meta_info.get("output_token_logprobs"), list):
        entries = meta_info["output_token_logprobs"]
        if len(entries) > 0 and all(isinstance(e, (list, tuple)) and len(e) >= 2 for e in entries):
            extracted_ids = [e[1] for e in entries]
            return _validate_token_id_list(
                extracted_ids, field_name="output_token_ids", allow_empty=False
            )
    raise VllmTitoProxyError(
        "missing output_token_ids: string-only completion logging is forbidden"
    )


def _extract_sampling_logprobs(
    response_json: dict[str, Any], choice: dict[str, Any] | None
) -> list[float]:
    if choice is not None:
        if choice.get("sampling_logprobs") is not None:
            return _validate_logprob_list(choice["sampling_logprobs"])
        logprobs = choice.get("logprobs")
        if isinstance(logprobs, dict):
            if logprobs.get("token_logprobs") is not None:
                return _validate_logprob_list(logprobs["token_logprobs"])
            content = logprobs.get("content")
            if isinstance(content, list) and len(content) > 0:
                if not all(isinstance(item, dict) and "logprob" in item for item in content):
                    raise VllmTitoProxyError(
                        "chat logprobs.content entries must each contain a numeric 'logprob'"
                    )
                return _validate_logprob_list([item["logprob"] for item in content])

    if response_json.get("sampling_logprobs") is not None:
        return _validate_logprob_list(response_json["sampling_logprobs"])

    meta_info = response_json.get("meta_info")
    if isinstance(meta_info, dict) and isinstance(meta_info.get("output_token_logprobs"), list):
        entries = meta_info["output_token_logprobs"]
        if len(entries) > 0 and all(isinstance(e, (list, tuple)) and len(e) >= 1 for e in entries):
            return _validate_logprob_list([e[0] for e in entries])

    raise VllmTitoProxyError(
        "missing sampling_logprobs: exact per-token logprobs are required for TITO capture"
    )


def parse_vllm_tito_response(
    response_json: dict[str, Any],
    *,
    config: VllmTitoConfig,
    prev_turn_tokens: list[int] | None = None,
    policy_version: int = 0,
) -> dict[str, Any]:
    """Parse a vLLM/SGLang completion payload into a validated TITOTurn and KV-cache telemetry.

    Fails closed on missing token IDs, missing or invalid logprobs, length mismatches, or
    string-only completions. Always pins ``live_provider_qualified: False`` because repository
    parsing does not substitute for live owner qualification under M4.
    """
    if not isinstance(config, VllmTitoConfig):
        raise VllmTitoProxyError("config must be a VllmTitoConfig instance")
    if not isinstance(response_json, dict):
        raise VllmTitoProxyError("response_json must be a JSON object (dict)")
    if not _is_non_negative_int(policy_version):
        raise VllmTitoProxyError("policy_version must be a non-negative integer")

    validated_prev: list[int] | None = None
    if prev_turn_tokens is not None:
        validated_prev = _validate_token_id_list(
            prev_turn_tokens, field_name="prev_turn_tokens", allow_empty=True
        )

    choice = _extract_primary_choice(response_json)
    prompt_token_ids = _extract_prompt_token_ids(response_json, choice)
    output_token_ids = _extract_output_token_ids(response_json, choice)
    sampling_logprobs = _extract_sampling_logprobs(response_json, choice)

    if len(sampling_logprobs) != len(output_token_ids):
        raise VllmTitoProxyError(
            f"sampling_logprobs length ({len(sampling_logprobs)}) must match "
            f"output_token_ids length ({len(output_token_ids)})"
        )

    if validated_prev:
        matched_prefix_tokens = _longest_common_prefix_len(
            validated_prev, prompt_token_ids
        )
        extends_prev_turn = (
            len(prompt_token_ids) >= len(validated_prev)
            and matched_prefix_tokens == len(validated_prev)
        )
        kv_cache_hit_ratio = (
            matched_prefix_tokens / len(prompt_token_ids)
            if prompt_token_ids
            else 0.0
        )
    else:
        matched_prefix_tokens = 0
        extends_prev_turn = False
        kv_cache_hit_ratio = 0.0

    schema_lineage: CaptureLineage | None = None
    if config.provider in SCHEMA_LINEAGE_PROVIDERS:
        schema_lineage = CaptureLineage(
            provider=config.provider,  # type: ignore[arg-type]
            base_checkpoint=config.model_id,
            tokenizer_revision=config.tokenizer_revision,
            behavior_checkpoint=config.model_id,
        )

    tito_turn = TITOTurn(
        prompt_token_ids=prompt_token_ids,
        output_token_ids=output_token_ids,
        sampling_logprobs=sampling_logprobs,
        action_loss_mask=[1] * len(output_token_ids),
        extends_prev_turn=extends_prev_turn,
        policy_version=policy_version,
        lineage=schema_lineage,
    )

    return {
        "tito_turn": tito_turn,
        "tito_turn_dict": tito_turn.model_dump(),
        "provider": config.provider,
        "model_id": config.model_id,
        "tokenizer_revision": config.tokenizer_revision,
        "endpoint_url": config.endpoint_url,
        "policy_version": policy_version,
        "extends_prev_turn": extends_prev_turn,
        "kv_cache_hit_ratio": kv_cache_hit_ratio,
        "matched_prefix_tokens": matched_prefix_tokens,
        "next_turn_prefix_tokens": prompt_token_ids + output_token_ids,
        "lineage": {
            "provider": config.provider,
            "base_checkpoint": config.model_id,
            "tokenizer_revision": config.tokenizer_revision,
            "behavior_checkpoint": config.model_id,
        },
        "evidence_class": "repository_local_only",
        "live_provider_qualified": False,
    }
