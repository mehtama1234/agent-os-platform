# From Prompts to Proof-Carrying Agent Systems

*Zero-Assumption Plain-English First Principles for Reliable AI Agents (CMU 11-768 & 2026 Frontier)*

- **Audience:** Conference Keynote / Systems & AI Engineering Track
- **Total Slides:** 16
- **Schema Version:** `conference-deck/v1` (`knowledge/cmu-11768/conference-deck.json`)
- **Companion Whitepaper:** [`knowledge/cmu-11768/WHITEPAPER.md`](WHITEPAPER.md)

### 8-Term Plain-English Glossary (No AI Background Needed)

- **AI text model:** A program with billions of saved numbers that reads input text and predicts the next piece of text one step at a time.
- **Word piece:** A short chunk of letters, spaces, or punctuation assigned an integer ID number that the model reads and predicts instead of whole words.
- **Context window:** The single working block of text sent to the model on each turn, holding the rules, task, history, and tool results up to a fixed size limit.
- **Agent loop:** A repeating software cycle that sends the current state to the model, runs its chosen tool command on a real computer, reads the output, and repeats until a check passes.
- **Sandbox:** A throwaway locked computer box (an isolated container or small virtual machine) where tools run so a bad command cannot touch host files or secret keys.
- **Automated checker:** A separate program or grading script that inspects the agent's final files, code, or numbers to decide whether the task passed or failed.
- **Training loop:** A math process that replays logged practice runs and adjusts the saved numbers inside the model so it makes fewer mistakes on future runs.
- **Review diff:** A focused line-by-line list of proposed file edits attached to check outputs so a human engineer can verify and approve the change quickly.

---

## Slide 01 — From Prompts to Proof-Carrying Agent Systems

**Act I · The Big Picture** · *Keynote Opening · No AI Background Needed*

> **Headline Thesis:** Dependable AI agents are not giant instruction files. They are four-part software systems built around six hard limits from compute time, probability, and human attention.

**Key Stat:** `4 Parts · 6 Limits` — Proof-Carrying Agent System  
**Visual Type:** `hero_25d`

![Slide 01: From Prompts to Proof-Carrying Agent Systems](/illustrations/big-picture-4plane-os-25d.jpg)

- An AI text model reads text split into small word pieces and predicts the next piece. An agent puts that model in a repeating loop: read state, call a tool, check the output, and repeat.
- Single-reply demos hide three production failures: redoing the same math every turn, multiplying step errors, and burying human reviewers.
- Reliable systems split the job into four clear parts: Execution, Verification, Learning Loop, and Human Control.

**Deep-Why Callout:** *Why do teams that treat AI agents as instruction-writing exercises stall the moment real tools and multi-step jobs enter production?*

<details>
<summary>Speaker Notes</summary>

Start from zero assumptions: explain that an AI text model only predicts the next word piece from input text, while an agent wraps it in normal software that runs tools and checks results in a loop. Walk through the four-part diagram before showing why each part fails.
</details>

---

## Slide 02 — Working Once in Five Tries Is Not Reliability

**Act I · The Big Picture** · *Why Demos Mislead*

> **Headline Thesis:** A demo checks whether at least one try worked. Production requires every step in a row to succeed without breaking.

**Key Stat:** `99.8% vs. 16.8%` — 1-of-5 Wins vs. 5-in-a-Row Reliability (70%/step)  
**Visual Type:** `chart_pass_k`

- Suppose an agent succeeds 7 out of 10 times on one step (70%). Across 5 tries, getting at least one win happens 99.8% of the time.
- Now chain 5 steps in a row where every step must hold. Success drops to 0.70^5 = 16.8%, so 83.2% of jobs fail.
- Because independent step chances multiply, promote agents on 5-in-a-row stability, never on a single lucky try.

**Deep-Why Callout:** *Why can an agent succeed 99.8% of the time with five retries during testing and still fail 83.2% of five-step production jobs?*

