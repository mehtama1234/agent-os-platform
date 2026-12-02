# Spec-Driven Development & The RePPIT Iterative Loop

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:spec-driven-development-reppit`
- **Kind:** `course_concept`
- **Source:** `raw-material/syllabus/cs146s-syllabus-2025-2026.json`
- **SHA-256:** `ec090946609b0712af021874945dc71f841e755cc71cb53e986fec184dfb7667`
- **Inspection scope:** `selected_sections_read`

## 5-Rung Why-Ladder

1. **What changed:** Fall 2026 Week 2 replaces bare-prompt code generation with spec-driven development and the RePPIT loop—writing an explicit short design spec (constraints, non-goals, relevant files, invariants, and verifiable acceptance criteria) before any agent edits code.
2. **Why it helps:** A bare prompt leaves architectural choices, existing data models, and non-goals underspecified, causing the agent to invent duplicate types or contradictory paths; an executable spec locks boundaries upfront and turns review into checking code against stated invariants.
3. **Why that matters (`boundary_constraint` limit):** It tightens the boundary_constraint and information limits before generation begins: resolving ambiguity in a 1-page spec costs minutes, whereas unwinding a 2,000-line agent diff built on a wrong assumption costs hours.
4. **Simple picture:** An architect hands a builder a one-page blueprint showing load-bearing walls, exact room widths, and what must stay untouched before anyone picks up a saw.
5. **Disproof test:** If running the same coding agent on a multi-file feature with a bare one-sentence prompt matched a one-page spec (constraints, non-goals, relevant files) in architectural consistency and rework rate, spec-driven development would add pure overhead.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `plan`, `limits`, `guess`, `rework`, `files`
- **Question & purpose:** Why does writing a one-page plan before asking a coding helper to build a feature save time instead of slowing you down?
- **Plain answer:** A short prompt forces a helper to guess your rules, edge cases, and which files matter. Those guesses often clash with code two folders away and trigger heavy rework. A one-page plan sets clear limits up front so the build lands inside the right lines.
- **Answer-changing condition:** If the task is a tiny throwaway script with no shared files or lasting rules, a formal plan takes longer than just writing and testing the code.

## MML Layer 2 — Analogy, Boundary & Transfer

- **Familiar situation:** Think of ordering custom shelves by writing down exact wall measurements, weight limits, and pipes to avoid before the carpenter cuts any wood.
- **What the analogy does NOT preserve:** Wood cannot be cheaply un-cut, whereas code diffs can be reverted—yet reverting and re-reading large wrong diffs still burns scarce human review time and pollutes context.
- **Unfamiliar transfer puzzle:** A startup asks a coding agent to 'add user roles to the billing app' in one prompt. The agent creates a brand-new user table that ignores the existing authentication module and breaks three downstream endpoints. What should the engineer write before re-running the agent?
- **Same mechanism:** Both cases hit the boundary_constraint limit: without explicit constraints, non-goals, and pointers to existing modules, the agent fills the vacuum with locally plausible but globally incompatible code.

### Transfer Rubric

- **Strong:** Writes a concise specification naming existing auth modules/files to reuse, explicit non-goals (no duplicate user table), invariants, and runnable acceptance tests before letting the agent edit code.
- **Partial:** Mentions pointing the agent to the auth file, but omits non-goals and verifiable acceptance criteria.
- **Misconception:** Assumes asking the agent to 'be careful and follow best practices' will prevent it from inventing duplicate data models.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **Spec-Driven Development** | Authoring concise constraints, non-goals, target files, and testable acceptance criteria before invoking code generation. |
| **RePPIT Loop** | CS146S's structured iterative workflow for planning, specifying, implementing, and testing with coding agents rather than one-shot prompting. |

### Evidence Boundaries

- **Boundaries:** Captures the Fall 2026 Week 2 syllabus framing and course description; exact slide decks for Fall 2026 Week 2 are linked dynamically on the client-rendered course site.
- **Verification script:** `none`
- **Source spans:**
  - cs146s-syllabus-2025-2026.json fall_2026.core_pillars & weeks[1]: Week 2 covers 'Advanced Context Engineering, RePPIT & Spec-Driven Development'.
  - week4/assignment.md lines 50-56: Parallel emphasis on concise, repo-specific constraints and guardrails over generic prose.
