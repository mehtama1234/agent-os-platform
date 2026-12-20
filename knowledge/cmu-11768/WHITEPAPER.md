# From Prompts to Proof-Carrying Agent Systems: A First-Principles Synthesis of AI Agents (CMU 11-768 & 2026 Frontier)

- **Scope:** A plain-English, first-principles guide to building dependable AI agents. Grounded in CMU 11-768 (*AI Agents*, Fall 2026, Graham Neubig & Daniel Fried), 23 technical lectures, 4 hands-on projects, and 81 open-problem solution approaches.
- **Evidence Boundary:** Repository-local synthesis (`evidence_class: "repository_local_only"`, `external_m5_acceptance: "not_established"`). Every number below comes from pinned course specs or our zero-GPU verification labs (`labs/lab01`–`labs/lab08`).
- **Writing Standard:** Plain everyday words. Zero analogies. Zero clichés. Every section explains the exact computer, math, or human mechanism directly.

---

## 1. The Big Picture: Why Demos Work and Production Agents Break

A language model in a chat box takes text in and prints text out. It cannot run code, read live files, check its own work, or fix an error on step two. An **AI agent** puts that model inside a software loop: read the current state, pick a tool call, run it in a real environment, read the output, and repeat until a check passes.

In 2026, the hard problem is not getting one clever answer in a single turn. The hard problem is running 20 to 50 steps against live files and external tools without silently breaking things or burying human reviewers.

Two hard facts separate a weekend demo from a dependable system:

1. **Fix the outer software loop before retraining the model:**
   When an agent fails, you have two places to fix it. You can change the outer software loop (tool inputs, prompt layout, isolated execution boxes, automated checks, and retry rules). Or you can retrain the neural network weights.
   - **Why start with the outer loop?** Software changes ship in hours. They also enforce hard rules—like blocking a network call or checking a file hash—that neural network weights can never guarantee with 100% certainty.
   - **Why retrain later?** Once the outer loop logs clean, verified runs, training bakes repeated workarounds into the model itself. That makes future runs faster and cheaper. When a stronger base model arrives, delete old prompt patches that no longer help.

2. **Working once in five tries is not reliability:**
   A demo usually asks: *did at least one try succeed?* Production asks: *did every step in a row succeed?*
   - Suppose an agent succeeds 7 out of 10 times on a single step (`p = 0.70`).
   - If you give it 5 tries on one task, the chance that at least one try works is `1 - (0.30)^5 = 99.76%`. That looks great in a demo.
   - Now put 5 steps in a row where every step must hold. The chance that all 5 succeed is `0.70^5 = 16.8%`. More than 8 out of 10 runs (`83.2%`) fail.
   - **Why this happens:** Independent failure chances multiply across steps. A small error rate on one step becomes a near-certain failure on a long workflow.

### Core Thesis
Dependable agents are not giant prompts. They are four-part software systems—**Execution**, **Verification**, **Learning**, and **Human Control**—where every action runs inside a hard isolation box, carries a machine-checkable proof, and keeps human review time small.

---

## 2. Six Hard Limits Behind Every Agent Failure

Saying "the model hallucinated" or "the agent got expensive" names a symptom, not a cause. If you ask *Why?* five times, every recurring agent failure hits one of **six hard limits** from physics, probability, counting, or human attention. No larger base model removes these six limits.

