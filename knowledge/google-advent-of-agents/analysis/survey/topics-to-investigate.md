# Frontier Topics to Investigate: Advent of Agents (Seasons 1–4 + S4 Day 04) Research Radar

A prioritized, actionable investigation radar surfaced directly from inspected primary sources in `knowledge/google-advent-of-agents/` (`raw-digests/s4-day01.md`..`s4-day04.md`, `raw-digests/mcp.json`, `raw-digests/llms.txt`, and `seasons/season-{1..4}-index.md`), mapped to concrete experiments and direct hooks inside `agent-os-platform`.

| Priority | Topic | Primary Advent Anchor | `agent-os-platform` Hook |
| :--- | :--- | :--- | :--- |
| **P0** | 1. WebMCP (`/.well-known/mcp.json` & `navigator.modelContext`) | `raw-digests/mcp.json`, `llms.txt`, S3 Day 31 | `packages/plane1_execution/tool_dispatch.py`, `apps/web/`, `apps/api/` |
| **P0** | 2. `google/skills` Progressive `SKILL.md` Spec & CI Scanning | S4 Day 04, S2 Days 06–07, S3 Day 14 | `packages/plane1_execution/skill_registry.py`, `packages/plane3_flywheel/skill_release.py` |
| **P0** | 3. 3-Tier Testing Pyramid vs. Balanced Grader Correlation Score / Pass^k | S4 Day 04, S2 Day 22, S3 Days 22 & 30 | `packages/plane2_verification/macro_mcc.py`, `verifier_cages/base.py`, `packages/plane3_flywheel/heldout.py` |
| **P1** | 4. ADK Session vs. State vs. Memory Bank Architecture | S4 Day 04, S4 Day 01, S1 Days 08–10, S3 Day 15 | `packages/plane1_execution/prompt_compiler.py`, `packages/core/database.py`, `packages/plane2_verification/tito_store.py` |
| **P1** | 5. Season 3 Obsidian Agent Identity & Data-Flow Privacy Auditing | S4 Day 04 (`06:54`), S3 Days 05–15, 22, 27 | `packages/plane1_execution/security_proxy.py`, `sandbox_adapter.py`, `packages/core/policy.py` |
| **P1** | 6. Software Factories Without AI Slop | S4 Day 04, S4 Day 02, S2 Day 20 & 27, S3 Days 25–26 | `packages/plane3_flywheel/harness_optimizer.py`, `closed_loop.py`, `packages/products/forgeproof/` |
| **P2** | 7. A2A Agent Cards & Cross-Framework Federation | S1 Days 14, 16, 20, 24; S2 Day 28; S3 Day 31 | `packages/core/schemas.py`, `packages/plane1_execution/tool_dispatch.py`, `apps/api/` |
| **P2** | 8. A2UI Declarative Surfaces (JSONL Streaming UI) | S1 Day 15, S2 Days 21 & 31 | `apps/web/`, `packages/products/scottystudio/`, `packages/products/citedesk/` |

---

## 1. WebMCP (`/.well-known/mcp.json` & `navigator.modelContext`) — `[P0]`

- **Source Anchor:** `raw-digests/mcp.json` (schema `2026-03-01`, `webMcpTools`, `contentNegotiation`), `raw-digests/llms.txt` (lines 4–5), S3 Day 31.
- **Why it matters:** WebMCP turns any web application into an agent-native tool surface without brittle DOM scraping or custom wrappers. By publishing `/.well-known/mcp.json`, supporting `Accept: text/markdown` / `.md` routes, and registering browser-side tools via `navigator.modelContext`, sites expose typed schemas directly to both CLI and browser agents.
- **Concrete investigation experiment:** Build a zero-GPU discovery test against `raw-digests/mcp.json` that parses `webMcpTools` (`search_advent_days`, `get_day_markdown`, `list_seasons`), validates JSON Schema constraints, and measures token savings and parse-error reduction compared to scraping equivalent HTML pages. Prototype serving a `/.well-known/mcp.json` manifest from `agent-os-platform`'s web/API surface.
- **Direct hook into `agent-os-platform`:**
  - `packages/plane1_execution/tool_dispatch.py` — add a WebMCP manifest loader (`/.well-known/mcp.json`) with schema pinning before registering remote tools.
  - `apps/api/` & `apps/web/` — expose an agent-readable `/.well-known/mcp.json` and `.md` content-negotiation endpoint for platform runbooks and verification reports.

---

## 2. `google/skills` Progressive `SKILL.md` Spec & CI Skill Scanning — `[P0]`

