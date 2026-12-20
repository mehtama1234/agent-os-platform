# From Prompts to Proof-Carrying Agent Systems

*A First-Principles Blueprint for AI Agents (CMU 11-768 & 2026 Frontier)*

- **Audience:** Conference Keynote / Systems & AI Engineering Track
- **Total Slides:** 16
- **Schema Version:** `conference-deck/v1` (`knowledge/cmu-11768/conference-deck.json`)
- **Companion Whitepaper:** [`knowledge/cmu-11768/WHITEPAPER.md`](WHITEPAPER.md)

---

## Slide 01 — From Prompts to Proof-Carrying Agent Systems

**Act I · The Big Picture** · *Keynote Opening · CMU 11-768 & 2026 Frontier*

> **Headline Thesis:** Dependable agents are not giant prompts; they are four-plane operating systems bounded by six physical, statistical, and human limits.

**Key Stat:** `4 Planes · 6 Limits` — End-to-End Agent OS  
**Visual Type:** `hero_25d`

![Slide 01: From Prompts to Proof-Carrying Agent Systems](/illustrations/big-picture-4plane-os-25d.jpg)

- An AI agent wraps a frozen model inside an observe-act-verify loop with tools, state, and hard isolation.
- Single-turn chat demos hide multi-turn prefill costs, compounding errors, and human review bottlenecks.
- Every reliable agent architecture separates Execution, Verification, Learning Flywheel, and Human-Agent Control.

**Deep-Why Callout:** *Why do teams that treat agents as prompt-writing exercises hit a wall the moment real tools and multi-step workflows enter production?*

<details>
<summary>Speaker Notes</summary>

Open with the everyday picture: a base model in a chat box is a consultant sliding one sheet of paper under a door. An agent gives that consultant a desk, tools, a filing cabinet, and a test bench. Walk through the 4-plane isometric diagram to anchor the entire talk before diving into failure modes.
</details>

---

## Slide 02 — Why Single-Turn Demos Mislead: pass@k vs. pass^k

**Act I · The Big Picture** · *The Demo-to-Production Chasm*

> **Headline Thesis:** Capability asks whether one lucky try worked (pass@k); production reliability demands that every consecutive run holds (pass^k).

**Key Stat:** `99.8% vs. 16.8%` — Pass@5 Capability vs. Pass^5 Reliability (p=0.70)  
**Visual Type:** `chart_pass_k`

- At a 70% single-run solve rate (p = 0.70), five-try capability looks comforting: pass@5 = 99.8%.
- Across five consecutive production steps, reliability collapses: pass^5 = 0.70^5 = 16.8% (83.2% failure rate).
- Shipping agents requires promoting changes on repeated-run pass^k stability rather than cherry-picked pass@1 peaks.

**Deep-Why Callout:** *Why can an agent score 99.8% on Pass@5 during development and still fail 83% of five-step production workflows?*

<details>
<summary>Speaker Notes</summary>

Point directly to the divergence curve between pass@k and pass^k. Emphasize Karthik Narasimhan's CMU 11-768 Lecture 22 lesson: benchmarks that only report pass@1 reward lucky peaks and hide run-to-run variance from operators.
</details>

---

## Slide 03 — The 5-Whys Discipline: Fix the Harness Before Retraining Weights

**Act I · The Big Picture** · *First-Principles Method · Harness vs. Weights*

> **Headline Thesis:** Climbing five Why-steps exposes whether a failure belongs to the outer software harness or requires updating model weights.

**Key Stat:** `5 Rungs → 1 Limit` — Causal Diagnosis Before Code or Training  
**Visual Type:** `five_whys_ladder`

- Surface symptoms like 'the model hallucinated' hide structural flaws in tool schemas, context layout, or verifier blind spots.
- Outer-harness fixes ship in hours and enforce hard boundaries that neural network weights cannot guarantee alone.
- Retrain weights via SFT or RL only after the harness captures clean, verified trajectories—then prune stale prompt patches on model upgrades.

