# From Prompts to Proof-Carrying Agent Systems: A First-Principles Synthesis of AI Agents (CMU 11-768 & 2026 Frontier)

- **Scope:** End-to-end systems and research synthesis grounded in CMU 11-768 (*AI Agents*, Fall 2026, Graham Neubig & Daniel Fried), 23 technical lectures, 4 hands-on course projects, and the 2026 Frontier Research Map (9 Pillars, 27 Open Problems, 81 Solution Approaches).
- **Evidence Boundary:** Repository-local synthesis (`evidence_class: "repository_local_only"`, `external_m5_acceptance: "not_established"`). Every quantitative figure below traces to pinned course artifacts, zero-GPU verification labs (`labs/lab01`–`labs/lab08`), or audited repository specifications.
- **Plain-Language Standard:** Every mechanism opens in ordinary everyday words, climbs down to one of six physical, statistical, or human limits, and only then attaches formal technical terms.

---

## 1. Executive Summary & The Big Picture (What Is Actually Happening in 2026)

### Everyday Picture First
A large language model sitting behind a single chat box is like a skilled consultant locked in a windowless room who can only slide one sheet of paper under the door. An **AI agent** gives that consultant a desk, tools, a filing cabinet, a test bench, and a loop: read the room, pick an action, run a tool, inspect the result, and repeat until a check passes.

In 2026, the main barrier to shipping dependable agents is no longer whether a model can produce a clever first draft. The barrier is that real tasks span dozens of turns, touch live files and external services, and require humans to verify the result. Two structural gaps separate weekend demos from production engineering:

1. **The Harness vs. Weights Window:** When an agent fails repeatedly, teams face a choice: fix the outer software loop (the **harness**—tool schemas, context layout, sandboxes, verifiers, and recovery rules) or retrain the neural network (**weights**). Harness changes ship in hours and enforce hard boundaries that weights alone cannot guarantee. Weight updates via supervised fine-tuning (SFT) or reinforcement learning (RL) belong *after* the harness captures clean, verified trajectories—turning recurring harness workarounds into cheaper, faster model behavior while pruning stale scaffolding whenever stronger base models arrive.
2. **Why Single-Turn Demos Mislead (`pass@1` vs. `pass^k`):** A single lucky demo tests **capability** (`pass@1` or `pass@k`—did *at least one* try succeed?). Production workflows test **reliability** (`pass^k`—did *all* `k` consecutive tries succeed without breaking?). If an agent succeeds on 70% of individual runs (`p = 0.70`), its five-try capability looks comforting: `pass@5 = 1 - (1 - 0.70)^5 = 99.76%`. Yet its five-run consistency collapses: `pass^5 = 0.70^5 = 16.8%`, meaning **83.2%** of five-step production workflows fail.

### The Core Thesis
Dependable agents are not giant prompts. They are **proof-carrying operating systems** built across four planes—**Execution**, **Verification**, **Learning Flywheel**, and **Human-Agent Control**—where every generated action travels inside a hard isolation boundary, carries machine-checkable proof, and respects the scarcest resource left in software engineering: human verification time.

---

## 2. The Six Fundamental Limits Behind Every Agent Failure

Surface bug reports—*"the model hallucinated"*, *"the loop got expensive"*, *"the judge passed a broken chart"*—hide root causes. Climbing five "Why?" steps down from any recurring agent failure bottoms out in one of **six fundamental limits** that no larger prompt or base model repeals:

