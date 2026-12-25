# AI Harnesses and the Four-Part Production Loop — Clean Companion Writeup

> **Domain:** `google-advent-of-agents` · **Fundamental Limit:** `waiting_or_movement` · **Status:** `draft_awaiting_meaning_review`

## Plain-Language Takeaway
**Puzzle:** If a smart writer can draft code on paper, why does it still fail to fix a real software bug until you wrap it in a helper program?

A code writer alone can only suggest text and cannot read files or run checks. A helper program wraps that writer in a steady loop that hands it tools, enforces safety rules, and feeds back fresh tests. This answer changes when the task is a one-shot text draft that needs no live checks or file edits.

## Deep Why Chain: From Symptom to Root Limit
1. **What changed:** Control over reading files, invoking tools, running tests, checking permissions, and stopping or asking a human moved out of manual copy-pasting and system prompts into a four-part software harness around the model.
2. **Why it helps:** The harness automates the read-edit-test-feedback cycle inside an isolated sandbox, passes exact error output back to the next edit, and blocks forbidden actions in code before they reach real systems.
3. **Why that matters:** Each bug fix requires moving code, test logs, and approvals across multiple steps; removing manual human transfers and bounding risky movement lets the loop iterate safely without stalling or causing damage.
4. **Simple picture:** Think of a chef calling out recipe tweaks from behind glass while a kitchen runner fetches ingredients, tastes the soup, checks allergy rules, and stops the burner if smoke appears.
5. **What would disprove it:** Disable the harness tool runner and test feedback loop on a multi-file bug fix; if the bare model matches the harnessed pass rate on the first shot without reading files or running tests, the harness adds no real value.

## Everyday Example & Where It Stops
- **Familiar example:** A hospital lab technician follows a strict checklist to draw blood, run the analyzer, verify safety labels, and hand exact lab numbers back to the doctor before the doctor adjusts a prescription.
- **Where it breaks:** A human technician can notice weird unscripted hazards using common sense, whereas a software harness only enforces the exact sandbox, tool permissions, and stop checks written into its code.

## Active-Recall Transfer Check
- **Scenario:** A warehouse team connects an AI planner to order restocking software with no inventory check loop, no spending cap, and only a prompt saying 'never over-order'.
- **Question:** *What happens when a supplier price sheet contains a typo or bad instruction, and what harness guard is missing?*
- **Strong answer:** Predicts that the planner can place oversized or duplicate orders because prompt text cannot enforce limits, and names software-enforced spending caps, sandboxed dry-run verification, and a human-approval pause before live orders.
- **Common misconception:** Assumes a smarter model will naturally verify stock levels and obey the 'never over-order' sentence without external software checks.
