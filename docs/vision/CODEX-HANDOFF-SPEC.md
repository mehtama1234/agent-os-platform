# Codex Engineering Handoff Specification: Building the 4-Plane Agent OS

Use this document as the **direct build specification** when handing off implementation to Codex (or an engineering team). Every module maps 1-to-1 to the verified first-principles mechanisms in this repository.

---

## 1. Target Monorepo Layout

```text
agent-os-platform/
├── pyproject.toml                   # Python 3.12, uv, FastAPI, Pydantic v2, SQLAlchemy 2, pytest
├── package.json                     # pnpm workspace (Next.js / Vite + React 19 + TypeScript + Tailwind)
├── docker-compose.yml               # Postgres 16 + Redis + API + Frontend
├── packages/
│   ├── core/                        # Shared Pydantic schemas (Run, TITOTurn, Skill, Policy, EvalResult)
│   ├── plane1_execution/
│   │   ├── prompt_compiler.py       # Immutable prefix + KV-cache tracker + 6k pinned-rule compaction
│   │   ├── skill_registry.py        # Progressive SKILL.md YAML loader + invoke_skill + trigger tests
│   │   ├── tool_dispatch.py         # Parallel async tool calls + recoverable error observations
│   │   ├── security_proxy.py        # Least-privilege credential proxy + deterministic policy caps
│   │   ├── runtime_monitor.py       # Rule-based + fast model-based tool-call/result monitor
│   │   └── sandbox_adapter.py       # Local Docker / Modal ephemeral sandbox interface
│   ├── plane2_verification/
│   │   ├── tito_store.py            # Exact token_ids + sampling_logprobs + action_loss_mask logger
│   │   ├── macro_mcc.py             # Terminal-exclusion multi-family MCC scorer + support flags
│   │   ├── distillation.py          # Pass@k tracker, Parallel-Distill-Refine (PDR), RTV selector
│   │   └── verifier_cages/          # Vertical verifier plugins (coding_cage, ops_cage, cite_cage)
│   ├── plane3_flywheel/
│   │   ├── harness_optimizer.py     # Fast loop: proposer agent editing SKILL.md/harness gated by MCC
│   │   ├── sequence_stitcher.py     # extension_suffix + stitch_trajectory (TITO parity)
│   │   ├── advantages.py            # REINFORCE vs. GRPO group-relative advantages + zero-var guard
│   │   └── async_grpo_trainer.py    # Producer-consumer queue, staleness<=4 filter, IS weights
│   └── products/
│       ├── forgeproof/              # Product 1: Localize-Reproduce-Diff-Verify + PR Proof Bundle
│       ├── vaultops/                # Product 2: API-first + Hybrid DOM/Visual CUA + Dry-Run Sim
│       ├── citedesk/                # Product 3: Multi-hop retrieval + Claim-to-Span SHA-256 Verifier
│       └── scottystudio/            # Product 4: TITO Proxy SDK + Eval/Ablation + RL Job Runner
├── apps/
│   ├── api/                         # FastAPI app (REST + SSE /v1/runs/{id}/stream + /v1/proxy/execute)
│   └── web/                         # React 19 + TS Post-IDE Supervision UI (4 product workspaces)
└── tests/
    ├── unit/                        # Offline zero-GPU pytest suite for every invariant below
    ├── integration/                 # FastAPI SSE + Proxy + Verifier Cage integration tests
    └── e2e/                         # Playwright desktop+mobile E2E tests for all 4 workspaces
```

---

## 2. Phased Implementation Plan (Strict Build Order)

### Phase 0 — Contracts, Database & Mock Inference Harness (Days 1–2)
- Define Pydantic v2 schemas in `packages/core/` matching `SYSTEM-DESIGN-BACKEND.md` (`AgentRun`, `TITOTurn`, `CredentialPolicy`, `Skill`, `EvalRun`, `RLJob`).
- Implement `MockPolicy` (zero API cost, deterministic token IDs and word-choice probabilities) so **100% of unit and integration tests run offline without GPUs or paid keys**.

