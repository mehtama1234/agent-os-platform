# Why compact old notes, reveal manuals on demand, and show legal moves instead of dumping everything into one prompt?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** notes, manual, summary, moves, script

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** How do you keep a long-running helper from drowning in its own past notes or wasting turns on illegal moves?

Keep only a short menu of each manual up front and open the full guide only when needed. When old notes grow past a set limit, fold the oldest pages into a tight summary while keeping the goal and latest turn untouched. Give the helper the list of legal moves up front, or let it run a short script to test ideas before acting.

**Answer-changing condition:** If every task finishes in two or three short turns and every rule fits in a few lines, compaction and on-demand manuals add overhead without saving space.

## 5-Rung Why-Ladder (Fundamental Limit: `waiting_or_movement`)
1. **What changed:** Assignment 1 pairs a shared ReAct loop with YAML-frontmatter progressive-disclosure skills, a 6000-token prefix compaction step that preserves system/task prompts and the latest assistant-tool turn, a 4-way Chess observation A/B (board-only vs. board plus legal moves), and sandboxed Python programmatic tool calling with simulate_move.
2. **Why it helps:** Loading only skill metadata until invoke_skill is called keeps unused instructions out of every prompt, prefix compaction caps per-turn token growth without losing active state, showing legal moves prevents repeated illegal-move retries, and running Python in the sandbox evaluates multi-ply move trees in one turn instead of many round trips.
3. **Why that matters:** It directly reduces waiting_or_movement—the cost of moving bloated prompt prefixes, unused manuals, and multi-turn trial-and-error round trips through the model on every step.
4. **Simple picture:** A mechanic at a crowded workbench keeps a one-line index of repair manuals on the wall, summarizes yesterday's scratchpad onto one index card while keeping the current wrench in hand, and checks a printed list of valid parts before ordering.
5. **What would disprove it:** If dumping every full manual and raw terminal log into every turn used the same tokens and wall time as progressive disclosure plus 6000-token compaction, or if hiding legal moves produced the same invalid-move rate as showing them across both tested models, these harness controls would be unnecessary.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** A pilot uses a short laminated checklist in the cockpit and opens the thick emergency binder only when a specific warning light turns on.
- **Where the analogy breaks:** A pilot retains long-term memory of what happened ten minutes ago outside the binder, whereas a stateless language model loses any earlier file path, failed command, or test output that compaction omits from the prompt.
- **Boundary / counterexample:** Compaction can drop fine-grained earlier details if the summary omits a key constraint or file path, and showing legal moves removes illegal-move errors without teaching deep chess strategy on its own.
- **Transfer puzzle:** A DevOps agent fixes multi-hour cloud outages across 40 internal runbooks and repeatedly guesses invalid CLI flags while its prompt crosses 80,000 tokens. *Which three harness changes from Assignment 1 cut token waste and invalid commands without retraining the model, and what must stay uncompacted?*
  - *Strong answer:* Proposes progressive-disclosure runbook skills (catalog + invoke_skill), threshold-triggered prefix compaction keeping system/task prompts and the latest assistant-tool turn verbatim, and surfacing valid CLI subcommands/flags in observations (plus sandboxed script batching for multi-step probes).
  - *Partial answer:* Suggests summarizing old logs or shortening prompts, but omits preserving the latest complete tool turn or misses progressive disclosure and observation-level valid-action hints.
  - *Common misconception:* Assumes a larger context window alone fixes runbook bloat and invalid CLI calls without changing what the harness puts into each turn.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **Progressive-Disclosure Skills** (Short manual catalog up front with full SKILL.md loaded on demand via invoke_skill), **Prefix Context Compaction** (Folding old notes past 6000 tokens into a factual working-memory summary), **Observation Space A/B** (Controlled 4-way test comparing board-only vs. board plus legal moves across two models), **Programmatic Tool Calling (run_python + simulate_move)** (Running a short sandboxed script to test moves before committing one live move)
- **Source:** `knowledge/cmu-11768/assignments/assignment-1-harness.md` (SHA-256: `20886a35b3b348aa…`)
- **What proof does not establish:** Passing offline unit tests does not guarantee private-test coverage (cleanup on failure, parallel chess call rejection, transport errors, or live Modal integration), and lower active tokens do not guarantee fewer total ReAct steps on every stochastic run.
