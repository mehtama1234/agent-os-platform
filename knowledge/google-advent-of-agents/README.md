# Google Advent of Agents: Production AI Harnesses & Agentic Systems (Seasons 1–4)

Curated first-principles knowledge pack for **Google Advent of Agents** (`https://adventofagents.com/`), spanning **Seasons 1–4 (91 published days)** and anchored on **Season 4 Day 04: "AI harnesses and production agents"** (`https://adventofagents.com/2026/12/04`), pinned with SHA-256 provenance and mapped directly onto the **4-Plane `agent-os-platform` Substrate**.

## 1. Pinned Primary Corpus (Seasons 1–4 · 91 Published Days)

- **Season 1 — December 2025 (Winter Holiday Edition, 25 days)** in `seasons/season-1-index.md`: ADK fundamentals, compiled context views (`Big Context != Better Memory`), Google Managed MCP, Interactions API, A2A & A2UI, A2A Extensions, durable execution (Restate), and security guardrails (*"Prompt Engineering is not a Security Strategy"*).
- **Season 2 — March 2026 (Spring Cherry Blossom Edition, 31 days)** in `seasons/season-2-index.md`: Progressive-disclosure `SKILL.md` modules, multi-agent workflow patterns (Sequential, Coordinator, Parallel Fan-Out, Hierarchical, Generator-Critic, Iterative Refinement, HITL), 6 Agent Protocols (`MCP`, `A2A`, `UCP`, `AP2`, `A2UI`, `AG-UI`), ADK trajectory/rubric evaluation, Model Armor, Scion worktree orchestration, and OpenTelemetry hierarchical tracing.
- **Season 3 — October 2026 (Autumn / Halloween Governance Edition, 31 days)** in `seasons/season-3-index.md`: SAIF threat modeling, SPIFFE cryptographic identity, user/offline token delegation, Agent Policies & Principal Access Boundaries, air-gapped code execution sandboxes, CI/CD skill scanning, scoped Memory Bank isolation, Agent Registry & dynamic MCP governance, Agent Gateway vs. Apigee, CodeMender, self-evolving agent kill-switches, VPC-SC/CMEK, deterministic dynamic model routing, and WebMCP.
- **Season 4 — December 2026 (Getting Work Done with Gemini, 4 published days)** in `seasons/season-4-index.md` and `raw-digests/s4-day01.md`–`s4-day04.md`: Anchored on **Day 04 ("AI harnesses and production agents")** — the 4-pillar harness architecture (context & memory, tools & graph flow, sandboxed runtime & code-enforced security, and 3-tier evaluation) plus companion deep-dives on harness engineering, ADK design patterns, the 3-tier testing pyramid, and anti-slop Software Factories.

## 2. Eight Thematic Modules & Fundamental Limits

| Module | Season Anchors | Core Topics | Fundamental Limit | Verification Lab |
| :--- | :--- | :--- | :--- | :--- |
| **1. AI Harness Loop vs. One-Shot** | S4 D04, S2 D20, S1 D07 | Read-edit-test-revise loop, tool invocation, bounded retries & human escalation | `feedback_or_delay` | `labs/lab01_harness_loop_vs_oneshot.py` |
| **2. Session, State & Memory Isolation** | S4 D04, S1 D08/D10, S3 D15 | Compiled context view, KV application state, distilled Memory Bank, tenant/region IAM scopes | `information` | `labs/lab02_session_state_memory_isolation.py` |
| **3. WebMCP & Progressive Skills** | S2 D06–D07, S3 D19/D31, S4 D04 | Progressive-disclosure `SKILL.md` loading, dynamic MCP registry, WebMCP declarative contracts | `waiting_or_movement` | `labs/lab03_webmcp_and_progressive_skills_budget.py` |
| **4. ADK Parallel Graphs & Retry Caps** | S4 D04, S2 D10, S3 D28 | Parallel fan-out verification (unit + lint + browser + security), strict per-node retry caps | `waiting_or_movement` | `labs/lab04_adk_parallel_graph_retry_caps.py` |
| **5. A2A Delegation & A2UI Schema Gate** | S1 D14–D15/D20, S2 D21/D28/D31 | A2A JSON-RPC task cards, extension sidecars, A2UI strict JSONL component-catalog gate | `information` | `labs/lab05_a2a_delegation_and_a2ui_schema_gate.py` |
| **6. Code-Enforced Sandbox & Guardrails** | S4 D04, S1 D22, S3 D08/D10/D13–D14 | Air-gapped sandbox, synthetic data, code-enforced tool permissions, Model Armor, HITL | `boundary_constraint` | `labs/lab06_code_enforced_sandbox_vs_prompt_guard.py` |
| **7. Three-Tier Evaluation Pyramid** | S4 D04, S2 D22, S3 D30 | Deterministic code/trajectory checks + evidence-grounded model judge + targeted human UX review | `incentive_or_proxy_gap` | `labs/lab07_three_tier_eval_pyramid_cost_recall.py` |
| **8. Software Factory Anti-Slop Gate** | S4 D04 (Factory), S3 D25–D26 | Immutable test cages, minimal-diff caps, spec-traceable PR proof bundles, kill-switches | `incentive_or_proxy_gap` | `labs/lab08_software_factory_slop_gate.py` |

## 3. Eight Deterministic Zero-GPU Python Verification Labs