### Phase 1 — Plane 1: Execution, Context Economics & Security (Days 3–6)
- Build `prompt_compiler.py`: enforce byte-identical leading prefix (assert zero dynamic timestamps in header) + `maybe_compact_context` at `6,000` tokens preserving pinned rules and latest step verbatim.
- Build `skill_registry.py`: discover `SKILL.md` folders, inject YAML `name`+`description` only, load body on `invoke_skill`.
- Build `security_proxy.py` + `runtime_monitor.py`: zero raw secrets in sandbox; enforce deterministic JSON caps (e.g., `max_amount_cents: 5000`, read-only SQL AST check, immutable test-file lock) and emit `pause_approval` / `block`.

### Phase 2 — Plane 2: Exact-Token Store, Balanced Grader Evaluation & Distillation (Days 7–10)
- Build `tito_store.py`: persist exact `prompt_token_ids`, `output_token_ids`, `sampling_logprobs`, `action_loss_mask`, and `extends_prev_turn`.
- Build `macro_mcc.py`: exact terminal-exclusion `macro_mcc` formula with `insufficient_support` flags; verify rubber-stamp predictor scores `0.000`.
- Build `distillation.py`: `Pass@k` curve tracker + PDR summary distiller + RTV tournament voting.

### Phase 3 — Plane 3: Fast & Slow Self-Improving Flywheel (Days 11–14)
- Build `sequence_stitcher.py` (`extension_suffix`, `stitch_trajectory`) and `advantages.py` (`reinforce` vs. `grpo`).
- Build `async_grpo_trainer.py` compatible with Tinker/SkyRL service interface (`forward_backward`, `optim_step`, `sample`), enforcing `max_staleness <= 4` and stale-run importance weighting (verified offline with `MockPolicy`).
- Build `harness_optimizer.py`: proposer loop that edits `SKILL.md` and promotes changes **only** when held-out `macro_mcc` strictly improves without regressions.

### Phase 4 — API, Post-IDE Frontend & All 4 Vertical Products (Days 15–21)
- Wire FastAPI REST + SSE streaming (`apps/api/`) and React 19 + TS Supervision UI (`apps/web/`) with all 6 shared components from `SYSTEM-DESIGN-FRONTEND.md`.
- Implement the 4 vertical adapters (`forgeproof`, `vaultops`, `citedesk`, `scottystudio`) with end-to-end demo fixtures runnable completely offline via `MockPolicy` and switchable via `.env` to live OpenAI/Anthropic/DeepSeek/SkyRL endpoints.

---

## 3. Mandatory Acceptance Tests (Codex Must Pass Before Merging)

1. **`test_prefix_cache_stability`**: Mutating nothing in `[SYSTEM + PINNED + SKILL_INDEX]` across 20 turns keeps prefix byte-identical (`kv_cache_hit_ratio >= 0.80`).
2. **`test_pinned_rules_survive_compaction`**: Triggering 3 consecutive compactions above 6,000 tokens preserves 100% of pinned safety rules verbatim in the active prompt.
3. **`test_progressive_skill_disclosure`**: Uninvoked skill body tokens never appear in `build_prompt()` output until `invoke_skill(slug)` is called.
4. **`test_zero_secret_sandbox_and_cap`**: Sandbox environment contains zero raw provider keys; calling `stripe.refund.create(amount=500000)` through the proxy is deterministically blocked/paused by `max_amount_cents=5000` regardless of prompt text.
5. **`test_terminal_exclusion_macro_mcc`**: Constant empty-prediction rubber-stamp validator scores `macro_mcc == 0.0` even when raw accuracy > 75%; terminal `execution_failure` runs are excluded from downstream family TP/TN/FP/FN.
6. **`test_tito_sequence_extension_and_async_staleness`**: `stitch_trajectory` collapses a 10-turn prefix-extending episode into 1 masked `TokenSequence` with exact token IDs; `AsyncGRPOTrainer.collect_fresh_batch` discards entries older than `max_staleness`.
7. **`test_e2e_four_workspaces_playwright`**: Desktop (`1280×800`) and mobile (`390×844`) Playwright suite verifies SSE streaming, `<ClarificationDrawer />`, `<ApprovalInterruptModal />`, `<ProofBundleViewer />`, `<MacroMCCEvalBoard />`, and `<AsyncRLTelemetryView />` with 0 console errors.

