"""Strict TITO (Tokens-In, Tokens-Out) inference gateway with token-exact KV-cache telemetry."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import math
from typing import Any


class TitoContractError(ValueError):
    """Raised when an upstream response or turn record violates the strict TITO contract."""


@dataclass(frozen=True)
class InferenceCapabilities:
    """Trusted adapter evidence describing whether a provider can produce TITO records."""

    exact_prompt_token_ids: bool = False
    exact_sampled_token_ids: bool = False
    aligned_sampling_logprobs: bool = False
    request_id: bool = False
    idempotent_request_retries: bool = False
    tokenizer_revision: str | None = None

    @property
    def tito_ready(self) -> bool:
        return all(
            (
                self.exact_prompt_token_ids,
                self.exact_sampled_token_ids,
                self.aligned_sampling_logprobs,
                self.request_id,
                self.idempotent_request_retries,
                bool(self.tokenizer_revision),
            )
        )

    def as_dict(self) -> dict[str, Any]:
        return {
            "exact_prompt_token_ids": self.exact_prompt_token_ids,
            "exact_sampled_token_ids": self.exact_sampled_token_ids,
            "aligned_sampling_logprobs": self.aligned_sampling_logprobs,
            "request_id": self.request_id,
            "idempotent_request_retries": self.idempotent_request_retries,
            "tokenizer_revision": self.tokenizer_revision,
            "tito_ready": self.tito_ready,
        }


def _is_non_negative_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _is_finite_logprob(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
        and float(value) <= 0.0
    )


def _longest_common_prefix_len(left: list[int], right: list[int]) -> int:
    matched = 0
    for a, b in zip(left, right):
        if a != b:
            break
        matched += 1
    return matched


class TitoGateway:
    """OpenAI/vLLM/SGLang-compatible TITO capture gateway with token-exact KV-cache measurement."""

    def __init__(
        self,
        provider: str,
        base_checkpoint: str,
        tokenizer_revision: str,
        sampling_checkpoint: str | None = None,
        capabilities: InferenceCapabilities | None = None,
    ) -> None:
        if not provider or not isinstance(provider, str):
            raise TitoContractError("provider must be a non-empty string")
        if not base_checkpoint or not isinstance(base_checkpoint, str):
            raise TitoContractError("base_checkpoint must be a non-empty string")
        if not tokenizer_revision or not isinstance(tokenizer_revision, str):
            raise TitoContractError("tokenizer_revision must be a non-empty string")

        self.provider = provider.strip()
        self.base_checkpoint = base_checkpoint.strip()
        self.tokenizer_revision = tokenizer_revision.strip()
        self.sampling_checkpoint = (sampling_checkpoint or base_checkpoint).strip()
        self.capabilities = capabilities or InferenceCapabilities()
        self._runs: dict[str, list[dict[str, Any]]] = {}

    def capability_report(self) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "base_checkpoint": self.base_checkpoint,
            "tokenizer_revision": self.tokenizer_revision,
            **self.capabilities.as_dict(),
        }

    def _build_lineage(self, sampling_checkpoint: str | None = None) -> dict[str, str]:
        checkpoint = (sampling_checkpoint or self.sampling_checkpoint).strip()
        if not checkpoint:
            raise TitoContractError("sampling_checkpoint must be a non-empty string")
        return {
            "provider": self.provider,
            "base_checkpoint": self.base_checkpoint,
            "tokenizer_revision": self.tokenizer_revision,
            "sampling_checkpoint": checkpoint,
            "behavior_checkpoint": checkpoint,
        }

    def record_completion(
        self,
        *,
        run_id: str,
        turn_index: int,
        policy_version: int,
        prompt_token_ids: list[int],
        output_token_ids: list[int],
        sampling_logprobs: list[float],
        action_loss_mask: list[int] | None = None,
        sampling_checkpoint: str | None = None,
        request_id: str | None = None,
        finish_reason: str | None = None,
        usage: dict[str, Any] | None = None,
        capture_source: str = "caller_asserted",
        observed_tokenizer_revision: str | None = None,
    ) -> dict[str, Any]:
        """Validate and record an exact TITO completion turn with KV-cache prefix overlap."""
        if not isinstance(run_id, str) or not run_id.strip():
            raise TitoContractError("run_id must be a non-empty string")
        if not _is_non_negative_int(turn_index):
            raise TitoContractError("turn_index must be a non-negative integer")
        if not _is_non_negative_int(policy_version):
            raise TitoContractError("policy_version must be a non-negative integer")

        if not isinstance(prompt_token_ids, list) or not all(
            _is_non_negative_int(tok) for tok in prompt_token_ids
        ):
            raise TitoContractError("prompt_token_ids must be a list of non-negative integers")
        if (
            not isinstance(output_token_ids, list)
            or len(output_token_ids) == 0
            or not all(_is_non_negative_int(tok) for tok in output_token_ids)
        ):
            raise TitoContractError("output_token_ids must be a non-empty list of non-negative integers")
        if not isinstance(sampling_logprobs, list) or len(sampling_logprobs) != len(output_token_ids):
            raise TitoContractError(
                "sampling_logprobs must be a list with the same length as output_token_ids"
            )
        if not all(_is_finite_logprob(lp) for lp in sampling_logprobs):
            raise TitoContractError("sampling_logprobs must contain finite values <= 0.0")
        if request_id is not None and (not isinstance(request_id, str) or not request_id.strip()):
            raise TitoContractError("request_id must be a non-empty string when supplied")
        if finish_reason is not None and not isinstance(finish_reason, str):
            raise TitoContractError("finish_reason must be a string when supplied")
        if usage is not None and not isinstance(usage, dict):
            raise TitoContractError("usage must be an object when supplied")

        if action_loss_mask is None:
            mask = [1] * len(output_token_ids)
        else:
            if (
                not isinstance(action_loss_mask, list)
                or len(action_loss_mask) != len(output_token_ids)
                or not all(
                    isinstance(m, int) and not isinstance(m, bool) and m in (0, 1)
                    for m in action_loss_mask
                )
            ):
                raise TitoContractError(
                    "action_loss_mask must contain 0/1 flags matching output_token_ids length"
                )
            mask = list(action_loss_mask)

        lineage = self._build_lineage(sampling_checkpoint=sampling_checkpoint)
        provider_verified = capture_source == "trusted_provider_proxy"
        tito_eligible = bool(
            provider_verified
            and self.capabilities.tito_ready
            and request_id
            and finish_reason
            and observed_tokenizer_revision == self.capabilities.tokenizer_revision
            and self.capabilities.tokenizer_revision == self.tokenizer_revision
        )
        if tito_eligible:
            eligibility_reason = None
        elif not provider_verified:
            eligibility_reason = "capture did not come from a trusted provider adapter"
        elif not self.capabilities.tito_ready:
            eligibility_reason = "provider has not passed all exact-token capability gates"
        elif not request_id or not finish_reason:
            eligibility_reason = "provider response is missing request or finish metadata"
        else:
            eligibility_reason = "provider tokenizer revision does not match the verified adapter"
        journal = self._runs.setdefault(run_id, [])
        previous = journal[-1] if journal else None

        if previous is None:
            lcp_tokens = 0
            kv_cache_hit_ratio = 0.0
            extends_prev_turn = False
        else:
            prior_tokens = previous["prompt_token_ids"] + previous["output_token_ids"]
            lcp_tokens = _longest_common_prefix_len(prior_tokens, prompt_token_ids)
            kv_cache_hit_ratio = (lcp_tokens / len(prompt_token_ids)) if prompt_token_ids else 0.0
            extends_prev_turn = (
                previous["lineage"] == lineage
                and previous["policy_version"] == policy_version
                and len(prompt_token_ids) >= len(prior_tokens)
                and lcp_tokens == len(prior_tokens)
            )

        record: dict[str, Any] = {
            "run_id": run_id,
            "turn_index": turn_index,
            "policy_version": policy_version,
            "prompt_token_ids": list(prompt_token_ids),
            "output_token_ids": list(output_token_ids),
            "sampling_logprobs": [float(lp) for lp in sampling_logprobs],
            "action_loss_mask": mask,
            "request_id": request_id,
            "finish_reason": finish_reason,
            "usage": deepcopy(usage),
            "capture_source": capture_source,
            "tito_eligible": tito_eligible,
            "eligibility_reason": eligibility_reason,
            "extends_prev_turn": extends_prev_turn,
            "lcp_tokens": lcp_tokens,
            "kv_cache_hit_ratio": kv_cache_hit_ratio,
            "lineage": lineage,
        }
        journal.append(record)
        return deepcopy(record)

    def replace_run(self, run_id: str, turns: list[dict[str, Any]]) -> None:
        """Hydrate one run from tenant-filtered durable turn records."""
        self._runs[run_id] = deepcopy(turns)

    def ingest_upstream_response(
        self,
        run_id: str,
        payload: dict[str, Any],
        *,
        turn_index: int | None = None,
        policy_version: int | None = None,
        trusted_provider: bool = False,
    ) -> dict[str, Any]:
        """Ingest an OpenAI/vLLM/SGLang upstream response; strictly reject text-only payloads."""
        if not isinstance(payload, dict):
            raise TitoContractError("Upstream payload must be a JSON object")

        choice: dict[str, Any] = {}
        choices = payload.get("choices")
        if isinstance(choices, list) and choices:
            if not isinstance(choices[0], dict):
                raise TitoContractError("Upstream choices[0] must be an object")
            choice = choices[0]

        prompt_token_ids = payload.get("prompt_token_ids")
        if prompt_token_ids is None:
            prompt_token_ids = choice.get("prompt_token_ids")

        output_token_ids = payload.get("output_token_ids")
        if output_token_ids is None:
            output_token_ids = choice.get("output_token_ids")
        if output_token_ids is None:
            output_token_ids = choice.get("token_ids")

        sampling_logprobs = payload.get("sampling_logprobs")
        if sampling_logprobs is None:
            sampling_logprobs = choice.get("sampling_logprobs")

        logprobs_obj = choice.get("logprobs")
        if isinstance(logprobs_obj, dict):
            if sampling_logprobs is None and isinstance(logprobs_obj.get("token_logprobs"), list):
                sampling_logprobs = logprobs_obj["token_logprobs"]
            content_lp = logprobs_obj.get("content")
            if isinstance(content_lp, list) and content_lp:
                if output_token_ids is None and all(
                    isinstance(item, dict) and "token_id" in item for item in content_lp
                ):
                    output_token_ids = [item["token_id"] for item in content_lp]
                if sampling_logprobs is None and all(
                    isinstance(item, dict) and "logprob" in item for item in content_lp
                ):
                    sampling_logprobs = [item["logprob"] for item in content_lp]

        if prompt_token_ids is None or output_token_ids is None or sampling_logprobs is None:
            raise TitoContractError(
                "Text-only upstream response rejected: exact prompt_token_ids, "
                "output_token_ids, and sampling_logprobs arrays are required"
            )

        resolved_turn_index = (
            turn_index
            if turn_index is not None
            else payload.get("turn_index", len(self._runs.get(run_id, [])))
        )
        resolved_policy_version = (
            policy_version
            if policy_version is not None
            else payload.get("policy_version", 0)
        )
        action_loss_mask = payload.get("action_loss_mask", choice.get("action_loss_mask"))
        sampling_checkpoint = payload.get("sampling_checkpoint")
        request_id = payload.get("id", payload.get("request_id"))
        finish_reason = choice.get("finish_reason", payload.get("finish_reason"))
        usage = payload.get("usage")
        observed_tokenizer_revision = payload.get("tokenizer_revision")

        return self.record_completion(
            run_id=run_id,
            turn_index=resolved_turn_index,
            policy_version=resolved_policy_version,
            prompt_token_ids=prompt_token_ids,
            output_token_ids=output_token_ids,
            sampling_logprobs=sampling_logprobs,
            action_loss_mask=action_loss_mask,
            sampling_checkpoint=sampling_checkpoint,
            request_id=request_id,
            finish_reason=finish_reason,
            usage=usage,
            capture_source="trusted_provider_proxy" if trusted_provider else "caller_payload",
            observed_tokenizer_revision=observed_tokenizer_revision,
        )

    def get_run_telemetry(self, run_id: str) -> dict[str, Any]:
        """Return token-exact KV-cache hit ratio and sequence-extension telemetry for a run."""
        if run_id not in self._runs:
            raise KeyError(f"Unknown run_id: {run_id}")
        return self.get_run_telemetry_for_turns(run_id, self._runs[run_id])

    def get_run_telemetry_for_turns(
        self, run_id: str, stored_turns: list[dict[str, Any]]
    ) -> dict[str, Any]:
        """Summarize durable turn rows using this gateway's negotiated identity."""
        if not stored_turns:
            raise KeyError(f"Unknown TITO run: {run_id}")
        turns = deepcopy(stored_turns)
        followup = turns[1:]
        mean_hit = (
            sum(t["kv_cache_hit_ratio"] for t in followup) / len(followup)
            if followup
            else 0.0
        )
        all_extended = all(t["extends_prev_turn"] for t in followup) if followup else True
        return {
            "run_id": run_id,
            "turn_count": len(turns),
            "mean_kv_cache_hit_ratio": mean_hit,
            "latest_kv_cache_hit_ratio": turns[-1]["kv_cache_hit_ratio"] if turns else 0.0,
            "all_extensions_valid": all_extended,
            "lineage": deepcopy(turns[-1]["lineage"]) if turns else self._build_lineage(),
            "capabilities": self.capability_report(),
            "turns": turns,
        }

    def list_runs(self) -> list[dict[str, Any]]:
        """List summary telemetry for all runs captured by this gateway."""
        return [self.get_run_telemetry(run_id) for run_id in self._runs]
