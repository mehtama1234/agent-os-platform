# AI Harnesses and the Four-Part Production Loop

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** helper, loop, tools, rules, tests

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** A code model can write functions from memory. Why does it still fail to fix a real bug until you wrap it in a helper program?

A code model alone only outputs text. It cannot open repository files, run commands, or read test failures. A helper program wraps the model in a steady loop. That loop supplies tools, enforces safety rules in code, and feeds back fresh tests after every edit. This answer changes when the task is a one-shot text draft that needs no live checks or file edits.

## 5-Rung Why-Ladder (Fundamental Limit: Rework & Waiting)
1. **What changed:** Reading files, calling tools, running tests, and checking permissions moved out of manual copy-pasting and prompt text. A four-part software harness now runs that loop around the model.
2. **Why it helps:** The harness automates the read-edit-test-feedback cycle inside an isolated sandbox. It feeds exact error output into the next edit and blocks forbidden actions in code before they reach real systems.
3. **Why that matters:** Fixing a real bug requires moving code, test logs, and approvals across multiple steps. Removing manual copy-pasting cuts wasted waiting time, and hard code checks stop risky commands before damage occurs.
4. **Simple picture:** The harness opens the failing repository inside a sandbox and hands the error log to the model. The model submits a patch, the harness runs the test suite, and the loop pauses for a human if a blocked command appears.
5. **What would disprove it:** Turn off the harness tool runner and test loop on a multi-file bug fix. If the bare model matches the harnessed pass rate on the first shot without reading files or running tests, the harness adds no real value.

## Layer 2 — Real-World Example, Break Point & Transfer Check
- **Real-world example:** A CI build runner checks out a pull request, executes unit tests in a clean container, and blocks merging until every required check passes. The model inside a harness follows the same software-enforced loop on every edit.
- **Where a Simple Mental Model Breaks Down:** A human developer can spot unusual hazards that were never written down. A software harness only enforces the exact sandbox limits, tool permissions, and stop checks written into its code.
- **Boundary / counterexample:** Some tasks have no automated test or objective check. If safety rules sit only in prompt text instead of harness code, the loop cannot verify progress or block unsafe actions.
- **Transfer puzzle:** A warehouse team connects an AI planner to restocking software with no inventory check loop and no spending cap. The only safeguard is a prompt line saying "never over-order." *What happens when a supplier price sheet contains a typo or bad instruction, and what harness guard is missing?*
  - *Strong answer:* Prompt text cannot enforce hard limits, so the planner can place oversized or duplicate orders. The missing guards are software-enforced spending caps, sandboxed dry-run checks, and a human-approval pause before live orders.
  - *Common misconception:* A smarter model will naturally verify stock levels and obey the "never over-order" sentence without external software checks.

## Layer 3 — Technical Names & Provenance
- **Technical names:**
  - **AI Harness:** The helper software wrapping a model to supply context, call tools, enforce permissions, and run the test-and-revise loop.
  - **Read-Edit-Test-Feedback Loop:** The repeated cycle where code changes are tested and exact errors feed into the next revision.
  - **Agent Sandbox:** An isolated runtime with synthetic data where edits and tests run without touching production systems.
  - **Durable Execution (ADK + Restate):** Saving loop progress so an agent survives crashes and pauses across long waits without losing its place.
- **Source:** `raw-digests/s4-day04.md` (SHA-256: `bc586b05fc0572d6…`)
- **What proof does not establish:** The ingested Day 04 digest documents the four-part harness architecture and video chapters. It does not report controlled benchmark pass-rate tables across models.
