# Frontier Source 04: ADK Graph Workflows, Parallel Checks, Retry Bounds, and Deterministic Routing

- **Primary Ingested Anchors:**
  - `knowledge/google-advent-of-agents/raw-digests/s4-day04.md` (SHA-256: `bc586b05fc0572d69218dd2260c141fa05ccf3d95544f86567a8ce603eadd502`, `complete_source_read`)
  - `knowledge/google-advent-of-agents/raw-digests/mcp.json` (SHA-256: `c56a0e6f7d391c23c858f4a5228bcf4a0ef1d5adf0343f7899504536e034f374`, `selected_sections_read`)
  - `knowledge/google-advent-of-agents/seasons/season-2-index.md` (SHA-256: `3ac762d2d324c5f40e185220bbfb20da3556a3d5a7ec301e78b062f92ee10011`, `complete_source_read`) — S2 Days 08–14 (Multi-Agent Patterns), S2 Day 24 (Batch Processing)
  - `knowledge/google-advent-of-agents/seasons/season-3-index.md` (SHA-256: `5269ca6b29c64bc6be9ea95b82fcfe69628bef9e67b45c8f53f5f048674de437`, `complete_source_read`) — S3 Day 28 (Cost & Token Controls), S3 Day 29 (Dynamic Model Routing)
- **Fundamental Limit:** `feedback_or_delay`

## 1. Core Thesis from Inspected Sources

Season 4 Day 04 (`raw-digests/s4-day04.md`, chapter `04:23`) and Seasons 2–3 show that reliable agent orchestration replaces unconstrained free-form AI text model loops with **explicit workflow graphs and deterministic control boundaries**:
- **Parallel checks & strict retry caps (S4 Day 04):** ADK graph workflows execute independent verification steps—such as unit tests and browser tests—concurrently, aggregate their results, and enforce hard retry limits so a failing loop stops or escalates to a human rather than burning tokens indefinitely.
- **Canonical multi-agent control topologies (S2 Days 08–14):**
  - Sequential pipelines (Day 08) for deterministic handoffs.
  - Coordinator/Dispatcher routing (Day 09) and Hierarchical Decomposition via `AgentTool` (Day 11).
  - Parallel Fanout and State Interpolation (Day 10) to cut wall-clock latency on independent grounded subtasks.
  - Generator-Critic `LoopAgent` (Day 12) and Iterative Refinement (Day 13) for bounded self-correction.
  - Human-in-the-Loop approval breakpoints (Day 14) before sensitive actions.
- **Deterministic zero-model routing & cost caps (S3 Days 28–29):** S3 Day 29 routes requests across tiered Gemini models using a deterministic ADK `FunctionNode` heuristic over structured metadata—**with zero AI text model calls in the router**—while S3 Day 28 pairs per-task cost telemetry with hard caps on agent loops, Cloud Run instances, and project spend.
- **Asynchronous batch orchestration (S2 Day 24):** Shifts high-volume workloads (10k scale) from interactive turn-by-turn loops to an Agent-as-Orchestrator pattern over the Gemini Batch API.

## 2. Three-Lens Synthesis

### Academia Signal
Control theory and distributed systems show that closed-loop feedback without damping or termination bounds oscillates or diverges under noisy error signals. Separating deterministic control flow (DAGs, fan-out/fan-in, retry counters) from variable-output step generators bounds tail latency and prevents unbounded error amplification.

### Industrial Lab Signal
ADK elevates workflow structure to first-class primitives (`Sequential`, `Parallel`, `LoopAgent`, `FunctionNode`, graph workflows, and Batch API orchestration) so engineers decide in code which edges are deterministic and where variable-output reasoning is permitted.

### Industry Production Signal
In production, unconstrained ReAct-style loops produce two acute operational failures: (1) serializing independent checks inflates wall-clock latency, and (2) un-capped retries against broken tools or flaky environments trigger runaway token burn and backend DDoS (addressed by S3 Day 20 Agent Gateway + Apigee and S3 Day 28 loop/spend caps).

## 3. Gap Diagnosis
Many agent frameworks default to giving an AI text model full control over routing, branching, and stopping. Advent of Agents S2–S4 demonstrates the opposite production rule: **use deterministic code for control flow, parallel fan-out, retry bounds, and tiered model routing, and reserve the AI text model for bounded semantic steps.**

## 4. Evidence Boundaries
- Parallel unit/browser checks and retry limits are directly verified in `raw-digests/s4-day04.md` (lines 45, 57).
- Zero-model `FunctionNode` routing and loop/billing caps are verified in `seasons/season-3-index.md` (Days 28–29) and `raw-digests/mcp.json` (lines 694–719).
- Specific latency benchmarks or retry-count defaults are not included in the ingested markdown digests.
