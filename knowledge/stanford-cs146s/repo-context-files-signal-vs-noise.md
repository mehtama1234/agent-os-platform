# AGENTS.md & CLAUDE.md: High-Signal Repo Context vs. Padding

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:repo-context-files-signal-vs-noise`
- **Kind:** `course_concept`
- **Source:** `raw-material/assignments/fall2026/week4/assignment.md`
- **SHA-256:** `f807f34e31c0e58b9d77bd2409be8774108e8847dd2c7c246eb985cae057cc99`
- **Inspection scope:** `complete_source_read`

## 5-Rung Why-Ladder

1. **What changed:** Week 4 defines a strict ~1-page quality bar for root AGENTS.md/CLAUDE.md files: domain summary, directory entry points, exact copy-pasteable build/test/lint commands, tacit repo conventions, and off-limits guardrails—explicitly banning generic coding advice and README restatements.
2. **Why it helps:** Because root config files load into every single session turn, exact commands eliminate trial-and-error shell exploration while omitting generic filler preserves context budget and prevents rules from going stale and turning into context conflict.
3. **Why that matters (`information` limit):** It optimizes the information and waiting_or_movement limits: every line in an always-loaded file pays a recurring token tax, so only repo-specific, non-obvious, executable facts earn their keep.
4. **Simple picture:** A one-page quick-start card taped inside a rented van lists the exact fuel type, mirror switch, and low-bridge height instead of a 20-page essay on how to drive safely.
5. **Disproof test:** If a 10-page AGENTS.md full of generic style advice and duplicated README prose produced fewer agent errors and lower token usage than a 1-page file of exact commands and non-obvious guardrails, conciseness would not matter.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `exact`, `short`, `local`, `cost`, `traps`
- **Question & purpose:** What belongs in a project's one-page guide for a coding helper, and what hurts more than it helps?
- **Plain answer:** That guide loads on every single turn, so every extra line has a steady cost. Keep it short and strictly local: exact build and test commands, key folders, and hidden traps not to touch. Leave out general coding tips the helper already knows.
- **Answer-changing condition:** If the repo's build commands or rules change and nobody updates the guide, those exact instructions turn into active traps that steer the helper wrong.

## MML Layer 2 — Analogy, Boundary & Transfer

- **Familiar situation:** Think of leaving a sticky note for a house-sitter with the exact breaker-box switch, Wi-Fi password, and finicky back-door lock rather than general advice on how to lock doors.
- **What the analogy does NOT preserve:** A house-sitter reads the sticky note once on arrival, whereas an agent re-processes root context files across turns, compounding both the token tax of bloat and the blast radius of stale rules.
- **Unfamiliar transfer puzzle:** A team copies a 400-line generic 'clean code' AGENTS.md from a blog into their monorepo, omitting the custom command needed to regenerate protobufs. Agents keep hand-editing generated files and running the wrong test runner. How should they rewrite the file and verify it?
- **Same mechanism:** Both cases hit the information limit: generic advice wastes always-on tokens while omitting repo-specific commands and generated-file guardrails leaves the agent guessing; testing the file on two real tasks reveals what actually failed.

### Transfer Rubric

- **Strong:** Cuts generic advice down to ~1 page covering domain, architecture entry points, exact copy-pasteable build/test/codegen commands, tacit conventions, and off-limits generated directories, then validates it on real tasks and iterates based on observed failures.
- **Partial:** Adds the protobuf command and removes some fluff, but skips empirical testing on real tasks to see what the agent still gets wrong.
- **Misconception:** Assumes a longer, more exhaustive AGENTS.md is always safer because it covers more edge cases.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **Root Agent Config (AGENTS.md / CLAUDE.md)** | A concise repository-root file loaded automatically into agent sessions to supply exact local commands, architecture, and guardrails. |
| **Empirical Config Validation** | Running real tasks against the repo with the config file in place and revising it based on actual observed agent mistakes. |

### Evidence Boundaries

- **Boundaries:** Directly verified from Fall 2026 Week 4 assignment specification.
- **Verification script:** `none`
- **Source spans:**
  - week4/assignment.md lines 48-56: Five required sections (domain, architecture, exact copy-pasteable commands, conventions, guardrails) and the ~1-page conciseness bar because 'length is a cost'.
  - week4/assignment.md lines 58-63: Mandatory empirical test—run two real tasks with the file in place and identify one grounded revision from observed behavior.
