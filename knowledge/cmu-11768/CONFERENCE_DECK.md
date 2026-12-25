# From Prompts to Proof-Carrying Agent Systems

*A Plain-English Guide to Building Reliable AI Agents (CMU 11-768)*

- **Audience:** Systems & AI Engineering Keynote
- **Total Slides:** 16
- **Companion Whitepaper:** [`knowledge/cmu-11768/WHITEPAPER.md`](WHITEPAPER.md)

### Key Terms in Plain English: Eight Core Concepts Without AI Jargon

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

**The Core Shift** · *Opening · No AI Background Needed*

> **Core Point:** Dependable AI agents are not giant instruction files. They are four-part software systems built around six hard limits from compute time, probability, and human attention.

**Key Number:** `4 Core Layers` — Execution, Grading, Learning, and Human Control

![Slide 01: From Prompts to Proof-Carrying Agent Systems](/illustrations/big-picture-4plane-os-25d.jpg)

- An AI text model reads text split into small word pieces and predicts the next piece. An agent puts that model in a repeating loop: read state, call a tool, check the output, and repeat.
- Single-reply demos hide three production failures: redoing the same math every turn, multiplying step errors, and burying human reviewers.
- Reliable systems split the job into four clear layers: Safe Execution, Honest Grading, Learning From Runs, and Keeping Humans in Charge.

**The Question That Matters:** *Why do teams that treat AI agents as instruction-writing exercises stall the moment real tools and multi-step jobs enter production?*

<details>
<summary>Speaker Notes</summary>

Start from zero assumptions: explain that an AI text model only predicts the next word piece from input text, while an agent wraps it in normal software that runs tools and checks results in a loop. Walk through the four-layer diagram before showing why each layer fails.
</details>

---

## Slide 02 — Working Once in Five Tries Is Not Reliability

**The Core Shift** · *Why Demos Mislead*

> **Core Point:** A demo checks whether at least one try worked. Production requires every step in a row to succeed without breaking.

**Key Number:** `99.8% vs. 16.8%` — 1-of-5 Lucky Win vs. 5 Steps in a Row (70%/step)

- Suppose an agent succeeds 7 out of 10 times on one step (70%). Across 5 tries, getting at least one win happens 99.8% of the time.
- Now chain 5 steps in a row where every step must hold. Success drops to 0.70^5 = 16.8%, so 83.2% of jobs fail.
- Because independent step chances multiply, promote agents on 5-in-a-row stability, never on a single lucky try.

**The Question That Matters:** *Why can an agent succeed 99.8% of the time with five retries during testing and still fail 83.2% of five-step production jobs?*

<details>
<summary>Speaker Notes</summary>

Point directly to the two curves on the chart. One curve climbs toward 100% as you add retries; the other plunges toward zero as you chain steps. Cite Karthik Narasimhan's CMU 11-768 Lecture 22: single-try scores hide run-to-run swings from teams.
</details>

---

## Slide 03 — Fix the Surrounding Software Before Retraining the Model

**The Core Shift** · *Surrounding Software vs. Model Numbers*

> **Core Point:** Tracing a failure down five causal steps shows whether to fix the surrounding software code or update the saved numbers inside the AI model.

**Key Number:** `Code First, Train Second` — Trace Every Failure to Its Root Limit

- Saying 'the model guessed wrong' hides concrete bugs in tool inputs, input layout, or broken automated checkers.
- Surrounding software fixes ship in hours and enforce hard walls—like file checks or blocked network calls—that the saved numbers inside a model can never guarantee.
- Update the model's saved numbers only after the surrounding software logs clean, verified runs, and delete old instruction patches whenever a stronger base model arrives.

**The Question That Matters:** *Why should teams fix recurring agent failures in the surrounding software first instead of jumping straight to retraining the AI model?*

<details>
<summary>Speaker Notes</summary>

Walk through the 5-step causal ladder: what changed in code, the direct mechanism, which hard limit it hits, what happens in the computer, and what test would prove the explanation wrong. Connect to CMU 11-768 Lecture 1 and Sasha Rush's Lecture 23.
</details>

---

## Slide 04 — Every Recurring Agent Failure Hits One of Six Hard Limits

**Why Agents Break** · *Six Hard Limits*