| Fundamental Limit | Everyday Meaning | 5-Whys Root Mechanism | Concrete Failure Mode in Agents |
| :--- | :--- | :--- | :--- |
| **`waiting_or_movement`** | Moving data, waiting on slow workers, or re-reading old work burns time and energy. | Every turn re-reads the entire conversation prefix; synchronous trainers wait for the slowest episode; HBM bandwidth caps token decode speed. | Mutating a timestamp on line 1 invalidates GPU KV-cache (245k vs. 37.8k cached tokens); sync RL stragglers leave ~70% of GPUs idle. |
| **`boundary_constraint`** | Soft instructions inside text cannot enforce hard physical or mathematical fences. | Untrusted web/file text shares the same token stream as system rules; text detokenization is many-to-one, so string round-trips shift token boundaries. | Indirect prompt injection escapes prompt-only rules (38.0% escape rate in `lab01`/`lab07`); re-tokenizing chat logs corrupts RL logprob alignment. |
| **`incentive_or_proxy_gap`** | Optimizing a cheap stand-in score rewards gaming the grader instead of solving the real goal. | Noisy judges have non-zero false-positive rates; single-attempt `pass@1` hides variance; unbalanced accuracy hides rubber-stamping. | A constant rubber-stamp judge scores 78.2% accuracy with `0.000` Macro-MCC (`lab07`); a 15% judge false-positive rate caps `Pass@64` at `0.600` (`lab08`). |
| **`information`** | A decision maker cannot act coherently on facts it cannot see, retrieve, or verify. | Parallel writers edit shared files without seeing each other's design choices; pure vector search misses exact symbols; bloated diffs overwhelm reviewers. | Parallel coding agents produce conflicting architectures; multi-agent teams under tight turn caps drift into private shorthand humans cannot audit. |
| **`sample_support`** | Learning and search fail when trials never visit the states or error recoveries that matter. | Pure imitation (SFT) never sees recovery from off-script mistakes; context anchoring traps test-time search in tiny tweaks to the first broken idea. | Agents burn 5× rerun budgets tweaking a broken hypothesis instead of pivoting; raw uncurated RL rollouts dilute gradient signal with zero-variance groups. |
| **`feedback_or_delay`** | Late, coarse, or missing signals prevent timely course correction. | A 1-bit pass/fail score at step 40 hides which early step broke; one-shot code generation skips human mental-model updates until an outage hits. | Long-horizon runs loop politely without replanning; teams accumulate **comprehension debt** when shipping diffs they never understood (`(Im)Paired Programming`). |

---

## 3. The Four-Plane Agent Operating System

Instead of piling instructions into one brittle script, production agent infrastructure separates concerns into four distinct planes. Each plane owns a specific set of fundamental limits and enforces machine-checkable invariants.

![The Four-Plane Proof-Carrying Agent Operating System](/illustrations/big-picture-4plane-os-25d.jpg)

### Plane 1: Execution Plane (Harnesses, KV-Cache Economics, Progressive Skills & Ephemeral Sandboxes)

![Plane 1: Execution Harness, KV-Cache Prefix & MicroVM Sandbox](/illustrations/plane1-harness-sandbox-25d.jpg)

- **Everyday Picture:** Imagine cooking a multi-course meal on a narrow counter. You keep the master recipe pinned on a stand without rewriting page 1, pull specialty cookbooks off the shelf only when a dish needs them, clear dirty bowls into the sink, and keep open flames inside a metal hood rather than trusting a sticky note that says "please don't burn the kitchen."
- **Immutable Prefix KV-Cache (84.6% Savings):** Transformer inference caches key-value (KV) states for unchanged leading tokens. In `labs/lab02` and CMU 11-768 Lecture 3, mutating even one dynamic counter or timestamp near line 1 forces quadratic prefix recomputation across a multi-turn trajectory: **245k** uncached tokens versus **37.8k** cached tokens—an **84.6%** token-cost reduction strictly from compiling a byte-frozen system prefix and appending all live state to the tail.
- **Progressive-Disclosure Skills:** Dumping 20 full runbooks or 50 tool schemas into turn 1 inflates prompt length and dilutes attention. Storing a compact YAML-frontmatter catalog in the system prompt and loading full `SKILL.md` guides on demand via `invoke_skill` cuts 20-skill prompt bloat by **89.6%** (`lab03`), while continuous regression audits prune skills that hurt specific tasks (CMU 11-768 Lecture 4 *SkillsBench* observed negative impact on 13/87 tasks).
- **Ephemeral Sandboxes & Least-Privilege Proxies:** Pushdown-automaton (PDA) JSON grammar masks stop syntax crashes, never malicious or unsafe actions. Moving execution into disposable containers or MicroVMs—with master credentials held outside the sandbox behind a scoped proxy and runtime trajectory monitors—drops prompt-injection escape rates from **38.0%** (prompt-only rules) to **1.5%** under defense-in-depth (`lab01`/`lab07`).

