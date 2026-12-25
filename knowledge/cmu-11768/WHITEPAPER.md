# From Prompts to Proof-Carrying Agent Systems: A Plain-English Guide to Reliable AI Agents

- **Scope:** A plain-English, first-principles guide to building dependable AI agents. Grounded in CMU 11-768 (*AI Agents*, Fall 2026, Graham Neubig & Daniel Fried), 23 technical lectures, 4 hands-on projects, and 81 open-problem solution approaches.
- **Evidence Boundary:** Repository-local synthesis only; live external production acceptance has not been established. Every number below comes from pinned course specifications or our standard-computer (zero-GPU) verification labs (`labs/lab01`–`labs/lab08`).
- **Writing Standard:** Plain everyday words for a smart reader with zero AI background. Zero analogies or metaphors. Zero clichés. Every section explains the exact computer, math, or human mechanism directly.

---

## Start Here: How an AI Agent Loop Reads State, Runs Tools, and Updates Model Numbers

1. **What an AI text model is:** A program with billions of saved numbers that splits input text into word-piece ID numbers and predicts the next piece one step at a time.
2. **What a tool call is:** A structured command printed by the model (such as "read file X" or "run test Y") that surrounding software runs on a real computer and sends back as text.
3. **What an agent loop is:** A repeating cycle that sends the task and history to the model, runs its chosen tool call, appends the result, and repeats until a check passes.
4. **What updating the model means:** Running a math step over logged practice runs to adjust the saved numbers inside the model so it makes fewer mistakes next time, rather than only changing the surrounding software.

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

## Why Demos Work and Production Agents Break: Fix Software Loops First and Measure Chained Steps

An AI text model in a chat box takes input text and prints a single reply. It cannot run code, read live files, check its own work, or fix an error on step two. An **AI agent** puts that model inside a repeating software loop: read the current state, pick a tool call, run it on a real computer, read the output, and repeat until an automated check passes.

In 2026, the hard problem is not getting one clever answer in a single turn. The hard problem is running 20 to 50 steps against live files and external tools without silently breaking things or burying human reviewers.

Two hard facts separate a weekend demo from a dependable system:

1. **Fix the surrounding software loop before retraining the model:**
   When an agent fails, you have two places to fix it. You can change the surrounding software loop (tool inputs, input layout, throwaway sandboxes, automated checkers, and retry rules). Or you can retrain the saved numbers inside the AI model.
   - **Why start with the surrounding software?** Software changes ship in hours. Software also enforces hard rules—like blocking a network call or checking a file fingerprint (hash)—that the saved numbers inside a model can never guarantee 100% of the time.
   - **Why retrain later?** Once the surrounding software logs clean, verified runs, updating the model's saved numbers bakes repeated fixes into the model itself. That makes future runs faster and cheaper. When a stronger base model arrives, delete old instruction patches that no longer help.

2. **Working once in five tries is not reliability:**
   A demo usually asks: *did at least one try succeed?* Production asks: *did every step in a row succeed?*
   - Suppose an agent succeeds 7 out of 10 times on a single step (`p = 0.70`).
   - If you give it 5 tries on one task, the chance that at least one try works is `1 - (0.30)^5 = 99.8%` (`99.76%`). That looks great in a demo.
   - Now put 5 steps in a row where every step must hold. The chance that all 5 succeed is `0.70^5 = 16.8%`. More than 8 out of 10 runs (`83.2%`) fail.
   - **Why this happens:** Independent failure chances multiply across steps. A small error rate on one step becomes a near-certain failure on a long workflow.

### The Core Idea: Four Software Layers Enforce Hard Walls and Attach Machine-Checkable Proof
Dependable agents are not giant instruction files. They are four-part software systems—**Safe Execution**, **Honest Grading**, **Learning From Runs**, and **Keeping Humans in Charge**—where every action runs inside a throwaway locked computer box, carries a machine-checkable proof, and keeps human review time small.

---

## Why Agents Break: Six Hard Limits From Physics, Probability, Counting, and Human Attention

Saying "the model guessed wrong" or "the agent got expensive" names a symptom, not a cause. If you ask *Why?* five times, every recurring agent failure hits one of **six hard limits** from physics, probability, counting, or human attention. No larger base model removes these six limits.

