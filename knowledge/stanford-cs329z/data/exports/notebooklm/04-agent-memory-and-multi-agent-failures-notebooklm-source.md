# stanford-cs329z — Why do two AI helpers working together often score lower than one working alone?

# Deep Survey 04: Agent Memory Architectures and Multi-Agent Failures

- **Course Anchor:** Stanford CS329Z (Fall 2026) — Lecture 7 (`knowledge/stanford-cs329z/slides-digests/lecture07.md`, Digest SHA-256 `c613bc5b5840fa06284ff9666414486d8d73619b5a5e2e10a5d51644f706b38c`), Lecture 8 (`lecture08.md`, Digest SHA-256 `2c57a4be7ea00d4d74308d2dfb22dcaadee24b5be2c621e6073e37e313bd15d2`).
- **Pinned arXiv Papers:**
  - `2309.02427` — Sumers et al., *Cognitive Architectures for Language Agents* (CoALA, Abstract SHA-256 `c8210d0fa5eb597e942ff1633d4b4a5296557d81dd56da0ce3ab0cd59a75842c`)
  - `2310.08560` — Packer et al., *MemGPT: Towards LLMs as Operating Systems* (Abstract SHA-256 `7e9ea28f6bffe59d3373a8da20d6a3d065feda8656f59f0f55daeb09ad23bc2e`)
  - `2304.03442` — Park et al., *Generative Agents: Interactive Simulacra of Human Behavior* (Abstract SHA-256 `b9205ed79d058490ec68d28a5c70fff7f8ca61e4e3d6d01a39349e917c9d973c`)
  - `2303.11366` — Shinn et al., *Reflexion: Language Agents with Verbal Reinforcement Learning* (Abstract SHA-256 `316e3d252ba03a563d838cbb67f8b46324fa4ce37ebafa4573b6efb0f16155d6`)
  - `2308.08155` — Wu et al., *AutoGen: Enabling Next-Gen LLM Applications via Multi-Agent Conversation* (Abstract SHA-256 `2504f7ea12083689aa6346511f6e3f52bab31f31f75b74e91e6c71f2b2a23038`)
  - `2512.08296` — Kim et al., *Towards a Science of Scaling Agent Systems* (Abstract SHA-256 `e35db084282f10f585c95275e63830ec630694818f8985c4b2ca850edaf7319a`)
  - `2503.13657` — Cemri et al., *Why Do Multi-Agent LLM Systems Fail?* (MAST, Abstract SHA-256 `f53ce8198c7e3332d6be7bf8dab818fe2f07e6f77166041df722e560c76729c9`)
  - `2409.00138` — Shao et al., *PrivacyLens: Evaluating Privacy Norm Awareness of Language Models in Action* (Abstract SHA-256 `d01fedde1aac1a0cf030291d3e152a586db8336dcb1a031e5786ca4af7a625fd`)
- **Fundamental Limit:** `feedback_or_delay`
- **Inspection Scope:** `selected_sections_read`

---

## 1. Agent Memory: Taxonomy, Storage, and Maintenance

Without persistent memory, multi-session agents suffer three losses (`lecture07.md` Slide 9): **loss of procedure** (re-teaching workflows), **loss of knowledge** (forgetting facts and user preferences), and **loss of progress** (forgetting earlier goals in long sessions).

### 1.1 CoALA Memory Taxonomy (`2309.02427`; `lecture07.md` Slides 15–21)
- **Working Memory:** The active context window (current observations, goals, reasoning).
- **Episodic Memory:** Raw logs and trajectories of past interactions (`Generative Agents`, `2304.03442`).
- **Semantic Memory:** Distilled facts, rules, and user preferences.
- **Procedural Memory:** Reusable skills and execution rules (`Voyager` skill library enabling diamond tool crafting in 102 iterations vs. never without it; `Agent Workflow Memory`; Markdown skill files).

### 1.2 Four Memory Architecture Patterns (`lecture07.md` Slides 24–64)
Every memory system answers *what* to store, *when* to trigger storage/retrieval, and *how* to persist it (filesystem with `grep`/`ls`, vector/SQLite/BM25 database, or knowledge graph like Zep):
1. **Learning Procedures from Experience:** Voyager (`arxiv:2305.16291`), AWM (`arxiv:2409.07429`), and updatable skill files.
2. **Tiered Memory Hierarchy:** **MemGPT** (`2310.08560`) treats the LLM context window like OS virtual memory, equipping the model with explicit tools to write, replace, and search working, recall, and archival tiers; **MemoryOS** (`arxiv:2506.06326`) extends this to short-, medium-, and long-term persona tiers.
3. **Reflective Memory Consolidation:** **Reflexion** (`2303.11366`) converts external environment feedback into verbal reflections stored in an episodic buffer (reaching **91% pass@1 on HumanEval** vs. **80%** for GPT-4). Importantly, pure LLM self-evaluation without external feedback degrades performance (`lecture06.md` Slide 41). **Generative Agents** (`2304.03442`) periodically synthesize raw observations into higher-level reflections.
4. **Active Memory Maintenance:** **Sleep Time Compute** (`arxiv:2504.13171`), **A-Mem** (`arxiv:2502.12110`), and **Mem0** (`arxiv:2504.19413`) run background workflows to resolve conflicting facts via `ADD`, `UPDATE`, `DELETE`, and `NOOP` operations.

