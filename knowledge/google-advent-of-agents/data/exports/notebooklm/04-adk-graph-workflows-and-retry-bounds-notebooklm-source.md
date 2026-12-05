# google-advent-of-agents — ADK Graph Workflows, Parallel Checks, and Retry Bounds

# Deep Survey 04: ADK Graph Workflows, Parallel Checks, and Retry Bounds

- **Theme ID:** `04-adk-graph-workflows-and-retry-bounds`
- **Fundamental Limit:** `feedback_or_delay`
- **Primary Ingested Sources:**
  - `knowledge/google-advent-of-agents/raw-digests/s4-day04.md` (SHA-256: `bc586b05fc0572d69218dd2260c141fa05ccf3d95544f86567a8ce603eadd502`, `complete_source_read`)
  - `knowledge/google-advent-of-agents/raw-digests/mcp.json` (SHA-256: `c56a0e6f7d391c23c858f4a5228bcf4a0ef1d5adf0343f7899504536e034f374`, `selected_sections_read`)
  - `knowledge/google-advent-of-agents/seasons/season-2-index.md` (SHA-256: `3ac762d2d324c5f40e185220bbfb20da3556a3d5a7ec301e78b062f92ee10011`, `complete_source_read`) — S2 Days 08–14 & 24
  - `knowledge/google-advent-of-agents/seasons/season-3-index.md` (SHA-256: `5269ca6b29c64bc6be9ea95b82fcfe69628bef9e67b45c8f53f5f048674de437`, `complete_source_read`) — S3 Days 28–29

## 1. Problem Statement: Unconstrained Loops, Serial Latency, and Runaway Retries
Giving an LLM an open-ended "keep trying until tests pass" loop creates two production failure modes:
1. **Serial verification delay:** Running independent checks (such as unit tests and browser tests) one after another stretches wall-clock feedback time and slows every revision cycle.
2. **Runaway retry oscillation:** When a test fails due to a broken environment, missing permission, or misunderstanding, an unbounded loop repeatedly edits code and re-runs tools—burning tokens, hammering downstream APIs, and never converging.

## 2. Explicit Graph Workflows & Multi-Agent Control Topologies
Season 4 Day 04 (`raw-digests/s4-day04.md`, chapter `04:23`) and Season 2 Days 08–14 replace free-form LLM control flow with **explicit ADK graph workflows**:
- **Parallel Fanout & Aggregation (S2 Day 10, S4 Day 04 `04:23`):** Independent checks—specifically unit tests and browser tests in S4 Day 04—run concurrently in parallel branches and merge their outputs via state interpolation before the next revision decision.
- **Bounded Refinement Loops (S2 Days 12–13, S4 Day 04 `04:23`):** ADK's `LoopAgent` (Generator-Critic) and graph workflows enforce **strict retry limits** in code. Once the retry counter hits its ceiling, the harness halts execution or escalates to a human rather than looping forever.
- **Deterministic Pipeline & Dispatch Primitives (S2 Days 08, 09, 11, 14):** Sequential agents enforce fixed stage ordering; Coordinator/Dispatcher and Hierarchical Decomposition (`AgentTool`) route work to specialists; Human-in-the-Loop breakpoints pause before sensitive external actions.
- **Zero-LLM Deterministic Model Routing & Spend Caps (S3 Days 28–29):** S3 Day 29 routes incoming requests across tiered Gemini models using a deterministic ADK `FunctionNode` heuristic over structured metadata—**with zero LLM calls in the router**—while S3 Day 28 pairs per-task cost telemetry with hard caps on agent loops, Cloud Run instances, and project spend.
- **Asynchronous Batch Orchestration (S2 Day 24):** High-volume jobs (10k scale) shift from interactive synchronous loops to an Agent-as-Orchestrator pattern backed by the Gemini Batch API.

## 3. Mechanism & Fundamental Limit (`feedback_or_delay`)
- **What changes:** Control over branching, parallel test execution, retry termination, and model-tier routing moves from open-ended LLM text decisions into an explicit ADK workflow graph with parallel edges, deterministic `FunctionNode` routers, and hard retry counters.
- **Why it helps:** Independent verification checks finish in the time of the slowest branch rather than the sum of all branches, deterministic routing removes extra LLM router hops, and hard retry caps terminate non-converging feedback loops before they waste budget.
- **Why it bottoms out at `feedback_or_delay`:** Closed-loop systems are governed by feedback latency and stability. Parallelizing independent checks shortens feedback delay per iteration, while strict retry caps damp unstable error loops when feedback stops producing progress.

