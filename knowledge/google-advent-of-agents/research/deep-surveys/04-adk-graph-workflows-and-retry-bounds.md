# Deep Survey 04: ADK Graph Workflows, Parallel Checks, and Retry Bounds

- **Theme ID:** `04-adk-graph-workflows-and-retry-bounds`
- **Fundamental Limit:** `feedback_or_delay`
- **Primary Ingested Sources:**
  - `knowledge/google-advent-of-agents/raw-digests/s4-day04.md` (SHA-256: `bc586b05fc0572d69218dd2260c141fa05ccf3d95544f86567a8ce603eadd502`, `complete_source_read`)
  - `knowledge/google-advent-of-agents/raw-digests/mcp.json` (SHA-256: `c56a0e6f7d391c23c858f4a5228bcf4a0ef1d5adf0343f7899504536e034f374`, `selected_sections_read`)
  - `knowledge/google-advent-of-agents/seasons/season-2-index.md` (SHA-256: `3ac762d2d324c5f40e185220bbfb20da3556a3d5a7ec301e78b062f92ee10011`, `complete_source_read`) — S2 Days 08–14 & 24
  - `knowledge/google-advent-of-agents/seasons/season-3-index.md` (SHA-256: `5269ca6b29c64bc6be9ea95b82fcfe69628bef9e67b45c8f53f5f048674de437`, `complete_source_read`) — S3 Days 28–29

## 1. Problem Statement: Unconstrained Loops, Serial Latency, and Runaway Retries
Giving an AI text model an open-ended "keep trying until tests pass" loop creates two production failure modes:
1. **Serial verification delay:** Running independent checks (such as unit tests and browser tests) one after another stretches wall-clock feedback time and slows every revision cycle.
2. **Runaway retry oscillation:** When a test fails due to a broken environment, missing permission, or misunderstanding, an unbounded loop repeatedly edits code and re-runs tools—burning tokens, hammering downstream APIs, and never converging.

## 2. Explicit Graph Workflows & Multi-Agent Control Topologies
Season 4 Day 04 (`raw-digests/s4-day04.md`, chapter `04:23`) and Season 2 Days 08–14 replace free-form AI text model control flow with **explicit ADK graph workflows**:
- **Parallel Fanout & Aggregation (S2 Day 10, S4 Day 04 `04:23`):** Independent checks—specifically unit tests and browser tests in S4 Day 04—run concurrently in parallel branches and merge their outputs via state interpolation before the next revision decision.
- **Bounded Refinement Loops (S2 Days 12–13, S4 Day 04 `04:23`):** ADK's `LoopAgent` (Generator-Critic) and graph workflows enforce **strict retry limits** in code. Once the retry counter hits its ceiling, the harness halts execution or escalates to a human rather than looping forever.
- **Deterministic Pipeline & Dispatch Primitives (S2 Days 08, 09, 11, 14):** Sequential agents enforce fixed stage ordering; Coordinator/Dispatcher and Hierarchical Decomposition (`AgentTool`) route work to specialists; Human-in-the-Loop breakpoints pause before sensitive external actions.
- **Deterministic Model Routing with Zero AI Text Model Calls & Spend Caps (S3 Days 28–29):** S3 Day 29 routes incoming requests across tiered Gemini models using a deterministic ADK `FunctionNode` heuristic over structured metadata—**with zero AI text model calls in the router**—while S3 Day 28 pairs per-task cost telemetry with hard caps on agent loops, Cloud Run instances, and project spend.
- **Asynchronous Batch Orchestration (S2 Day 24):** High-volume jobs (10k scale) shift from interactive synchronous loops to an Agent-as-Orchestrator pattern backed by the Gemini Batch API.

## 3. Mechanism & Fundamental Limit (`feedback_or_delay`)
- **What changes:** Control over branching, parallel test execution, retry termination, and model-tier routing moves from open-ended AI text model decisions into an explicit ADK workflow graph with parallel edges, deterministic `FunctionNode` routers, and hard retry counters.
- **Why it helps:** Independent verification checks finish in the time of the slowest branch rather than the sum of all branches, deterministic routing removes extra AI text model router hops, and hard retry caps terminate non-converging feedback loops before they waste budget.
- **Why it bottoms out at `feedback_or_delay`:** Closed-loop systems are governed by feedback latency and stability. Parallelizing independent checks shortens feedback delay per iteration, while strict retry caps damp unstable error loops when feedback stops producing progress.

## 4. Failure Modes & Boundaries
- **Hidden shared state in parallel branches:** Running unit tests and browser tests concurrently against the same mutable database or filesystem directory causes race conditions and flaky failures; parallel branches must isolate state or use synthetic fixtures.
- **Retry cap set too low or too high:** A cap of 1 stops valid self-correction after a trivial syntax error; a cap of 50 allows silent token burn when a dependency is down.
- **Brittle routing heuristics:** A deterministic `FunctionNode` router with zero AI text model calls (S3 Day 29) requires clean structured metadata; if task complexity is not reflected in metadata, simple heuristics can under-route hard tasks to small models.

## 5. Evidence Boundaries
- Parallel unit/browser checks and strict retry limits are directly verified in `raw-digests/s4-day04.md` (lines 45, 57).
- Deterministic `FunctionNode` routing (zero AI text model calls) and loop/instance/spend caps are verified in `seasons/season-3-index.md` (Days 28–29) and `raw-digests/mcp.json` (lines 694–719).
- Specific wall-clock speedup numbers or optimal retry thresholds depend on workload and are not claimed beyond the inspected sources.