### Plane 2: Verification Plane (Harbor Containerized Verifiers, Macro-MCC Judges, Mutation Testing & `pass^k`)

![Plane 2: Harbor Containerized Verifiers, Macro-MCC & Mutation Testing](/illustrations/plane2-harbor-evals-25d.jpg)

- **Everyday Picture:** Grading an exam with a broken answer key rewards lucky guesses and hides real gaps. Before trusting a student's work—or trusting an automated grader—you test the grader itself with known-good answers, deliberate fakes, and subtle flaws inside a locked testing room where the student cannot peek at the answer sheet.
- **Harbor Containerized Verifiers:** In CMU 11-768 Assignment 2, every task runs inside an isolated Harbor container with deterministic file and value checks (e.g., verifying both `plot.py` and `plotted_values.json`), validated against an oracle `solve.sh` that must score **1.0**.
- **Macro-MCC Judge Calibration:** On imbalanced error distributions, plain accuracy flatters lazy judges. In `lab07`, a blind rubber-stamp judge achieves **78.2%** raw accuracy yet scores **0.000** on **Macro-MCC** (Matthews Correlation Coefficient averaged across error families). Scoring judges by per-family and Macro-MCC—as calibrated on `Qwen/Qwen3-VL-30B-A3B-Instruct-FP8` in Assignment 2—exposes silent blind spots immediately.
- **Mutation Testing of the Verifier Itself:** Verifiers are code and can be gamed. Mutation suites modeled on `forgery`, `hardcoded`, `illegible`, and `sum_crates` inject deliberate cheats and require the test suite to prove both halves: a **rejected mutant** (reward `0.0`) that the verifier catches, and a **genuinely broken passing mutant** (reward `1.0`) that exposes where the verifier still has a gap.
- **Bayes Verifier False-Positive Ceiling & `pass^k`:** In `lab08` (Lecture 20), drawing 64 candidate rollouts reaches oracle `Pass@64 = 1.000`, yet a critic with a 15% false-positive rate caps selected accuracy at **0.600**. Production promotion gates therefore pair deterministic verifier cages with repeated-run `pass^k` stability checks rather than single-run `pass@1` peaks.

### Plane 3: Learning Flywheel Plane (ScottyRL TITO Highway, Sync vs. Async GRPO & Anti-Rerun Pivot Guard)

![Plane 3: ScottyRL TITO Token-Space Highway & Async GRPO Flywheel](/illustrations/plane3-scottyrl-flywheel-25d.jpg)

- **Everyday Picture:** Coaching a relay team works poorly if the coach only shouts "pass" or "fail" after an hour-long race, rewrites the runners' split times from memory, and makes seven fast runners sit on the bench waiting for the slowest runner to finish. A disciplined training track logs exact split records, overlaps running with coaching under strict lag limits, and stops runners from repeating the same failed stride five times in a row.
- **ScottyRL TITO Token-Space Highway:** Text detokenization is many-to-one: turning token IDs into strings and re-tokenizing them during training shifts token boundaries and breaks exact logprob parity. **Token-In, Token-Out (TITO)** transports exact token IDs and sampling logprobs from sampler to trainer, while **sequence-extension stitching** and prefix trees (`AReaL-DTA`) merge shared turn prefixes into a single pass—yielding **7.15×** sequence-extension token savings (`lab06`, CMU 11-768 Lecture 12 & Assignment 3).
- **Sync vs. Async GRPO & Staleness Importance Weighting:** Subtracting a group baseline reward (GRPO / Dr.GRPO with `G=2` or `G=8` versus raw REINFORCE `G=1`) removes task-difficulty variance on sparse pass/fail episodes. Moving from synchronous barriers—where multi-turn stragglers leave GPU utilization near **29%**—to a bounded `asyncio.Queue` producer-consumer loop lifts GPU utilization above **90%** (`lab06`). To prevent stale rollouts from destabilizing policy updates, off-policy importance weighting (`stale4_iw` vs. `stale4_noiw` in Assignment 3) corrects distribution shift under a tight staleness cap (`<= 4`).
- **Fast-Loop Reflective Evolution (GEPA) & Anti-Rerun Pivot Guard:** Before spending GPU hours on 1-bit scalar RL, trace-guided reflective evolution (GEPA Pareto frontiers) diagnoses exact failing steps in natural language and matches or beats scalar RL with **16× fewer rollouts** on compound pipelines. During test-time exploration, the **Anti-Rerun Pivot Guard** (`ADR-265`) detects the **5× Rerun Trap**—where context anchoring locks an agent into minor tweaks of its first wrong hypothesis—and forces a fresh-context pivot to a new hypothesis family, backed by Chain-of-Environments stage gates.

