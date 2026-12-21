# Why compact old notes, reveal manuals on demand, and show legal moves instead of dumping everything into one prompt?

> **Status:** Draft awaiting human meaning review · Claims not yet approved · **Everyday words:** notes, manual, summary, moves, script

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** How do you keep a long-running helper from drowning in its own past notes or wasting turns on illegal moves?

Keep only a short menu of each manual up front and open the full guide only when needed. When old notes grow past a set limit, fold the oldest pages into a tight summary while keeping the goal and latest turn untouched. Give the helper the list of legal moves up front, or let it run a short script to test ideas before acting.

**Answer-changing condition:** If every task finishes in two or three short turns and every rule fits in a few lines, compaction and on-demand manuals add overhead without saving space.

## 5-Rung Why-Ladder (Fundamental Limit: **Rework & Waiting**)
1. **What changed:** Assignment 1 pairs a shared observe-think-act loop with on-demand skill manuals. It adds 6,000-token history compaction that keeps system rules, the task goal, and the latest turn intact. It also tests board-only versus board-plus-legal-moves views in Chess and adds a sandboxed Python runner with a move simulator.
2. **Why it helps:** Loading short skill headers keeps unused instructions out of every prompt. Compacting old turns caps prompt growth without losing active state. Showing legal moves stops repeated illegal-move retries. Running a Python script in the sandbox tests multi-step move trees in one turn instead of many round trips.
3. **Why that matters:** It directly reduces **Rework & Waiting**. Every extra turn avoids pushing bloated history, unused manuals, and wasted trial-and-error calls through the model.
4. **Simple picture:** A mechanic keeps a one-line manual index on the wall and condenses yesterday's notes onto one card. The current wrench stays in hand, and a printed parts list prevents invalid orders.
5. **What would disprove it:** Suppose dumping every full manual and raw log into every turn used the same tokens and wall time as compaction. Or suppose hiding legal moves gave the same invalid-move rate as showing them. Then these harness controls would be unnecessary.

## Layer 2 — Real-World Example, Break Point & Transfer Check
- **Real-world example:** A pilot reads a short laminated checklist in the cockpit. The pilot opens the thick emergency binder only when a specific warning light turns on.
- **Where a Simple Mental Model Breaks Down:** A pilot keeps long-term memory outside the binder. A stateless language model loses any earlier file path, failed command, or test output that compaction leaves out.
- **Boundary / counterexample:** Compaction can drop key details if the summary misses a constraint or file path. Showing legal moves removes illegal-move errors, yet it does not teach deep chess strategy on its own.
- **Transfer puzzle:** A cloud-operations agent fixes multi-hour outages across 40 internal runbooks. It repeatedly guesses invalid command flags while its prompt crosses 80,000 tokens. *Which three harness changes cut token waste and invalid commands without retraining, and what must stay uncompacted?*
  - *Strong answer:* Load runbooks on demand with a short menu up front. Compact old logs past a token threshold while keeping system rules, the task goal, and the latest tool turn verbatim. List valid flags in observations, and batch multi-step checks inside a sandboxed script.
  - *Partial answer:* Summarizes old logs or shortens prompts. However, it forgets to keep the latest tool turn intact or misses on-demand runbooks and valid-flag lists.
  - *Common misconception:* Assumes a larger context window alone fixes runbook bloat and invalid flags without changing what the harness puts into each turn.

## Layer 3 — Plain Technical Map & Provenance
- **Core mechanisms:**
  - **On-Demand Skill Manuals:** Keep a short catalog up front and load the full guide only when requested.
  - **History Compaction:** Fold old notes past 6,000 tokens into a factual summary while pinning the goal and latest turn.
  - **Observation-Space A/B Test:** Compare board-only views against board plus legal moves across two models.
  - **Scripted Action Batching:** Run a short sandboxed Python script to simulate candidate moves before committing one live move.
- **Source:** `knowledge/cmu-11768/assignments/assignment-1-harness.md` (SHA-256: `20886a35b3b348aa…`)
- **What proof does not establish:** Passing offline unit tests does not guarantee private-test coverage such as cleanup on failure, parallel call rejection, or live cloud sandbox runs. Fewer active tokens also do not guarantee fewer total loop steps on every random trial.