**Deep-Why Callout:** *Why solve recurring agent failures in the outer harness first instead of jumping straight to retraining model weights?*

<details>
<summary>Speaker Notes</summary>

Walk the audience down the 5-Rung Why-Ladder: What changed -> Why it helps (no circular buzzwords) -> Which fundamental limit it hits -> Everyday picture -> Disproof test. Connect this to CMU 11-768 Lecture 1 and Sasha Rush's Lecture 23.
</details>

---

## Slide 04 — Six Fundamental Limits Behind Every Agent Failure

**Act II · The Six Fundamental Limits** · *Root-Cause Taxonomy*

> **Headline Thesis:** Every recurring agent failure bottoms out in one of six limits from physics, probability, formal languages, or human cognition.

**Key Stat:** `6 Limits · 23 Lectures` — CMU 11-768 Root-Cause Map  
**Visual Type:** `chart_limits_matrix`

- waiting_or_movement & boundary_constraint: KV-cache prefill recomputation, GPU stragglers, prompt-injection porousness, and many-to-one detokenization.
- incentive_or_proxy_gap & sample_support: rubber-stamp judges, false-positive verifier ceilings, imitation drift, and 5x rerun local-optima traps.
- information & feedback_or_delay: parallel-writer collisions, private protocol drift, 1-bit late rewards, and human comprehension debt.

**Deep-Why Callout:** *Why does no larger base model repeal these six limits, even as single-turn reasoning scores keep rising?*

<details>
<summary>Speaker Notes</summary>

Show how all 23 technical lectures and 27 frontier open problems map cleanly onto these 6 limits. When an engineering team names the exact limit, the right systems fix becomes obvious.
</details>

---

## Slide 05 — Progressive Skills & Ephemeral Sandboxes Outside the Prompt

**Act III · The Four-Plane Agent OS** · *Plane 1 · Execution Harness & Isolation*

> **Headline Thesis:** Prompt text cannot enforce security boundaries, and dumping every manual into turn 1 dilutes attention and burns budget.

**Key Stat:** `38.0% → 1.5%` — Injection Escape Drop Under Defense-in-Depth  
**Visual Type:** `plane1_25d`

![Slide 05: Progressive Skills & Ephemeral Sandboxes Outside the Prompt](/illustrations/plane1-harness-sandbox-25d.jpg)

- Progressive-disclosure SKILL.md catalogs keep compact YAML headers in turn 1 and load guides on demand, cutting 20-skill prompt bloat by 89.6%.
- Skills still require regression audits: CMU 11-768 Lecture 4 (SkillsBench) showed injected skills hurt on 13 of 87 tasks.
- Grammar masks stop syntax crashes, never attacks; ephemeral MicroVMs, least-privilege proxies, and runtime monitors cut escape rates from 38.0% to 1.5%.

**Deep-Why Callout:** *Why do strict JSON grammar masks and polite system-prompt warnings fail against indirect prompt injection?*

<details>
<summary>Speaker Notes</summary>

Highlight the kitchen counter analogy: keep the open flame inside a metal hood (sandbox + credential proxy), not behind a sticky note asking the cook to be careful. Cite lab01, lab03, lab07, and CMU 11-768 Lectures 2, 4, and 13.
</details>

---

## Slide 06 — Immutable KV-Cache Prefix & Prefix-Safe Compaction

**Act III · The Four-Plane Agent OS** · *Plane 1 · Prefill Economics*

> **Headline Thesis:** Mutating a single token near line 1 invalidates the entire GPU KV-cache and forces quadratic prefill recomputation across every turn.

**Key Stat:** `84.6% Savings` — 245k Broken-Prefix vs. 37.8k Cached Tokens  
**Visual Type:** `chart_kv_cache`

