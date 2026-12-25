# How do you stop a coding assistant from shipping one-shot junk into production?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** plan, loop, proof, checkpoint, cap, router

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why does asking an assistant to write an app in one go produce fragile junk, while a structured software factory ships reliable code?

A single unverified draft gives almost no proof that it works in real life. A software factory starts with a clear plan, runs unit and browser checks in a bounded retry loop, and demands reproducible proof before code merges. In production, a saved checkpoint survives crashes, a spend cap stops runaway retries, and a fast router picks the right model size. This answer changes for a throwaway personal script that never enters shared production.

## 5-Rung Why-Ladder (Fundamental Limit: Narrow Tries)
1. **What changed:** Engineering shifts from single-shot code generation to a Software Factory harness. It combines upfront planning, progressive skills, parallel unit and browser checks with retry caps, sandboxed exploit proofs (CodeMender), topology checks, Terraform/Cloud Build CI/CD, durable execution (Restate), batch runs, and deterministic model routing with zero AI text model calls.
2. **Why it helps:** Each stage turns hopeful single-pass guesses into empirical execution evidence. It verifies builds, browser behavior, security fixes, dependency impact, and crash recovery before and after deployment.
3. **Why that matters:** This overcomes the **Narrow Tries** limit. One unverified generation provides only a single fragile sample of behavior, whereas parallel checks, reproducible exploit proofs, and durable state checkpoints back every shipped change with repeatable evidence.
4. **Simple picture:** Before a pull request merges, the factory runs unit tests and browser checks in parallel with a 3-try cap, verifies a security patch against a live exploit in a sandbox, and saves Restate checkpoints so crashes resume cleanly.
5. **What would disprove it:** Compare single-shot unverified code generation against a harness-backed Software Factory across production repositories. If single-shot drafts match the factory in pre-merge defect rate, browser pass rate, security vulnerability rate, and crash recovery, the **Narrow Tries** explanation is disproved.

## Layer 2 — Real-World Example, Break Point & Transfer Check
- **Real-world example:** Release engineering teams run automated builds, integration tests, security scanners, and canary rollbacks before promoting any commit to production. A Software Factory wraps an AI coding agent in those exact same verification stages.
- **Where a Simple Mental Model Breaks Down:** Static build pipelines assume stable dependencies and fixed compute cost per commit. Production agent factories face changing upstream APIs, tool topology dependencies, and variable per-request model costs that require live topology checks and dynamic model routing.
- **Boundary / counterexample:** Factory harnesses and declarative deployment pipelines carry upfront setup and maintenance cost. Teams building quick throwaway prototypes pay extra friction if they enforce full production CI/CD before validating whether the task is worth automating.
- **Transfer puzzle:** A startup lets an AI coding assistant open 20 pull requests a day directly into production with no retry caps, browser tests, security exploit checks, or durable workflow state. It also routes every trivial and complex request to its largest model. *Which production failures will compound first, and which Software Factory stages stop them?*
  - *Strong answer:* Unverified single-shot code causes silent UI and security regressions, unbounded loops inflate bills, crashes lose work, and flat routing wastes model spend. The fixes are parallel unit and browser checks with retry caps, sandboxed security proofs (CodeMender), durable execution checkpoints, and deterministic model routing with zero AI text model calls.
  - *Common misconception:* Upgrading to a bigger foundation model alone eliminates broken pull requests, server crash losses, and runaway token bills without harness engineering.

## Layer 3 — Technical Names & Provenance
- **Technical names:**
  - **Software Factory & AI Harness:** The surrounding software loop that supplies context, tools, parallel test checks, retry caps, and permissions.
  - **ADK Graph Workflows & Progressive-Disclosure `SKILL.md`:** Parallel unit and browser check loops with retry caps and on-demand instruction modules.
  - **CodeMender & App Topology:** Pre-merge sandboxed exploit proof for vulnerabilities and live dependency mapping before deleting tools.
  - **Durable Execution (ADK + Restate) & Terraform/Cloud Build IaC:** Crash-surviving workflow checkpoints paired with repeatable declarative cloud deployment.
  - **Deterministic `FunctionNode` Model Routing & Gemini Batch API:** A metadata router using zero AI text model calls for cost control and asynchronous orchestration for 10k-scale workloads.
- **Source:** `knowledge/google-advent-of-agents/research/deep-surveys/08-software-factories-and-production-deployment.md` (SHA-256: `63948c23846450ab…`)
- **What proof does not establish:** The inspected digests do not publish measured defect-reduction percentages for CodeMender or Software Factory pipelines. They also do not report exact dollar savings from `FunctionNode` routing.
