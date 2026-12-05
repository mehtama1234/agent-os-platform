# AI Harnesses and the Four-Part Production Loop

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** helper, loop, tools, rules, tests

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** If a smart writer can draft code on paper, why does it still fail to fix a real software bug until you wrap it in a helper program?

A code writer alone can only suggest text and cannot read files or run checks. A helper program wraps that writer in a steady loop that hands it tools, enforces safety rules, and feeds back fresh tests. This answer changes when the task is a one-shot text draft that needs no live checks or file edits.

## 5-Rung Why-Ladder (Fundamental Limit: `waiting_or_movement`)
1. **What changed:** Control over reading files, invoking tools, running tests, checking permissions, and stopping or asking a human moved out of manual copy-pasting and system prompts into a four-part software harness around the model.
2. **Why it helps:** The harness automates the read-edit-test-feedback cycle inside an isolated sandbox, passes exact error output back to the next edit, and blocks forbidden actions in code before they reach real systems.
3. **Why that matters:** Each bug fix requires moving code, test logs, and approvals across multiple steps; removing manual human transfers and bounding risky movement lets the loop iterate safely without stalling or causing damage.
4. **Simple picture:** Think of a chef calling out recipe tweaks from behind glass while a kitchen runner fetches ingredients, tastes the soup, checks allergy rules, and stops the burner if smoke appears.
5. **What would disprove it:** Disable the harness tool runner and test feedback loop on a multi-file bug fix; if the bare model matches the harnessed pass rate on the first shot without reading files or running tests, the harness adds no real value.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** A hospital lab technician follows a strict checklist to draw blood, run the analyzer, verify safety labels, and hand exact lab numbers back to the doctor before the doctor adjusts a prescription.
- **Where the analogy breaks:** A human technician can notice weird unscripted hazards using common sense, whereas a software harness only enforces the exact sandbox, tool permissions, and stop checks written into its code.
- **Boundary / counterexample:** When a task has no automated test or objective check, or when safety rules are placed only in prompt text instead of harness code, the loop cannot reliably verify progress or block unsafe actions.
- **Transfer puzzle:** A warehouse team connects an AI planner to order restocking software with no inventory check loop, no spending cap, and only a prompt saying 'never over-order'. *What happens when a supplier price sheet contains a typo or bad instruction, and what harness guard is missing?*
  - *Strong answer:* Predicts that the planner can place oversized or duplicate orders because prompt text cannot enforce limits, and names software-enforced spending caps, sandboxed dry-run verification, and a human-approval pause before live orders.
  - *Common misconception:* Assumes a smarter model will naturally verify stock levels and obey the 'never over-order' sentence without external software checks.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **AI Harness** (the helper software wrapping a model to supply context, call tools, enforce permissions, and run the test-and-revise loop), **Read-Edit-Test-Feedback Loop** (the repeated cycle where code changes are tested and errors are fed back into the next revision), **Agent Sandbox** (an isolated runtime with synthetic data where edits and tests run without touching production systems), **Durable Execution (ADK + Restate)** (saving loop progress so an agent survives crashes and can pause across long waits without losing its place)
- **Source:** `raw-digests/s4-day04.md` (SHA-256: `bc586b05fc0572d6…`)
- **What proof does not establish:** The ingested Day 04 digest documents the four-part harness architecture and video chapters, not controlled benchmark pass-rate tables across models.