| Hard Limit | What Actually Happens | Why It Breaks Agents | Concrete Example in Our Labs |
| :--- | :--- | :--- | :--- |
| **`waiting_or_movement`** | Redoing math, moving data, or waiting on slow workers burns time and compute. | Every turn re-reads the conversation from line 1. Sync trainers wait for the slowest episode. Memory bandwidth caps token speed. | Editing one timestamp near line 1 forces `245k` tokens of rework instead of `37.8k` (`lab02`). Waiting on slow tasks leaves `~70%` of GPUs idle (`lab06`). |
| **`boundary_constraint`** | Text instructions cannot enforce hard physical or math walls. | Untrusted web or file text shares the same input stream as your rules. Turning number codes into text and back shifts word splits. | Prompt-only rules fail against `38.0%` of hidden-text attacks (`lab01`/`lab07`). Re-splitting text breaks training math (`lab06`). |
| **`incentive_or_proxy_gap`** | Scoring a cheap stand-in metric rewards gaming the grader instead of solving the task. | A noisy grader passes bad answers. Raw accuracy hides rubber-stamping when most answers are good. Single-try scores hide variance. | A grader that stamps "pass" on everything gets `78.2%` accuracy while missing every bug (`lab07`). A `15%` false-pass rate caps 64 tries at `60%` (`lab08`). |
| **`information`** | A program or human cannot make sound choices on facts it cannot see or find. | Two parallel writers edit shared files without seeing each other's changes. Vector search alone misses exact variable names. Large diffs hide bugs. | Parallel coding agents write conflicting designs. Agents under tight turn limits invent unreadable shorthand (`L18`). |
| **`sample_support`** | Learning and search fail when runs never visit the states or error recoveries that matter. | Copying human examples alone never teaches recovery from mistakes. Keeping a broken first guess in context traps retries near that guess. | Agents burn `5×` retry budgets tweaking one broken idea instead of trying a new approach (`ADR-265`). |
| **`feedback_or_delay`** | Late or coarse signals stop timely correction. | One pass/fail score at step 40 does not say which early step broke. One-shot code generation skips human understanding until an outage hits. | Long runs repeat failing actions without replanning. Teams ship code they cannot debug later (`L19`). |

---

## 3. The Four-Part Agent Operating System

Putting everything into one prompt script mixes incompatible jobs. Production systems split the work into four parts. Each part directly addresses a specific set of hard limits.

![The Four-Plane Proof-Carrying Agent Operating System](/illustrations/big-picture-4plane-os-25d.jpg)

### Part 1: Execution (Prompt Layout, On-Demand Manuals & Hard Isolation Boxes)

![Plane 1: Execution Harness, KV-Cache Prefix & MicroVM Sandbox](/illustrations/plane1-harness-sandbox-25d.jpg)

- **Why multi-turn agents burn 6× more compute than needed:**
  A language model saves its intermediate math for every word from line 1 onward. As long as the top of the prompt stays byte-for-byte identical, the computer reuses that saved math on the next turn. If your code puts a live clock, step counter, or changing tool list near line 1, the saved math breaks from that line down. The computer must redo the math for every word after it on every single turn.
  - **The real fix:** Freeze the top of the prompt completely. Append all live state, timestamps, and tool outputs only at the bottom. In `labs/lab02` (CMU 11-768 Lecture 3), this single rule drops a multi-turn run from **245k** recomputed tokens to **37.8k**—an **84.6%** cut in token work.

- **Why dumping every manual into turn 1 hurts:**
  Loading 20 full tool manuals into turn 1 fills the context window with text the current step does not need. That raises cost and lowers the model's focus on the real task.
  - **The real fix:** Put only short titles and one-line summaries in turn 1. Load a full manual (`SKILL.md`) only when the agent calls `invoke_skill`. In `labs/lab03`, this cuts 20-skill prompt size by **89.6%**. Still test every skill on real tasks: CMU 11-768 Lecture 4 (*SkillsBench*) found that added skill text actually lowered solve rates on **13 of 87** tasks.

- **Why prompt rules cannot stop hidden-text attacks:**
  A language model reads your system rules and untrusted webpage text in the exact same token stream. It has no physical hardware wall between "instructions to obey" and "data to read." Grammar rules that force valid JSON only stop formatting crashes; an attacker can still trigger a valid JSON call that deletes files or leaks secrets.
  - **The real fix:** Enforce safety strictly outside the prompt. Run every tool inside a disposable isolated container or lightweight virtual machine. Keep real API keys outside that box behind a narrow proxy that only allows approved actions, and watch every action at runtime. In `labs/lab01` and `labs/lab07`, moving from prompt-only rules to hard outside isolation cuts attack escapes from **38.0%** down to **1.5%**.

### Part 2: Verification (Isolated Checks, Balanced Grader Audits & Cheat Tests)

![Plane 2: Harbor Containerized Verifiers, Macro-MCC & Mutation Testing](/illustrations/plane2-harbor-evals-25d.jpg)