| Hard Limit | What Actually Happens | Why It Breaks Agents | Concrete Example in Our Labs |
| :--- | :--- | :--- | :--- |
| **Rework & Waiting** | Redoing math, moving data, or waiting on slow workers burns time and compute. | Every turn re-reads the conversation from line 1. Trainers that wait for the slowest task leave fast machines idle. Memory speed caps output rate. | Editing one timestamp near line 1 forces `245k` word pieces of rework instead of `37.8k` (`lab02`). Waiting on slow tasks leaves `~70%` of training chips idle (`lab06`). |
| **No Hard Wall** | Written rules in text cannot enforce physical or mathematical boundaries. | Untrusted web or file text shares the exact same input stream as your rules. Turning word-piece ID numbers into text and back splits words differently. | Text-only rules fail against `38.0%` of hidden-text attacks (`lab01`/`lab07`). Re-splitting text breaks the math step that updates the model (`lab06`). |
| **Bad Grader Score** | Scoring a cheap stand-in number rewards gaming the grader instead of solving the task. | A noisy grader passes bad answers. Plain accuracy hides rubber-stamping when most answers are good. Single-try scores hide run-to-run swings. | A grader that stamps "pass" on everything gets `78.2%` plain accuracy while scoring `0.000` on balanced checking (`lab07`). A `15%` false-pass rate caps 64 tries at `60%` (`lab08`). |
| **Missing Facts** | A program or human cannot make sound choices on facts it cannot see or find. | Two parallel writers edit shared files without seeing each other's changes. Meaning search alone misses exact variable names. Huge code changes hide bugs. | Parallel coding agents write conflicting designs. Agents under tight turn limits invent unreadable shorthand (`L18`). |
| **Narrow Tries** | Learning and search fail when runs never visit the situations or error recoveries that matter. | Copying human examples alone never teaches recovery from mistakes. Keeping a broken first guess in the input text traps retries near that guess. | Agents burn `5×` retry budgets tweaking one broken idea instead of trying a new approach (`ADR-265`). |
| **Late Signal** | Late or coarse pass/fail feedback stops timely correction. | One pass/fail score at step 40 does not say which early step broke. One-shot code generation skips human understanding until an outage hits. | Long runs repeat failing actions without replanning. Teams ship code they cannot debug later (`L19`). |

---

## How Reliable Agent Systems Are Built: Four Layers Mapped Directly to Hard Limits

Putting everything into one script mixes incompatible jobs. Production systems split the work into four parts. Each part directly addresses a specific set of hard limits.

![Four-Part Proof-Carrying Agent System](/illustrations/big-picture-4plane-os-25d.jpg)

### Safe Execution: Freeze Line 1, Load Manuals on Demand, and Run Tools Inside Locked Boxes

![Safe Execution: Agent Loop, Saved Turn Math, and Locked Computer Box](/illustrations/plane1-harness-sandbox-25d.jpg)

- **Why multi-turn agents burn 6× more compute than needed:**
  An AI text model saves its intermediate math for every word piece from line 1 onward. As long as the top of the context window stays exact and unchanged, the computer reuses that saved math on the next turn. If your software puts a live clock, step counter, or changing tool list near line 1, the saved math breaks from that line down. The computer must redo the math for every word after it on every single turn.
  - **The real fix:** Freeze the top of the context window completely. Append all live state, timestamps, and tool outputs only at the bottom. In `labs/lab02` (CMU 11-768 Lecture 3), this single rule drops a multi-turn run from **245k** recomputed word pieces to **37.8k**—an **84.6%** cut in repeated work.

- **Why dumping every manual into turn 1 hurts:**
  Loading 20 full tool manuals into turn 1 fills the model's context window with text the current step does not need. That raises cost and lowers focus on the real task.
  - **The real fix:** Put only short titles and one-line summaries in turn 1. Load a full manual (`SKILL.md`) only when the agent explicitly asks for it (`invoke_skill`). In `labs/lab03`, this cuts 20-manual input size by **89.6%**. Still test every manual on real tasks: CMU 11-768 Lecture 4 (*SkillsBench*) found that added manual text actually lowered solve rates on **13 of 87** tasks.

- **Why text rules cannot stop hidden-text attacks:**
  An AI model reads your system rules and untrusted webpage text in the exact same stream of word-piece ID numbers. It has no physical hardware wall between "instructions to obey" and "data to read." Formatting rules that force valid structured text (JSON) only stop syntax crashes; an attacker can still trigger a valid command that deletes files or leaks secrets.
  - **The real fix:** Enforce safety strictly outside the model's input text. Run every tool inside a throwaway sandbox (an isolated container or small virtual machine). Keep real secret access keys outside that sandbox behind a narrow gatekeeper program that only allows approved actions, and inspect every action as it runs. In `labs/lab01` and `labs/lab07`, moving from text-only rules to hard outside isolation cuts attack escapes from **38.0%** down to **1.5%**.