> **Core Point:** No larger AI model repeals the six limits of compute time, memory, probability, counting, and human attention.

**Key Number:** `6 Hard Limits` — Verified Across 23 CMU 11-768 Lectures

- Rework & Waiting and No Hard Wall: redoing turn math, waiting on slow workers, mixed rule/data text streams, and changing word splits when converting text.
- Bad Grader Score and Narrow Tries: lazy rubber-stamp graders, false-pass ceilings, and retrying one broken guess five times.
- Missing Facts and Late Signal: parallel writers clashing on shared files, unreadable agent shorthand, late pass/fail scores, and human review backlogs.

**The Question That Matters:** *Why does no larger AI model repeal these six limits, even as single-turn coding and math scores keep climbing?*

<details>
<summary>Speaker Notes</summary>

Show how all 23 CMU 11-768 lectures and 27 open problems map cleanly onto these 6 hard limits: Rework & Waiting, No Hard Wall, Bad Grader Score, Missing Facts, Narrow Tries, and Late Signal. Naming the exact limit turns guesswork into direct engineering.
</details>

---

## Slide 05 — Load Tool Manuals on Demand & Enforce Safety Outside the Text

**Safe Execution** · *Tool Manuals & Hard Isolation*

> **Core Point:** Written rules cannot stop hostile data from hijacking tool calls, and dumping 20 manuals into turn 1 wastes work and weakens focus.

**Key Number:** `38.0% → 1.5%` — Attack Escapes Cut by Sandbox Isolation

![Slide 05: Load Tool Manuals on Demand & Enforce Safety Outside the Text](/illustrations/plane1-harness-sandbox-25d.jpg)

- Keep only short titles in turn 1 and load full manuals only when needed, cutting 20-manual context window size by 89.6% (lab03).
- Test every added manual on real tasks: CMU 11-768 Lecture 4 (SkillsBench) found added manual text hurt solve rates on 13 of 87 tasks.
- Text-format rules stop syntax crashes, never attacks. Running tools in a throwaway sandbox with a narrow key gatekeeper cuts attack escapes from 38.0% to 1.5%.

**The Question That Matters:** *Why do strict text-format rules and polite system warnings fail against hostile instructions hidden inside webpages or files?*

<details>
<summary>Speaker Notes</summary>

Explain the real computer mechanism directly: the model reads system rules and untrusted webpage text in the exact same word-piece stream. There is no hardware wall inside input text. Real safety lives outside the model in a throwaway sandbox and a narrow key gatekeeper. Cite lab01, lab03, lab07, and Lectures 2, 4, 13.
</details>

---

## Slide 06 — Freeze Line 1 of the Context Window to Cut Turn Rework by 84.6%

**Safe Execution** · *Saved Turn Math & Compute Cost*

> **Core Point:** The computer saves its math for every word piece from line 1 onward. Changing one number near the top forces it to redo all math after it.

**Key Number:** `84.6% Less Rework` — 37.8k Frozen-Top vs. 245k Broken-Top Word Pieces

- Every new turn replays the entire conversation from line 1. Putting clocks, counters, and live tool outputs only at the bottom keeps saved math valid.
- In labs/lab02, freezing line 1 onward cuts a multi-turn run from 245k recomputed word pieces to 37.8k—84.6% saved work (over 6× cheaper).
- When runs grow too long (6,000 word pieces in Assignment 1), shorten older middle turns while keeping the top rules exact and unchanged.

**The Question That Matters:** *Why does updating one timestamp or step counter near line 1 multiply compute work by more than 6× across a 30-turn run?*

<details>
<summary>Speaker Notes</summary>

Walk through the two curves on the chart: rapidly rising rework when line 1 changes versus flat reuse when the top stays frozen. This is Permanent Rule #1—it comes directly from how computer memory and model math work, not model quality.
</details>

---

## Slide 07 — Isolate Grading Sandboxes & Attack Your Own Checker With Cheats

**Honest Grading** · *Isolated Checks & Cheat Testing*

> **Core Point:** Every automated checker is code with blind spots. Run checks in locked sandboxes and test the checker itself with deliberate fakes.

**Key Number:** `Ref 1.0 · Cheat 0.0` — Isolated Grading Sandbox Standard