All 8 labs live in `labs/`, use pure Python standard library with fixed random seeds, require zero GPU, and expose `simulate() -> dict` returning `{"lab_id", "topic", "fundamental_limit", "metrics", "takeaway"}`.

Run all 8 labs and regenerate `data/exports/lab-verification-results.json`:

```bash
python3 knowledge/google-advent-of-agents/labs/run_all_labs.py
```

| Lab | Verified Quantitative Signal |
| :--- | :--- |
| `aoa_lab01` | Closing the read-edit-test-revise harness loop lifts solve rate from `47.8%` (one-shot) to `85.5%` (`+37.8 pp`) in `1.78` avg iterations; capping retries at `4` with escalation saves `27.5%` tokens vs. uncapped retries. |
| `aoa_lab02` | Separating session logs, KV state, and distilled memory lifts active-state recall from `53.3%` to `97.3%` at `79.3%` fewer prompt tokens; deterministic tenant/region scoping eliminates cross-tenant leakage (`98.2%` -> `0.0%`). |
| `aoa_lab03` | Progressive-disclosure `SKILL.md` + dynamic MCP loading cuts per-turn prompt movement by `93.7%` and lifts selection accuracy from `58.2%` to `95.0%`; WebMCP typed contracts lift web completion from `56.3%` to `96.0%` at `93.7%` fewer tokens. |
| `aoa_lab04` | ADK parallel fan-out cuts p50 verification latency from `28.1s` to `12.6s` (`2.23x` speedup); capping retries at `3` retains `94.5%` transient recovery and cuts runaway calls on deterministic failures by `75.0%`. |
| `aoa_lab05` | A2A structured task cards + typed sidecars lift 3-hop multi-agent completion from `23.2%` to `100.0%` (`100.0%` vs. `74.6%` field preservation); the A2UI JSONL schema gate blocks `100.0%` of unsafe UI/script payloads (`34` -> `0`). |
| `aoa_lab06` | Prompt-only guardrails leak `24.7%` of indirect prompt-injection attacks and Model Armor alone still leaks `5.3%`; code-enforced sandboxing + tool permission boundaries drive attack success to `0.0%` at `99.7%` benign utility. |
| `aoa_lab07` | The 3-Tier Eval Pyramid reaches `96.3%` total defect recall (`84.4%` on subtle UX flaws) vs. `61.0%` (code-only) and `68.0%` (model-judge-only), while cutting evaluation cost by `88.2%` vs. full human review (`$317.73` vs. `$2700.00`). |
| `aoa_lab08` | Combining an immutable test cage, minimal-diff cap, and proof-bundle check cuts factory slop/regression escape from `92.0%` (naive CI) to `0.9%`, catching `100.0%` of test-tampering PRs while preserving `100.0%` valid PR throughput. |

## 4. Investigation Radar (`analysis/survey/topics-to-investigate.md`)

Open research questions, production gaps, and follow-up engineering spikes surfaced across Seasons 1–4 are tracked in **`analysis/survey/topics-to-investigate.md`**, covering:
- **Durable Law vs. Temporary Harness Patch classification** across ADK graph workflows, progressive `SKILL.md` routing, WebMCP browser contracts, and Model Armor.
- **Multi-agent protocol interoperability** (A2A 1.0 + extension sidecars + SPIFFE workload identity across heterogeneous runtimes).
- **Zero-trust execution boundaries** (sandboxed code execution, Memory Bank IAM scoping, and CI/CD skill scanning against indirect prompt injection).
- **Anti-slop software factory governance** (immutable test cages, proof bundles, and kill-switch rollback criteria for self-evolving agents).

## 5. Direct Mapping onto `agent-os-platform` Planes 1–4

- **Plane 1 · Execution, Context & Security Plane (`boundary_constraint` / `waiting_or_movement`)**:
  - Code-enforced air-gapped sandboxes, synthetic test fixtures, deterministic tool allowlists, and SPIFFE-scoped runtime boundaries (`lab06`).
  - Compiled 3-layer context (session transcript vs. KV state vs. tenant-scoped Memory Bank) and progressive-disclosure `SKILL.md` + WebMCP contracts (`lab02`, `lab03`).
  - ADK-style parallel fan-out verification graphs with strict per-node retry caps and spend circuit breakers (`lab04`).
- **Plane 2 · Verification, Eval & Exact-Token Trace Plane (`incentive_or_proxy_gap`)**:
  - Three-Tier Evaluation Pyramid combining deterministic code/trajectory gates, evidence-grounded model-as-a-Judge scoring, and targeted human UX audits (`lab07`).
  - Immutable test cages, diff-bloat caps, and spec-traceable PR Proof Bundles for **ForgeProof** (`lab08`).
- **Plane 3 · Self-Improving Flywheel (`feedback_or_delay` / `sample_support`)**:
  - Bounded read-edit-test-revise harness loops with structured failure traces and human escalation when retries stall (`lab01`).
  - Gated self-evolution with golden-dataset policy rubrics and one-call rollback kill-switches (`lab07`, `lab08`).
- **Plane 4 · Post-IDE Trust & Delegation Surface (`information` / `boundary_constraint`)**:
  - A2A structured cross-agent delegation with typed sidecars and A2UI strict JSONL component-catalog rendering gates that block unsafe HTML/script payloads (`lab05`).
  - Explicit human-in-the-loop approval breakpoints for sensitive actions and high-risk UX changes (`lab06`, `lab07`).
