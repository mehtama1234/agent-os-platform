# Agent Skills vs. MCP: Progressive Disclosure & Encoding Judgment

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:agent-skills-vs-mcp-progressive-disclosure`
- **Kind:** `course_concept`
- **Source:** `raw-material/assignments/fall2026/week3/assignment.md`
- **SHA-256:** `2e942e8a4a915fbb956fadf691215d6ab57e0f141992cec72836dce63aec02b7`
- **Inspection scope:** `complete_source_read`

## Deep Why Chain: From Symptom to Root Limit

1. **What changed:** Week 3 introduces portable Agent Skills (SKILL.md following agentskills.io). Each skill keeps only a brief trigger line always visible. It loads detailed decision rules and reference files only when triggered, instead of loading dozens of MCP tool schemas upfront.
2. **Why it helps:** Always-on tool schemas consume prompt tokens on every turn even when unused, crowding out task context. A skill stays tiny until its description matches the user's request. Then it injects repeatable decision rules and exact commands on demand.
3. **Why that matters (**Rework & Waiting** limit):** It relieves the **Rework & Waiting** limit of finite context windows. Moving bulky checklists and reference material out of the default prompt into lazy-loaded skill files keeps baseline context lean while preserving specialized judgment.
4. **Simple picture:** A developer keeps a one-line list of specialized scripts in their prompt and opens the full deployment checklist only when a release task arrives.
5. **Disproof test:** If loading 100 full procedural manuals and tool schemas into every turn produced no increase in token latency, cost, or wrong-tool selection compared with lazy-loaded skills, progressive disclosure would not be needed.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `short`, `trigger`, `rules`, `space`, `judgment`
- **Question & purpose:** Why is it better to load a short checklist only when a specific job comes up instead of pasting every rule into every chat?
- **Plain answer:** Every extra rule you paste up front eats limited working space on every turn. A skill keeps only a short trigger line visible until the right job arrives. Once triggered, it loads exact commands and clear judgment for tricky choices without crowding unrelated work.
- **Answer-changing condition:** If the short trigger line is too vague, the skill either never fires when needed or fires on near-miss tasks where it gets in the way.

## MML Layer 2 — Real-World Example, Boundary & Transfer

- **Real-world example:** A coding agent configured with 15 specialized workflows keeps only 15 two-line descriptions in its base prompt. When asked to migrate a database, it loads only the migration skill and its SQL reference file.
- **Where a Simple Mental Model Breaks Down:** A human developer deliberately opens a specific handbook file by name. An agent instead relies on matching natural-language requests against the skill's short description. That matching requires testing both positive triggers and near-miss negatives.
- **Unfamiliar transfer puzzle:** An ops team puts 25 runbooks (40 pages total) into its support bot's permanent system prompt. Replies become slow and the bot mixes up database steps with billing steps. How should they restructure those runbooks, and how should they test the new setup?
- **Same mechanism:** Both cases hit the **Rework & Waiting** limit of context space. Permanent bulk instructions bloat every turn and cause cross-task confusion. Lazy-loaded skills keep only concise triggers in view and must be verified with positive and near-miss prompts.

### Transfer Rubric

- **Strong:** Converts each repeatable multi-decision runbook into a lean on-demand skill with supporting reference files. Encodes decision judgment plus exact commands, and validates each trigger with multiple positive prompts and at least one near-miss negative prompt.
- **Partial:** Splits runbooks into on-demand files to save tokens, but omits either decision judgment (turning them into plain shell aliases) or near-miss trigger testing.
- **Misconception:** Assumes a bigger context window eliminates the need to separate always-on instructions from on-demand workflows.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **Agent Skill (SKILL.md / agentskills.io)** | A portable folder containing a concise trigger description, procedural judgment, exact commands, and optional supporting files loaded on demand. |
| **Progressive Disclosure** | Keeping only minimal metadata in default context and loading full instructions or references only when a task matches. |
| **Near-Miss Trigger Test** | A closely related prompt that should NOT activate the skill, used to catch overly broad trigger descriptions. |

### Evidence Boundaries

- **Boundaries:** Assignment defines the Fall 2026 Week 3 skill-authoring standard; quantitative token savings vs. MCP are demonstrated deterministically in our companion lab.
- **Verification script:** `experiments/run_all.py`
- **Source spans:**
  - week3/assignment.md lines 5-11: Skill defined as a repeatable procedure with a real decision point, contrasting with a single fixed shell alias.
  - week3/assignment.md lines 58-63: Four quality criteria—triggering description, judgment not just steps, exact deterministic commands, and lean body pushing long references into supporting files.
  - week3/assignment.md lines 67-68: Mandatory trigger evaluation using three positive prompts and one near-miss negative prompt.
