# google-advent-of-agents — How do you stop a coding assistant from shipping one-shot junk into production?

# Deep Survey 08: Software Factories, Harness Engineering, and Production Deployment

- **Knowledge Base:** Google Cloud Advent of Agents (Seasons 1–4, Dec 2025 – Dec 2026)
- **Primary Inspected Sources:**
  - `knowledge/google-advent-of-agents/raw-digests/s4-day04.md` (`sha256`: `bc586b05fc0572d69218dd2260c141fa05ccf3d95544f86567a8ce603eadd502`) — *AI harnesses and production agents* (Annie Wang, 9:28; plus companion sessions *Build a "Software Factory" That Doesn't Produce AI Slop* by Rody Davis, *How Google Engineers Build AI Agents in Production (27m)*, and *Harness Engineering Explained*)
  - `knowledge/google-advent-of-agents/raw-digests/s4-day02.md` (`sha256`: `a0dd18dbac6e3fbdcd0f6d18e7fc9971cbd474cf326c9c3a49d6bc9b9abcc887`) — *Gemini 4 Neon & Antigravity* (`/grill-me` planning, parallel `/swarm` builds, browser use)
  - `knowledge/google-advent-of-agents/seasons/season-1-index.md` (`sha256`: `1b3a8d1c6f9cbb1673461faf8c07089cc2e3ec9779758b82887e7078cc9859aa`) — Days 04, 05, 06, 23
  - `knowledge/google-advent-of-agents/seasons/season-2-index.md` (`sha256`: `3ac762d2d324c5f40e185220bbfb20da3556a3d5a7ec301e78b062f92ee10011`) — Days 06, 07, 13, 16, 24, 25, 27
  - `knowledge/google-advent-of-agents/seasons/season-3-index.md` (`sha256`: `5269ca6b29c64bc6be9ea95b82fcfe69628bef9e67b45c8f53f5f048674de437`) — Days 01, 17, 23, 25, 28, 29, 31

---

## 1. Executive Synthesis: Turning Single-Shot "AI Slop" into Evidence-Backed Software Factories

A language model writing code in one pass produces plausible-looking text with minimal **sample_support**: there is only one unverified generation and zero execution evidence that the code compiles, passes unit and browser tests, preserves production topology, or survives process crashes.

Across Seasons 1–4 of *Advent of Agents*, **Software Factories** and **Production Harness Engineering** systematically replace single-shot prompting with repeatable, multi-stage execution pipelines:
- **Plan and decompose first** (`/grill-me` planning and parallel `/swarm` builds in S4 Day 02; Five Phases of Agent Development Lifecycle from Scope to Optimize in S3 Day 01).
- **Wrap the model in a disciplined AI harness** (S4 Day 04: context/memory split, Python + MCP tools, ADK graph workflows running parallel unit and browser checks with strict retry limits, sandboxed execution, and three-part evaluation).
- **Prove security and blast-radius safety before merge** (CodeMender sandboxed exploit proofs in S3 Day 25; App Topology impact checks in S3 Day 23).
- **Deploy with durable execution, IaC, and cost-aware scaling** (Agent Engine / Cloud Run, Terraform + Cloud Build, Restate durable execution, Gemini Batch API, and deterministic model routing).

---

## 2. The Software Factory Loop: Planning, Skills, Parallel Checks, and Self-Refinement

### 2.1 Four-Pillar Harness Execution (S4 Day 04)
In **S4 Day 04**, Annie Wang decomposes production coding harnesses into four interacting pillars:
1. **Context and memory separation:** Full conversation/tool transcripts live in the **session**, active task fields live in structured key-value **application state**, and distilled cross-session preferences live in **long-term memory** (ADK session and memory services).
2. **Tools and execution flow:** Python functions and MCP servers supply deterministic file editing, test execution, and build-log inspection. **ADK graph workflows** run independent verification checks (**unit tests and browser tests**) in parallel and enforce **strict retry limits** (`04:23`) so failing loops cannot burn unbounded tokens.
3. **Runtime isolation and enforced permissions:** Sandboxed execution with synthetic test data and code-enforced tool permissions (`05:18`, `06:00`).
4. **Three-part evaluation:** Deterministic checks, evidence-grounded LLM-as-a-judge, and human review (`07:25`–`08:37`).

### 2.2 Progressive-Disclosure Skills and Anti-Slop Factories
- **Progressive-disclosure `SKILL.md` modules (S2 Days 06–07; S4 Day 04 Companion Reading):** Load complex instructions only when needed using five structured patterns (*Tool Wrapper, Generator, Reviewer, Inversion, Pipeline*) and curated cloud workflows (Google Cloud Developer Plugin, 150+ curated skills).
- **Structured planning and parallel builds (S4 Day 02; S4 Day 04 Go Deeper):** Pairs `/grill-me` planning, parallel `/swarm` builds, and live browser verification (S4 Day 02) with Rody Davis's *Build a "Software Factory" That Doesn't Produce AI Slop* (Antigravity, 10m) and *How Google Engineers Build AI Agents in Production* (27m: Learn, Guard, Review, and Score).
- **Meta-agents and isolated worktrees (S2 Days 13, 16, 27):** Composes Skills, MCP, and Code Execution into iterative build-test-refine loops (S2 Day 13), accelerates multi-agent scaffolding via ADK Dev Skills (S2 Day 16), and isolates concurrent agent workspaces in git worktrees and containers via **Scion** (S2 Day 27).

---

## 3. Production Deployment, Durability, Pre-Merge Proof, and Fleet Scaling

### 3.1 Declarative Deployment & Zero-Config Observability
- **Source-based & managed runtimes (S1 Day 04; S2 Day 25):** Deploy agents directly from source code to **Vertex AI Agent Engine** (eliminating serialization headaches) or **Google Cloud Run**.
- **Infrastructure as Code (S3 Day 17, *Infrastructure as Code: Terraform & Cloud Build CI/CD*):** Pairs Terraform with Cloud Build to package agent containers and declaratively deploy Agent Runtimes, SPIFFE identities, and Agent Gateways.
- **Built-in IDE & observability scaffolding (S1 Days 05–06):** Agent Starter Pack ships zero-config Cloud Trace, Log Analytics, and BigQuery integration alongside IDE context for Antigravity, Gemini CLI, Cursor, and Firebase Studio.

### 3.2 Pre-Merge Proof & Topology Safety
- **CodeMender (S3 Day 25, *CodeMender: Fix Vulnerable Code Before It Merges*):** Scans every pull request, **proves each finding with a sandboxed exploit**, and commits a reviewed patch before merge—replacing speculative static warnings with reproducible execution evidence.
- **App Topology checks (S3 Day 23, *Agent Topology: See What Breaks Before You Delete a Tool*):** Queries live topology to map which agents are bound to an MCP server and actively calling it before shipping a breaking change.

### 3.3 Durability, Batch Scale, and Deterministic Cost Routing
- **Durable execution (S1 Day 23, *Durable, Resilient Agents with Google ADK + Restate*):** Prevents fragile agent crashes by persisting execution state so workflows survive failures and can pause for days without losing context.
- **Asynchronous 10k-scale orchestration (S2 Day 24, *Batch Processing: Scale to 10k with ADK*):** Shifts high-volume workloads from interactive loops to an **Agent as Orchestrator** pattern backed by the **Gemini Batch API**.
- **Cost caps and zero-LLM model routing (S3 Days 28–29):** Caps agent loops, Cloud Run instances, and project spend (S3 Day 28), and routes incoming requests across tiered Gemini models using a **deterministic ADK `FunctionNode` heuristic** over structured metadata with **zero LLM calls in the router** (S3 Day 29).
- **Autonomous operations fleet (S3 Day 31):** Combines ADK, A2A, WebMCP, and Cloud Run into a self-monitoring engineering fleet.

---

## 4. Evidence Boundaries & Open Tensions

1. **Inspection scope:** Grounded in complete reads of `raw-digests/s4-day04.md` and `raw-digests/s4-day02.md`, plus complete index reads of `seasons/season-1-index.md`, `seasons/season-2-index.md`, and `seasons/season-3-index.md`. Companion YouTube sessions linked from `s4-day04.md` (*Software Factory*, *27m production roadmap*, *Harness Engineering Explained*) were not transcribed locally; only titles, presenters, durations, and framing explicitly present in `s4-day04.md` are cited.
2. **Orchestration overhead vs. prototype speed:** Multi-stage harnesses, Terraform/Cloud Build pipelines, Restate durability, and parallel test suites require upfront engineering investment; small one-off exploratory scripts rarely justify full factory machinery until code enters a shared production repository.
3. **What the source does not establish:** The inspected digests do not report empirical defect-reduction percentages for CodeMender or Software Factory pipelines, nor do they benchmark exact cost savings of `FunctionNode` routing across real enterprise traffic distributions.

---

# How do you stop a coding assistant from shipping one-shot junk into production?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** plan, loop, proof, checkpoint, cap, router

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why does asking an assistant to write an app in one go produce fragile junk, while a structured software factory ships reliable code?

A single unverified draft has almost no proof that it works in real life. A software factory starts with a clear plan, runs unit and browser checks inside a bounded retry loop, and demands reproducible proof before code merges. In production, a saved checkpoint survives crashes, a spend cap stops runaway retries, and a fast router picks the right model size. This answer changes for a throwaway personal script that never enters shared production.

## 5-Rung Why-Ladder (Fundamental Limit: `sample_support`)
1. **What changed:** Engineering shifts from single-shot code generation to a Software Factory harness: upfront planning, progressive-disclosure skills, parallel unit and browser verification with retry caps in ADK graph workflows, sandboxed exploit proofs (CodeMender), topology checks, Terraform/Cloud Build CI/CD, durable execution (Restate), batch orchestration, and zero-LLM deterministic model routing.
2. **Why it helps:** Each stage converts hopeful single-pass guesses into empirical execution evidence—verifying builds, browser behavior, security exploits, dependency impact, and crash recovery before and after deployment.
3. **Why that matters:** It overcomes scarce sample_support: one unverified generation provides only a single fragile sample of behavior, whereas parallel checks, reproducible exploit proofs, and durable state checkpoints back every shipped change with repeatable verification evidence.
4. **Simple picture:** An aircraft plant does not glue a plane together in one guess and fly it; it follows blueprints, tests wings and electronics in parallel rigs, proves every safety fix under load, and logs every part before takeoff.
5. **What would disprove it:** If single-shot unverified code generation matches a harness-backed Software Factory in pre-merge defect rate, browser pass rate, security vulnerability rate, and crash recovery across production repositories, the sample-support explanation is disproved.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** A commercial bakery using standardized recipes, oven temperature checks, batch timers, and taste tests on every lot rather than eyeballing ingredients once and shipping straight to stores.
- **Where the analogy breaks:** Physical bakery ingredients obey stable chemistry every day, whereas production software factories face changing upstream APIs, tool topology dependencies, and variable per-request model costs that require live topology checks and dynamic model routing.
- **Boundary / counterexample:** Factory harnesses and declarative deployment pipelines carry upfront setup and maintenance cost; teams building quick throwaway prototypes pay unnecessary friction if they enforce full production CI/CD before validating whether the task is worth automating.
- **Transfer puzzle:** A startup uses an AI coding assistant to generate 20 pull requests a day directly into production without retry caps, browser tests, security exploit checks, or durable workflow state, while sending every trivial and complex request to its largest model. *Which production failures will compound first, and which Software Factory stages stop them?*
  - *Strong answer:* Identifies thin sample support (unverified single-shot code causing silent UI/security regressions), unbounded retry cost, crash fragility, and wasted model spend; prescribes parallel unit/browser checks with retry caps, sandboxed security proofs (CodeMender), durable execution checkpoints, and deterministic zero-LLM model routing.
  - *Common misconception:* Assumes upgrading to a bigger foundation model alone will eliminate broken pull requests, server crash losses, and runaway token bills without harness engineering.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **Software Factory & AI Harness** (the surrounding software loop that supplies context, tools, parallel test checks, retry caps, and permissions), **ADK Graph Workflows & Progressive-Disclosure SKILL.md** (parallel unit/browser check loops with retry caps and on-demand instruction modules), **CodeMender & App Topology** (pre-merge sandboxed exploit proof for vulnerabilities and live dependency mapping before deleting tools), **Durable Execution (ADK + Restate) & Terraform/Cloud Build IaC** (crash-surviving workflow checkpoints paired with repeatable declarative cloud deployment), **Deterministic FunctionNode Model Routing & Gemini Batch API** (a zero-LLM metadata router for cost control and asynchronous orchestration for 10k-scale workloads)
- **Source:** `knowledge/google-advent-of-agents/research/deep-surveys/08-software-factories-and-production-deployment.md` (SHA-256: `63948c23846450ab…`)
- **What proof does not establish:** Does not establish measured defect-reduction percentages for CodeMender or Software Factory pipelines or exact dollar savings from FunctionNode routing, because those benchmark figures are not published in the inspected digests.