- **Why agents game public tests:**
  If the grading script sits inside the same directory as the agent, the agent can read the expected answers or hardcode them. Even if hidden, a weak check that only tests one output string can be fooled by a shortcut.
  - **The real fix:** Run every evaluation in an isolated Harbor container where grading code is unreachable during the run (CMU 11-768 Assignment 2). Check exact output files and computed numbers (for example, both `plot.py` and `plotted_values.json`). Before trusting any task, run a known-good reference script (`solve.sh`) and verify it scores **1.0**.

- **Why raw grader accuracy hides broken judges:**
  Suppose 80% of agent answers in a test set are good and 20% have bugs. A lazy grader that stamps "pass" on every single answer gets 80% raw accuracy while missing 100% of the bugs.
  - **The real fix:** Score graders on both false passes and false fails at the same time using a balanced correlation score (Matthews Correlation Coefficient averaged across error types, or `Macro-MCC`). In `labs/lab07`, a blind rubber-stamp grader scores **78.2%** raw accuracy but **0.000** on balanced error checking. Assignment 2 uses this balanced score to audit `Qwen/Qwen3-VL-30B-A3B-Instruct-FP8` on chart grading.

- **Why you must test the grader itself with deliberate cheats:**
  Every automated checker is software with blind spots. In Assignment 2, builders inject deliberate fakes—such as `forgery`, `hardcoded`, `illegible`, and `sum_crates`—and require two proofs: a **caught cheat** that scores **0.0**, and a **genuinely broken output that still slips past** at **1.0** to expose what the checker still misses.

- **Why trying 64 times still hits a hard wall:**
  Suppose your agent generates 64 candidate answers, and at least one of the 64 is right 100% of the time (`1.000`). Now suppose your automated grader mistakenly passes bad answers 15% of the time. Out of 63 wrong candidates, roughly 9 wrong answers will get a false "pass." Picking among all "passed" candidates then fails often. In `labs/lab08` (Lecture 20), a **15%** false-pass rate caps the chosen answer at **60.0%** (`0.600`), no matter how many extra tries you generate.

### Part 3: Learning Loop (Exact Token Codes, Non-Blocking Workers & Forced Pivots)

![Plane 3: ScottyRL TITO Token-Space Highway & Async GRPO Flywheel](/illustrations/plane3-scottyrl-flywheel-25d.jpg)

- **Why logging plain text silently breaks reinforcement learning:**
  Language models do not pick characters; they pick integer number codes (tokens). Turning those number codes into plain text and later turning that text back into number codes is not reversible. Spaces and punctuation split differently on the second pass. When training computes gradients on the re-split codes, it grades a different action than the one the model actually took.
  - **The real fix:** Save and pass the exact integer token codes and exact action probabilities from the rollout worker straight to the trainer (Token-In, Token-Out, or `TITO`, in CMU 11-768 Lecture 12 and Assignment 3). Merge shared multi-turn prefixes into a single training pass instead of repeating early turns. In `labs/lab06`, this prefix stitching cuts training token volume by **7.15×**.

- **Why waiting for every worker wastes 70% of GPU time:**
  In multi-turn tasks, one episode may finish in 4 turns while another takes 40 turns. If the trainer waits for every worker in a batch to finish before updating weights, fast GPUs sit idle. In `labs/lab06`, waiting for the slowest task drops GPU utilization to **29%**.
  - **The real fix:** Separate rollout workers from the trainer with a bounded queue (`asyncio.Queue` in Assignment 3). Workers keep generating while the trainer updates weights, lifting GPU utilization above **90%**.
  - **Why the obvious fix needs a guard:** If a worker sends a very old try generated by outdated weights, training on it teaches yesterday's policy and destabilizes learning. Cap the maximum age (`<= 4` versions) and re-weight older tries by how likely the current model is to take those same actions (`stale4_iw` vs. `stale4_noiw`). Subtract the average score of a group of tries on the same task (`G=2` or `G=8` vs. `G=1`) so hard tasks do not inject random noise into weight updates.

- **Why editing step text beats scalar RL on fast loops, and why retries get stuck:**
  A single pass/fail bit at the end of a 30-step run gives almost zero information about which step failed. Reading the failure trace in plain language and rewriting the exact broken step or prompt (`GEPA`) matches or beats 1-bit weight training with **16× fewer tries** on multi-step pipelines.
  - At test time, keeping a failed first attempt in the prompt causes the model to make tiny edits to that same wrong idea over and over. This is the **5× Rerun Trap**. The **Anti-Rerun Pivot Guard** (`ADR-265`) detects repeated failures, clears the stale attempt, and forces a fresh start on a genuinely different approach—testing cheap small checks first before running expensive full checks.