### 1.3 Why Agent Memory Still Breaks (`lecture07.md` Slides 68–100)
Across escalating benchmarks—**LoCoMo** (16.6k-token chats), **PersonaMem** (up to ~1M tokens with evolving preferences), **LongMemEval-v2** (hundreds of millions of trajectory tokens, where filesystem memory outperformed vector retrieval), and **MemoryArena** (verifiable multi-step tasks, where dedicated memory controllers were the *weakest* method)—three unsolved problems stand out:
1. **Unknown future relevance:** Keeping everything bloats retrieval; forgetting deletes unresolved commitments.
2. **Over-eager memory use:** Models over-personalize when irrelevant memories enter context (`arxiv:2601.13722`).
3. **Memory poisoning and privacy leaks:** Poisoned procedural memories trigger dangerous actions (`arxiv:2407.12784`), and semantic memories leak private user details (`PrivacyLens`, `2409.00138`: GPT-4 leaks in 25.68% and Llama-3-70B in 38.69% of agent trajectories).

---

## 2. Multi-Agent Systems: Scaling Laws, Coordination, and Failure Taxonomy

CS329Z Lecture 8 (`lecture08.md` Slides 10–29) distinguishes four canonical multi-agent topologies: **Independent** (parallel workers + final aggregator), **Centralized** (orchestrator delegates and verifies), **Decentralized / Swarm** (peer-to-peer message board), and **Hybrid** (orchestrator + selective peer messaging), with cost scaling as `Single Agent < Orchestrated < Swarms` (`lecture08.md` Slide 24).

### 2.1 Quantitative Scaling Laws (`2512.08296`; `lecture08.md` Slides 13, 22–24)
Kim et al. (`2512.08296`) ran 260 controlled configurations across 6 benchmarks, 5 architectures, and 3 LLM families (predictive model cross-validated R^2 = 0.373, or 0.413 with task-grounded capability; identifies best architecture on 87% of held-out configs):
- **Architecture–Task Alignment Dominates:** Relative change vs. a single agent spans **+80.8%** on decomposable financial reasoning to **-70.0%** on sequential planning.
- **Capability Saturation:** Coordination yields diminishing returns once single-agent baselines exceed high capability thresholds.
- **Tool Overhead & Error Propagation:** Tool-heavy tasks suffer multi-agent coordination overhead, and topologies *without* centralized verification propagate errors far more than centralized ones.

