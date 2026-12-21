# Why do twenty guides clutter an agent while a short menu and revisable plan help?

> **Status:** Draft awaiting human meaning review · Claims not yet approved · **Everyday words:** menu, guide, clutter, plan, check

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why does stuffing twenty how-to guides into an agent's view hurt it, while a short menu and a flexible plan work?

Loading twenty full guides at once creates clutter that crowds out focus and overrides good habits. Keep only a short menu visible and open one matching guide when needed. Pair that guide with a flexible plan you check against the real world at every step.

**Answer-changing condition:** If an agent only ever handles one narrow task with a single short playbook, keeping that one guide loaded at all times adds no clutter.

## 5-Rung Why-Ladder (Fundamental Limit: **Narrow Tries**)
1. **What changed:** Agents expose only short header descriptions of each skill up front (loading full workflows only on demand), extract reusable skills from verified past runs, and treat task plans as revisable proposals checked against what the environment can actually do right now.
2. **Why it helps:** Hiding unused skill guides keeps the active prompt focused on relevant instructions, while checking each planned step against real environment capabilities prevents impossible actions.
3. **Why that matters:** It directly addresses **Narrow Tries**—prompt space and verified examples are finite: Lecture 4 shows focused skills lift pass rate from 33.9% to 50.5% yet lower pass rate on 13/87 tasks when mismatched or overloaded, and on-demand loading cuts 20-skill prompt bloat by 89.6%.
4. **Simple picture:** A mechanic keeps a clean wall index of repair manuals and pulls down only the brake manual for a brake job, checking each bolt on the actual car rather than trusting a sketch from memory.
5. **What would disprove it:** If injecting 20 full skill manuals into every prompt never lowered task pass rates or raised token costs, and if fixed upfront plans never failed when environment state drifted, on-demand loading and live step-checking would add pure overhead.

## Layer 2 — Real-World Example, Break Point & Transfer Check
- **Real-world example:** A chef consults a short recipe index and opens one page at a time while adjusting seasoning after tasting the actual pot.
- **Where a Simple Mental Model Breaks Down:** A human chef instinctively ignores an outdated recipe line when the ingredients look wrong, whereas a language model conditioned on loaded guide text can rigidly follow a mismatched guide and override a stronger default habit.
- **Boundary / counterexample:** Poorly written trigger descriptions cause missed loads or wrong-guide misfires, and self-extracted skills can lower task pass rates (13/87 tasks in SkillsBench) if not regression-tested.
- **Transfer puzzle:** A cloud-operations team dumps 25 full incident-response runbooks into its on-call agent's system prompt and lets the agent execute a 10-step fix plan without checking intermediate service states. *Why does resolution quality drop, and what two structural changes fix it?*
  - *Strong answer:* Replaces upfront runbook dumping with on-demand `SKILL.md` triggers (keeping 1–3 focused skills active and pruning harmful ones), and converts the fixed plan into precondition-checked revisable steps.
  - *Common misconception:* Assumes more runbook text in the system prompt always improves reliability.

## Layer 3 — Plain Technical Map & Provenance
- **Core mechanisms:** **On-Demand Skill Loading (`SKILL.md`)** (Keeping a short menu in the base prompt and opening the full guide only when triggered), **Verified Skill Extraction (Voyager / Stitch / LILO)** (Saving reusable parameterized routines distilled from verified past runs), **Capability-Grounded Planning** (Filtering proposed plan steps by what the environment can actually execute right now)
- **Source:** `research/deep-surveys/skills-memory-and-grounded-planning.md` (SHA-256: `2cc0148fe6de8f89…`)
- **What proof does not establish:** Poorly written trigger descriptions cause missed loads or wrong-guide misfires, and self-extracted skills can lower task pass rates (13/87 tasks in SkillsBench) if not regression-tested.