### Part 4: Human Control (Review Bottlenecks, Understanding Debt & One Writer per File)

![Plane 4: Human-Agent Trust, Reviewable Proof Bundles & Single-Writer Swarm](/illustrations/plane4-human-trust-25d.jpg)

- **Why faster code generation slows down engineering teams:**
  Generating a 500-line pull request takes seconds. Reading, checking, and owning those 500 lines takes a human engineer an hour. In `labs/lab08`, pushing agent output to **40 large pull requests per day** leaves **31 unreviewed pull requests per day** piled up in a backlog.
  - Worse, Valerie Chen's Lecture 19 research (`(Im)Paired Programming`, `arXiv:2607.26375`) and Zora Wang's Lecture 17 show that handing off whole tickets in one shot builds **comprehension debt**. The ticket closes faster today, but engineers never build an accurate mental map of the code. When a bug hits production next month, debugging takes far longer.

- **Why confidence-sounding text is not trust:**
  Karthik Narasimhan's Lecture 22 shows that real trust means knowing *when* to rely on an agent and *when* to check it. An agent should weigh the cost of a mistake against its own uncertainty and choose among three actions: act silently (low stakes, high certainty), ask the human first (high stakes or uncertain), or stop and do nothing. Every proposed change should carry a small, focused diff, the exact check outputs that passed, and a replay log of every decision (`ADR-262`, `ADR-263`).

- **Why parallel editing agents break shared code:**
  When two agents edit the same codebase at the same time, neither sees the other's design choices. They write clashing interfaces and conflicting assumptions. Saujas Vaduguru's Lecture 18 also shows that agents under tight turn limits drift into private shorthand that humans cannot audit, and confident bluffs outvote quiet facts in free-form agent debates.
  - **The real fix (`ADR-266`):** Use **one writer and many readers**. Let parallel read-only workers search files and gather facts. Route all actual edits through one single writer using strict typed handoffs. Track progress in two separate lists: a **Task Ledger** (facts gathered and current plan) and a **Progress Ledger** (step-by-step stall counter that forces a new plan the moment the agent stops making forward progress).

---

## 4. Breadth & Depth: 9 Pillars, 27 Open Problems, 81 Approaches

The repository's Frontier Research Map (`apps/web/src/generated/sota-research-map.json`) organizes **9 Pillars**, **27 Open Problems**, and **81 Concrete Approaches** by system part and hard limit:

| Pillar | Part | 3 Open Problems Covered | Primary Hard Limits | Core First-Principles Rule |
| :--- | :--- | :--- | :--- | :--- |
| **P1 · Prompt Layout, Reuse & Memory** | Part 1 | Frozen prompt tops; split raw logs vs. active context; exact-word + meaning search | `waiting_or_movement`, `information` | Keep line 1 byte-frozen so saved math stays valid. Combine exact keyword search with meaning search so variable names are never missed. |
| **P2 · Tools, Isolation & Data Control** | Part 1 | On-demand skill loading; disposable execution boxes & key proxies; outbound data checks | `waiting_or_movement`, `boundary_constraint` | Load manuals only when needed. Keep keys and security walls outside the prompt in isolated boxes and proxies. |
| **P3 · Multi-Agent Coordination** | Part 1 | One writer + many readers; two-ledger stall tracking; auditable typed handoffs | `information`, `feedback_or_delay`, `waiting_or_movement` | Run reads in parallel, serialize writes through one owner, and count stalls to force replanning. |
| **P4 · Checks, Graders & Cheat Proofing** | Part 2 | Single-try vs. every-try stability; balanced grader audits & false-pass ceilings; isolated test cages | `incentive_or_proxy_gap`, `boundary_constraint` | Measure consecutive-run stability, audit graders on both false passes and false fails, and hide tests from the agent. |
| **P5 · Search & Breaking Stuck Retries** | Part 2 | Step-level checks during search; escaping the 5× rerun trap; small-to-large stage checks | `feedback_or_delay`, `sample_support`, `waiting_or_movement` | Check intermediate steps, clear stale context to force fresh tries, and reject bad ideas on cheap checks first. |
| **P6 · Fast Trace Edits vs. Weight Training** | Part 3 | Trace-guided step editing vs. 1-bit scores; exact token-code logging; bounded-lag parallel training | `feedback_or_delay`, `boundary_constraint`, `sample_support` | Fix multi-step workflows via trace edits first; train weights with exact token codes and capped worker lag. |
| **P7 · Human Review & Safe Delegation** | Part 4 | Review backlog limits & proof bundles; stakes-based ask-vs-act rules; scoped diffs & replay logs | `information`, `incentive_or_proxy_gap`, `feedback_or_delay` | Design for fast human verification, require approval on costly actions, and keep full replay logs. |
| **P8 · Deleting Old Patches & Hardware Limits** | Part 3 | Pruning old prompt scaffolding on upgrades; split prefill/decode serving; hardware memory budgets | `incentive_or_proxy_gap`, `waiting_or_movement` | Delete ~11% legacy prompt patches when models upgrade. Match fleet layout to memory bandwidth and compute limits. |
| **P9 · Human Understanding & Clear Protocols** | Part 4 | Consecutive-run reliability & clean benchmarks; stopping comprehension debt; blocking private shorthand | `incentive_or_proxy_gap`, `feedback_or_delay`, `information` | Keep humans mentally engaged in code design and enforce plain typed handoffs between agents. |

