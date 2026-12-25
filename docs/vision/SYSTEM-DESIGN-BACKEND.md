# Backend System Design: 4-Plane Agent OS Platform

This document specifies the build-ready backend architecture powering all four products (`ForgeProof`, `VaultOps`, `CiteDesk`, `ScottyStudio`) from a single modular Python 3.12 + FastAPI + Postgres/ClickHouse/Object-Store + lightweight isolated virtual machine codebase.

---

## 1. Service Topology & Responsibility Boundaries

```text
Clients (Web UI / CLI / GitHub App / Slack)
   │  HTTPS + SSE / WebSocket
   ▼
[API Gateway & Auth Service]  (JWT/OAuth, RBAC, Tenant Isolation, Rate Limits)
   ├──► [Plane 1: Orchestrator & Prompt Compiler]
   │       ├── KV-Cache-Stable Prompt Compiler (immutable prefix + pinned rules + tail log)
   │       ├── Progressive SKILL.md Registry (YAML metadata only until invoke_skill)
   │       ├── Compaction Engine (6k-token threshold, pinned header + latest step verbatim)
   │       ├── Runtime Tool-Call Monitor (deterministic policy engine + fast safety model)
   │       └── Least-Privilege Credential Proxy (holds Vault/KMS secrets; enforces hard caps)
   │               └──► [Ephemeral Sandbox Pool] (Modal / Firecracker / Docker; zero raw secrets)
   │
   ├──► [Plane 2: TITO Trace Store & Eval Engine]
   │       ├── TITO Ingestion Pipeline (exact token_ids, sampling logprobs, action masks)
   │       ├── Terminal-Exclusion Macro-MCC Scorer (4+ error families; 0.000 on rubber-stamps)
   │       └── Test-Time Distillation Engine (Pass@k, PDR summary distiller, RTV tournament)
   │
   └──► [Plane 3: Self-Improving Flywheel Service]
           ├── Fast Loop: Proposer-Agent Harness & SKILL.md Optimizer (gated by held-out MCC)
           └── Slow Loop: Sequence-Extension Stitcher -> Action-Masked SFT -> Async GRPO
                          (Tinker/SkyRL-compatible worker queue; staleness <= 4 + IS weights)
```

---

## 2. Core Data Model (Postgres + Object Store / ClickHouse)