- **Source Anchor:** `raw-digests/s4-day04.md` (lines 75–76, `https://github.com/google/skills`), S2 Day 06 (*ADK Skills*), S2 Day 07 (*Five Design Patterns: Tool Wrapper, Generator, Reviewer, Inversion, Pipeline*), S3 Day 14 (*Skill Scanning*).
- **Why it matters:** Loading every procedural SOP into the base system prompt wastes tokens and dilutes attention. Progressive-disclosure `SKILL.md` modules load instructions only when triggered, while CI skill scanning blocks hidden prompt injections and exfiltration directives before a skill reaches production registries.
- **Concrete investigation experiment:** Classify existing `agent-os-platform` skills under `skills/` into the five S2 Day 07 patterns (Tool Wrapper, Generator, Reviewer, Inversion, Pipeline), measure baseline vs. progressive-disclosure prompt token budgets across 20 tasks, and run a static CI scanner that flags forbidden shell/exfiltration patterns or unpinned URLs in `SKILL.md` files.
- **Direct hook into `agent-os-platform`:**
  - `packages/plane1_execution/skill_registry.py` — enforce `SKILL.md` frontmatter metadata, pattern classification, and lazy body loading.
  - `packages/plane3_flywheel/skill_release.py` — add an automated S3 Day 14 pre-publish security & injection scan gate before promoting skills.

---

## 3. 3-Tier Testing Pyramid vs. Balanced Grader Correlation Score / Pass^k — `[P0]`

- **Source Anchor:** `raw-digests/s4-day04.md` (chapters `07:25`–`08:37`, companion *3-Tier Testing Pyramid*), S2 Day 22 (*ADK Evaluation: Trajectory Tests*), S3 Day 22 (0.33 doc quality score caught by trace-to-eval pipeline), S3 Day 30 (*Continuous Alignment* & AQuA).
- **Why it matters:** S4 Day 04's three-tier pyramid (deterministic code checks → evidence-grounded model-as-a-judge → human UX review) complements statistical reliability metrics like balanced grader correlation and multi-trial Pass^k. Deterministic checks catch hard contract violations cheaply; evidence-grounded judges catch explanation drift; Pass^k and balanced grader correlation expose run-to-run flakiness and class-imbalance gaming that single-pass evals hide.
- **Concrete investigation experiment:** Run a controlled eval benchmark over `verifier_cages` comparing (a) deterministic pass/fail + trajectory assertions, (b) evidence-grounded model-judge rubric scores, and (c) balanced grader correlation + Pass^k (k=5) across mutated prompts/harnesses to quantify false-pass rates when any single tier is removed.
- **Direct hook into `agent-os-platform`:**
  - `packages/plane2_verification/macro_mcc.py` & `packages/plane2_verification/verifier_cages/base.py` — integrate explicit Tier-1 (deterministic trajectory/artifact assertions) and Tier-2 (evidence-grounded rubric) outputs alongside balanced grader correlation scoring.
  - `packages/plane3_flywheel/heldout.py` — gate harness/skill promotions on both deterministic trajectory regressions and Pass^k stability.

---

## 4. ADK Session vs. State vs. Memory Bank Architecture — `[P1]`

- **Source Anchor:** `raw-digests/s4-day04.md` (chapters `01:40`–`02:46`), `raw-digests/s4-day01.md` (four-layer memory & Dream Mode), S1 Days 08–10 (Context as Compiled View, Undo/Time Travel, Context Compaction), S3 Day 15 (Memory Bank scopes & IAM Conditions).
- **Why it matters:** Conflating raw conversation history, active workflow variables, and long-term user preferences causes "lost in the middle" failures, high token costs, and cross-tenant data leaks. Treating context as a compiled view over three distinct stores (Session, State, Memory Bank) makes runs resumable, rewindable, and tenant-isolated.
- **Concrete investigation experiment:** Simulate a 40-turn coding/triage task comparing (1) raw append-only transcript, (2) Session + structured key-value State + compacted transcript, and (3) IAM-scoped Memory Bank preference retrieval with a cross-tenant leak test (verifying Tenant A's distilled preference never appears in Tenant B's compiled prompt).
- **Direct hook into `agent-os-platform`:**
  - `packages/plane1_execution/prompt_compiler.py` — formalize compiled-view assembly from separate Session, State scratchpad, and scoped Memory Bank slices with deterministic token budgets.
  - `packages/core/database.py` & `packages/plane2_verification/tito_store.py` — enforce tenant/project scope keys and checkpoint rewind IDs on persisted trajectories and distilled memories.

---

## 5. Season 3 Obsidian Agent Identity & Data-Flow Privacy Auditing — `[P1]`

- **Source Anchor:** `raw-digests/s4-day04.md` (chapters `05:18`–`06:54`), `raw-digests/s4-day01.md` (governance & budget caps), S3 Days 05–15, 22, 27 (`seasons/season-3-index.md`), `raw-digests/mcp.json` (Swyx/CMU IPI & Karan Shingde ADK callbacks).
- **Why it matters:** Prompt instructions cannot stop indirect prompt injection or accidental PII leakage. Production agents need per-agent cryptographic identities (SPIFFE), on-behalf-of (OBO) and offline token delegation, Principal Access Boundaries (PAB), sandbox isolation, in-process pre-tool scrubbers, and end-to-end data-flow audits tracking where tool outputs land (hosted AI text models, session logs, Memory Bank, BigQuery).
- **Concrete investigation experiment:** Build a deterministic data-flow taint test that injects synthetic PII tokens and an indirect prompt-injection payload inside a mock PR diff/tool output, then verifies that (1) the sandbox blocks credential/network egress, (2) pre-tool/pre-model scrubbers redact PII before reaching the model or trace store, and (3) a data-flow audit log records every hop with agent identity + delegated user scope.
- **Direct hook into `agent-os-platform`:**
  - `packages/plane1_execution/security_proxy.py` & `packages/core/policy.py` — add per-agent principal IDs, OBO scope checks, PAB boundary rules, and PII redaction callbacks (`before_agent` / `before_tool`).
  - `packages/plane1_execution/sandbox_adapter.py` & `packages/plane1_execution/runtime_monitor.py` — emit structured data-flow provenance tags showing which destinations received each tool output.