![Slide 07: Isolate Grading Sandboxes & Attack Your Own Checker With Cheats](/illustrations/plane2-harbor-evals-25d.jpg)

- Isolated grading sandboxes keep test scripts unreachable during the run, checking exact output files and computed numbers directly.
- Before testing any agent, run a known-good reference script and prove it scores 1.0.
- Inject deliberate fakes (forged charts, hardcoded numbers, unreadable plots, wrong totals) to prove both halves: a caught cheat scoring 0.0 and a broken output still slipping past at 1.0.

**The Question That Matters:** *Why do public coding and chart tests stop measuring real skill the moment agents can inspect grading files or exploit checker shortcuts?*

<details>
<summary>Speaker Notes</summary>

Connect directly to CMU 11-768 Assignment 2: students do not just run tests—they build deliberate fake answers to expose where their own checker still fails, catching shortcut gaming before training or shipping.
</details>

---

## Slide 08 — Check Both False Passes and False Fails to Catch Blind Rubber-Stamp Graders

**Honest Grading** · *Balanced Grader Audits*

> **Core Point:** If 80% of answers are good, a lazy automated checker that stamps 'pass' on everything gets 80% plain accuracy while missing every single bug.

**Key Number:** `78.2% vs. 0.000` — Raw Accuracy vs. Balanced Score (60% Retry Cap)

- In labs/lab07, a blind rubber-stamp grader scores 78.2% fake accuracy while earning 0.000 on a balanced score that checks both false passes and false fails.
- Assignment 2 audits an image-and-text AI grader strictly by balanced error checking across unseen, harder chart runs.
- In labs/lab08 (Lecture 20), 64 tries contain a right answer 100% of the time, yet a 15% false-pass grader caps picked accuracy at 60%.

**The Question That Matters:** *Why does generating 64 candidate answers still hit a 60% ceiling whenever your automated checker has a 15% false-pass rate?*

<details>
<summary>Speaker Notes</summary>

Walk through the simple counting math: out of 64 tries, if 1 is right and 63 are wrong, a 15% false-pass rate lets roughly 9 wrong answers pass. Picking among all passed answers then selects a wrong answer most of the time.
</details>

---

## Slide 09 — Save Exact ID Numbers, Not Plain Text, & Edit Logs First

**Learning From Runs** · *Exact Word-Piece IDs & Log Edits*

> **Core Point:** Turning model word-piece ID numbers into text and back splits words differently, so the training loop grades a different action than the model took.

**Key Number:** `7.15× Less Rework` — Exact-ID Merging · 16× Fewer Tries via Log Edits

![Slide 09: Save Exact ID Numbers, Not Plain Text, & Edit Logs First](/illustrations/plane3-scottyrl-flywheel-25d.jpg)

- Text conversion is not reversible: saving plain chat text and re-splitting it during training shifts word boundaries and corrupts the math step that updates the model.
- Passing exact word-piece ID numbers and choice odds straight to the trainer and merging shared starting turns cuts repeated training work by 7.15× (lab06).
- Before spending chip hours on single pass/fail score training, reading failure logs and rewriting broken steps directly needs 16× fewer tries.

**The Question That Matters:** *Why does converting model outputs to plain text and re-splitting them before training silently corrupt the model's updated numbers?*

<details>
<summary>Speaker Notes</summary>

Explain the two-speed loop cleanly: log-guided step editing fixes multi-step pipelines fast with 16x fewer runs; exact word-piece ID training bakes verified behavior into the model's saved numbers without text re-splitting errors.
</details>

---

## Slide 10 — Stop Waiting on Slow Workers & Break the 5× Rerun Trap

**Learning From Runs** · *Non-Blocking Workers & Breaking Stuck Retries*

> **Core Point:** Making fast machines sit idle for one slow task wastes 70% of compute time, while keeping a broken first guess in the context window traps retries.

**Key Number:** `29% → >90% Active` — Non-Blocking Queue With Capped Version Age

- Subtracting the group average score across 2 or 8 tries (instead of 1) removes task-difficulty noise on pass/fail runs.
- A size-limited worker waiting line (bounded queue) lifts machine use from 29% to >90%, while capping model version age (<= 4 updates) and re-weighting older runs prevents drift.
- During live runs, the Anti-Rerun Pivot Guard (ADR-265) clears repeated failed tries and forces a fresh start on a distinct approach.