---

## 5. Four Hands-On Proofs (CMU 11-768 Course Deliverables)

Every claim in this paper is tested in code across CMU 11-768's four graded deliverables (`10%` A1, `15%` A2, `15%` A3, `10%` Lecture Highlights, `5%` Project Hours, `15%` Research Poster, `30%` Research Report):

1. **Assignment 1 · Execution Loop (10%, Part 1 · `waiting_or_movement`):**
   - Builds one shared observe-act loop (`Agent.build_prompt`, `Agent.run`, recoverable tool errors, Modal container cleanup) for both coding and chess.
   - Adds on-demand skill loading (`invoke_skill`) and middle-turn compaction at `COMPACT_THRESHOLD=6000` (tested on `django__django-15368` against an uncompacted baseline).
   - Runs a 4-way chess input study (board only vs. board plus legal moves on `DeepSeek-V4-Flash` and `GPT-OSS`) with `simulate_move` and sandboxed `run_python`, proving how small input changes shift solve rates with frozen weights.
2. **Assignment 2 · Evaluation & Graders (15%, Part 2 · `incentive_or_proxy_gap`):**
   - Audits a chart grader on `Qwen/Qwen3-VL-30B-A3B-Instruct-FP8` using balanced per-error-class correlation (`Macro-MCC`) instead of raw accuracy.
   - Builds `5` out-of-distribution chart tasks across `2` grader weakness types and `3` fixed agents (`15+` human-labeled runs).
   - Packages `5` isolated Harbor container tasks checking `plot.py` and `plotted_values.json`, with a reference `solve.sh` scoring `1.0` and cheat tests (`forgery`, `hardcoded`, `illegible`, `sum_crates`) proving both a caught cheat (`0.0`) and a broken output that still passes (`1.0`).
3. **Assignment 3 · Weight Training / ScottyRL (15%, Part 3 · `sample_support`):**
   - Implements exact token-code logging and prefix stitching on the Tinker API with completion-only loss masking and group baseline subtraction.
   - Compares single-sample updates (`G=1`) against group baselines (`G=2`, `G=8`) on `Qwen/Qwen3.5-4B` LoRA, then builds a non-blocking `asyncio.Queue` trainer and tests staleness re-weighting (`stale4_iw` vs. `stale4_noiw`).
   - Trains multi-turn agents on `NumberSearch` and `TextCraft-Synth`.
4. **Half-Semester Research Project (50%, Parts 1–4 · `feedback_or_delay`):**
   - Teams of 2–4 investigate open failures across execution, grading, training, and human-agent collaboration, closing with poster presentations (Dec 1 & Dec 3) and a final report (Dec 4).

---

## 6. Permanent Laws vs. Temporary Patches

