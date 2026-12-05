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
