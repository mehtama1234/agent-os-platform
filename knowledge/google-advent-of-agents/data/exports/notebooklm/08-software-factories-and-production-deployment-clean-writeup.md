# How do you stop a coding assistant from shipping one-shot junk into production? — Clean Companion Writeup

> **Domain:** `google-advent-of-agents` · **Fundamental Limit:** `sample_support` · **Status:** `draft_awaiting_meaning_review`

## Plain-Language Takeaway
**Puzzle:** Why does asking an assistant to write an app in one go produce fragile junk, while a structured software factory ships reliable code?

A single unverified draft has almost no proof that it works in real life. A software factory starts with a clear plan, runs unit and browser checks inside a bounded retry loop, and demands reproducible proof before code merges. In production, a saved checkpoint survives crashes, a spend cap stops runaway retries, and a fast router picks the right model size. This answer changes for a throwaway personal script that never enters shared production.

## Deep Why Chain: From Symptom to Root Limit
1. **What changed:** Engineering shifts from single-shot code generation to a Software Factory harness: upfront planning, progressive-disclosure skills, parallel unit and browser verification with retry caps in ADK graph workflows, sandboxed exploit proofs (CodeMender), topology checks, Terraform/Cloud Build CI/CD, durable execution (Restate), batch orchestration, and deterministic model routing with zero AI text model calls.
2. **Why it helps:** Each stage converts hopeful single-pass guesses into empirical execution evidence—verifying builds, browser behavior, security exploits, dependency impact, and crash recovery before and after deployment.
3. **Why that matters:** It overcomes thin test coverage: one unverified generation provides only a single fragile sample of behavior, whereas parallel checks, reproducible exploit proofs, and durable state checkpoints back every shipped change with repeatable verification evidence.
4. **Simple picture:** An aircraft plant does not glue a plane together in one guess and fly it; it follows blueprints, tests wings and electronics in parallel rigs, proves every safety fix under load, and logs every part before takeoff.
5. **What would disprove it:** If single-shot unverified code generation matches a harness-backed Software Factory in pre-merge defect rate, browser pass rate, security vulnerability rate, and crash recovery across production repositories, the sample-support explanation is disproved.

## Everyday Example & Where It Stops
- **Familiar example:** A commercial bakery using standardized recipes, oven temperature checks, batch timers, and taste tests on every lot rather than eyeballing ingredients once and shipping straight to stores.
- **Where it breaks:** Physical bakery ingredients obey stable chemistry every day, whereas production software factories face changing upstream APIs, tool topology dependencies, and variable per-request model costs that require live topology checks and dynamic model routing.

## Active-Recall Transfer Check
- **Scenario:** A startup uses an AI coding assistant to generate 20 pull requests a day directly into production without retry caps, browser tests, security exploit checks, or durable workflow state, while sending every trivial and complex request to its largest model.
- **Question:** *Which production failures will compound first, and which Software Factory stages stop them?*
- **Strong answer:** Identifies thin sample support (unverified single-shot code causing silent UI/security regressions), unbounded retry cost, crash fragility, and wasted model spend; prescribes parallel unit/browser checks with retry caps, sandboxed security proofs (CodeMender), durable execution checkpoints, and deterministic model routing with zero AI text model calls.
- **Common misconception:** Assumes upgrading to a bigger foundation model alone will eliminate broken pull requests, server crash losses, and runaway token bills without harness engineering.