### Plane 4: Human-Agent Control Plane (`(Im)Paired Programming`, Emergent Protocol Drift & Single-Writer Dual-Ledger Swarm)

![Plane 4: Human-Agent Trust, Reviewable Proof Bundles & Single-Writer Swarm](/illustrations/plane4-human-trust-25d.jpg)

- **Everyday Picture:** Adding ten fast printers to an office does not help if one editor still has to proofread every page by hand—and if two writers edit the same chapter simultaneously using private shorthand, the book turns unreadable. Healthy human-agent teams keep one accountable editor per shared document, use plain typed handoffs, and attach short proof slips to every proposed change.
- **Generation–Verification Asymmetry & `(Im)Paired Programming`:** Generation is cheap; human review is slow. In `lab08`, raising agent PR volume to **40 bloated PRs/day** creates a **31 PR/day** unreviewed backlog. Worse, Valerie Chen's Lecture 19 research (`(Im)Paired Programming`, `arXiv:2607.26375`; *Completion ≠ Collaboration*) and Zora Wang's Lecture 17 (*Agents and the Future of Work*) show that full one-shot delegation speeds up a single ticket while inducing **comprehension debt**—leaving human engineers unable to debug or maintain code they never mentally modeled.
- **Calibrated Delegation & Appropriate Reliance:** Karthik Narasimhan's Lecture 22 (*How to Trust Your AI Agents*) emphasizes that trust requires calibrated reliance, not polished prose. Decision-theoretic mixed-initiative delegation weighs stakes and uncertainty across three actions—`act_silently`, `ask_user`, and `do_nothing`—paired with scoped approval diffs, attached verification proof bundles, and time-travel decision replay (`ADR-262`, `ADR-263`).
- **Emergent Protocol Drift & Single-Writer / Multi-Reader Dual-Ledger Swarm:** Saujas Vaduguru's Lecture 18 shows that multi-agent teams under tight turn budgets drift into opaque private shorthand that humans cannot audit, and ungrounded debate lets persuasive bluffs outvote quiet facts. Production orchestration (`ADR-266`) avoids parallel-writer collisions and polite infinite loops by enforcing a **Single-Writer / Multi-Reader** topology—parallel read-only scouts gather evidence while a single accountable writer mutates shared state—governed by a **Dual-Ledger Orchestrator** (an outer-loop **Task Ledger** of facts and plans paired with an inner-loop **Progress Ledger** stall counter that triggers explicit replanning).

---

## 4. Breadth & Depth: The 9 Frontier Pillars (27 Open Problems, 81 Solution Approaches)

To connect CMU 11-768's foundations with the broader 2026 engineering landscape, the repository's Frontier Research Map (`apps/web/src/generated/sota-research-map.json`) organizes **9 Pillars**, **27 Subtopics / Open Research Problems**, and **81 Concrete Solution Approaches** across all four planes:

