# ADR-009: Real TITO Inference Gateway & Contextual Post-Training Bridge

- **Status:** Proposed (Parallel Track 2)
- **Date:** 2026-12-02
- **Disjoint Owned Paths:**
  - `packages/plane2_verification/tito_gateway.py`
  - `packages/plane3_flywheel/contextual_learner.py`
  - `apps/api/tito_gateway.py`
  - `apps/web/src/TitoGateway.tsx`
  - `specs/acceptance/test_goal2_tito_gateway.py`

## Decision
Close the gap between offline mock simulation and real contextual agent post-training:
1. **Strict TITO Capture Gateway (`tito_gateway.py`):** Expose an OpenAI/vLLM/SGLang-compatible proxy capturing exact `prompt_token_ids`, `output_token_ids`, `sampling_logprobs`, `policy_version`, and immutable `lineage` (`provider`, `base_checkpoint`, `tokenizer_revision`, `sampling_checkpoint`). Reject text-only upstream responses that omit exact TITO arrays.
2. **Token-Exact KV-Cache Hit Measurement:** Compute true `kv_cache_hit_ratio` directly from longest-common token-ID prefix overlap across consecutive turns in a run.
3. **Contextual Offline/Live Learner (`contextual_learner.py`):** Upgrade the context-free offline byte learner to a deterministic **contextual feature-conditioned policy learner** (conditioned on case/turn token features) so offline `CheckpointComparison` demonstrates genuine held-out NLL and routing MCC uplift over a constant baseline, while keeping the live Tinker/SkyRL LoRA adapter plug-compatible.