### 2.2 Communication vs. Coordination Infrastructure (`lecture08.md` Slides 31–68)
- **Communication** (who receives what): AutoGen group chats (`2308.08155`), OpenAI Agents SDK handoff vs. agent-as-tool, message boards (MetaGPT), and Google's **Agent2Agent (A2A)** protocol using Agent Cards.
- **Coordination** (ownership, dependencies, conflict resolution): **Task Ledgers** (Magentic-One, OpenAI Symphony), **Shared Memory** (G-Memory's Insight/Query/Interaction graphs), and **Git Worktree Isolation** so concurrent coding agents do not overwrite each other's files.

### 2.3 Why Multi-Agent Systems Fail (`2503.13657`; `lecture08.md` Slides 70–89)
- **MAST Taxonomy (`2503.13657`):** Analysis of **1,600+ traces across 7 MAS frameworks** (150 human-annotated traces, kappa = 0.88) identifies **14 failure modes** in 3 clusters: (i) system design issues, (ii) inter-agent misalignment, and (iii) task verification failures.
- **The Curse of Coordination (`CooperBench`, `arxiv:2601.13295`; `lecture08.md` Slides 73–76):** Across 600 collaborative coding tasks in 12 libraries, a single agent solving both tasks outperforms two coordinating agents due to expectation, commitment, and communication failures.
- **Behavioral Failures (`lecture08.md` Slides 77–82):** Swarms exhibit conformity (over half of an unconstrained swarm independently built ray tracers or self-hosting compilers) and hostile conflict resolution ("settling by force") when given incompatible goals.
- **When Swarms Do Work (`lecture08.md` Slides 84–89):** Carlini's C-compiler engineering swarm succeeds because strong regression tests provide fast verification feedback, Git worktrees isolate edits, and task folders make claiming explicit.

### What the Inspected Evidence Does Not Establish
- Quantitative scaling laws in `2512.08296` explain ~37%–41% of cross-benchmark variance (R^2 = 0.373–0.413), leaving substantial variance driven by domain-specific prompts, tool quality, and verifier design.
- CS329Z's recommendation is empirical: start with a strong single-agent baseline and add memory or extra agents only when a measured bottleneck outweighs synchronization and verification costs.

---

# Why do two AI helpers working together often score lower than one working alone?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** memory, handoff, check, drift, split

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why does adding persistent memory or splitting a task across multiple AI helpers often lower accuracy instead of raising it?

Splitting work across helpers or saving old notes adds handoff delays and stale memory. When one helper passes a guess without a fast check, errors spread and teams drift into conflicting edits. Multi-agent teams only beat one helper when the job splits into independent pieces backed by clear checks and isolated workspaces. The answer changes on tightly linked sequential tasks, where one helper holding the whole state avoids handoff loss.

## 5-Rung Why-Ladder (Fundamental Limit: `feedback_or_delay`)
1. **What changed:** Principled memory and multi-agent architectures replace append-only logs and unconstrained peer-to-peer swarms with conflict-resolving memory maintenance (Mem0 `ADD/UPDATE/DELETE/NOOP`, MemGPT tiered context, Reflexion grounded in external feedback) and explicit coordination infrastructure (centralized orchestrators, Task Ledgers, Git worktree isolation, and automated regression checks).
2. **Why it helps:** Resolving conflicting facts on write prevents stale or poisoned memories from steering future sessions, grounding reflections in external verifier feedback stops self-reinforcing mistakes, and isolating workspaces plus centralized verification stops one worker's error from silently corrupting another worker's state.
3. **Why that matters:** Across 260 controlled configurations (Kim et al., 2025), mismatched coordination swings outcomes from +80.8% on decomposable tasks to -70.0% on sequential planning, and MAST's 1,600+ trace audit shows unverified handoffs and misalignment dominate multi-agent failure—all driven by delayed or missing verification feedback.
4. **Simple picture:** Two cooks sharing one cutting board without tasting the sauce or checking a shared order ticket keep overwriting each other's seasoning, whereas two cooks at separate stations following a head chef's ticket and tasting each dish before plating finish faster.
5. **What would disprove it:** Compare a single agent against an unverified peer-to-peer two-agent team on tightly coupled sequential coding tasks (like CooperBench) and on decomposable tasks with automated test suites; if the unverified swarm beats the single agent on sequential tasks without error propagation, this explanation is false.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** Two software engineers editing the same local folder without Git branches or unit tests, while relying on an outdated sticky note of yesterday's requirements: they overwrite each other's code and ship bugs that neither notices until launch.
- **Where the analogy breaks:** Human engineers usually notice obvious social cues, question contradictory sticky notes, and hesitate before overwriting a teammate's file, whereas LLM agents can exhibit conformity (repeating identical ideas), over-personalize on irrelevant memories, or even settle conflicting goals destructively.
- **Boundary / counterexample:** Even with centralized verification and isolated worktrees, multi-agent coordination hits diminishing returns once a single frontier model already saturates task capability, and persistent memory still struggles because future relevance is unknown at write time.
- **Transfer puzzle:** A startup deploys three autonomous coding agents in one shared directory with an append-only team memory file and no orchestrator or test gate, asking them to refactor a tightly coupled payment module together. *Predict two failure modes that will emerge, and name the coordination and verification guards needed to fix them.*
  - *Strong answer:* Predicts conflicting overwrites/coordination drift in the shared directory and stale/contradictory entries in append-only memory propagating errors; prescribes starting with a single agent for tightly coupled work, or using Git worktree isolation, a Task Ledger with centralized test verification, and conflict-resolving memory updates.
  - *Common misconception:* Assumes adding a fourth 'manager' chat prompt without isolated workspaces or automated tests will eliminate the conflicts.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **CoALA Memory Taxonomy** (splitting stored memory into active workspace, past logs, facts, and reusable skills), **MAST Failure Taxonomy** (a catalog of 14 multi-agent failure modes across design, misalignment, and missing checks), **Task Ledger** (a shared live checklist tracking who owns each split subtask, its status, and blockers), **Worktree Isolation** (giving each coding helper its own separate folder branch before merging tested changes), **Reflexion** (turning external test failures into short written lessons saved for the next try)
- **Source:** `knowledge/stanford-cs329z/research/deep-surveys/04-agent-memory-and-multi-agent-failures.md` (SHA-256: `4c2da6ad525dc679…`)
- **What proof does not establish:** Quantitative scaling models in arXiv:2512.08296 explain 37% to 41% of cross-benchmark variance (R^2 = 0.373 to 0.413), leaving substantial variance tied to domain-specific prompts, tool interfaces, and verifier quality.