---

## Implementation audit after the VaultOps scorecard

| Boundary | Evidence in the repository | Evidence still needed |
|---|---|---|
| Execution to supervision | All four fixture runs exercise clarification, persisted SSE replay and proof delivery. The VaultOps simulator tests a blocked over-cap request, a bounded edit and capability revocation. [API integration tests](../../tests/integration/test_api.py) | The local ForgeProof sandbox permits one fixture transformation. A claim about general repository execution requires isolation and teardown evidence from the deployed sandbox. |
| Verification to training | A ten-turn test checks exact token IDs and masks. Capture records the sampler’s tokenizer revision, base and behavior checkpoints, and policy version. The job API rejects missing or mixed lineage. A configured learner checks the checkpoint and tokenizer pins before allocation. [Plane tests](../../tests/unit/test_planes.py) · [Training admission tests](../../tests/integration/test_api.py) | A hosted deployment needs a gateway that reports the sampler’s actual identities and operator pins that match the learner deployment. Offline transport tests exercise this contract. |
| Training to serving | Jobs select explicit tenant-owned runs and persist the proof and turn digests of each source alongside its contribution status. Tests exercise a masked optimizer step, tenant isolation, stale and future group rejection, mismatched behavior checkpoints, and zero reward variance. [Job API](../../apps/api/main.py) · [Trainer](../../packages/plane3_flywheel/async_grpo_trainer.py) | Optional held-out evaluation freezes separate fixture families and compares the baseline and saved candidate on masked reference actions. The VaultOps scorecard also runs the saved checkpoint on blinded case facts and scores its actual routing against frozen operator judgments. This comparison covers the supplied import. The release API reserves a separate cohort and gates a tenant routing pointer on named operator judgments, class support, MCC and error counts. Tests cover rollback, revocation and fallback to rules. [Release criteria](../../specs/ADRs/ADR-004-vaultops-routing-releases.md) A deployment still needs representative partner cases and evidence from its configured live sampler. |
| Shadow pilot to a purchase decision | A tenant can reconcile exports, record or revise a review, and inspect confirmed matches, missed exceptions and coverage on current evidence. Earlier reviews without a routing judgment stay visible. [Pilot integration tests](../../tests/integration/test_shadow_decisions.py) | Measuring handling time and missed exceptions against the customer's current workflow requires consecutive eligible cases, baseline dispositions and reviewer time from a partner. The sample exports supply none of those commercial measurements. [Founding strategy](FOUNDING-STRATEGY.md) |

The skill publisher now exercises the fast loop through the run API. It samples a proposal and baseline on private, paired evaluation tasks, persists the accepted Markdown in the tenant catalog, and resolves the selected revision before clarification. Integration tests compare the captured prompts of runs launched on opposite sides of a release. The successful promotion uses a controlled sampler. The unmodified offline mock demonstrates rejection on tied predictions. [Skill release tests](../../tests/integration/test_skill_release.py) · [Operator procedure](../../specs/EXTENSION-GUIDE.md)

The slow loop supports replay and fresh product rollouts. Fresh groups draw sibling answers from a frozen learner checkpoint. Each answer selects a bounded artifact that the product cage has independently graded. The job records the raw action token and its sampling probability, the behavior checkpoint, the version at consumption, and the checkpoint produced by an accepted update. The offline integration test reconstructs the final weights from those receipts across all four fixture products. This establishes the training mechanism on a two-choice task. It supplies no estimate of performance on customer cases. [Integration test](../../tests/integration/test_fresh_rollouts.py) · [Sampler boundaries](../../specs/ADRs/ADR-006-fresh-product-rollouts.md)