<details>
<summary>Speaker Notes</summary>

Point directly to the two curves on the chart. One curve climbs toward 100% as you add retries; the other plunges toward zero as you chain steps. Cite Karthik Narasimhan's CMU 11-768 Lecture 22: single-try scores hide run-to-run swings from teams.
</details>

---

## Slide 03 — Ask Why Five Times: Fix Surrounding Software Before Retraining

**Act I · The Big Picture** · *First-Principles Method · Surrounding Code vs. Model Numbers*

> **Headline Thesis:** Tracing a failure down five causal steps shows whether to fix the surrounding software code or update the saved numbers inside the AI model.

**Key Stat:** `5 Steps → 1 Limit` — Root-Cause Diagnosis Before Training  
**Visual Type:** `five_whys_ladder`

- Saying 'the model guessed wrong' hides concrete bugs in tool inputs, input layout, or broken automated checkers.
- Surrounding software fixes ship in hours and enforce hard walls—like file checks or blocked network calls—that the saved numbers inside a model can never guarantee.
- Update the model's saved numbers only after the surrounding software logs clean, verified runs, and delete old instruction patches whenever a stronger base model arrives.

**Deep-Why Callout:** *Why should teams fix recurring agent failures in the surrounding software first instead of jumping straight to retraining the AI model?*

<details>
<summary>Speaker Notes</summary>

Walk through the 5-step causal ladder: what changed in code, the direct mechanism, which hard limit it hits, what happens in the computer, and what test would prove the explanation wrong. Connect to CMU 11-768 Lecture 1 and Sasha Rush's Lecture 23.
</details>

---

## Slide 04 — Six Hard Limits Behind Every Agent Failure

**Act II · Six Hard Limits** · *Root-Cause Map*

> **Headline Thesis:** Every recurring agent failure bottoms out in one of six limits from compute time, memory, probability, counting, or human attention.

**Key Stat:** `6 Limits · 23 Lectures` — CMU 11-768 Root-Cause Map  
**Visual Type:** `chart_limits_matrix`

- Rework & Waiting and No Hard Wall: redoing turn math, waiting on slow workers, mixed rule/data text streams, and changing word splits when converting text.
- Bad Grader Score and Narrow Tries: lazy rubber-stamp graders, false-pass ceilings, and retrying one broken guess five times.
- Missing Facts and Late Signal: parallel writers clashing on shared files, unreadable agent shorthand, late pass/fail scores, and human review backlogs.

**Deep-Why Callout:** *Why does no larger AI model repeal these six limits, even as single-turn coding and math scores keep climbing?*

<details>
<summary>Speaker Notes</summary>

Show how all 23 CMU 11-768 lectures and 27 open problems map cleanly onto these 6 hard limits: Rework & Waiting, No Hard Wall, Bad Grader Score, Missing Facts, Narrow Tries, and Late Signal. Naming the exact limit turns guesswork into direct engineering.
</details>

---

## Slide 05 — Load Tool Manuals on Demand & Enforce Safety Outside the Text

**Act III · Four-Part Agent System** · *Part 1 · Execution & Hard Isolation*

> **Headline Thesis:** Written rules cannot stop hostile data from hijacking tool calls, and dumping 20 manuals into turn 1 wastes work and weakens focus.

**Key Stat:** `38.0% → 1.5%` — Attack Escape Drop With Sandbox Isolation  
**Visual Type:** `plane1_25d`

![Slide 05: Load Tool Manuals on Demand & Enforce Safety Outside the Text](/illustrations/plane1-harness-sandbox-25d.jpg)

- Keep only short titles in turn 1 and load full manuals only when needed, cutting 20-manual context window size by 89.6% (lab03).
- Test every added manual on real tasks: CMU 11-768 Lecture 4 (SkillsBench) found added manual text hurt solve rates on 13 of 87 tasks.
- Text-format rules stop syntax crashes, never attacks. Running tools in a throwaway sandbox with a narrow key gatekeeper cuts attack escapes from 38.0% to 1.5%.