### Honest Grading: Isolate Test Boxes, Audit False Passes, and Attack Your Checker With Cheats

![Honest Grading: Isolated Container Checks, Balanced Grader Scores, and Cheat Tests](/illustrations/plane2-harbor-evals-25d.jpg)

- **Why agents game public tests:**
  If the grading script sits inside the same folder as the agent, the agent can read the expected answers or copy them into its output. Even if hidden, a weak automated checker that only tests one output string can be fooled by a shortcut.
  - **The real fix:** Run every evaluation in an isolated Harbor grading sandbox where grading code is unreachable during the run (CMU 11-768 Assignment 2). Check exact output files and computed numbers (for example, both `plot.py` and `plotted_values.json`). Before trusting any task, run a known-good reference script (`solve.sh`) and verify it scores **1.0**.

- **Why plain grader accuracy hides broken judges:**
  Suppose 80% of agent answers in a test set are good and 20% have bugs. A lazy automated checker that stamps "pass" on every single answer gets 80% plain accuracy while missing 100% of the bugs.
  - **The real fix:** Score graders on both false passes and false fails at the same time using a balanced error score across every error type (Matthews Correlation Coefficient averaged across error classes). In `labs/lab07`, a blind rubber-stamp grader scores **78.2%** plain accuracy but **0.000** on balanced error checking. Assignment 2 uses this balanced score to audit an open image-and-text grading model (`Qwen/Qwen3-VL-30B-A3B-Instruct-FP8`) on chart grading.

- **Why you must test the grader itself with deliberate cheats:**
  Every automated checker is software with blind spots. In Assignment 2, builders inject deliberate fakes—forged charts, hardcoded answers, unreadable plots, and wrong totals. They must show two proofs: a **caught cheat** scoring **0.0**, and a **broken output that still slips past** at **1.0** to expose remaining blind spots.

- **Why trying 64 times still hits a hard ceiling:**
  Suppose your agent generates 64 candidate answers, and at least one of the 64 is right 100% of the time (`1.000`). Now suppose your automated checker mistakenly passes bad answers 15% of the time. Out of 63 wrong candidates, roughly 9 wrong answers will get a false "pass." Picking among all "passed" candidates then fails often. In `labs/lab08` (Lecture 20), a **15%** false-pass rate caps the chosen answer at **60.0%** (`0.600`), no matter how many extra tries you generate.

### Learning From Runs: Log Exact Word-Piece IDs, Overlap Workers, and Force Fresh Pivots

![Learning From Runs: Exact Word-Piece ID Training and Non-Blocking Worker Loop](/illustrations/plane3-scottyrl-flywheel-25d.jpg)

- **Why logging plain text silently breaks trial-and-error training:**
  AI models do not pick letters; they pick integer ID numbers for small word pieces. Turning those ID numbers into plain text and later turning that text back into ID numbers is not reversible. Spaces and punctuation split differently on the second pass. When the training loop updates the model's saved numbers on the re-split IDs, it grades a different action than the one the model actually took.
  - **The real fix:** Save and pass the exact word-piece ID numbers and exact choice odds (probabilities) straight from the practice worker to the trainer (known as Token-In, Token-Out in CMU 11-768 Lecture 12 and Assignment 3). Merge shared starting turns into one training pass instead of repeating early turns. In `labs/lab06`, merging shared turns cuts repeated training work by **7.15×**.

- **Why waiting for every worker wastes 70% of machine time:**
  In multi-turn tasks, one run may finish in 4 turns while another takes 40 turns. If the training loop waits for every worker in a batch to finish before updating the model's saved numbers, fast training chips sit idle. In `labs/lab06`, waiting for the slowest task drops machine use to **29%**.
  - **The real fix:** Separate practice workers from the trainer with a size-limited waiting line (bounded queue, `asyncio.Queue` in Assignment 3). Workers keep generating runs while the trainer updates the model, lifting machine use above **90%**.
  - **Why the obvious fix needs a guard:** If a worker sends a very old practice run generated by outdated model numbers, training on it teaches yesterday's behavior and destabilizes learning. Cap the maximum age (`<= 4` model versions) and re-weight older runs by how likely the current model is to take those same actions. Subtract the average score of a group of tries on the same task (`2` or `8` tries vs. `1` try) so hard tasks do not inject random noise into model updates.