---

## 6. Software Factories Without AI Slop — `[P1]`

- **Source Anchor:** `raw-digests/s4-day04.md` (Rody Davis, *Build a "Software Factory" That Doesn't Produce AI Slop*; Ryan Lopopolo & Tilde Thurium, *Harness Engineering Explained*), `raw-digests/s4-day02.md` (`/grill-me`, parallel `/swarm`), S2 Day 20 (Generate-Validate-Refine), S2 Day 27 (Scion worktree isolation), S3 Days 25–26 (CodeMender exploit proof & 5 governance gates + Day 0 kill-switch).
- **Why it matters:** Multi-agent swarms can generate thousands of lines of code in minutes, but without spec-first alignment (`/grill-me`), isolated worktrees, deterministic verification loops, and rollback kill-switches, velocity turns into unreviewable "AI slop" and silent security regressions.
- **Concrete investigation experiment:** Run a side-by-side coding benchmark on 10 synthetic PR tasks comparing (a) open-loop single-shot generation vs. (b) spec-first checklist + isolated worktree + parallel unit/lint/security verification loop with retry cap `<= 3` and automated rollback on gate failure. Track defect escape rate, diff bloat, and tokens per merged clean patch.
- **Direct hook into `agent-os-platform`:**
  - `packages/plane3_flywheel/harness_optimizer.py` & `packages/plane3_flywheel/closed_loop.py` — enforce S3 Day 26's five-gate promotion policy and one-call Day 0 baseline rollback kill-switch on every autonomous harness update.
  - `packages/products/forgeproof/verifier_cage.py` & `pilot_cage.py` — require exploit/reproduction proof (CodeMender pattern) and diff-bloat bounds before marking generated patches verified.

---

## 7. A2A Agent Cards & Cross-Framework Federation — `[P2]`

- **Source Anchor:** S1 Days 14, 16, 20 (*A2A Extensions Sidecar*), 24 (*A2A-ify Anything*); S2 Day 28 (*A2A 1.0: Decoupling Reasoning from Execution — Python LangGraph ↔ Go ADK*); S3 Day 31.
- **Why it matters:** Enterprise agent estates span multiple frameworks and languages. A2A Agent Cards standardize discovery, capability advertisement, and task delegation across framework boundaries, while A2A Extensions let teams carry domain-specific telemetry, provenance, or policy metadata in a backward-compatible sidecar.
- **Concrete investigation experiment:** Define an A2A Agent Card JSON schema and a custom provenance/verification sidecar extension for two `agent-os-platform` product adapters (e.g., `citedesk` delegating a verification check to `vaultops`), and verify schema compatibility and trace-ID propagation across the handoff.
- **Direct hook into `agent-os-platform`:**
  - `packages/core/schemas.py` — add A2A Agent Card and Sidecar Extension schemas carrying trace IDs and policy scopes.
  - `packages/products/registry.py` & `apps/api/` — publish Agent Cards for registered product adapters so external orchestrators can discover and invoke them uniformly.

---

## 8. A2UI Declarative Surfaces (JSONL Streaming UI) — `[P2]`

- **Source Anchor:** S1 Day 15 (*Introducing A2UI*), S2 Day 21 (*Six Protocols Disambiguated*), S2 Day 31 (*A2UI & A2A: Building the Dog Weather App*).
- **Why it matters:** Traditional chat transcripts are a poor interface for structured approvals, diff reviews, and interactive dashboards, yet letting agents emit arbitrary executable HTML/JS introduces XSS and design-system drift. A2UI decouples UI definition from rendering by streaming declarative JSONL component payloads rendered safely by the host app's native component library.
- **Concrete investigation experiment:** Prototype a minimal JSONL A2UI emitter for human-in-the-loop approval breakpoints (showing tool call arguments, data-flow risk flags, and Approve/Deny actions) and test strict schema validation against a fixed component catalog to guarantee zero arbitrary script execution.
- **Direct hook into `agent-os-platform`:**
  - `apps/web/` — build a sandboxed declarative A2UI renderer for approval cards, verification scorecards, and diff-review widgets.
  - `packages/products/scottystudio/` & `packages/products/citedesk/` — emit structured A2UI JSONL payloads for interactive citations and media/workflow previews instead of raw markdown walls.
