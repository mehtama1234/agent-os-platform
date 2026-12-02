# Why do twenty guides clutter an agent while a short menu and revisable plan help?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** menu, guide, clutter, plan, check

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why does stuffing twenty how-to guides into an agent's view hurt it, while a short menu and a flexible plan work?

Loading twenty full guides at once creates clutter that crowds out focus and overrides good habits. Keep only a short menu visible and open one matching guide when needed. Pair that guide with a flexible plan you check against the real world at every step.

## 5-Rung Why-Ladder (Fundamental Limit: `sample_support`)
1. **What changed:** Agents expose only compact YAML skill metadata up front (progressive disclosure), load full workflows on demand, induce reusable skills from verified runs, and treat task plans as revisable affordance-checked proposals.
2. **Why it helps:** Hiding unused skill bodies keeps active context focused on relevant examples, while checking plan subgoals against real environment affordances prevents hallucinated steps.
3. **Why that matters:** Prompt space and verified examples are finite: Lecture 4 shows focused skills lift pass rate from 33.9% to 50.5% yet hurt on 13/87 tasks when mismatched or overloaded, and progressive disclosure cuts 20-skill prompt bloat by 89.6%.
4. **Simple picture:** A mechanic keeps a clean wall index of repair manuals and pulls down only the brake manual for a brake job, checking each bolt on the actual car rather than trusting a sketch from memory.
5. **What would disprove it:** If injecting 20 full skill manuals into every prompt never degraded task pass rates or raised token costs, and if open-loop upfront plans never failed when environment state drifted, progressive disclosure and affordance replanning would add pure overhead.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** A chef consulting a short recipe index and opening one page at a time while adjusting seasoning after tasting the actual pot.
- **Where the analogy breaks:** A human chef instinctively ignores an outdated recipe line when the ingredients look wrong, whereas a language model conditioned on loaded skill text can rigidly follow a mismatched skill and displace a stronger default habit.
- **Boundary / counterexample:** Poorly written trigger descriptions cause false-negative misses or near-miss misfires, and self-induced skills can hurt performance (13/87 tasks in SkillsBench) if not regression-tested.
- **Transfer puzzle:** A DevOps team dumps 25 full incident-response runbooks into its on-call agent's system prompt and lets the agent execute a 10-step remediation plan without checking intermediate service states. *Why does resolution quality drop, and what two structural changes fix it?*
  - *Strong answer:* Replaces eager runbook injection with progressive-disclosure `SKILL.md` triggers (keeping 1–3 focused skills active and pruning harmful ones), and converts the open-loop plan into precondition-checked revisable steps.
  - *Common misconception:* Assumes more runbook text in the system prompt always improves reliability.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **Progressive Disclosure (`SKILL.md`)** (Short menu in base prompt, full guide loaded on demand), **Skill Induction (Voyager / Stitch / LILO)** (Extracting reusable parameterized routines from verified past trajectories), **Affordance-Grounded Planning** (Filtering proposed plan subgoals by what the environment can actually execute right now)
- **Source:** `research/deep-surveys/skills-memory-and-grounded-planning.md` (SHA-256: `2cc0148fe6de8f89…`)
- **What proof does not establish:** Poorly written trigger descriptions cause false-negative misses or near-miss misfires, and self-induced skills can hurt performance (13/87 tasks in SkillsBench) if not regression-tested.
