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
