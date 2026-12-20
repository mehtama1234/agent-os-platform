# From Prompts to Proof-Carrying Agent Systems

*Plain-English First Principles for Reliable AI Agents (CMU 11-768 & 2026 Frontier)*

- **Audience:** Conference Keynote / Systems & AI Engineering Track
- **Total Slides:** 16
- **Schema Version:** `conference-deck/v1` (`knowledge/cmu-11768/conference-deck.json`)
- **Companion Whitepaper:** [`knowledge/cmu-11768/WHITEPAPER.md`](WHITEPAPER.md)

---

## Slide 01 — From Prompts to Proof-Carrying Agent Systems

**Act I · The Big Picture** · *Keynote Opening · CMU 11-768 & 2026 Frontier*

> **Headline Thesis:** Dependable agents are not giant prompts. They are four-part software systems built around six hard limits from physics, math, and human attention.

**Key Stat:** `4 Parts · 6 Limits` — Proof-Carrying Agent System  
**Visual Type:** `hero_25d`

![Slide 01: From Prompts to Proof-Carrying Agent Systems](/illustrations/big-picture-4plane-os-25d.jpg)

- A chat model only takes text in and prints text out. An agent adds a software loop: read state, run a tool, inspect the result, and repeat until a check passes.
- Single-turn demos hide three production killers: repeated prompt math, multiplying step errors, and slow human code review.
- Reliable systems split the job into four clear parts: Execution, Verification, Learning Loop, and Human Control.

**Deep-Why Callout:** *Why do teams that treat agents as prompt-writing exercises hit a wall the moment real tools and multi-step jobs enter production?*

<details>
<summary>Speaker Notes</summary>

Open directly with the real computer difference: a chat model generates one reply with no feedback. An agent runs a multi-step loop against live files and tools. Walk through the four-part diagram to anchor the entire talk before examining why each part breaks.
</details>

---

## Slide 02 — Working Once in Five Tries Is Not Reliability

**Act I · The Big Picture** · *Why Demos Mislead*

> **Headline Thesis:** A demo checks whether at least one try worked. Production requires every step in a row to succeed without breaking.

**Key Stat:** `99.8% vs. 16.8%` — 1-of-5 Wins vs. 5-in-a-Row Reliability (p=0.70)  
**Visual Type:** `chart_pass_k`

- Suppose an agent succeeds 7 out of 10 times on one step (p = 0.70). Across 5 tries, getting at least one win happens 99.8% of the time.
- Now chain 5 steps in a row where every step must hold. Success drops to 0.70^5 = 16.8%, so 83.2% of jobs fail.
- Because independent step probabilities multiply, promote agents on consecutive-run stability, never on a single lucky run.

**Deep-Why Callout:** *Why can an agent succeed 99.8% of the time with five retries during testing and still fail 83% of five-step production jobs?*

<details>
<summary>Speaker Notes</summary>

Point directly to the two curves on the chart. One curve goes up toward 100% as you add retries; the other plunges toward zero as you chain steps. Cite Karthik Narasimhan's CMU 11-768 Lecture 22: single-try benchmarks hide run-to-run variance from teams.
</details>

---

## Slide 03 — Ask Why Five Times: Fix the Outer Loop Before Retraining

**Act I · The Big Picture** · *First-Principles Method · Outer Loop vs. Weights*

> **Headline Thesis:** Tracing a failure down five causal steps shows whether to fix the surrounding software code or retrain the model weights.

**Key Stat:** `5 Steps → 1 Limit` — Root-Cause Diagnosis Before Training  
**Visual Type:** `five_whys_ladder`

- Saying 'the model hallucinated' hides concrete bugs in tool inputs, prompt layout, or broken automated checks.
- Outer-loop code changes ship in hours and enforce hard boundaries—like file checks or blocked network calls—that neural weights can never guarantee.
- Retrain weights only after the outer loop logs clean, verified runs, and delete old prompt workarounds whenever a stronger base model ships.

**Deep-Why Callout:** *Why should teams fix recurring agent failures in the outer software loop first instead of jumping straight to retraining model weights?*

<details>
<summary>Speaker Notes</summary>

Walk through the 5-step causal ladder: what changed in code, the direct mechanism, which hard limit it hits, what happens physically, and what test would prove the explanation wrong. Connect to CMU 11-768 Lecture 1 and Sasha Rush's Lecture 23.
</details>

---

## Slide 04 — Six Hard Limits Behind Every Agent Failure