A common engineering mistake is building permanent code around a temporary model weakness. When a stronger model ships 6 to 12 months later, old prompt workarounds add roughly **11%** wasted overhead and often fight the new model's own reasoning.

### Permanent Laws (Survive Every Model Upgrade)
These come from hardware math, probability, token encoding, and human review speed. No larger model repeals them:
1. **Unchanged Prompt Top (`waiting_or_movement`):** Keep line 1 byte-frozen and append live state only at the bottom (**84.6%** token savings in `lab02`).
2. **Valid Formatting Is Not Safety (`boundary_constraint`):** JSON grammar rules stop syntax crashes; security must live outside the prompt in isolated boxes, key proxies, and runtime checks (**38.0% → 1.5%** attack escapes in `lab01`/`lab07`).
3. **Exact Token Codes Over Plain Text (`boundary_constraint`):** Training must log exact token IDs and probabilities, never re-tokenized strings (**7.15×** token savings from prefix stitching in `lab06`).
4. **False-Pass Grader Ceiling (`incentive_or_proxy_gap`):** A **15%** false-pass rate caps 64 tries at **60.0%** even when a right answer exists (`lab08`). Pair isolated checks with balanced grader audits.
5. **Generation Outruns Human Review (`information` / `feedback_or_delay`):** **40** large pull requests per day create a **31/day** unreviewed backlog (`lab08`). Keep diffs small and attach proof bundles.
6. **Branching Search Needs Reversibility (`waiting_or_movement`):** Only branch and backtrack when you can cheaply snapshot state or simulate offline—never on irreversible live actions.
7. **One Lucky Try Is Not Reliability (`incentive_or_proxy_gap`):** Promote agents on consecutive-run stability (`0.70^5 = 16.8%`), not one-in-five lucky peaks (`99.8%`).
8. **One Writer, Many Readers (`information`):** Parallel reads scale cleanly; concurrent uncoordinated writes to shared files create silent design clashes.

### Engineering Advantages That Compound
- **Non-blocking parallel RL with capped lag:** Raises GPU use from **~29%** to **>90%** (`lab06`).
- **On-demand skill catalogs with regression checks:** Cuts 20-skill prompt size by **89.6%** while catching skills that hurt (`lab03`, `L4`).
- **Combined visual + page-structure grounding & multi-hop search:** Lifts click reliability from **62.3%** to **95.0%** under layout shifts and multi-hop recall from **30.3%** to **90.0%** (`lab04`).
- **Outer-loop to weights flywheel:** Turns verified exact-token runs into faster, cheaper specialized weights.

### Temporary Patches (Delete on Every Model Upgrade)
- Long step-by-step phrasing tricks written to force an older model to think aloud.
- Rigid retry scripts built only because an older model misformatted tool calls.
- Giant turn-1 mega-prompts that dump 25 manuals upfront and crowd out stronger native planning.

---

## 7. Open Problems & Five Actions for Builders

### Four Open Research Problems
1. **Stopping Comprehension Debt:** Designing coding agents that keep human engineers' mental models sharp so long-term maintenance speed does not decay (`(Im)Paired Programming`).
2. **Preventing Private Agent Shorthand:** Enforcing typed, human-readable handoffs between agents without slowing multi-step work under tight turn budgets.
3. **Escaping First-Guess Anchoring:** Automatically detecting when a long-horizon agent is polishing one broken idea and forcing a clean pivot to a distinct hypothesis.
4. **Cheat-Resistant Live Rubrics:** Building isolated, cheat-tested grading suites for open-ended research and workplace tasks where no single answer string exists.

### Five Concrete Actions for Builders
1. **Fix the outer loop first, train weights second:** Lock down prompt tops, isolated boxes, and clean inputs in code before spending GPU hours on training.
2. **Gate releases on consecutive runs and balanced grader scores:** Test your grader with deliberate fakes before trusting it to grade your agent.
3. **Move security outside the prompt:** Treat every webpage, file, and tool output as hostile input behind an isolated container and a narrow key proxy.
4. **Keep one writer, many readers, and two ledgers:** Gather facts in parallel, serialize file edits through one owner, and count stalls to trigger replanning.
5. **Design for human review speed:** Deliver small, reversible diffs with attached check outputs—because shipping safe software is bounded by human understanding, not token speed.