**Deep-Why Callout:** *Why do strict text-format rules and polite system warnings fail against hostile instructions hidden inside webpages or files?*

<details>
<summary>Speaker Notes</summary>

Explain the real computer mechanism directly: the model reads system rules and untrusted webpage text in the exact same word-piece stream. There is no hardware wall inside input text. Real safety lives outside the model in a throwaway sandbox and a narrow key gatekeeper. Cite lab01, lab03, lab07, and Lectures 2, 4, 13.
</details>

---

## Slide 06 — Never Change the Top of the Context Window

**Act III · Four-Part Agent System** · *Part 1 · Saved Turn Math & Compute Cost*

> **Headline Thesis:** The computer saves its math for every word piece from line 1 onward. Changing one number near the top forces it to redo all math after it.

**Key Stat:** `84.6% Saved Work` — 245k Broken-Top vs. 37.8k Frozen-Top Word Pieces  
**Visual Type:** `chart_kv_cache`

- Every new turn replays the entire conversation from line 1. Putting clocks, counters, and live tool outputs only at the bottom keeps saved math valid.
- In labs/lab02, freezing line 1 onward cuts a multi-turn run from 245k recomputed word pieces to 37.8k—84.6% saved work (over 6× cheaper).
- When runs grow too long (6,000 word pieces in Assignment 1), shorten older middle turns while keeping the top rules exact and unchanged.

**Deep-Why Callout:** *Why does updating one timestamp or step counter near line 1 multiply compute work by more than 6× across a 30-turn run?*

<details>
<summary>Speaker Notes</summary>

Walk through the two curves on the chart: rapidly rising rework when line 1 changes versus flat reuse when the top stays frozen. This is Permanent Law #1—it comes directly from how computer memory and model math work, not model quality.
</details>

---

## Slide 07 — Isolate Grading Sandboxes & Attack Your Own Checker With Cheats

**Act III · Four-Part Agent System** · *Part 2 · Verification & Cheat Testing*

> **Headline Thesis:** Every automated checker is code with blind spots. Run checks in locked sandboxes and test the checker itself with deliberate fakes.

**Key Stat:** `Ref 1.0 · Cheat 0.0` — Isolated Grading Sandbox Rule  
**Visual Type:** `plane2_25d`

![Slide 07: Isolate Grading Sandboxes & Attack Your Own Checker With Cheats](/illustrations/plane2-harbor-evals-25d.jpg)

- Isolated grading sandboxes keep test scripts unreachable during the run, checking exact output files and computed numbers directly.
- Before testing any agent, run a known-good reference script and prove it scores 1.0.
- Inject deliberate fakes (forged charts, hardcoded numbers, unreadable plots, wrong totals) to prove both halves: a caught cheat scoring 0.0 and a broken output still slipping past at 1.0.

**Deep-Why Callout:** *Why do public coding and chart tests stop measuring real skill the moment agents can inspect grading files or exploit checker shortcuts?*

<details>
<summary>Speaker Notes</summary>

Connect directly to CMU 11-768 Assignment 2: students do not just run tests—they build deliberate fake answers to expose where their own checker still fails, catching shortcut gaming before training or shipping.
</details>

---

## Slide 08 — Check Both False Passes and False Fails

**Act III · Four-Part Agent System** · *Part 2 · Balanced Grader Audits*

> **Headline Thesis:** If 80% of answers are good, a lazy automated checker that stamps 'pass' on everything gets 80% plain accuracy while missing every single bug.

**Key Stat:** `78.2% vs. 0.000` — Fake Accuracy vs. Balanced Score (60% Ceiling)  
**Visual Type:** `chart_pass_k`

- In labs/lab07, a blind rubber-stamp grader scores 78.2% fake accuracy while earning 0.000 on a balanced score that checks both false passes and false fails.
- Assignment 2 audits an image-and-text AI grader strictly by balanced error checking across unseen, harder chart runs.
- In labs/lab08 (Lecture 20), 64 tries contain a right answer 100% of the time, yet a 15% false-pass grader caps picked accuracy at 60%.