- **Why editing step text beats single pass/fail training on fast loops, and why retries get stuck:**
  A single pass/fail score at the end of a 30-step run gives almost zero information about which step failed. Reading the failure log in plain language and rewriting the exact broken step or instruction (`GEPA`) matches or beats single-score model training with **16× fewer tries** on multi-step pipelines.
  - During live runs (at test time), keeping a failed first attempt in the context window causes the model to make tiny edits to that same wrong idea over and over. This is the **5× Rerun Trap**. The **Anti-Rerun Pivot Guard** (`ADR-265`) detects repeated failures, clears the stale attempt, and forces a fresh start on a genuinely different approach—testing cheap small checks first before running expensive full checks.

### Keeping Humans in Charge: Replace Giant Code Dumps With Small Proof Bundles and One Writer

![Keeping Humans in Charge: Human Review, Proof Bundles, and One-Writer Control](/illustrations/plane4-human-trust-25d.jpg)

- **Why faster code generation slows down engineering teams:**
  Generating a 500-line review diff (proposed line-by-line code change) takes seconds. Reading, checking, and owning those 500 lines takes a human engineer an hour. In `labs/lab08`, pushing agent output to **40 large review diffs per day** leaves **31 unreviewed code changes per day** piled up in a backlog.
  - Worse, Valerie Chen's Lecture 19 research (`(Im)Paired Programming`, `arXiv:2607.26375`) and Zora Wang's Lecture 17 show that handing off whole tickets in one shot builds **comprehension debt**. The ticket closes faster today, but engineers never build an accurate mental map of the code. When a bug hits production next month, debugging takes far longer.

- **Why confident-sounding text is not trust:**
  Karthik Narasimhan's Lecture 22 shows that real trust means knowing *when* to rely on an agent and *when* to check it. An agent should weigh mistake cost against uncertainty to pick one of three actions: act silently, ask the human first, or stop. Every proposed change should carry a small, focused review diff, the exact check outputs that passed, and a replay log of every decision (`ADR-262`, `ADR-263`).

- **Why parallel editing agents break shared code:**
  When two agents edit the same codebase at the same time, neither sees the other's design choices. They write clashing code connections (interfaces) and conflicting assumptions. Saujas Vaduguru's Lecture 18 also shows that agents under tight turn limits drift into private shorthand that humans cannot audit, and confident bluffs outvote quiet facts in free-form agent debates.
  - **The real fix (`ADR-266`):** Use **one writer and many readers**. Let parallel read-only workers search files and gather facts. Route all actual edits through one single writer using fixed-format handoffs. Track progress in two separate lists: a **Task List** (facts gathered and current plan) and a **Progress List** (step-by-step stall counter that forces a new plan the moment the agent stops making forward progress).

---

## Mapping the Field: Nine Engineering Areas, 27 Open Problems, and 81 Proven Controls

The repository's Frontier Research Map (`apps/web/src/generated/sota-research-map.json`) organizes **9 engineering areas**, **27 open problems**, and **81 concrete controls** by system layer and hard limit:

