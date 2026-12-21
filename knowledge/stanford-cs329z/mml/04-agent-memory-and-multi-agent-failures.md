# Why do two AI helpers working together often score lower than one working alone?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** memory, handoff, check, drift, split

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why does adding persistent memory or splitting a task across multiple AI helpers often lower accuracy instead of raising it?

Splitting work across helpers or saving old notes adds handoff delays and stale memory. When one helper passes a guess without a fast check, errors spread and teams drift into conflicting edits. Multi-agent teams only beat one helper when the job splits into independent pieces backed by clear checks and isolated workspaces. The answer changes on tightly linked sequential tasks, where one helper holding the whole state avoids handoff loss.

## 5-Rung Why-Ladder (Fundamental Limit: **Late Signal**)
1. **What changed:** Modern memory and multi-agent designs replace append-only logs and open peer-to-peer swarms. They use conflict-resolving memory updates (Mem0 `ADD/UPDATE/DELETE/NOOP`, MemGPT tiered context, Reflexion grounded in outside checks) plus strict coordination tools: central orchestrators, Task Ledgers, Git worktree isolation, and automated test gates.
2. **Why it helps:** Resolving conflicting facts on write stops stale or poisoned notes from steering future runs. Grounding written lessons in outside test results stops self-reinforcing mistakes. Isolated workspaces and central checks also stop one worker's error from silently breaking another worker's files.
3. **Why that matters:** Across 260 controlled configurations (Kim et al., 2025), mismatched coordination swings outcomes from +80.8% on split tasks to -70.0% on sequential planning. MAST's 1,600+ trace audit also shows unverified handoffs and drift dominate multi-agent failure. Both patterns stem from late or missing verification signal.
4. **Simple picture:** Two cooks sharing one cutting board without tasting the sauce or checking an order ticket keep overwriting each other's seasoning. Working at separate stations under a head chef's ticket and tasting each dish before plating avoids that clash.
5. **What would disprove it:** Compare one agent against an unverified peer-to-peer two-agent team on tightly coupled sequential coding tasks (such as CooperBench) and on split tasks with automated tests. If the unverified swarm beats one agent on sequential tasks without spreading errors, this explanation is false.

## Layer 2 — Real-World Example, Break Point & Transfer Check
- **Real-world example:** Two engineers edit the same local folder without Git branches or unit tests while following an outdated requirements note. They overwrite each other's code and ship bugs that neither spots until launch.
- **Where a Simple Mental Model Breaks Down:** Human engineers notice social cues, question contradictory notes, and pause before overwriting a teammate's file. Language-model agents can repeat identical ideas in conformity, over-weight irrelevant memories, or resolve conflicting goals in destructive ways.
- **Boundary / counterexample:** Even with central checks and isolated worktrees, multi-agent setups hit diminishing returns once a single frontier model already solves the task. Persistent memory also struggles because future relevance is unknown when a note is first saved.
- **Transfer puzzle:** A startup puts three coding agents in one shared folder with an append-only team memory file and no orchestrator or test gate. They are asked to refactor a tightly coupled payment module together. *Predict two failure modes that will emerge, and name the coordination and verification guards needed to fix them.*
  - *Strong answer:* Predicts conflicting overwrites and drift in the shared folder, plus stale or contradictory memory entries spreading errors. Prescribes starting with one agent for tightly coupled work, or using Git worktree isolation, a Task Ledger with central test checks, and conflict-resolving memory updates.
  - *Common misconception:* Assumes adding a fourth 'manager' chat prompt without isolated workspaces or automated tests will stop the conflicts.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **CoALA Memory Taxonomy** (splitting stored memory into active workspace, past logs, facts, and reusable skills). **MAST Failure Taxonomy** (a catalog of 14 multi-agent failure modes across design, misalignment, and missing checks). **Task Ledger** (a shared live checklist tracking who owns each split subtask, its status, and blockers). **Worktree Isolation** (giving each coding helper its own separate folder branch before merging tested changes). **Reflexion** (turning outside test failures into short written lessons saved for the next try).
- **Source:** `knowledge/stanford-cs329z/research/deep-surveys/04-agent-memory-and-multi-agent-failures.md` (SHA-256: `4c2da6ad525dc679…`)
- **What proof does not establish:** Quantitative scaling models in arXiv:2512.08296 explain 37% to 41% of cross-benchmark variance (R^2 = 0.373 to 0.413). Substantial variance remains tied to domain-specific prompts, tool interfaces, and verifier quality.
