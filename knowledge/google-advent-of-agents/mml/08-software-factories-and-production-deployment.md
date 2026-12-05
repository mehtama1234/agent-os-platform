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