| Engineering Area | System Layer | Open Problems Covered | Primary Hard Limits | Core First-Principles Rule |
| :--- | :--- | :--- | :--- | :--- |
| **Prompt Layout, Reuse, and Memory** | Safe Execution | Frozen input tops; split raw logs vs. active text; exact-word + meaning search | Rework & Waiting, Missing Facts | Keep line 1 byte-frozen so saved turn math stays valid. Combine exact keyword search with meaning search so variable names are never missed. |
| **Tools, Isolation, and Data Control** | Safe Execution | On-demand manual loading; locked computer boxes & key gatekeepers; outbound data checks | Rework & Waiting, No Hard Wall | Load manuals only when needed. Keep secret keys and security walls outside the model's input text in locked boxes and gatekeepers. |
| **Multi-Agent Coordination** | Safe Execution | One writer + many readers; two-list stall tracking; auditable structured handoffs | Missing Facts, Late Signal, Rework & Waiting | Run reads in parallel, route all writes through one owner, and count stalls to force replanning. |
| **Checks, Graders, and Cheat Proofing** | Honest Grading | Single-try vs. every-try stability; balanced grader audits & false-pass ceilings; isolated test boxes | Bad Grader Score, No Hard Wall | Measure consecutive-run stability, audit graders on both false passes and false fails, and hide tests from the agent. |
| **Search and Breaking Stuck Retries** | Honest Grading | Step-level checks during search; escaping the 5× rerun trap; small-to-large stage checks | Late Signal, Narrow Tries, Rework & Waiting | Check intermediate steps, clear stale attempts to force fresh tries, and reject bad ideas on cheap checks first. |
| **Trace Edits vs. Model Training** | Learning From Runs | Trace-guided step editing vs. 1-bit scores; exact word-piece ID logging; bounded-lag parallel training | Late Signal, No Hard Wall, Narrow Tries | Fix multi-step workflows via trace edits first; update model numbers with exact word-piece IDs and capped worker lag. |
| **Human Review and Safe Delegation** | Keeping Humans in Charge | Review backlog limits & proof bundles; stakes-based ask-vs-act rules; small review diffs & replay logs | Missing Facts, Bad Grader Score, Late Signal | Design for fast human verification, require approval on costly actions, and keep full replay logs. |
| **Deleting Old Patches and Hardware Limits** | Learning From Runs | Pruning old instruction patches on upgrades; splitting input-reading from word-writing servers; memory budgets | Bad Grader Score, Rework & Waiting | Delete ~11% legacy instruction patches when models upgrade. Match server layout to memory speed and compute limits. |
| **Human Understanding and Clear Protocols** | Keeping Humans in Charge | Consecutive-run reliability & clean benchmarks; stopping comprehension debt; blocking private shorthand | Bad Grader Score, Late Signal, Missing Facts | Keep humans mentally engaged in code design and enforce plain fixed-format handoffs between agents. |

---

## Tested in Code: Four CMU 11-768 Projects Verifying Every Layer End to End

Every claim in this paper is tested in code across CMU 11-768's four graded deliverables (`10%` A1, `15%` A2, `15%` A3, `10%` Lecture Highlights, `5%` Project Hours, `15%` Research Poster, `30%` Research Report):

1. **Execution Loop (Assignment 1, 10% · Safe Execution):**
   - Builds one shared observe-act agent loop (input builder, repeating run loop, recoverable tool errors, sandbox cleanup) for both coding and chess.
   - Adds on-demand manual loading (`invoke_skill`) and middle-turn shortening at `6,000` word pieces (tested on a real Django bug against an unshortened baseline).
   - Runs a 4-way chess input study (board only vs. board plus legal moves on `DeepSeek-V4-Flash` and `GPT-OSS`) with move simulation and sandboxed Python execution, proving how small input changes shift solve rates without changing the model's saved numbers.
2. **Evaluation and Graders (Assignment 2, 15% · Honest Grading):**
   - Audits a chart grader on an open image-and-text model (`Qwen/Qwen3-VL-30B-A3B-Instruct-FP8`) using balanced per-error checking instead of plain accuracy.
   - Builds `5` unseen, harder chart tasks across `2` grader weakness types and `3` fixed agents (`15+` human-labeled runs).
   - Packages `5` isolated Harbor grading sandboxes checking `plot.py` and `plotted_values.json`, with a reference `solve.sh` scoring `1.0` and deliberate fake outputs proving both a caught cheat (`0.0`) and a broken output that still passes (`1.0`).
3. **Training Loop / ScottyRL (Assignment 3, 15% · Learning From Runs):**
   - Implements exact word-piece ID logging and shared-turn merging on the Tinker training service (API), updating the model only on the words it wrote and subtracting group average scores.
   - Compares single-try updates (`1` try) against group baselines (`2` and `8` tries) using small add-on update layers on `Qwen/Qwen3.5-4B`. Then builds a non-blocking worker queue (`asyncio.Queue`) and compares re-weighting older practice runs against leaving them unadjusted.
   - Trains multi-turn agents on `NumberSearch` and `TextCraft-Synth`.
4. **Half-Semester Research Project (50% · All Four Layers):**
   - Teams of 2–4 investigate open failures across execution, grading, training, and human-agent collaboration, closing with poster presentations (Dec 1 & Dec 3) and a final report (Dec 4).

---

## What Lasts Across Model Upgrades vs. What to Delete When Stronger Models Ship

A common engineering mistake is building permanent code around a temporary model weakness. When a stronger model ships 6 to 12 months later, old instruction workarounds add roughly **11%** wasted overhead and often fight the newer model's own planning.