**The Question That Matters:** *Why do wait-for-all training loops leave ~70% of machines idle, and why does training on very old practice runs destabilize model updates?*

<details>
<summary>Speaker Notes</summary>

Contrast waiting for the slowest 40-turn task against running a size-limited worker queue from Assignment 3. Then connect training variety to live-run variety: without clearing stale failed tries, agents spend 5x retries tweaking their first wrong guess.
</details>

---

## Slide 11 — Fast Code Generation Creates Review Backlogs & Comprehension Debt

**Keeping Humans in Charge** · *Human Review & Understanding*

> **Core Point:** Generating code takes seconds while human review takes an hour. Full one-shot handoffs speed up one ticket while hollowing out team knowledge.

**Key Number:** `40 Diffs → 31 Backlog` — Daily Code Output vs. Human Review Speed

![Slide 11: Fast Code Generation Creates Review Backlogs & Comprehension Debt](/illustrations/plane4-human-trust-25d.jpg)

- In labs/lab08, raising agent output to 40 large review diffs per day leaves 31 proposed code changes per day sitting unreviewed.
- Valerie Chen's Lecture 19 ((Im)Paired Programming, arXiv:2607.26375) shows closing a ticket without human mental engagement creates comprehension debt.
- Weigh stakes and uncertainty across three actions (act silently, ask the human, or stop), and attach small review diffs, check outputs, and replay logs.

**The Question That Matters:** *Why can handing entire coding tickets to an agent speed up today's code release while slowing down a team's ability to debug next month's outage?*

<details>
<summary>Speaker Notes</summary>

Make the human limit unmistakable. Cite Valerie Chen (L19), Zora Wang (L17), and Karthik Narasimhan (L22): trust does not come from confident prose. It comes from small review diffs, attached proof outputs, and keeping humans mentally active in design.
</details>

---

## Slide 12 — Prevent File Clashes With One Writer, Many Readers, and Two Progress Lists

**Keeping Humans in Charge** · *Multi-Agent Coordination*

> **Core Point:** Parallel agents editing the same files write conflicting designs and drift into private shorthand. Run reads in parallel, route all edits through one writer, and count stalls.

**Key Number:** `1 Writer, Many Readers` — Auditable Multi-Agent Control Rule

- CMU 11-768 Lecture 18 shows agents under tight turn limits invent unreadable shorthand humans cannot audit, and confident bluffs outvote quiet facts.
- One Writer / Many Readers (ADR-266) runs read-only workers in parallel to gather facts, while one accountable writer applies all edits via fixed-format handoffs.
- Two separate lists prevent polite infinite loops: a Task List holds facts and plans, while a Progress List counts stalls and forces replanning.

**The Question That Matters:** *Why do two parallel coding agents editing the same codebase often produce broken combined code even when each change passes its own local test?*

<details>
<summary>Speaker Notes</summary>

Explain the Missing Facts limit directly: parallel writers cannot see each other's in-flight design choices. Separating parallel read-only fact gathering from a single writer eliminates silent clashes while the stall counter breaks loops.
</details>

---

## Slide 13 — Map 81 Frontier Controls to Six Hard Limits Instead of Chasing Scattered Tricks

**Field Map & Proofs** · *Frontier Research Map*

> **Core Point:** Sorting 81 frontier techniques by system layer and hard limit turns scattered papers into a practical engineering map.

**Key Number:** `81 Proven Controls` — Mapped Across 27 Open Problems and 9 Areas

- Safe Execution: Frozen input tops, combined keyword + meaning search, throwaway sandboxes, and one-writer multi-agent control.
- Honest Grading: Consecutive-run checks, balanced grader audits, isolated test sandboxes, step-level checks, and forced fresh-start pivots.
- Learning & Human Control: Log-guided edits, exact word-piece ID non-blocking training, pruning old patches, stopping comprehension debt, and fixed-format handoffs.

**The Question That Matters:** *Why does grouping 81 frontier techniques by hard limit prevent teams from adopting flashy patches that break under real workloads?*

<details>
<summary>Speaker Notes</summary>

Tour the 9 engineering areas briefly. Every open problem links a real failure mechanism to one of the six hard limits (Rework & Waiting, No Hard Wall, Bad Grader Score, Missing Facts, Narrow Tries, Late Signal) and a concrete engineering control.
</details>