The pilot scorecard measures agreement with the operator who saw the VaultOps findings. The comparative study uses a separate reviewer credential and screen. A coordinator freezes both workflows’ routing decisions before an independent reviewer sees the original evidence. Sealing locks the judgments and opens the paired report, including omitted decisions, uncertain judgments, missed exceptions and support and finance time. Partner-supplied consecutive cases, workflow observations and measured times are still required for a purchase decision. [Comparison protocol](../../specs/ADRs/ADR-007-blinded-pilot-comparison.md) · [Pilot study design](FOUNDING-STRATEGY.md)

### What the offline gates establish

| Phase | Path through the system | Scope of the evidence |
|---|---|---|
| 0 · Contracts and persistence | A tenant opens a session, launches a run, and reconnects to its persisted event stream. The mock emits exact byte-token trajectories. [API tests](../../tests/integration/test_api.py) | The contract suite checks public operations and fixture payloads. Hosted sampler identity and capture are tested at the transport boundary. [Policy tests](../../tests/unit/test_policy.py) |
| 1 · Execution | A clarification pins task constraints. Compaction preserves the prefix, a selected skill discloses its body, and the credential proxy checks structured tool calls before execution. [Invariant tests](../../specs/acceptance/test_invariants.py) | The suite exercises repeated compaction, capability scope, retry semantics and denial. Measured provider cache hits, latency and token charges require deployment telemetry. |
| 2 · Verification | Exact action tokens and observation masks feed training. Each product cage checks its own artifacts, and the evaluation board reports support and terminal-exclusion balanced grader correlation. [Plane tests](../../tests/unit/test_planes.py) | Search-budget and distillation tests exercise candidate selection. ForgeProof checks a locked regression and CiteDesk checks named spans and arithmetic in a fixed corpus. General code repair and open-domain citation quality need independent task sets. |
| 3 · Improvement | Verified runs feed held-out skill evaluation, masked learning and fresh grouped rollouts. The release workflow reserves separate cases, checks error counts and supports rollback and revocation. [Skill release](../../tests/integration/test_skill_release.py) · [Fresh rollouts](../../tests/integration/test_fresh_rollouts.py) · [Routing release](../../tests/integration/test_vaultops_releases.py) | The offline learner establishes the update mechanics. Actual specialization payback depends on a measured lift and tenant serving volume. |
| 4 · Supervision and pilot | All four workspaces exercise the run, trace and proof flow. VaultOps also supports read-only reconciliation, decision history and a separate blinded comparison of two workflows. [Workspace checks](../../apps/web/e2e/workspaces.spec.ts) · [Blind comparison](../../apps/web/e2e/studies.spec.ts) | Desktop and mobile checks cover light and dark themes. The paired pilot report can support a purchase decision once a partner supplies real cases, baseline observations and measured time. |

### Production-readiness controls

The pilot now validates deployment configuration before creating the app. Production requires tenant credentials, reviewer credentials must be unique and named, retention and audit-page limits are bounded, and liveness is available at `/healthz`. A study receives a retention deadline, rejects access after expiry, and can produce a coordinator-only derived export with a content digest. The coordinator console exposes tenant-scoped low-cardinality counters for enrollments, evidence opens, judgments, seals, exports and rejected requests. These counters are operational signals and do not replace durable request logs or a metrics backend. The [VaultOps pilot runbook](VAULTOPS-PILOT-RUNBOOK.md) covers the deployment, recovery and evidence boundaries.

The production-readiness suite includes reviewer reassignment protection, cross-tenant isolation, expired-study rejection, export allowlisting, malformed configuration checks and sixteen concurrent read-only reconciliations across two tenants. These tests establish deterministic behavior under synthetic load. They do not establish capacity, latency SLOs or partner outcomes for a hosted deployment.

## 4. Ready-to-Paste Kickoff Prompt for Codex

> Work in `agent-os-platform`. Read `AGENTS.md`, `docs/vision/`, the three course collections in `knowledge/`, and the contracts, decisions, fixtures and acceptance tests in `specs/`. Start with the implementation audit above. Trace each remaining Phase 0–4 requirement through the operator workflow and the corresponding test. Preserve the six architectural invariants and keep the offline tests runnable with `MockPolicy`. Verify acceptance, integration, the production web build and all four Playwright viewport/theme combinations. Identify which conclusions still require a partner pilot or a configured hosted adapter.