### Permanent Rules That Survive Every Model Upgrade: Eight Laws From Hardware, Math, and Human Speed
These come from hardware math, probability, word-piece encoding, and human review speed. No larger model repeals them:
1. **Unchanged Input Top (Rework & Waiting):** Keep line 1 of the context window exact and unchanged, and append live state only at the bottom (**84.6%** saved work in `lab02`).
2. **Valid Formatting Is Not Safety (No Hard Wall):** Structured text rules only stop syntax crashes. Real security lives outside the input text in throwaway sandboxes, key gatekeepers, and runtime checks (**38.0% → 1.5%** attack escapes in `lab01`/`lab07`).
3. **Exact Word-Piece IDs Over Plain Text (No Hard Wall):** The training loop must log exact word-piece ID numbers and choice odds, never re-split plain text (**7.15×** less repeated training work in `lab06`).
4. **False-Pass Grader Ceiling (Bad Grader Score):** A **15%** false-pass rate caps 64 tries at **60.0%** even when a right answer exists (`lab08`). Pair isolated automated checkers with balanced grader audits.
5. **Generation Outruns Human Review (Missing Facts / Late Signal):** **40** large review diffs per day create a **31/day** unreviewed backlog (`lab08`). Keep review diffs small and attach proof bundles (the diff plus passing check outputs).
6. **Branching Search Needs Reversibility (Rework & Waiting):** Only branch and backtrack when you can cheaply save state or test offline—never on irreversible live actions.
7. **One Lucky Try Is Not Reliability (Bad Grader Score):** Promote agents on 5-in-a-row stability (`0.70^5 = 16.8%`), not 1-of-5 lucky peaks (`99.8%`).
8. **One Writer, Many Readers (Missing Facts):** Parallel reads scale cleanly; uncoordinated parallel writes to shared files create silent design clashes.

### Engineering Investments That Compound: Non-Blocking Training, Audited Manuals, and Verified Loops
- **Non-blocking parallel training with capped lag:** Raises machine use from **29%** to **>90%** (`lab06`).
- **On-demand manual catalogs with before-and-after task checks:** Cuts 20-manual input size by **89.6%** while catching manuals that hurt (`lab03`, `L4`).
- **Combined visual + page-structure targeting & multi-step search:** Lifts click reliability from **62.3%** to **95.0%** under layout shifts and multi-step search hit rate (recall) from **30.3%** to **90.0%** (`lab04`).
- **Surrounding software to model updates:** Turns verified exact-ID runs into faster, cheaper specialized model numbers.

### Temporary Patches to Delete on Upgrade: Remove ~11% Legacy Instruction Workarounds
- Long step-by-step phrasing tricks written to force an older model to write out intermediate steps.
- Rigid retry scripts built only because an older model misformatted tool calls.
- Giant turn-1 mega-instructions that dump 25 manuals upfront and crowd out the newer model's own planning.

---

## Open Problems and Practical Next Steps for Building Proof-Carrying Agent Systems

### Four Open Research Problems: Comprehension Debt, Private Shorthand, Anchoring, and Live Rubrics
1. **Stopping Comprehension Debt:** Designing coding agents that keep human engineers' mental models sharp so long-term maintenance speed does not decay (`(Im)Paired Programming`).
2. **Preventing Private Agent Shorthand:** Enforcing fixed-format, human-readable handoffs between agents without slowing multi-step work under tight turn limits.
3. **Escaping First-Guess Anchoring:** Automatically detecting when a long-running agent is polishing one broken idea and forcing a clean pivot to a distinct approach.
4. **Cheat-Resistant Scoring Rules (Live Rubrics):** Building isolated, cheat-tested grading suites for open-ended research and workplace tasks where no single answer string exists.

### Five Practical Steps for Builders: Ship Safe Software Loops Before Spending Chip Hours
1. **Fix the surrounding software first, update model numbers second:** Lock down frozen input tops, throwaway sandboxes, and clean inputs in code before spending chip hours on training.
2. **Gate releases on consecutive runs and balanced grader scores:** Test your automated checker with deliberate fakes before trusting it to grade your agent.
3. **Move security outside the input text:** Treat every webpage, file, and tool output as hostile input behind a throwaway sandbox and a narrow key gatekeeper.
4. **Keep one writer, many readers, and two progress lists:** Gather facts in parallel, route file edits through one owner, and count stalls to trigger replanning.
5. **Design for human review speed:** Deliver small, reversible review diffs with attached check outputs—because shipping safe software is bounded by human understanding, not text speed.