## 4. Failure Modes & Boundaries
- **Hidden shared state in parallel branches:** Running unit tests and browser tests concurrently against the same mutable database or filesystem directory causes race conditions and flaky failures; parallel branches must isolate state or use synthetic fixtures.
- **Retry cap set too low or too high:** A cap of 1 stops valid self-correction after a trivial syntax error; a cap of 50 allows silent token burn when a dependency is down.
- **Brittle routing heuristics:** A zero-LLM `FunctionNode` router (S3 Day 29) requires clean structured metadata; if task complexity is not reflected in metadata, simple heuristics can under-route hard tasks to small models.

## 5. Evidence Boundaries
- Parallel unit/browser checks and strict retry limits are directly verified in `raw-digests/s4-day04.md` (lines 45, 57).
- Zero-LLM `FunctionNode` routing and loop/instance/spend caps are verified in `seasons/season-3-index.md` (Days 28–29) and `raw-digests/mcp.json` (lines 694–719).
- Specific wall-clock speedup numbers or optimal retry thresholds depend on workload and are not claimed beyond the inspected sources.

---

# ADK Graph Workflows, Parallel Checks, and Retry Bounds

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** tracks, lanes, limit, wait, stop

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why does telling an agent to keep fixing a bug until all tests pass lead to slow runs and runaway bills?

Running checks one by one makes every fix wait too long, and an open loop without a stop rule burns budget when a problem is stuck. Putting checks on fixed tracks with parallel lanes and a hard retry limit delivers fast results and halts hopeless loops. This answer changes when a task needs only a single fast check with no retries.

## 5-Rung Why-Ladder (Fundamental Limit: `feedback_or_delay`)
1. **What changed:** Execution control moved from an open-ended LLM retry prompt into an explicit ADK workflow graph that runs independent unit and browser checks in parallel, enforces strict retry counters in code, and routes model tiers with a deterministic zero-LLM `FunctionNode`.
2. **Why it helps:** Independent tests finish in the time of the slowest branch rather than their sum, deterministic routing avoids extra LLM calls on every request, and hard retry caps halt non-converging error loops before tokens and API calls spiral.
3. **Why that matters:** Closed-loop repair is constrained by how long each feedback cycle takes and whether noisy failures cause endless oscillation; parallel checks shorten feedback delay while retry caps damp runaway loops.
4. **Simple picture:** Think of a car inspection station where brakes and lights are checked in two side-by-side lanes at once, and a car that fails three times is pulled off the line for a mechanic instead of circling forever.
5. **What would disprove it:** Inject a deliberately unfixable environment error (such as a revoked API key) into a coding task; if an uncapped serial loop finishes faster and spends less than a parallel graph with a retry cap of 3, the graph bounds are counterproductive.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** A bakery runs oven temperature checks and frosting quality checks at the same time, and stops a batch after two failed tries so it does not waste a whole sack of flour.
- **Where the analogy breaks:** In a bakery, two inspectors checking the same cake rarely corrupt each other's workspace, whereas parallel software tests that share one mutable database or temp folder can collide and trigger false failures unless isolated.
- **Boundary / counterexample:** Parallel branches fail if they mutate shared state without isolation, and setting the retry limit too low (such as 1) can abort fixes that would succeed on the second pass.
- **Transfer puzzle:** A data pipeline agent must validate a nightly CSV export against schema checks, row-count checks, and downstream dashboard rendering, and automatically retries whenever any check fails with no cap. *What happens when the upstream dashboard service has an outage at 2 a.m., and what two workflow changes prevent slow runs and runaway bills?*
  - *Strong answer:* Predicts that the agent will loop all night burning tokens against an unfixable outage, and specifies running independent schema/row-count/dashboard checks in parallel isolated lanes plus enforcing a hard software retry limit that stops and alerts an on-call human.
  - *Common misconception:* Assumes the model will recognize an external outage on its own and cleanly terminate without a code-enforced retry counter.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **ADK Graph Workflow** (the code-defined tracks controlling sequential stages, parallel lanes, and bounded loops), **Parallel Fanout & State Interpolation** (running independent checks in parallel lanes and merging their results into shared workflow state), **Retry Bound / `LoopAgent` Cap** (the hard software limit that forces a stop or human handoff after repeated failures), **Deterministic `FunctionNode` Router** (a code rule that picks the model tier from structured metadata with zero LLM router calls)
- **Source:** `raw-digests/s4-day04.md` (SHA-256: `bc586b05fc0572d6…`)
- **What proof does not establish:** The ingested digests establish the ADK graph, parallel fanout, retry-cap, and zero-LLM routing architecture, but do not publish specific wall-clock speedup numbers or universal retry-cap constants.
