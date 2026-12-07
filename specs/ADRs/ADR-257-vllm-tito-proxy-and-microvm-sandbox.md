# ADR-257: vLLM/SGLang HTTPS TITO Capture Proxy Adapter & Hardened MicroVM/Container Sandbox Runner

- Status: Accepted
- Date: 2026-12-07

## Context

Agent-OS Platform enforces two fail-closed boundaries before live inference capture or
untrusted code execution can be trusted in production or RL flywheels:

1. **Token-Exact TITO Capture (Plane 2):** Hosted inference endpoints must use HTTPS
   (`packages/core/policy.py`) and capture exact `prompt_token_ids`, `output_token_ids`,
   and aligned `sampling_logprobs` validated against `TITOTurn` (`packages/core/schemas.py`).
   String-only completion logging is forbidden because re-tokenizing text drifts from the
   sampler's exact token distribution and breaks importance-weighted RL and KV-cache
   prefix accounting.
2. **Hardened Untrusted Execution (Plane 1):** Running untrusted or agent-generated
   code requires deterministic isolation invariants (no network egress, non-root UID/GID,
   dropped Linux capabilities, read-only root filesystem, zero host secret environment
   passthrough, and bounded memory/CPU/PIDs/timeout limits).

This ADR introduces standalone, repository-local, fail-closed adapters for both boundaries
without modifying core schemas, hosted route gates, or live qualification state.

## Decision

### 1. vLLM/SGLang HTTPS TITO Capture Proxy Adapter (`packages/plane2_verification/vllm_tito_proxy.py`)

- **`VllmTitoConfig` (frozen dataclass):**
  - Fields: `endpoint_url`, `model_id`, `tokenizer_revision`, `provider="vllm"`,
    `timeout_seconds=30.0`.
  - Enforces **HTTPS-only** (`scheme == "https"` with non-empty host, no whitespace)
    fail-closed, plus non-empty `model_id` and `tokenizer_revision`, allowed provider
    vocabulary (`vllm`, `sglang`, `openai`, `tinker`), and bounded finite timeout `(0, 300]`.
- **`parse_vllm_tito_response(response_json, *, config, prev_turn_tokens=None, policy_version=0) -> dict`:**
  - Extracts `prompt_token_ids`, `output_token_ids`, and `sampling_logprobs` from
    vLLM `/v1/completions`, vLLM `/v1/chat/completions`, and SGLang `/generate` response
    structures.
  - Fails closed (`VllmTitoProxyError`) if token IDs or logprobs are missing, empty,
    non-finite, positive (`> 0.0`), or mismatched in length — prohibiting string-only RL
    logging.
  - Validates the extracted turn through `packages.core.schemas.TITOTurn` (`strict=True`).
    Because `CaptureLineage.provider` is pinned to `Literal["mock", "openai", "anthropic", "deepseek", "tinker"]`
    and not altered by this ADR, `TITOTurn.lineage` is populated when `config.provider` is
    in that literal set and left `None` for `"vllm"`/`"sglang"`, while the returned
    envelope always records the exact provider `lineage` metadata.
  - Computes exact prefix continuity (`extends_prev_turn: bool`) and token-exact
    `kv_cache_hit_ratio: float` against `prev_turn_tokens`.
  - Explicitly pins `"evidence_class": "repository_local_only"` and
    `"live_provider_qualified": False` (requires live owner qualification per M4).

### 2. Hardened MicroVM/Container Sandbox Runner (`packages/plane1_execution/microvm_sandbox.py`)

- **`MicroVMSpec` (frozen dataclass):**
  - Fields: `image`, `memory_mb=256`, `cpus=1.0`, `pids_limit=64`, `timeout_seconds=10`,
    `user="10001:10001"`, `network_mode="none"`, `read_only_root=True`,
    `drop_all_caps=True`, `allow_env_passthrough=False`.
  - Enforces fail-closed invariants (`SandboxPolicyError`): rejects `network_mode != "none"`,
    root/UID-0/GID-0 users (`0:0`, `root`, etc.), `allow_env_passthrough=True`,
    `read_only_root=False`, `drop_all_caps=False`, `memory_mb > 4096`, `pids_limit > 256`,
    invalid `cpus`/`timeout_seconds`, and flag-injecting image strings.
- **`build_docker_isolation_command(spec, *, workspace_dir, entrypoint_cmd) -> list[str]`:**
  - Emits the hardened `docker run --rm` CLI array with `--network=none`, `--read-only`,
    `--cap-drop=ALL`, `--security-opt=no-new-privileges`, `--pids-limit`, `--memory`,
    `--cpus`, `--user=10001:10001`, `--tmpfs /tmp:rw,noexec,nosuid,size=64m`, read-only
    workspace bind mount, and zero `-e`/`--env`/`--env-file` host environment flags.
- **`evaluate_redteam_policy_matrix(spec) -> dict`:**
  - Statically audits all 6 hostile-code threat vectors (`egress_blocked`, `non_root_user`,
    `capabilities_dropped`, `read_only_rootfs`, `zero_secret_env`, `bounded_resources`).
  - Explicitly pins `"evidence_class": "repository_local_only"` and
    `"live_hostile_qualification": False`.

## Non-Goals and Scope Boundaries

- Repository-side parsing and static policy verification **do NOT** establish live
  provider qualification (`live_provider_qualified: False`) or live hostile-code red-team
  qualification (`live_hostile_qualification: False`).
- This ADR does **NOT** modify `packages/core/schemas.py`, `packages/core/policy.py`,
  existing hosted `503` gates, or M4 qualification artifacts.

## Consequences

Plane 2 can deterministically parse and validate vLLM/SGLang TITO payloads with exact
KV-cache prefix telemetry, and Plane 1 can deterministically generate and statically audit
hardened container/MicroVM execution commands. Unit tests in
`tests/unit/test_tito_proxy_and_microvm.py` verify all fail-closed invariants and
qualification boundaries.