- Every turn replays the full prompt prefix; moving timestamps and live counters to the append-only tail preserves KV-cache hits.
- In labs/lab02, keeping an immutable leading prefix drops multi-turn token cost from 245k uncached tokens to 37.8k cached tokens (84.6% savings).
- When trajectories exceed context budgets (e.g., COMPACT_THRESHOLD=6000 in Assignment 1), compact middle turns while pinning system rules verbatim.

**Deep-Why Callout:** *Why does editing one timestamp or counter near the top of an agent prompt multiply token cost across a 30-turn run?*

<details>
<summary>Speaker Notes</summary>

Walk through the KV-cache chart comparing broken-prefix quadratic growth against append-only cached prefill. Note that this is Durable Law #1—it is rooted in transformer attention and memory bandwidth, not model intelligence.
</details>

---

## Slide 07 — Harbor Containerized Verifiers & Mutation-Tested Graders

**Act III · The Four-Plane Agent OS** · *Plane 2 · Verification & Containerized Evals*

> **Headline Thesis:** An automated grader is software that can be gamed; test the verifier itself with oracle runs and deliberate cheats inside isolated containers.

**Key Stat:** `Oracle 1.0 · Mutant 0.0` — Harbor Deterministic Verifier Contract  
**Visual Type:** `plane2_25d`

![Slide 07: Harbor Containerized Verifiers & Mutation-Tested Graders](/illustrations/plane2-harbor-evals-25d.jpg)

- Harbor tasks run inside isolated containers with deterministic checks (such as plot.py and plotted_values.json) separated from the agent workspace.
- Every benchmark task requires an oracle solve.sh proving reward 1.0 before any agent is evaluated against it.
- Mutation tests (forgery, hardcoded, illegible, sum_crates) require both a rejected mutant (reward 0.0) and a broken passing mutant (reward 1.0) to expose verifier gaps.

**Deep-Why Callout:** *Why do public coding and visualization benchmarks stop measuring real capability once agents can inspect tests or exploit grader shortcuts?*

<details>
<summary>Speaker Notes</summary>

Connect directly to CMU 11-768 Assignment 2: students do not just run evals—they adversarially stress-test their own verifiers with deliberate mutants so reward hacking is caught before training or deployment.
</details>

---

## Slide 08 — Macro-MCC Judge Calibration & Bayes False-Positive Ceilings

**Act III · The Four-Plane Agent OS** · *Plane 2 · Judge Calibration & Verifier Ceilings*

> **Headline Thesis:** Raw accuracy flatters blind rubber-stamp judges, and even a 15% critic false-positive rate puts a hard ceiling on test-time search.

**Key Stat:** `78.2% Acc = 0.000 MCC` — Rubber-Stamp Judge Trap vs. 0.600 Critic Ceiling  
**Visual Type:** `chart_pass_k`

- On imbalanced error classes (lab07), a constant rubber-stamp judge scores 78.2% accuracy while earning exactly 0.000 on Macro-MCC.
- Assignment 2 calibrates Qwen3-VL-30B-A3B-Instruct-FP8 strictly by per-family MCC and Macro-MCC across adversarial out-of-distribution runs.
- In lab08 (Lecture 20), oracle Pass@64 reaches 1.000, yet a critic with a 15% false-positive rate caps selected accuracy at 0.600.

**Deep-Why Callout:** *Why does drawing 64 candidate rollouts plateau at 0.600 far below oracle Pass@64 whenever the critic has a 15% false-positive rate?*

<details>
<summary>Speaker Notes</summary>

Explain Bayes' rule simply: when you draw 64 candidates, wrong candidates outnumber right ones early or compete closely, so a 15% false-positive rate floods the top-ranked slot with plausible-looking failures.
</details>

---

## Slide 09 — ScottyRL TITO Token-Space Highway & Fast-Loop GEPA Evolution

**Act III · The Four-Plane Agent OS** · *Plane 3 · Learning Flywheel & Token Lineage*

