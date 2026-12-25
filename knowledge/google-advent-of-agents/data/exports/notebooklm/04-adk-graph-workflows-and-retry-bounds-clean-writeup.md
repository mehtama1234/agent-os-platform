# ADK Graph Workflows, Parallel Checks, and Retry Bounds — Clean Companion Writeup

> **Domain:** `google-advent-of-agents` · **Fundamental Limit:** `feedback_or_delay` · **Status:** `draft_awaiting_meaning_review`

## Plain-Language Takeaway
**Puzzle:** Why does telling an agent to keep fixing a bug until all tests pass lead to slow runs and runaway bills?

Running checks one by one makes every fix wait too long, and an open loop without a stop rule burns budget when a problem is stuck. Putting checks on fixed tracks with parallel lanes and a hard retry limit delivers fast results and halts hopeless loops. This answer changes when a task needs only a single fast check with no retries.

## Deep Why Chain: From Symptom to Root Limit
1. **What changed:** Execution control moved from an open-ended AI text model retry prompt into an explicit ADK workflow graph that runs independent unit and browser checks in parallel, enforces strict retry counters in code, and routes model tiers with a deterministic `FunctionNode` that makes zero AI text model calls.
2. **Why it helps:** Independent tests finish in the time of the slowest branch rather than their sum, deterministic routing avoids extra AI text model calls on every request, and hard retry caps halt non-converging error loops before tokens and API calls spiral.
3. **Why that matters:** Closed-loop repair is constrained by how long each feedback cycle takes and whether noisy failures cause endless oscillation; parallel checks shorten feedback delay while retry caps damp runaway loops.
4. **Simple picture:** Think of a car inspection station where brakes and lights are checked in two side-by-side lanes at once, and a car that fails three times is pulled off the line for a mechanic instead of circling forever.
5. **What would disprove it:** Inject a deliberately unfixable environment error (such as a revoked API key) into a coding task; if an uncapped serial loop finishes faster and spends less than a parallel graph with a retry cap of 3, the graph bounds are counterproductive.

## Everyday Example & Where It Stops
- **Familiar example:** A bakery runs oven temperature checks and frosting quality checks at the same time, and stops a batch after two failed tries so it does not waste a whole sack of flour.
- **Where it breaks:** In a bakery, two inspectors checking the same cake rarely corrupt each other's workspace, whereas parallel software tests that share one mutable database or temp folder can collide and trigger false failures unless isolated.

## Active-Recall Transfer Check
- **Scenario:** A data pipeline agent must validate a nightly CSV export against schema checks, row-count checks, and downstream dashboard rendering, and automatically retries whenever any check fails with no cap.
- **Question:** *What happens when the upstream dashboard service has an outage at 2 a.m., and what two workflow changes prevent slow runs and runaway bills?*
- **Strong answer:** Predicts that the agent will loop all night burning tokens against an unfixable outage, and specifies running independent schema/row-count/dashboard checks in parallel isolated lanes plus enforcing a hard software retry limit that stops and alerts an on-call human.
- **Common misconception:** Assumes the model will recognize an external outage on its own and cleanly terminate without a code-enforced retry counter.
