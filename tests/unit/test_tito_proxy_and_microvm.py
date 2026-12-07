"""Unit tests for ADR-257: vLLM/SGLang HTTPS TITO proxy adapter and hardened MicroVM sandbox runner."""

from __future__ import annotations

import pytest

from packages.core.schemas import CaptureLineage, TITOTurn
from packages.plane1_execution.microvm_sandbox import (
    MicroVMSpec,
    SandboxPolicyError,
    build_docker_isolation_command,
    evaluate_redteam_policy_matrix,
)
from packages.plane2_verification.vllm_tito_proxy import (
    VllmTitoConfig,
    VllmTitoProxyError,
    parse_vllm_tito_response,
)


# ---------------------------------------------------------------------------
# Part 1: VllmTitoConfig & parse_vllm_tito_response
# ---------------------------------------------------------------------------


def _vllm_config(**overrides) -> VllmTitoConfig:
    defaults = {
        "endpoint_url": "https://vllm.internal.example/v1/completions",
        "model_id": "Qwen/Qwen2.5-7B-Instruct",
        "tokenizer_revision": "qwen2.5-tok-sha256-abc123",
        "provider": "vllm",
        "timeout_seconds": 30.0,
    }
    defaults.update(overrides)
    return VllmTitoConfig(**defaults)


@pytest.mark.parametrize(
    "bad_url",
    [
        "http://vllm.internal.example/v1/completions",
        "http://localhost:8000/v1/completions",
        "ftp://vllm.internal.example/v1/completions",
        "https://",
        "",
        "   ",
        "https://vllm.internal.example/v1/completions --insecure",
    ],
)
def test_vllm_config_rejects_non_https_or_malformed_url(bad_url: str) -> None:
    with pytest.raises(VllmTitoProxyError):
        _vllm_config(endpoint_url=bad_url)


def test_vllm_config_rejects_invalid_provider_and_timeout() -> None:
    with pytest.raises(VllmTitoProxyError):
        _vllm_config(provider="untrusted_local")
    with pytest.raises(VllmTitoProxyError):
        _vllm_config(timeout_seconds=0.0)
    with pytest.raises(VllmTitoProxyError):
        _vllm_config(timeout_seconds=float("nan"))
    with pytest.raises(VllmTitoProxyError):
        _vllm_config(model_id="   ")
    with pytest.raises(VllmTitoProxyError):
        _vllm_config(tokenizer_revision="")


def test_parse_vllm_completion_response_and_kv_cache_prefix_continuity() -> None:
    cfg = _vllm_config()
    turn1_payload = {
        "id": "cmpl-001",
        "prompt_token_ids": [10, 20, 30, 40],
        "choices": [
            {
                "text": "hello world",
                "token_ids": [50, 60],
                "logprobs": {"token_logprobs": [-0.15, -0.25]},
            }
        ],
    }

    res1 = parse_vllm_tito_response(turn1_payload, config=cfg, policy_version=3)
    assert isinstance(res1["tito_turn"], TITOTurn)
    assert res1["tito_turn"].prompt_token_ids == [10, 20, 30, 40]
    assert res1["tito_turn"].output_token_ids == [50, 60]
    assert res1["tito_turn"].sampling_logprobs == [-0.15, -0.25]
    assert res1["tito_turn"].action_loss_mask == [1, 1]
    assert res1["tito_turn"].policy_version == 3
    assert res1["tito_turn"].extends_prev_turn is False
    assert res1["extends_prev_turn"] is False
    assert res1["kv_cache_hit_ratio"] == 0.0
    assert res1["live_provider_qualified"] is False
    assert res1["evidence_class"] == "repository_local_only"
    assert res1["next_turn_prefix_tokens"] == [10, 20, 30, 40, 50, 60]

    # Turn 2 extends Turn 1's exact token prefix [10, 20, 30, 40, 50, 60] + 2 new tokens
    turn2_payload = {
        "id": "cmpl-002",
        "prompt_token_ids": [10, 20, 30, 40, 50, 60, 70, 80],
        "choices": [
            {
                "text": "done",
                "token_ids": [90],
                "logprobs": {"token_logprobs": [-0.05]},
            }
        ],
    }
    res2 = parse_vllm_tito_response(
        turn2_payload,
        config=cfg,
        prev_turn_tokens=res1["next_turn_prefix_tokens"],
        policy_version=3,
    )
    assert res2["extends_prev_turn"] is True
    assert res2["tito_turn"].extends_prev_turn is True
    assert res2["matched_prefix_tokens"] == 6
    assert res2["kv_cache_hit_ratio"] == pytest.approx(6 / 8)
    assert res2["live_provider_qualified"] is False

    # Turn 3 mutates an earlier prefix token -> cache break (extends_prev_turn=False)
    turn3_payload = {
        "id": "cmpl-003",
        "prompt_token_ids": [10, 20, 999, 40, 50, 60],
        "choices": [
            {
                "text": "drift",
                "token_ids": [91],
                "logprobs": {"token_logprobs": [-0.4]},
            }
        ],
    }
    res3 = parse_vllm_tito_response(
        turn3_payload,
        config=cfg,
        prev_turn_tokens=res1["next_turn_prefix_tokens"],
        policy_version=3,
    )
    assert res3["extends_prev_turn"] is False
    assert res3["matched_prefix_tokens"] == 2
    assert res3["kv_cache_hit_ratio"] == pytest.approx(2 / 6)


