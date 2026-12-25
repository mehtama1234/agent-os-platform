# ADK Graph Workflows, Parallel Checks, and Retry Bounds

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** tracks, lanes, limit, wait, stop

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why does telling an agent to keep fixing a bug until all tests pass lead to slow runs and runaway bills?

Running checks one by one makes every fix wait too long. An open loop without a stop rule burns budget when a problem is stuck. Putting checks on fixed tracks with parallel lanes and a hard retry limit returns fast results and halts hopeless loops. This answer changes when a task needs only a single fast check with no retries.

## 5-Rung Why-Ladder (Fundamental Limit: Late Signal)
1. **What changed:** Execution control moved from an open-ended model retry prompt into an explicit ADK workflow graph. That graph runs independent unit and browser checks in parallel, enforces strict retry counters in code, and routes model tiers with a deterministic `FunctionNode` using zero AI text model calls.
2. **Why it helps:** Independent tests finish in the time of the slowest branch rather than their sum. Deterministic routing avoids extra model calls on every request. Hard retry caps halt non-converging error loops before tokens and API calls spiral.
3. **Why that matters:** Closed-loop repair depends on how fast each feedback cycle finishes and whether noisy failures cause endless looping. Parallel checks cut feedback delay, while code retry caps stop runaway loops.
4. **Simple picture:** After an agent edits a web form, the workflow graph launches unit tests and headless browser checks at the same time in isolated workspaces. A code counter stops the loop after 3 failed tries and hands the logs to a developer.
5. **What would disprove it:** Inject an unfixable environment error, such as a revoked API key, into a coding task. If an uncapped serial loop finishes faster and spends less than a parallel graph with a retry cap of 3, the graph bounds are counterproductive.

## Layer 2 — Real-World Example, Break Point & Transfer Check
- **Real-world example:** A modern CI pipeline runs linting, unit tests, and UI tests in parallel containers, then cancels the job after a fixed retry count if an external dependency is down. ADK graph workflows enforce that same structure around agent edits.
- **Where a Simple Mental Model Breaks Down:** Parallel checks only stay independent when each branch has its own workspace. Parallel software tests that share one mutable database or temp folder collide and trigger false failures unless isolated.
- **Boundary / counterexample:** Parallel branches fail if they mutate shared state without isolation. Setting the retry limit too low, such as 1, can also abort fixes that would succeed on the second pass.
- **Transfer puzzle:** A data pipeline agent validates a nightly CSV export against schema checks, row-count checks, and downstream dashboard rendering. It retries automatically whenever any check fails with no cap. *What happens when the upstream dashboard service has an outage at 2 a.m., and what two workflow changes prevent slow runs and runaway bills?*
  - *Strong answer:* The agent will loop all night burning tokens against an unfixable outage. Running independent schema, row-count, and dashboard checks in parallel isolated lanes cuts wait time, and a hard software retry limit stops the loop and alerts an on-call human.
  - *Common misconception:* The model will recognize an external outage on its own and stop cleanly without a code-enforced retry counter.

## Layer 3 — Technical Names & Provenance
- **Technical names:**
  - **ADK Graph Workflow:** The code-defined tracks controlling sequential stages, parallel lanes, and bounded loops.
  - **Parallel Fanout & State Interpolation:** Running independent checks in parallel lanes and merging their results into shared workflow state.
  - **Retry Bound / `LoopAgent` Cap:** The hard software limit that forces a stop or human handoff after repeated failures.
  - **Deterministic `FunctionNode` Router:** A code rule that picks the model tier from structured metadata with zero model router calls.
- **Source:** `raw-digests/s4-day04.md` (SHA-256: `bc586b05fc0572d6…`)
- **What proof does not establish:** The ingested digests establish the ADK graph, parallel fanout, retry-cap, and deterministic routing (zero AI text model calls) architecture. They do not publish specific wall-clock speedup numbers or universal retry-cap constants.