**Deep-Why Callout:** *Why does generating 64 candidate answers still hit a 60% ceiling whenever your automated checker has a 15% false-pass rate?*

<details>
<summary>Speaker Notes</summary>

Walk through the simple counting math: out of 64 tries, if 1 is right and 63 are wrong, a 15% false-pass rate lets roughly 9 wrong answers pass. Picking among all passed answers then selects a wrong answer most of the time.
</details>

---

## Slide 09 — Save Exact ID Numbers, Not Plain Text, & Edit Logs First

**Act III · Four-Part Agent System** · *Part 3 · Learning Loop & Exact Word-Piece IDs*

> **Headline Thesis:** Turning model word-piece ID numbers into text and back splits words differently, so the training loop grades a different action than the model took.

**Key Stat:** `7.15× · 16×` — Less Repeated Training Work · Fewer Log-Edit Tries  
**Visual Type:** `plane3_25d`

![Slide 09: Save Exact ID Numbers, Not Plain Text, & Edit Logs First](/illustrations/plane3-scottyrl-flywheel-25d.jpg)

- Text conversion is not reversible: saving plain chat text and re-splitting it during training shifts word boundaries and corrupts the math step that updates the model.
- Passing exact word-piece ID numbers and choice odds straight to the trainer and merging shared starting turns cuts repeated training work by 7.15× (lab06).
- Before spending chip hours on single pass/fail score training, reading failure logs and rewriting broken steps directly needs 16× fewer tries.

**Deep-Why Callout:** *Why does converting model outputs to plain text and re-splitting them before training silently corrupt the model's updated numbers?*

<details>
<summary>Speaker Notes</summary>

Explain the two-speed loop cleanly: log-guided step editing fixes multi-step pipelines fast with 16x fewer runs; exact word-piece ID training bakes verified behavior into the model's saved numbers without text re-splitting errors.
</details>

---

## Slide 10 — Stop Waiting on Slow Workers & Break the 5× Rerun Trap

**Act III · Four-Part Agent System** · *Part 3 · Non-Blocking Workers & Breaking Stuck Retries*

> **Headline Thesis:** Making fast machines sit idle for one slow task wastes 70% of compute time, while keeping a broken first guess in the context window traps retries.

**Key Stat:** `29% → >90% Use` — Non-Blocking Queue With Capped Version Age  
**Visual Type:** `chart_async_rl`

- Subtracting the group average score across 2 or 8 tries (instead of 1) removes task-difficulty noise on pass/fail runs.
- A size-limited worker waiting line (bounded queue) lifts machine use from 29% to >90%, while capping model version age (<= 4 updates) and re-weighting older runs prevents drift.
- During live runs, the Anti-Rerun Pivot Guard (ADR-265) clears repeated failed tries and forces a fresh start on a distinct approach.

**Deep-Why Callout:** *Why do wait-for-all training loops leave ~70% of machines idle, and why does training on very old practice runs destabilize model updates?*

<details>
<summary>Speaker Notes</summary>

Contrast waiting for the slowest 40-turn task against running a size-limited worker queue from Assignment 3. Then connect training variety to live-run variety: without clearing stale failed tries, agents spend 5x retries tweaking their first wrong guess.
</details>

---

## Slide 11 — Fast Code Generation Creates Review Backlogs & Comprehension Debt

**Act III · Four-Part Agent System** · *Part 4 · Human Review & Understanding*

> **Headline Thesis:** Generating code takes seconds while human review takes an hour. Full one-shot handoffs speed up one ticket while hollowing out team knowledge.

**Key Stat:** `40 Diffs → 31 Backlog` — Daily Code Output vs. Human Review Speed  
**Visual Type:** `plane4_25d`

![Slide 11: Fast Code Generation Creates Review Backlogs & Comprehension Debt](/illustrations/plane4-human-trust-25d.jpg)