> **Headline Thesis:** Text round-trips silently corrupt RL logprobs; transport exact token IDs (TITO) for weight updates and use trace reflection for fast pipeline fixes.

**Key Stat:** `7.15× · 16×` — TITO Stitching Savings · GEPA Rollout Reduction  
**Visual Type:** `plane3_25d`

![Slide 09: ScottyRL TITO Token-Space Highway & Fast-Loop GEPA Evolution](/illustrations/plane3-scottyrl-flywheel-25d.jpg)

- Detokenization is many-to-one: logging strings and re-tokenizing during training shifts token boundaries and breaks off-policy logprob parity.
- Token-In, Token-Out (TITO) sequence-extension stitching and prefix trees (AReaL-DTA) merge shared turn prefixes for 7.15x token savings (lab06).
- Before burning GPUs on 1-bit scalar RL, trace-guided reflective evolution (GEPA Pareto frontiers) diagnoses exact failing steps with 16x fewer rollouts.

**Deep-Why Callout:** *Why does re-tokenizing chat transcripts between sampling and training create silent logprob mismatches that corrupt RL updates?*

<details>
<summary>Speaker Notes</summary>

Use the two-speed flywheel framing: GEPA reflective evolution is the fast outer loop for multi-stage prompts/workflows; ScottyRL TITO is the slow inner loop that bakes verified behavior into weights without detokenization drift.
</details>

---

## Slide 10 — Bounded-Staleness Async GRPO & Escaping the 5× Rerun Trap

**Act III · The Four-Plane Agent OS** · *Plane 3 · Async RL Systems & Exploration*

> **Headline Thesis:** Synchronous RL starves GPUs behind stragglers, while unguarded test-time loops anchor on broken hypotheses instead of pivoting.

**Key Stat:** `29% → >90% GPU` — Async Producer-Consumer GRPO Utilization  
**Visual Type:** `chart_async_rl`

- Subtracting group baselines (Dr.GRPO G=2, G=8 vs. REINFORCE G=1) removes task-difficulty noise from sparse pass/fail episodes.
- Async producer-consumer queues lift GPU utilization from ~29% under sync stragglers to >90%, stabilized by staleness importance weighting (stale4_iw vs. stale4_noiw).
- At test time, the Anti-Rerun Pivot Guard (ADR-265) breaks the 5x Rerun Trap by forcing a fresh-context pivot to a new hypothesis family.

**Deep-Why Callout:** *Why do synchronous RL loops leave ~70% of GPUs idle, and why does staleness importance weighting matter when workers run asynchronously?*

<details>
<summary>Speaker Notes</summary>

Contrast sync barrier stalls with bounded asyncio.Queue backpressure from Assignment 3. Then connect training-time sample support to test-time sample support: without forced fresh-context pivots, agents keep tweaking their first wrong idea.
</details>

---

## Slide 11 — (Im)Paired Programming, Comprehension Debt & Appropriate Reliance

**Act III · The Four-Plane Agent OS** · *Plane 4 · Human-Agent Collaboration & Trust*

> **Headline Thesis:** Generation is cheap and human review is slow; full one-shot delegation speeds up a single ticket while hollowing out team understanding.

**Key Stat:** `40 PRs → 31 Backlog` — Generation–Verification Asymmetry Bottleneck  
**Visual Type:** `plane4_25d`

![Slide 11: (Im)Paired Programming, Comprehension Debt & Appropriate Reliance](/illustrations/plane4-human-trust-25d.jpg)

- Generation-Verification Asymmetry (lab08): raising agent volume to 40 bloated PRs/day creates a 31 PR/day unreviewed backlog.
- Valerie Chen's Lecture 19 ((Im)Paired Programming, arXiv:2607.26375) shows Completion != Collaboration: passive review builds comprehension debt.
- Decision-theoretic delegation (act_silently vs. ask_user vs. do_nothing) plus small proof-carrying diffs and time-travel replay build calibrated reliance.

