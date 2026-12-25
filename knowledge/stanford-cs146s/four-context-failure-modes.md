# The Four Context Failure Modes: Poisoning, Distraction, Confusion & Conflict

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:four-context-failure-modes`
- **Kind:** `course_concept`
- **Source:** `raw-material/readings/curated-studies-and-readings.md`
- **SHA-256:** `5c6e9385540fdedd5e802b1af8266af8239d5a5e079f42e29fb56a004993d7fc`
- **Inspection scope:** `selected_sections_read`

## Deep Why Chain: From Symptom to Root Limit

1. **What changed:** Context engineering replaces ad-hoc prompt tweaking with four named failure modes inside the working context window. They are poisoning (a false premise stays in history), distraction (long irrelevant history drowns the active goal), confusion (excess tools or files trigger wrong calls), and conflict (contradictory docs or rules).
2. **Why it helps:** Naming the exact failure mode tells an engineer which intervention actually fixes it. You clear or compact history for distraction, prune tools for confusion, reset tainted state for poisoning, or set an authority hierarchy for conflict—instead of blindly adding instructions that worsen bloat.
3. **Why that matters (**Missing Facts** limit):** It directly targets the **Missing Facts** limit of finite attention. Adding more words to a degraded context window lowers signal-to-noise ratio unless stale, irrelevant, or conflicting tokens are actively removed.
4. **Simple picture:** A coding agent's context window stops working when it holds an early wrong guess, 50 pages of unrelated build logs, 30 unused tool schemas, and two docs that contradict each other.
5. **Disproof test:** If appending unlimited unrelated logs, conflicting rules, and prior wrong guesses to a coding agent's context never lowered its task accuracy, context-failure management would not matter.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `noise`, `clash`, `mistake`, `focus`, `clear`
- **Question & purpose:** Why can giving a coding helper more background context make its code worse instead of better?
- **Plain answer:** Extra text is not free. Old logs add noise that pulls focus away from the real task, an early mistake keeps getting repeated as fact, and two old notes can clash with each other. Keeping the workspace clear matters more than piling in every file.
- **Answer-changing condition:** If you strip out too much context without leaving exact pointers to key files and rules, the helper invents code that breaks existing parts of the project.

## MML Layer 2 — Real-World Example, Boundary & Transfer

- **Real-world example:** During a long debugging session, a coding agent loads five unrelated log files, an outdated `AGENTS.md`, and an earlier hallucinated function name. Its next patch keeps calling the nonexistent function despite new prompts.
- **Where a Simple Mental Model Breaks Down:** A human developer quickly notices that an older note is crossed out or obsolete. An AI text model weights tokens in its context window without built-in awareness of which file is newer or authoritative unless told.
- **Unfamiliar transfer puzzle:** After an hour of debugging, a coding assistant keeps re-introducing a deleted helper function and ignoring the current API schema even though the developer keeps pasting new reminders at the bottom. Which context failure modes are happening, and what action fixes them?
- **Same mechanism:** Both cases hit the **Missing Facts** limit. The stale early guess causes poisoning, the hour-long log causes distraction, and pasting contradictory reminders creates conflict. Compacting or starting a fresh session with a clean spec removes the tainted tokens.

### Transfer Rubric

- **Strong:** Identifies context poisoning (re-citing the deleted function), distraction (hour-long log), and conflict (old vs. new reminders). Recommends resetting or compacting the session around a clean, minimal specification rather than appending more text.
- **Partial:** Suggests starting a new chat session to clear clutter, but cannot distinguish poisoning from conflict or explain why appending reminders fails.
- **Misconception:** Assumes pasting the correct schema a third time in bold at the end of the same long thread will reliably erase the earlier wrong assumption.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **Context Poisoning** | An early wrong assumption or hallucination remains in history and keeps being treated as ground truth. |
| **Context Distraction & Confusion** | Irrelevant history (distraction) or superfluous tools/files (confusion) diverting attention from the active task. |
| **Context Conflict** | Two or more instructions or documents in context directly contradicting each other. |

### Evidence Boundaries

- **Boundaries:** Taxonomy is synthesized from the CS146S Context Engineering reading list; empirical decay under conflict/noise is modeled deterministically in experiments/run_all.py.
- **Verification script:** `experiments/run_all.py`
- **Source spans:**
  - curated-studies-and-readings.md section 4: Four context failure modes (poisoning, distraction, confusion, conflict) from CS146S Context Engineering readings.
  - week6/app/AGENTS.md vs. docs/adr/0009-at-least-once-delivery.md: Live Switchyard repository demonstrating deliberate context conflict.