**Act II · Six Hard Limits** · *Root-Cause Map*

> **Headline Thesis:** Every recurring agent failure bottoms out in one of six limits from compute time, memory, probability, counting, or human attention.

**Key Stat:** `6 Limits · 23 Lectures` — CMU 11-768 Root-Cause Map  
**Visual Type:** `chart_limits_matrix`

- Time and hard walls (waiting_or_movement, boundary_constraint): redoing prompt math, waiting on slow workers, mixed instruction/data streams, and lossy text re-splitting.
- Bad scores and narrow samples (incentive_or_proxy_gap, sample_support): lazy rubber-stamp graders, false-pass ceilings, and retrying one broken guess five times.
- Missing facts and late signals (information, feedback_or_delay): parallel writers clashing on shared files, unreadable agent shorthand, late 1-bit scores, and human review backlogs.

**Deep-Why Callout:** *Why does no larger base model repeal these six limits, even as single-turn coding and math scores keep climbing?*

<details>
<summary>Speaker Notes</summary>

Show how all 23 CMU 11-768 lectures and 27 open problems map cleanly onto these 6 hard limits. Once a team names the exact limit, the engineering fix stops being guesswork.
</details>

---

## Slide 05 — Load Tool Manuals on Demand & Enforce Safety Outside the Prompt

**Act III · Four-Part Agent System** · *Part 1 · Execution & Hard Isolation*

> **Headline Thesis:** Prompt text cannot stop hostile data from hijacking tool calls, and dumping 20 manuals into turn 1 wastes tokens and weakens focus.

**Key Stat:** `38.0% → 1.5%` — Attack Escape Drop With Outside Isolation  
**Visual Type:** `plane1_25d`

![Slide 05: Load Tool Manuals on Demand & Enforce Safety Outside the Prompt](/illustrations/plane1-harness-sandbox-25d.jpg)

- Keep only short titles in turn 1 and load full SKILL.md manuals only when needed, cutting 20-skill prompt size by 89.6% (lab03).
- Test every added skill against real tasks: CMU 11-768 Lecture 4 (SkillsBench) found added skill text hurt solve rates on 13 of 87 tasks.
- JSON format rules stop syntax crashes, never attacks. Disposable containers, narrow key proxies, and runtime checks cut attack escapes from 38.0% to 1.5%.

**Deep-Why Callout:** *Why do strict JSON format rules and polite system-prompt warnings fail against hostile instructions hidden inside webpages or files?*

<details>
<summary>Speaker Notes</summary>

Explain the real mechanism directly: the model reads system rules and untrusted webpage text in the exact same token stream. There is no hardware wall inside the prompt. Real safety lives outside the model in disposable containers and narrow credential proxies. Cite lab01, lab03, lab07, and Lectures 2, 4, 13.
</details>

---

## Slide 06 — Never Change the Top of the Prompt

**Act III · Four-Part Agent System** · *Part 1 · Prompt Math & Memory Cost*

> **Headline Thesis:** The computer saves its math for every word from line 1 onward. Changing one number near the top forces it to redo all math after it.

**Key Stat:** `84.6% Less Work` — 245k Broken-Top vs. 37.8k Frozen-Top Tokens  
**Visual Type:** `chart_kv_cache`

- Every new turn replays the entire conversation from line 1. Moving clocks, counters, and live tool state to the bottom keeps saved prefix math valid.
- In labs/lab02, freezing line 1 onward cuts a multi-turn run from 245k recomputed tokens to 37.8k cached tokens—84.6% less work (over 6x cheaper).
- When runs grow too long (COMPACT_THRESHOLD=6000 in Assignment 1), summarize middle turns while keeping the top rules byte-for-byte identical.

**Deep-Why Callout:** *Why does updating one timestamp or step counter near line 1 multiply compute cost by more than 6x across a 30-turn run?*

<details>
<summary>Speaker Notes</summary>

Walk through the two curves on the chart: quadratic rework when line 1 mutates versus flat reuse when the top stays frozen. This is Permanent Law #1—it comes directly from how attention math and GPU memory work, not model quality.
</details>

---

## Slide 07 — Isolate Grading Containers & Attack Your Own Checker With Cheats

**Act III · Four-Part Agent System** · *Part 2 · Verification & Cheat Testing*

> **Headline Thesis:** Every automated grader is code with blind spots. Run checks in isolated containers and test the grader itself with deliberate cheats.

**Key Stat:** `Ref 1.0 · Cheat 0.0` — Isolated Container Verification Rule  
**Visual Type:** `plane2_25d`