**Deep-Why Callout:** *Why can full one-shot coding automation speed up a single ticket while slowing down a team's long-term ownership of its codebase?*

<details>
<summary>Speaker Notes</summary>

Emphasize that trust is not about making the agent sound polished. Cite Karthik Narasimhan (L22), Valerie Chen (L19), and Zora Wang (L17): trustworthy systems expose uncertainty, attach proof bundles, and keep the human mentally in the driver's seat.
</details>

---

## Slide 12 — Single-Writer / Multi-Reader & Dual-Ledger Swarm Control

**Act III · The Four-Plane Agent OS** · *Plane 4 · Multi-Agent Coordination Topology*

> **Headline Thesis:** Parallel agents editing shared state collide and drift into private shorthand; fan out reads, serialize writes, and track stalls in two ledgers.

**Key Stat:** `1 Writer · N Readers` — Auditable Dual-Ledger Swarm Topology  
**Visual Type:** `chart_limits_matrix`

- CMU 11-768 Lecture 18 shows agents pressed by tight turn budgets invent opaque private codes and let persuasive bluffs outvote quiet facts.
- Single-Writer / Multi-Reader topology (ADR-266) dispatches parallel read-only scouts while one accountable writer mutates shared state under typed contracts.
- Dual-Ledger Orchestration pairs an outer-loop Task Ledger (facts and plan) with an inner-loop Progress Ledger stall counter that forces replanning.

**Deep-Why Callout:** *Why do two parallel coding agents editing the same codebase often produce incompatible designs even when each sub-task looks right in isolation?*

<details>
<summary>Speaker Notes</summary>

Walk through the failure modes of uncoordinated multi-agent swarms: merge conflicts, silent architectural divergence, and polite infinite loops. Show how Single-Writer + Dual-Ledger solves both information and feedback_or_delay limits.
</details>

---

## Slide 13 — 9 Pillars, 27 Open Problems, 81 Solution Approaches

**Act IV · Breadth, Depth & Empirical Proofs** · *2026 Frontier Research Map*

> **Headline Thesis:** Mapping the entire agent landscape by plane and fundamental limit turns scattered papers into a navigable engineering blueprint.

**Key Stat:** `9 · 27 · 81` — Pillars · Open Problems · Solution Approaches  
**Visual Type:** `five_whys_ladder`

- Plane 1 (Pillars 1–3): Context/KV economics, sandboxed tools & contextual integrity, and Single-Writer/Dual-Ledger multi-agent topologies.
- Plane 2 (Pillars 4–5): Pass^k & Macro-MCC verifier cages, process-supervised tree search, stage gates, and escaping the 5x Rerun Trap.
- Planes 3–4 (Pillars 6–9): GEPA + TITO async RLVR, Sense-to-Silicon hardware envelopes, comprehension debt, and auditable handoff contracts.

**Deep-Why Callout:** *Why does organizing 81 frontier techniques by fundamental limit prevent teams from adopting shiny patches that fail in production?*

<details>
<summary>Speaker Notes</summary>

Briefly tour all 9 pillars of sota-research-map.json, noting that every subtopic carries a Deep-Why question, a fundamental limit, explicit failure modes, and concrete platform controls.
</details>

---

## Slide 14 — Four Empirical Proofs: Assignments 1–3 & Half-Semester Research

**Act IV · Breadth, Depth & Empirical Proofs** · *Hands-On Verification · CMU 11-768*

> **Headline Thesis:** Every plane of the Agent OS is verified end-to-end in runnable code across CMU 11-768's four course deliverables.

**Key Stat:** `10% · 15% · 15% · 50%` — A1 Harness · A2 Eval · A3 ScottyRL · Research  
**Visual Type:** `plane2_25d`

![Slide 14: Four Empirical Proofs: Assignments 1–3 & Half-Semester Research](/illustrations/plane2-harbor-evals-25d.jpg)