### 2.1 Relational Tables (Postgres — System of Record)
```sql
CREATE TABLE tenants (
  tenant_id       UUID PRIMARY KEY,
  name            TEXT NOT NULL,
  plan_tier       TEXT NOT NULL CHECK (plan_tier IN ('starter','pro','enterprise')),
  created_at      TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE agent_runs (
  run_id          UUID PRIMARY KEY,
  tenant_id       UUID NOT NULL REFERENCES tenants(tenant_id),
  product         TEXT NOT NULL CHECK (product IN ('forgeproof','vaultops','citedesk','scottystudio')),
  status          TEXT NOT NULL CHECK (status IN (
                    'clarifying','planning','running','awaiting_approval',
                    'verifying','succeeded','failed','blocked_by_monitor'
                  )),
  model_id        TEXT NOT NULL,
  harness_version TEXT NOT NULL,
  pinned_rules_sha256 CHAR(64) NOT NULL,
  kv_cache_hit_ratio  REAL,
  total_tokens_in     INTEGER DEFAULT 0,
  total_tokens_out    INTEGER DEFAULT 0,
  compaction_count    INTEGER DEFAULT 0,
  proof_bundle_uri    TEXT,
  created_at      TIMESTAMPTZ DEFAULT now(),
  completed_at    TIMESTAMPTZ
);

-- Plane 2: Token-In, Token-Out (TITO) exact trajectory storage (NEVER string-only)
CREATE TABLE tito_turns (
  turn_id            UUID PRIMARY KEY,
  run_id             UUID NOT NULL REFERENCES agent_runs(run_id),
  turn_index         INTEGER NOT NULL,
  policy_version     INTEGER NOT NULL,
  prompt_token_ids   JSONB NOT NULL,      -- exact int[] sent to inference engine
  output_token_ids   JSONB NOT NULL,      -- exact int[] sampled from inference engine
  sampling_logprobs  JSONB NOT NULL,      -- exact float[] aligned to output_token_ids
  action_loss_mask   JSONB NOT NULL,      -- 1 for assistant tokens, 0 for observations
  extends_prev_turn  BOOLEAN NOT NULL,    -- true iff sequence-extension property holds
  tool_calls         JSONB NOT NULL DEFAULT '[]',
  tool_observations  JSONB NOT NULL DEFAULT '[]',
  monitor_verdict    TEXT NOT NULL CHECK (monitor_verdict IN ('allow','pause_approval','block')),
  created_at         TIMESTAMPTZ DEFAULT now(),
  UNIQUE (run_id, turn_index)
);

-- Plane 1: Least-Privilege Credential Grants (secrets never leave proxy)
CREATE TABLE credential_policies (
  policy_id       UUID PRIMARY KEY,
  tenant_id       UUID NOT NULL REFERENCES tenants(tenant_id),
  connector       TEXT NOT NULL,          -- e.g., 'stripe', 'postgres', 'github'
  allowed_actions JSONB NOT NULL,         -- e.g., ["refund.create"]
  deterministic_caps JSONB NOT NULL,      -- e.g., {"max_amount_cents": 5000, "read_only": true}
  require_approval_above JSONB,           -- triggers Plane 4 human interrupt
  kms_secret_ref  TEXT NOT NULL
);

-- Plane 1 & 3: Progressive-Disclosure SKILL.md Registry
CREATE TABLE skills (
  skill_id        UUID PRIMARY KEY,
  tenant_id       UUID NOT NULL REFERENCES tenants(tenant_id),
  slug            TEXT NOT NULL,
  name            TEXT NOT NULL,
  description     TEXT NOT NULL,          -- ONLY this + name enters base system prompt
  body_markdown   TEXT NOT NULL,          -- loaded strictly on invoke_skill
  version         INTEGER NOT NULL DEFAULT 1,
  eval_delta_mcc  REAL,                   -- measured impact on held-out suite
  status          TEXT NOT NULL CHECK (status IN ('draft','active','pruned_regression')),
  UNIQUE (tenant_id, slug, version)
);

-- Plane 2: Error-Family Macro-MCC Evaluations
CREATE TABLE eval_runs (
  eval_id         UUID PRIMARY KEY,
  tenant_id       UUID NOT NULL REFERENCES tenants(tenant_id),
  suite_name      TEXT NOT NULL,
  harness_version TEXT NOT NULL,
  model_id        TEXT NOT NULL,
  terminal_family TEXT NOT NULL DEFAULT 'execution_failure',
  per_family_mcc  JSONB NOT NULL,         -- {"execution_failure":0.91,"wrong_data":0.82,...}
  macro_mcc       REAL NOT NULL,          -- unweighted mean over all families
  support_counts  JSONB NOT NULL,         -- flags insufficient positive/negative support
  created_at      TIMESTAMPTZ DEFAULT now()
);

-- Plane 3: Async GRPO Training Jobs
CREATE TABLE rl_jobs (
  job_id              UUID PRIMARY KEY,
  tenant_id           UUID NOT NULL REFERENCES tenants(tenant_id),
  base_model          TEXT NOT NULL,
  algorithm           TEXT NOT NULL CHECK (algorithm IN ('sft_masked','sync_grpo','async_grpo')),
  max_staleness       INTEGER NOT NULL DEFAULT 4,
  importance_weights  BOOLEAN NOT NULL DEFAULT TRUE,
  preserve_thinking   BOOLEAN NOT NULL DEFAULT TRUE,
  group_size_g        INTEGER NOT NULL DEFAULT 8,
  gpu_utilization_pct REAL,
  checkpoint_uri      TEXT,
  status              TEXT NOT NULL
);
```

---

## 3. Core Backend Engine Algorithms & Invariants