![Slide 07: Isolate Grading Containers & Attack Your Own Checker With Cheats](/illustrations/plane2-harbor-evals-25d.jpg)

- Harbor tasks run inside isolated containers so the agent cannot read grading scripts, checking exact outputs like plot.py and plotted_values.json.
- Before testing any agent, run a known-good reference script (solve.sh) and prove it scores 1.0.
- Inject deliberate cheats (forgery, hardcoded, illegible, sum_crates) to prove both halves: a caught cheat scoring 0.0 and a broken output still slipping past at 1.0.

**Deep-Why Callout:** *Why do public coding and chart benchmarks stop measuring real skill the moment agents can inspect tests or exploit grader shortcuts?*

<details>
<summary>Speaker Notes</summary>

Connect directly to CMU 11-768 Assignment 2: students do not just run tests—they build deliberate fake answers to expose where their own checker still fails, catching reward gaming before training or shipping.
</details>

---

## Slide 08 — Check Both False Passes and False Fails

**Act III · Four-Part Agent System** · *Part 2 · Balanced Grader Audits*

> **Headline Thesis:** If 80% of answers are good, a lazy grader that stamps 'pass' on everything gets 80% accuracy while missing every single bug.

**Key Stat:** `78.2% Acc = 0.000` — Lazy Grader Score vs. 60% False-Pass Ceiling  
**Visual Type:** `chart_pass_k`

- In labs/lab07, a blind rubber-stamp grader scores 78.2% raw accuracy while earning 0.000 when scored on both false passes and false fails (Macro-MCC).
- Assignment 2 audits Qwen3-VL-30B-A3B-Instruct-FP8 strictly by balanced per-error correlation across hard out-of-distribution chart runs.
- In labs/lab08 (Lecture 20), 64 tries contain a right answer 100% of the time, yet a 15% false-pass grader caps picked accuracy at 60.0%.

**Deep-Why Callout:** *Why does generating 64 candidate answers still plateau at 60.0% accuracy whenever your automated grader has a 15% false-pass rate?*

<details>
<summary>Speaker Notes</summary>

Walk through the simple counting math: out of 64 tries, if 1 is right and 63 are wrong, a 15% false-pass rate lets roughly 9 wrong answers pass. Picking among all passed answers then selects a wrong answer most of the time.
</details>

---

## Slide 09 — Save Exact Number Codes, Not Plain Text, & Edit Traces First

**Act III · Four-Part Agent System** · *Part 3 · Learning Loop & Exact Token Codes*

> **Headline Thesis:** Turning model number codes into text and back splits words in different places, so training grades a different action than the model took.

**Key Stat:** `7.15× · 16×` — Prefix Stitching Savings · Trace-Edit Rollout Cut  
**Visual Type:** `plane3_25d`

![Slide 09: Save Exact Number Codes, Not Plain Text, & Edit Traces First](/illustrations/plane3-scottyrl-flywheel-25d.jpg)

- Text conversion is many-to-one: logging plain chat text and re-splitting it during training shifts token boundaries and corrupts gradient math.
- Passing exact token codes and probabilities straight to the trainer (TITO) and merging shared turn prefixes cuts training tokens by 7.15x (lab06).
- Before spending GPU hours on 1-bit pass/fail training, reading failure traces and editing broken steps directly (GEPA) needs 16x fewer tries.

**Deep-Why Callout:** *Why does converting model outputs to plain text and re-tokenizing them before reinforcement learning silently corrupt weight updates?*

<details>
<summary>Speaker Notes</summary>

Explain the two-speed loop cleanly: trace-guided step editing fixes multi-step pipelines fast with 16x fewer runs; exact token-code training bakes verified behavior into model weights without re-splitting errors.
</details>

---

## Slide 10 — Stop Waiting on Slow Workers & Break the 5× Rerun Trap

**Act III · Four-Part Agent System** · *Part 3 · Parallel Workers & Breaking Stuck Retries*

> **Headline Thesis:** Making fast workers sit idle for one slow task wastes 70% of GPU time, while keeping a broken first guess in context traps retries.

**Key Stat:** `29% → >90% GPU` — Non-Blocking Queue With Capped Version Lag  
**Visual Type:** `chart_async_rl`

- Subtracting the group average score (G=2 or G=8 vs. G=1) removes task-difficulty noise on sparse pass/fail runs.
- A bounded worker queue lifts GPU use from 29% to over 90%, while capping version lag (<= 4) and re-weighting older tries (stale4_iw vs. stale4_noiw) prevents drift.
- At test time, the Anti-Rerun Pivot Guard (ADR-265) clears repeated failed tries and forces a fresh start on a distinct approach.