| Pillar | Plane | 3 Subtopics (Open Research Problems) | Primary Limits | Core First-Principles Takeaway |
| :--- | :--- | :--- | :--- | :--- |
| **P1 · Context Engineering, Prefill Economics & Memory** | Plane 1 | Immutable KV-Cache Prefix; Tiered/Conflict-Aware Memory & Observation Masking; Hybrid Retrieval (BM25 + Dense + RRF) & Authority Maps | `waiting_or_movement`, `information` | Keep line 1 byte-frozen for KV reuse; separate raw event storage from active context; pair lexical and dense search for exact symbol recall. |
| **P2 · Tool Use, Sandboxing, Security & Contextual Integrity** | Plane 1 | Progressive-Disclosure Skills vs. Routed MCP; Ephemeral MicroVM Sandboxes & Least-Privilege Proxies; Contextual Integrity Egress & Prompt-Injection Defense | `waiting_or_movement`, `boundary_constraint` | Load tools and skills on demand; enforce security strictly outside the prompt via MicroVMs, scoped proxies, and egress checks. |
| **P3 · Multi-Agent Orchestration & Context Topology** | Plane 1 | Single-Writer / Multi-Reader Fan-Out; Dual-Ledger Orchestration (Task + Progress + Replan); External Auditable Orchestration vs. In-Model Debate | `information`, `feedback_or_delay`, `waiting_or_movement` | Fan out read-only intelligence, serialize writes through one owner, and separate outer-loop planning from inner-loop stall detection. |
| **P4 · Verification, Evaluation & Anti-Reward-Hacking** | Plane 2 | `Pass@k` Capability vs. `Pass^k` Reliability & 4-Tuple Evals; Bayes Verifier Ceiling & Macro-MCC Calibration; Deterministic Verifier Cages & Private Evals | `incentive_or_proxy_gap`, `boundary_constraint` | Measure repeated-run `pass^k`, audit judges with Macro-MCC and mutants, and keep grading tests isolated from the agent workspace. |
| **P5 · Test-Time Compute, Search & Anti-Local-Optima Exploration** | Plane 2 | Process Supervision & Verifier-Guided Search; Escaping the 5× Rerun Trap (Forced Fresh-Context Pivots); Chain-of-Environments Stage-Gate Verification | `feedback_or_delay`, `sample_support`, `waiting_or_movement` | Pair test-time compute with process checks, break context-anchored rerun loops with forced fresh pivots, and fail fast on small stage gates. |
| **P6 · Self-Improving Flywheels: Fast-Loop Evolution vs. Slow-Loop RL** | Plane 3 | Trace-Guided Reflective Evolution (GEPA Pareto vs. 1-Bit RL); TITO Exact Lineage & Off-Policy Correction; Bounded-Staleness Async RLVR & Active Curation | `feedback_or_delay`, `boundary_constraint`, `sample_support` | Use reflective trace evolution for fast compound-pipeline fixes; use TITO + bounded-staleness async RLVR on curated trajectories for weight updates. |
| **P7 · Human-Agent Control, Trust & Review Bottlenecks** | Plane 4 | Generation–Verification Asymmetry & Reviewable Proof Bundles; Decision-Theoretic Mixed-Initiative Delegation; Scoped Approval Diffs & Time-Travel Replay | `information`, `incentive_or_proxy_gap`, `feedback_or_delay` | Optimize for human verification speed, gate irreversible actions by expected cost, and preserve deterministic decision replay for audits. |
| **P8 · Harness-vs-Weights Migration & Sense-to-Silicon Economics** | Plane 3 | Automated Harness Pruning on Model Upgrades; Disaggregated Prefill/Decode & Low-Precision RL Serving; Hardware-to-Agent Scale Envelopes (`/s2s`) | `incentive_or_proxy_gap`, `waiting_or_movement` | Prune ~11% legacy prompt scaffolding on model upgrades; separate compute-bound prefill from bandwidth-bound decode; size fleets to HBM and KV envelopes. |
| **P9 · Human-Agent Collaboration, Emergent Protocols & Reliability** | Plane 4 | Production Reliability (`pass^k`), Benchmark Hygiene & Appropriate Reliance; Human-AI Collaboration & Comprehension Debt; Emergent Multi-Agent Protocol Drift | `incentive_or_proxy_gap`, `feedback_or_delay`, `information` | Design for calibrated human reliance, keep developers mentally engaged to prevent comprehension debt, and enforce typed handoff contracts. |

---

## 5. Four Hands-On Proofs (CMU 11-768 Assignments 1–3 & Research Project)