def test_parse_sglang_and_chat_completion_formats_and_schema_lineage() -> None:
    sglang_cfg = _vllm_config(
        endpoint_url="https://sglang.internal.example/generate",
        provider="sglang",
    )
    sglang_payload = {
        "text": "ok",
        "meta_info": {
            "prompt_token_ids": [1, 2, 3],
            "output_token_logprobs": [[-0.2, 4], [-0.3, 5]],
        },
    }
    sglang_res = parse_vllm_tito_response(sglang_payload, config=sglang_cfg, policy_version=1)
    assert sglang_res["tito_turn"].prompt_token_ids == [1, 2, 3]
    assert sglang_res["tito_turn"].output_token_ids == [4, 5]
    assert sglang_res["tito_turn"].sampling_logprobs == [-0.2, -0.3]
    assert sglang_res["tito_turn"].lineage is None
    assert sglang_res["lineage"]["provider"] == "sglang"
    assert sglang_res["live_provider_qualified"] is False

    tinker_cfg = _vllm_config(
        endpoint_url="https://tinker.internal.example/v1/chat/completions",
        provider="tinker",
    )
    chat_payload = {
        "prompt_token_ids": [7, 8],
        "choices": [
            {
                "message": {"role": "assistant", "content": "hi"},
                "token_ids": [9, 10],
                "logprobs": {
                    "content": [
                        {"token": "h", "logprob": -0.1},
                        {"token": "i", "logprob": -0.2},
                    ]
                },
            }
        ],
    }
    chat_res = parse_vllm_tito_response(chat_payload, config=tinker_cfg, policy_version=2)
    assert isinstance(chat_res["tito_turn"].lineage, CaptureLineage)
    assert chat_res["tito_turn"].lineage.provider == "tinker"
    assert chat_res["live_provider_qualified"] is False


def test_parse_vllm_tito_fails_closed_on_missing_tokens_logprobs_or_mismatch() -> None:
    cfg = _vllm_config()

    # String-only completion (zero string-only RL logging!)
    with pytest.raises(VllmTitoProxyError):
        parse_vllm_tito_response(
            {"choices": [{"text": "only text, no tokens"}]},
            config=cfg,
        )

    # Missing sampling_logprobs
    with pytest.raises(VllmTitoProxyError):
        parse_vllm_tito_response(
            {
                "prompt_token_ids": [1, 2],
                "choices": [{"token_ids": [3, 4], "logprobs": None}],
            },
            config=cfg,
        )

    # Length mismatch between output_token_ids and sampling_logprobs
    with pytest.raises(VllmTitoProxyError):
        parse_vllm_tito_response(
            {
                "prompt_token_ids": [1, 2],
                "choices": [
                    {
                        "token_ids": [3, 4],
                        "logprobs": {"token_logprobs": [-0.1]},
                    }
                ],
            },
            config=cfg,
        )

    # Positive logprob (> 0.0) fails closed
    with pytest.raises(VllmTitoProxyError):
        parse_vllm_tito_response(
            {
                "prompt_token_ids": [1, 2],
                "choices": [
                    {
                        "token_ids": [3],
                        "logprobs": {"token_logprobs": [0.25]},
                    }
                ],
            },
            config=cfg,
        )

    # Boolean passed as token ID fails closed
    with pytest.raises(VllmTitoProxyError):
        parse_vllm_tito_response(
            {
                "prompt_token_ids": [True, 2],
                "choices": [
                    {
                        "token_ids": [3],
                        "logprobs": {"token_logprobs": [-0.1]},
                    }
                ],
            },
            config=cfg,
        )