**Deep-Why Callout:** *Why do synchronous training loops leave ~70% of GPUs idle, and why does training on very old tries destabilize model updates?*

<details>
<summary>Speaker Notes</summary>

Contrast waiting for the slowest 40-turn episode against running a bounded asyncio.Queue from Assignment 3. Then connect training sample diversity to test-time diversity: without clearing stale failed context, agents spend 5x retries polishing their first wrong guess.
</details>

---

## Slide 11 — Fast Code Generation Creates Review Backlogs & Comprehension Debt

**Act III · Four-Part Agent System** · *Part 4 · Human Review & Understanding*

> **Headline Thesis:** Generating code takes seconds while human review takes an hour. Full one-shot handoffs speed up one ticket while hollowing out team knowledge.

**Key Stat:** `40 PRs → 31 Backlog` — Daily Generation vs. Human Review Speed  
**Visual Type:** `plane4_25d`

![Slide 11: Fast Code Generation Creates Review Backlogs & Comprehension Debt](/illustrations/plane4-human-trust-25d.jpg)

- In labs/lab08, raising agent output to 40 large pull requests per day leaves 31 pull requests per day sitting unreviewed.
- Valerie Chen's Lecture 19 ((Im)Paired Programming, arXiv:2607.26375) shows closing a ticket without human mental engagement creates comprehension debt.
- Weigh stakes and uncertainty across three actions (act silently, ask the human, or stop), and attach small diffs, check outputs, and replay logs.

**Deep-Why Callout:** *Why can handing entire coding tickets to an agent speed up today's merge while slowing down a team's ability to debug next month's outage?*

<details>
<summary>Speaker Notes</summary>

Make the human limit unmistakable. Cite Valerie Chen (L19), Zora Wang (L17), and Karthik Narasimhan (L22): trust does not come from confident prose. It comes from small reviewable diffs, attached proof outputs, and keeping humans mentally active in design.
</details>

---

## Slide 12 — One Writer, Many Readers & Two Progress Lists

**Act III · Four-Part Agent System** · *Part 4 · Multi-Agent Coordination*

> **Headline Thesis:** Parallel agents editing the same files write conflicting designs and drift into private shorthand. Fan out reads, serialize writes, and count stalls.

**Key Stat:** `1 Writer · N Readers` — Auditable Multi-Agent Control Rule  
**Visual Type:** `chart_limits_matrix`

- CMU 11-768 Lecture 18 shows agents under tight turn limits invent opaque shorthand humans cannot read, and confident bluffs outvote quiet facts.
- One Writer / Many Readers (ADR-266) runs read-only workers in parallel to gather facts, while one accountable writer applies all edits via typed handoffs.
- Two separate lists prevent polite infinite loops: a Task Ledger holds facts and plans, while a Progress Ledger counts stalls and forces replanning.

**Deep-Why Callout:** *Why do two parallel coding agents editing the same repository often produce broken combined code even when each change passes its own local test?*

<details>
<summary>Speaker Notes</summary>

Explain the exact information limit: parallel writers cannot see each other's in-flight design choices. Separating parallel read-only fact gathering from a single serialized writer eliminates silent clashes while the stall counter breaks loops.
</details>

---

## Slide 13 — 9 Pillars, 27 Open Problems, 81 Concrete Approaches

**Act IV · Breadth, Depth & Code Proofs** · *2026 Frontier Research Map*

> **Headline Thesis:** Sorting 81 frontier techniques by system part and hard limit turns scattered papers into a practical engineering map.

**Key Stat:** `9 · 27 · 81` — Pillars · Open Problems · Approaches  
**Visual Type:** `five_whys_ladder`

- Part 1 (Pillars 1–3): Frozen prompt tops, combined keyword+meaning search, isolated execution boxes, and one-writer multi-agent control.
- Part 2 (Pillars 4–5): Consecutive-run checks, balanced grader audits, isolated test cages, step-level checks, and forced fresh-context pivots.
- Parts 3–4 (Pillars 6–9): Trace-guided edits, exact token-code async training, pruning old patches, stopping comprehension debt, and typed handoffs.

**Deep-Why Callout:** *Why does grouping 81 frontier techniques by hard limit prevent teams from adopting flashy patches that break under real workloads?*

<details>
<summary>Speaker Notes</summary>