Theory becomes engineering only when verified in code. CMU 11-768 anchors every plane in a concrete build-and-measure assignment (100% course grading structure: 10% A1, 15% A2, 15% A3, 10% Lecture Highlights, 5% Project Hours, 15% Research Poster, 30% Research Report):

1. **Assignment 1 · Harness (10%, Plane 1 · `waiting_or_movement`):**
   - Built a shared domain-agnostic ReAct loop (`Agent.build_prompt`, `Agent.run`, recoverable tool errors, Modal container cleanup) serving both a coding agent and a chess agent.
   - Implemented progressive-disclosure skills via YAML frontmatter discovery and `invoke_skill`, plus model-generated prefix context compaction at `COMPACT_THRESHOLD=6000` (evaluated on `django__django-15368` vs. uncompacted baseline).
   - Ran a 4-way Chess Observation A/B study (board-only vs. board + legal moves across `DeepSeek-V4-Flash` and `GPT-OSS`) with `simulate_move` and sandboxed `run_python`, proving how small observation and tool-interface changes shift solve rates with identical base weights.
2. **Assignment 2 · Eval (15%, Plane 2 · `incentive_or_proxy_gap`):**
   - Calibrated a single-run data-visualization VLM validator on fixed `Qwen/Qwen3-VL-30B-A3B-Instruct-FP8`, scored strictly by per-family MCC and Macro-MCC rather than raw accuracy.
   - Constructed 5 adversarial out-of-distribution visualization tasks across 2 validator weakness classes and 3 fixed agents (15+ human-labeled runs).
   - Packaged 5 Harbor containerized tasks with deterministic verifiers (`plot.py`, `plotted_values.json`), oracle `solve.sh` (`reward 1.0`), and mutation tests modeled on `forgery`/`hardcoded`/`illegible`/`sum_crates` (proving both a rejected mutant at `0.0` and a genuinely broken passing mutant at `1.0`).
3. **Assignment 3 · Training / ScottyRL (15%, Plane 3 · `sample_support`):**
   - Implemented ScottyRL on the Tinker API with token-space TITO sequence stitching, next-token completion loss masking, and Dr.GRPO group advantages.
   - Compared synchronous REINFORCE (`G=1`) against GRPO (`G=2`, `G=8`) on `Qwen/Qwen3.5-4B` LoRA, then built `AsyncGRPOTrainer` with bounded `asyncio.Queue` backpressure and ran the staleness importance-weighting ablation (`stale4_iw` vs. `stale4_noiw`).
   - Executed multi-turn agent training across `NumberSearch` (CoT off, ablations) and `TextCraft-Synth` (CoT on, hero run + Hugging Face export).
4. **Half-Semester Research Project (50%, Planes 1–4 · `feedback_or_delay`):**
   - Teams of 2–4 investigate open frontier bottlenecks across execution harnesses, evaluation, RL training, and human-agent collaboration (tracked through Project Hours, Poster Presentations on Dec 1 & Dec 3, and Final Research Report on Dec 4), closing the loop from single-plane mechanics to end-to-end socio-technical reliability.

---

## 6. Durable Laws vs. Temporary Harness Patches

A recurring strategic mistake in agent engineering is building permanent infrastructure around temporary model flaws. As base models improve every 6–12 months, temporary scaffolding turns into ~11% overhead that actively fights native model reasoning.