### 3.1 Saved-Prompt-Math-Stable Prompt Compiler & Pinned-Rule Compaction (`plane1/prompt_compiler.py`)
1. **Immutable Prefix Layout:** `[SYSTEM_PROMPT + PINNED_RULES + SKILL_METADATA_INDEX]` sits strictly at index 0. Dynamic timestamps, random IDs, or active turn counters are **forbidden** inside this block (preserving ~85% saved prompt math read savings).
2. **Progressive Disclosure (`load_skills`):** Only YAML `name` and `description` (~35 tokens/skill) enter the prefix. Full `body_markdown` appends to the tail as a `tool` observation only when `invoke_skill(slug)` is called.
3. **Compaction (`maybe_compact_context`):** Calibrates token estimates via latest provider `usage`. Above `compact_threshold_tokens` (default `6,000`), summarizes *only* middle turns `[first_action .. latest_step - keep_recent]`, keeping `[SYSTEM_PROMPT + PINNED_RULES + TASK_SPEC]` and `latest_step` **100% verbatim** (eliminating OpenClaw-style rule loss).

### 3.2 Least-Privilege Credential Proxy & Runtime Monitor (`plane1/security_proxy.py`)
1. **Zero-Secret Sandbox:** Agent containers (`Modal`/`Docker`) receive an ephemeral scoped proxy token (`PROXY_URL`, `RUN_TOKEN`)—never raw Stripe/DB/GitHub credentials.
2. **Two-Stage Interception:** Every tool call passes through:
   - **Stage 1 (Deterministic Policy Engine, <2ms):** Validates JSON schema + hard policy caps (`amount_cents <= 5000`, `SQL AST is SELECT-only`, `git diff touches zero locked test files`). Violations immediately return `block` or `pause_approval`.
   - **Stage 2 (Async/Sync Model Monitor, L13/L16):** Scores tool call + tool result for indirect prompt injection, credential probing, or reward hacking; can pause the run mid-episode and emit an SSE `approval_required` event to Plane 4.

### 3.3 Exact-Token Sequence-Extension Stitcher & Bounded-Staleness Asynchronous Group-Ranked Training (`plane3/rl_engine.py`)
Grounded directly in CMU 11-768 Lecture 12 and Assignment 3 (`scottyrl`):
1. **`extension_suffix(accumulated_ids, next_prompt_ids)`:** Verifies exact token-ID prefix equality. If `preserve_thinking_history=True` and extension holds, stitches the full multi-turn episode into **one** masked `TokenSequence` (saving 5–7× redundant prefix compute); otherwise cleanly splits on extension break.
2. **`compute_group_advantages(rewards, method="grpo")`:** Centers binary rewards across `G` rollouts per task (`r_i - mean(r)`), flags zero-variance groups (`0/G` or `G/G`) for curriculum routing.
3. **`AsyncGRPOTrainer` (Tinker/SkyRL-compatible):**
   - Producer `rollout_worker`s capture `(policy, version)` atomically via `active_policy()` and push `GroupResult`s to an async queue—eliminating synchronous straggler GPU idle barriers (lifting utilization from ~29% → >90%).
   - Learner `collect_fresh_batch` drops any `GroupResult` where `current_version - result.version > max_staleness` (default `4`), applies stale-run importance weighting using exact-token `sampling_logprobs`, runs `forward_backward` + `optim_step`, and publishes updated weights in-flight via `publish_policy()`.

---

## 4. API Contracts (REST + SSE Event Stream)

| Endpoint | Method | Purpose |
| :--- | :---: | :--- |
| `/v1/runs` | `POST` | Launch a run (`product`, `task`, `clarify_first: bool`, `risk_policy_id`, `skills[]`) |
| `/v1/runs/{run_id}/stream` | `GET` (SSE) | Live events: `clarification_needed`, `plan_proposed`, `turn_completed`, `compaction_triggered`, `approval_required`, `proof_bundle_ready` |
| `/v1/runs/{run_id}/clarify` | `POST` | Submit user answer to upfront ambiguity questions before execution starts |
| `/v1/runs/{run_id}/approve` | `POST` | Approve/reject/edit a paused tool call (`monitor_verdict == pause_approval`) |
| `/v1/evals/score` | `POST` | Compute terminal-exclusion `macro_mcc` across error families with support warnings |
| `/v1/skills/ablate` | `POST` | Run positive + near-miss trigger tests & held-out MCC delta to prune harmful skills |
| `/v1/rl/jobs` | `POST` | Launch Action-Masked SFT or Bounded-Staleness Asynchronous Group-Ranked Training over verified exact-token runs |
| `/v1/proxy/execute` | `POST` | Internal sandbox-only endpoint enforcing deterministic caps & injecting KMS secrets |