---

## Slide 14 — Four CMU 11-768 Projects Verify Every Agent Layer in Runnable Code

**Field Map & Proofs** · *Hands-On Verification · CMU 11-768*

> **Core Point:** Every layer of this four-part system is built and measured in runnable code across CMU 11-768's four graded projects.

**Key Number:** `4 Graded Projects` — Execution Loop, Eval Suite, Training Loop, and Research

![Slide 14: Four CMU 11-768 Projects Verify Every Agent Layer in Runnable Code](/illustrations/plane2-harbor-evals-25d.jpg)

- Execution Loop (Assignment 1, 10%): Shared observe-act agent loop, on-demand manuals, middle-turn shortening at 6,000 word pieces, and a 4-way chess input study.
- Honest Grading (Assignment 2, 15%): Balanced grader audit on an image-and-text AI grader, 5 unseen chart tasks, 5 isolated Harbor grading sandboxes, reference checks, and deliberate cheat tests.
- Training Loop (Assignment 3, 15%) & Research (50%): Exact word-piece ID merging, group baselines (1 vs. 2 and 8 tries), non-blocking worker queue with small add-on model layers, plus team research.

**The Question That Matters:** *Why does building turn shortening, cheat-tested graders, and exact-ID non-blocking training from scratch expose bugs that off-the-shelf tool wrappers hide?*

<details>
<summary>Speaker Notes</summary>

Ground every claim in runnable course deliverables. Remind the audience that every number on these slides comes from pinned course specifications and repeatable standard-computer verification labs.
</details>

---

## Slide 15 — Keep Eight Permanent System Laws and Delete Temporary Instruction Patches on Upgrade

**What Lasts** · *Architecture Filter*

> **Core Point:** Invest engineering time in rules that survive every model upgrade, and delete old instruction workarounds whenever a stronger model arrives.

**Key Number:** `~11% Overhead Cut` — Keep 8 Permanent Rules, Delete Temporary Patches

- Permanent Rules: Frozen input top (84.6% saved work), throwaway sandboxes (38.0% → 1.5%), exact word-piece IDs (7.15×), false-pass ceiling (60%), review backlog, and 5-in-a-row math.
- Compounding Engineering: Non-blocking parallel training (>90% machine use), audited manual catalogs (89.6% size cut), and visual + page-structure clicks (62.3% → 95.0%).
- Delete on Upgrade: Hand-tuned step scripts, rigid retry scripts, and turn-1 mega-instructions (~11% overhead that fights stronger newer models).

**The Question That Matters:** *Why does keeping last year's elaborate instruction scaffolding often make a newly released stronger model cost more and solve fewer tasks?*

<details>
<summary>Speaker Notes</summary>

Give engineering leaders a clean filter: if a piece of code addresses a hard limit of compute time, probability, or human attention, keep it and invest deeply. If it only patches an older model's formatting bug, delete it on the next model upgrade.
</details>

---

## Slide 16 — Build Proof-Carrying Agent Systems for Human Understanding

**What Lasts** · *Closing Takeaway*

> **Core Point:** The dependable agent systems of 2026 prioritize verified consecutive-run reliability and human understanding, not raw text speed.

**Key Number:** `Proof-Carrying Agents` — Safe Execution, Honest Grading, Learning, and Human Control

![Slide 16: Build Proof-Carrying Agent Systems for Human Understanding](/illustrations/big-picture-4plane-os-25d.jpg)

- Fix the surrounding software first (frozen input tops, throwaway sandboxes, strictly checked tools) and update model numbers later using exact word-piece IDs and capped-age worker queues.
- Gate every release on 5-in-a-row stability, balanced grader scores, and isolated cheat-tested automated checkers.
- Ship small, reversible review diffs with attached proof outputs under one-writer, two-list control so humans stay in command.

**The Question That Matters:** *When generating code becomes nearly free, what happens to your organization if verification and human understanding stay unbuilt?*

<details>
<summary>Speaker Notes</summary>

Close on the four-part system diagram. Leave the audience with one concrete takeaway: stop trying to instruct a model into being safe and reliable—build the four software layers that enforce hard walls and attach proof to every action.
</details>