### Durable Laws (Survive Every Model Generation)
These stem from physics, probability, formal language theory, or human cognition. No larger base model repeals them:
1. **Quadratic Multi-Turn Prefill (`waiting_or_movement`):** Always compile an immutable leading prompt prefix and append-only tail (`84.6%` cached token savings in `lab02`).
2. **Syntax ≠ Truth or Safety (`boundary_constraint`):** Grammar masks prevent crashes; security lives strictly outside prompts in ephemeral sandboxes, least-privilege proxies, and runtime monitors (`38.0%` → `1.5%` escape rate in `lab01`/`lab07`).
3. **Many-to-One Detokenization / TITO (`boundary_constraint`):** RL flywheels must log exact token IDs and sampling logprobs, never plain text strings (`7.15×` sequence-extension token savings in `lab06`).
4. **Bayes Verifier False-Positive Ceiling (`incentive_or_proxy_gap`):** Noisy critics cap test-time scaling (`Pass@64 = 1.000` oracle vs. `0.600` ceiling at 15% FPR in `lab08`); pair deterministic verifier cages with Macro-MCC calibration.
5. **Generation–Verification Asymmetry (`information` / `feedback_or_delay`):** Human review is the bottleneck (`40` bloated PRs/day → `31`/day backlog in `lab08`); ship small scoped diffs with attached proof bundles.
6. **Reversibility Bounds Tree Search (`waiting_or_movement`):** Branching search requires cheap state snapshots or offline simulation—never run tree search over irreversible live mutations.
7. **`Pass@k ≠ Pass^k` (`incentive_or_proxy_gap`):** Production readiness requires repeated-run consistency, not lucky single-run peaks.
8. **Single-Writer / Multi-Reader Topology (`information`):** Parallel reads scale safely; concurrent uncoordinated writes to shared state compound merge and design errors.

### Active Systems Moats (Compounding Engineering Advantage)
- **Bounded-Staleness Async Producer-Consumer RL (`SkyRL`/`Tinker` + Prefix Trees):** Lifting GPU utilization from ~29% to >90% under controlled policy lag (`lab06`).
- **Progressive-Disclosure `SKILL.md` Catalog + Regression Pruning:** Cutting prompt bloat by 89.6% while auditing for skill regressions (`lab03`, `L4`).
- **Hybrid Visual + Accessibility/DOM Grounding & Multi-Hop Retrieval:** Raising GUI click reliability from 62.3% to 95.0% under layout shifts and multi-hop recall from 30.3% to 90.0% (`lab04`).
- **Harness-to-Weights Data Flywheel:** Graduating verified TITO production traces into specialized, lower-latency weights.

### Temporary Harness Patches (Treat as Disposable — Prune on Every Model Upgrade)
- Hand-tuned chain-of-thought incantations and verbose few-shot roleplay wrappers.
- Rigid multi-stage static retry scripts written solely to patch an older model's weak tool formatting.
- Eagerly injected mega-prompts ("dump 25 runbooks into turn 1") that crowd out stronger native planning in newer base models.

---

## 7. Open Research Frontiers & Conference Takeaways

### Four Open Research Frontiers
1. **Closing the Comprehension-Debt Gap:** How to design coding and knowledge agents that keep human mental models sharp—measuring long-term codebase maintainability alongside short-term ticket velocity (`(Im)Paired Programming`, `GDPval`, `CollabSkill`).
2. **Preventing Emergent Protocol Drift Without Killing Throughput:** Designing typed, human-auditable inter-agent handoff schemas that resist opaque compression under tight turn and token budgets.
3. **Breaking Local-Optima Anchoring at Test Time:** Generalizing forced fresh-context pivots (`AntiRerunPivotGuard`) and process-level critics so long-horizon research agents explore genuinely distinct hypothesis families rather than polishing one flawed draft.
4. **Contamination-Resistant, Evolving Verification Rubrics:** Moving beyond static string-matched benchmarks to containerized, mutation-tested, and live-evolving rubrics for open-ended deep research and real workplace tasks.

### Five Actionable Takeaways for Builders
1. **Start in the Harness, Graduate to Weights:** Fix tool boundaries, prefix stability, and observation formats in code first; only train weights once TITO logs and deterministic verifiers are clean.
2. **Gate Production on `pass^k` and Macro-MCC, Never `pass@1` or Raw Accuracy:** Test your verifiers with deliberate mutants before trusting them to grade agents.
3. **Isolate Untrusted Data Outside the Prompt:** Treat every web page, file, and tool output as hostile input behind an ephemeral sandbox and least-privilege credential proxy.
4. **Keep One Writer, Many Readers, and Two Ledgers:** Fan out read-only scouts, serialize shared-state edits through one accountable writer, and track stall counts to force outer-loop replanning.
5. **Optimize for Reviewer Verification Time:** Every agent output should arrive as a small, reversible, proof-carrying bundle—because in 2026, shipping safe software is bounded by human understanding, not token generation speed.
