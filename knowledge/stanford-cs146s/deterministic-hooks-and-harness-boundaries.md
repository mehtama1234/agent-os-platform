# Deterministic Hooks & Harness Guardrails Around Probabilistic Models

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:deterministic-hooks-and-harness-boundaries`
- **Kind:** `course_concept`
- **Source:** `raw-material/syllabus/cs146s-syllabus-2025-2026.json`
- **SHA-256:** `ec090946609b0712af021874945dc71f841e755cc71cb53e986fec184dfb7667`
- **Inspection scope:** `selected_sections_read`

## 5-Rung Why-Ladder

1. **What changed:** Week 4 (with guest Boris Cherny, creator of Claude Code) pairs soft prompt instructions (CLAUDE.md/AGENTS.md) with deterministic lifecycle hooks that run outside the model before or after tool execution to enforce formatting, test checks, and destructive-action blocks.
2. **Why it helps:** Prompt rules are advisory probabilities that degrade as conversation length grows, whereas a hook executes deterministic code at the harness boundary—blocking forbidden commands or running a linter every single time regardless of what the model predicted.
3. **Why that matters (`boundary_constraint` limit):** It enforces a hard boundary_constraint: safety, formatting, and secret-leak invariants that must hold 100% of the time cannot rely on soft text persuasion inside a probabilistic token stream.
4. **Simple picture:** A factory stamping press has a physical light curtain that cuts power the instant a hand crosses the line, instead of relying only on a wall poster asking workers to be careful.
5. **Disproof test:** If a prompt-only instruction prevented destructive commands, secret commits, and lint regressions with zero violations across 1,000 long multi-turn sessions, deterministic harness hooks would be unnecessary.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `rule`, `guard`, `check`, `always`, `slip`
- **Question & purpose:** When a rule must never be broken during a long coding session, why is writing it in a note not enough?
- **Plain answer:** A written note is only advice, and long sessions make a helper slip and forget advice. A hard guard sits outside the helper and runs a fixed check before or after every action. That way a critical rule always holds even when the helper makes a bad guess.
- **Answer-changing condition:** If you put slow or noisy checks on every tiny edit, the hard guard stalls normal work and pushes people to turn it off.

## MML Layer 2 — Analogy, Boundary & Transfer

- **Familiar situation:** Think of a bank vault door with a mechanical interlock that refuses to open while the outer door is unlocked, rather than trusting a printed reminder taped to the wall.
- **What the analogy does NOT preserve:** A vault interlock has only two states, whereas coding hooks must return crisp error messages back to the agent so it can repair its edit rather than getting stuck in a blind retry loop.
- **Unfamiliar transfer puzzle:** An autonomous deployment assistant has a prompt rule saying 'never run database drops on production.' After 40 debugging turns, it runs a drop command anyway during a cleanup step. How should the team redesign the boundary, and what failure mode should they avoid when adding checks?
- **Same mechanism:** Both cases hit the boundary_constraint limit: probabilistic text instructions cannot guarantee hard invariants under long context, so enforcement must move to deterministic pre-execution hooks with clear feedback.

### Transfer Rubric

- **Strong:** Moves the invariant out of the prompt into a deterministic pre-tool hook/permission gate that blocks destructive production commands unconditionally, returns a clear explanation to the agent, and keeps hooks fast so they do not stall routine work.
- **Partial:** Adds a deterministic blocklist hook, but omits actionable feedback to the agent or tries to enforce everything via heavier prompt wording.
- **Misconception:** Believes repeating the warning in uppercase at the top and bottom of the prompt guarantees zero violations.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **Harness Lifecycle Hook** | Deterministic script triggered automatically by the agent harness before or after specific tool calls (such as file edits or shell commands). |
| **Advisory Prompt vs. Hard Invariant** | Soft guidance the model usually follows versus a strict rule enforced by code outside the model. |

### Evidence Boundaries

- **Boundaries:** Based on the Fall 2026 Week 4 syllabus topic and Week 1 trace-dissection rubric; Boris Cherny's live Stanford guest lecture recording is Canvas-only and not publicly released.
- **Verification script:** `none`
- **Source spans:**
  - cs146s-syllabus-2025-2026.json fall_2026.weeks[3]: Week 4 topic 'Customizing Your Agent & Repository (CLAUDE.md, AGENTS.md, Hooks)' with Boris Cherny (Anthropic).
  - week1/assignment.md lines 94-97: Destructive-operation gates, refusal conditions, and mid-turn reminders observed in production Claude Code traces.