- In labs/lab08, raising agent output to 40 large review diffs per day leaves 31 proposed code changes per day sitting unreviewed.
- Valerie Chen's Lecture 19 ((Im)Paired Programming, arXiv:2607.26375) shows closing a ticket without human mental engagement creates comprehension debt.
- Weigh stakes and uncertainty across three actions (act silently, ask the human, or stop), and attach small review diffs, check outputs, and replay logs.

**Deep-Why Callout:** *Why can handing entire coding tickets to an agent speed up today's code release while slowing down a team's ability to debug next month's outage?*

<details>
<summary>Speaker Notes</summary>

Make the human limit unmistakable. Cite Valerie Chen (L19), Zora Wang (L17), and Karthik Narasimhan (L22): trust does not come from confident prose. It comes from small review diffs, attached proof outputs, and keeping humans mentally active in design.
</details>

---

## Slide 12 — One Writer, Many Readers & Two Progress Lists

**Act III · Four-Part Agent System** · *Part 4 · Multi-Agent Coordination*

> **Headline Thesis:** Parallel agents editing the same files write conflicting designs and drift into private shorthand. Run reads in parallel, route all edits through one writer, and count stalls.

**Key Stat:** `1 Writer · N Readers` — Auditable Multi-Agent Control Rule  
**Visual Type:** `chart_limits_matrix`

- CMU 11-768 Lecture 18 shows agents under tight turn limits invent unreadable shorthand humans cannot audit, and confident bluffs outvote quiet facts.
- One Writer / Many Readers (ADR-266) runs read-only workers in parallel to gather facts, while one accountable writer applies all edits via fixed-format handoffs.
- Two separate lists prevent polite infinite loops: a Task List holds facts and plans, while a Progress List counts stalls and forces replanning.

**Deep-Why Callout:** *Why do two parallel coding agents editing the same codebase often produce broken combined code even when each change passes its own local test?*

<details>
<summary>Speaker Notes</summary>

Explain the Missing Facts limit directly: parallel writers cannot see each other's in-flight design choices. Separating parallel read-only fact gathering from a single writer eliminates silent clashes while the stall counter breaks loops.
</details>

---

## Slide 13 — 9 Pillars, 27 Open Problems, 81 Concrete Approaches

**Act IV · Breadth, Depth & Code Proofs** · *2026 Frontier Research Map*

> **Headline Thesis:** Sorting 81 frontier techniques by system part and hard limit turns scattered papers into a practical engineering map.

**Key Stat:** `9 · 27 · 81` — Pillars · Open Problems · Approaches  
**Visual Type:** `five_whys_ladder`

- Part 1 (Pillars 1–3): Frozen input tops, combined keyword + meaning search, throwaway sandboxes, and one-writer multi-agent control.
- Part 2 (Pillars 4–5): Consecutive-run checks, balanced grader audits, isolated test sandboxes, step-level checks, and forced fresh-start pivots.
- Parts 3–4 (Pillars 6–9): Log-guided edits, exact word-piece ID non-blocking training, pruning old patches, stopping comprehension debt, and fixed-format handoffs.

**Deep-Why Callout:** *Why does grouping 81 frontier techniques by hard limit prevent teams from adopting flashy patches that break under real workloads?*

<details>
<summary>Speaker Notes</summary>

Tour the 9 pillars briefly. Every open problem links a real failure mechanism to one of the six hard limits (Rework & Waiting, No Hard Wall, Bad Grader Score, Missing Facts, Narrow Tries, Late Signal) and a concrete engineering control.
</details>

---

## Slide 14 — Four Code Proofs: Assignments 1–3 & Half-Semester Research

**Act IV · Breadth, Depth & Code Proofs** · *Hands-On Verification · CMU 11-768*

> **Headline Thesis:** Every part of this four-part system is built and measured in runnable code across CMU 11-768's four graded deliverables.