- A1 Harness (10%): Shared ReAct loop, progressive skills, prefix compaction (COMPACT_THRESHOLD=6000 on django__django-15368), and 4-way Chess Observation A/B.
- A2 Eval (15%): Macro-MCC calibration on Qwen3-VL-30B-A3B-Instruct-FP8, 5 adversarial OOD tasks, 5 Harbor containers, oracle solve.sh, and mutation tests.
- A3 ScottyRL (15%) & Research Project (50%): TITO stitching, REINFORCE vs. GRPO vs. AsyncGRPO (stale4_iw/noiw) on Qwen3.5-4B LoRA, plus open-problem team research.

**Deep-Why Callout:** *Why does implementing compaction, mutation-tested verifiers, and async TITO RL from scratch reveal failure modes that high-level APIs hide?*

<details>
<summary>Speaker Notes</summary>

Ground the talk in concrete code artifacts from the four CMU 11-768 assignments. Remind the audience that every metric cited in this keynote traces back to pinned specs and deterministic zero-GPU verification labs.
</details>

---

## Slide 15 — Durable Engineering Laws vs. Temporary Harness Patches

**Act V · Durable Strategy & Takeaways** · *Strategic Architecture Filter*

> **Headline Thesis:** Build permanent platform equity on laws that survive every model generation, and prune legacy prompt scaffolding on every upgrade.

**Key Stat:** `8 Laws · ~11% Pruned` — Permanent Substrate vs. Disposable Patches  
**Visual Type:** `durable_laws_board`

- Durable Laws: Quadratic prefill (84.6% KV savings), Syntax != Safety, Many-to-One TITO, Bayes verifier ceiling, Generation-Verification asymmetry, and Pass@k != Pass^k.
- Active Systems Moats: Bounded-staleness async RL (>90% GPU), audited SKILL.md catalogs (89.6% bloat cut), hybrid visual+DOM grounding (62.3% → 95.0%), and TITO data flywheels.
- Prune on Upgrade: Hand-tuned CoT incantations, static retry wrappers, and eagerly dumped mega-prompts (~11% overhead that fights stronger native models).

**Deep-Why Callout:** *Why does keeping last year's elaborate prompt scaffolding often make a newly released stronger model cost more and solve fewer tasks?*

<details>
<summary>Speaker Notes</summary>

This is the executive architecture slide. Give engineering leaders a clear filter: if a feature fixes a physical, statistical, or human limit, invest deeply; if it patches an old model's formatting quirk, mark it for deletion on the next release.
</details>

---

## Slide 16 — Build Proof-Carrying Agent Systems for Human Understanding

**Act V · Durable Strategy & Takeaways** · *Closing Blueprint*

> **Headline Thesis:** The winning agent systems of 2026 optimize for verified reliability and human comprehension, not raw token velocity.

**Key Stat:** `Proof-Carrying OS` — Execution · Verification · Flywheel · Trust  
**Visual Type:** `hero_25d`

![Slide 16: Build Proof-Carrying Agent Systems for Human Understanding](/illustrations/big-picture-4plane-os-25d.jpg)

- Start in the harness (immutable prefixes, MicroVM sandboxes, typed tools) and graduate recurring wins into weights via TITO + async RLVR.
- Gate every release on pass^k stability, Macro-MCC judge calibration, and mutation-tested containerized verifiers.
- Ship small, reversible, proof-carrying diffs with Single-Writer / Dual-Ledger governance so humans remain firmly in control.

**Deep-Why Callout:** *When generation becomes nearly free, what happens to your organization if verification and human understanding remain unengineered?*

<details>
<summary>Speaker Notes</summary>

Close by returning to the 4-Plane Agent OS visual. Leave the audience with the single sentence to remember: stop asking how to prompt a model into behaving—build the four planes that carry proof for every action.
</details>

---