Tour the 9 pillars in sota-research-map.json briefly. Every open problem links a real failure mechanism to one of the six hard limits and a concrete engineering control.
</details>

---

## Slide 14 — Four Code Proofs: Assignments 1–3 & Half-Semester Research

**Act IV · Breadth, Depth & Code Proofs** · *Hands-On Verification · CMU 11-768*

> **Headline Thesis:** Every part of this four-part system is built and measured in runnable code across CMU 11-768's four graded deliverables.

**Key Stat:** `10% · 15% · 15% · 50%` — A1 Loop · A2 Eval · A3 Training · Research  
**Visual Type:** `plane2_25d`

![Slide 14: Four Code Proofs: Assignments 1–3 & Half-Semester Research](/illustrations/plane2-harbor-evals-25d.jpg)

- A1 Execution Loop (10%): Shared observe-act loop, on-demand skills, middle-turn compaction (COMPACT_THRESHOLD=6000 on django__django-15368), and 4-way chess input A/B.
- A2 Verification (15%): Balanced grader audit on Qwen3-VL-30B-A3B-Instruct-FP8, 5 out-of-distribution chart tasks, 5 Harbor containers, solve.sh, and cheat tests.
- A3 Training (15%) & Research (50%): Exact token-code stitching, G=1 vs. G=2/G=8, non-blocking queue (stale4_iw/noiw) on Qwen3.5-4B LoRA, plus open-problem team research.

**Deep-Why Callout:** *Why does building compaction, cheat-tested graders, and exact-token async training from scratch expose bugs that wrapper APIs hide?*

<details>
<summary>Speaker Notes</summary>

Ground every claim in runnable course deliverables. Remind the audience that every number on these slides comes from pinned course specs and deterministic zero-GPU verification labs.
</details>

---

## Slide 15 — Permanent Laws vs. Temporary Prompt Patches

**Act V · Permanent Strategy & Takeaways** · *Architecture Filter*

> **Headline Thesis:** Invest engineering time in laws that survive every model upgrade, and delete old prompt workarounds whenever a stronger model arrives.

**Key Stat:** `8 Laws · ~11% Deleted` — Permanent Foundation vs. Temporary Patches  
**Visual Type:** `durable_laws_board`

- Permanent Laws: Frozen prompt top (84.6% savings), outside isolation (38.0% → 1.5%), exact token codes (7.15x), false-pass ceiling (60%), review bottleneck, and consecutive-run math.
- Compounding Engineering: Non-blocking parallel RL (>90% GPU), audited skill catalogs (89.6% size cut), and visual+DOM click grounding (62.3% → 95.0%).
- Delete on Upgrade: Hand-tuned thinking scripts, rigid retry wrappers, and turn-1 mega-prompts (~11% overhead that fights stronger native models).

**Deep-Why Callout:** *Why does keeping last year's elaborate prompt scaffolding often make a newly released stronger model cost more and solve fewer tasks?*

<details>
<summary>Speaker Notes</summary>

Give engineering leaders a clean filter: if a piece of code addresses a hard limit of physics, probability, or human attention, keep it and invest deeply. If it only patches an older model's formatting quirk, delete it on the next model upgrade.
</details>

---

## Slide 16 — Build Proof-Carrying Agent Systems for Human Understanding

**Act V · Permanent Strategy & Takeaways** · *Closing Blueprint*

> **Headline Thesis:** The dependable agent systems of 2026 prioritize verified consecutive-run reliability and human understanding, not raw token speed.

**Key Stat:** `Proof-Carrying OS` — Execution · Verification · Learning · Control  
**Visual Type:** `hero_25d`

![Slide 16: Build Proof-Carrying Agent Systems for Human Understanding](/illustrations/big-picture-4plane-os-25d.jpg)

- Fix the outer loop first (frozen prompt tops, isolated containers, typed tools) and train weights later using exact token codes and capped-lag queues.
- Gate every release on consecutive-run stability, balanced grader scores, and isolated cheat-tested verifiers.
- Ship small, reversible diffs with attached proof outputs under one-writer, two-ledger control so humans stay in command.

**Deep-Why Callout:** *When generating code becomes nearly free, what happens to your organization if verification and human understanding stay unbuilt?*

<details>
<summary>Speaker Notes</summary>

Close on the four-part system diagram. Leave the audience with one concrete takeaway: stop trying to prompt a model into being safe and reliable—build the four software parts that enforce boundaries and attach proof to every action.
</details>

---