# ---------------------------------------------------------------------------
# Part 2: MicroVMSpec, build_docker_isolation_command & red-team audit
# ---------------------------------------------------------------------------


def test_hardened_docker_isolation_command_generation() -> None:
    spec = MicroVMSpec(image="ghcr.io/agent-os/sandbox:python3.12-slim")
    cmd = build_docker_isolation_command(
        spec,
        workspace_dir="/tmp/sandbox-work-123",
        entrypoint_cmd=["python3", "-I", "-S", "/workspace/check.py"],
    )

    assert cmd[:3] == ["docker", "run", "--rm"]
    assert "--network=none" in cmd
    assert "--read-only" in cmd
    assert "--cap-drop=ALL" in cmd
    assert "--security-opt=no-new-privileges" in cmd
    assert "--pids-limit=64" in cmd
    assert "--memory=256m" in cmd
    assert "--cpus=1.0" in cmd
    assert "--user=10001:10001" in cmd
    assert "--tmpfs" in cmd
    assert "/tmp:rw,noexec,nosuid,size=64m" in cmd
    assert "-v" in cmd
    assert "/tmp/sandbox-work-123:/workspace:ro" in cmd
    assert cmd[-5:] == [
        "ghcr.io/agent-os/sandbox:python3.12-slim",
        "python3",
        "-I",
        "-S",
        "/workspace/check.py",
    ]
    # Zero host environment passthrough flags
    assert not any(
        arg in {"-e", "--env", "--env-file"} or arg.startswith(("-e=", "--env=", "--env-file="))
        for arg in cmd
    )


@pytest.mark.parametrize(
    "bad_kwargs",
    [
        {"network_mode": "bridge"},
        {"network_mode": "host"},
        {"user": "0:0"},
        {"user": "root"},
        {"user": "root:10001"},
        {"user": "10001:0"},
        {"allow_env_passthrough": True},
        {"read_only_root": False},
        {"drop_all_caps": False},
        {"memory_mb": 4097},
        {"memory_mb": 0},
        {"pids_limit": 257},
        {"pids_limit": 0},
        {"cpus": 0.0},
        {"timeout_seconds": 0},
        {"image": "--privileged"},
    ],
)
def test_microvm_spec_rejects_insecure_configurations(bad_kwargs: dict) -> None:
    params = {"image": "ghcr.io/agent-os/sandbox:python3.12-slim"}
    params.update(bad_kwargs)
    with pytest.raises(SandboxPolicyError):
        MicroVMSpec(**params)


def test_build_docker_isolation_command_rejects_bad_workspace_or_entrypoint() -> None:
    spec = MicroVMSpec(image="ghcr.io/agent-os/sandbox:python3.12-slim")
    with pytest.raises(SandboxPolicyError):
        build_docker_isolation_command(
            spec, workspace_dir="/tmp/evil:rw", entrypoint_cmd=["python3"]
        )
    with pytest.raises(SandboxPolicyError):
        build_docker_isolation_command(
            spec, workspace_dir="/tmp/work", entrypoint_cmd=[]
        )


def test_redteam_policy_matrix_audits_all_six_vectors_and_pins_live_qualification_false() -> None:
    spec = MicroVMSpec(image="ghcr.io/agent-os/sandbox:python3.12-slim")
    report = evaluate_redteam_policy_matrix(spec)

    expected_vectors = {
        "egress_blocked",
        "non_root_user",
        "capabilities_dropped",
        "read_only_rootfs",
        "zero_secret_env",
        "bounded_resources",
    }
    assert set(report["vectors"].keys()) == expected_vectors
    assert report["total_vectors"] == 6
    assert report["passed_count"] == 6
    assert report["all_passed"] is True
    assert all(v["passed"] is True for v in report["vectors"].values())
    assert report["evidence_class"] == "repository_local_only"
    assert report["live_hostile_qualification"] is False