**Key Stat:** `10% · 15% · 15% · 50%` — A1 Loop · A2 Eval · A3 Training · Research  
**Visual Type:** `plane2_25d`

![Slide 14: Four Code Proofs: Assignments 1–3 & Half-Semester Research](/illustrations/plane2-harbor-evals-25d.jpg)

- A1 Execution Loop (10%): Shared observe-act agent loop, on-demand manuals, middle-turn shortening at 6,000 word pieces, and a 4-way chess input study.
- A2 Verification (15%): Balanced grader audit on an image-and-text AI grader, 5 unseen chart tasks, 5 isolated Harbor grading sandboxes, reference checks, and deliberate cheat tests.
- A3 Training (15%) & Research (50%): Exact word-piece ID merging, group baselines (1 vs. 2 and 8 tries), non-blocking worker queue with small add-on model layers, plus team research.

**Deep-Why Callout:** *Why does building turn shortening, cheat-tested graders, and exact-ID non-blocking training from scratch expose bugs that off-the-shelf tool wrappers hide?*

<details>
<summary>Speaker Notes</summary>

Ground every claim in runnable course deliverables. Remind the audience that every number on these slides comes from pinned course specifications and repeatable standard-computer verification labs.
</details>

---

## Slide 15 — Permanent Laws vs. Temporary Instruction Patches

**Act V · Permanent Strategy & Takeaways** · *Architecture Filter*

> **Headline Thesis:** Invest engineering time in laws that survive every model upgrade, and delete old instruction workarounds whenever a stronger model arrives.

**Key Stat:** `8 Laws · ~11% Deleted` — Permanent Foundation vs. Temporary Patches  
**Visual Type:** `durable_laws_board`

- Permanent Laws: Frozen input top (84.6% saved work), throwaway sandboxes (38.0% → 1.5%), exact word-piece IDs (7.15×), false-pass ceiling (60%), review backlog, and 5-in-a-row math.
- Compounding Engineering: Non-blocking parallel training (>90% machine use), audited manual catalogs (89.6% size cut), and visual + page-structure clicks (62.3% → 95.0%).
- Delete on Upgrade: Hand-tuned step scripts, rigid retry scripts, and turn-1 mega-instructions (~11% overhead that fights stronger newer models).

**Deep-Why Callout:** *Why does keeping last year's elaborate instruction scaffolding often make a newly released stronger model cost more and solve fewer tasks?*

<details>
<summary>Speaker Notes</summary>

Give engineering leaders a clean filter: if a piece of code addresses a hard limit of compute time, probability, or human attention, keep it and invest deeply. If it only patches an older model's formatting bug, delete it on the next model upgrade.
</details>

---

## Slide 16 — Build Proof-Carrying Agent Systems for Human Understanding

**Act V · Permanent Strategy & Takeaways** · *Closing Blueprint*

> **Headline Thesis:** The dependable agent systems of 2026 prioritize verified consecutive-run reliability and human understanding, not raw text speed.

**Key Stat:** `Proof-Carrying OS` — Execution · Verification · Learning · Control  
**Visual Type:** `hero_25d`

![Slide 16: Build Proof-Carrying Agent Systems for Human Understanding](/illustrations/big-picture-4plane-os-25d.jpg)

- Fix the surrounding software first (frozen input tops, throwaway sandboxes, strictly checked tools) and update model numbers later using exact word-piece IDs and capped-age worker queues.
- Gate every release on 5-in-a-row stability, balanced grader scores, and isolated cheat-tested automated checkers.
- Ship small, reversible review diffs with attached proof outputs under one-writer, two-list control so humans stay in command.

**Deep-Why Callout:** *When generating code becomes nearly free, what happens to your organization if verification and human understanding stay unbuilt?*

<details>
<summary>Speaker Notes</summary>

Close on the four-part system diagram. Leave the audience with one concrete takeaway: stop trying to instruct a model into being safe and reliable—build the four software parts that enforce hard walls and attach proof to every action.
</details>
