# When should you rewrite an assistant's written instructions instead of retraining its brain?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** checklist, practice, notes, score, habit, tradeoff

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** When an assistant keeps making domain mistakes, should you rewrite its checklist or retrain its habits from scratch?

When you only have a small stack of practice runs, rewriting the checklist from written notes about each mistake teaches far more per attempt than nudging habits from a single pass-or-fail score. Keeping several strong checklists that each shine on different cases protects useful tradeoffs instead of erasing old skills. This answer changes once you have thousands of graded practice runs or need a smaller, faster helper whose habits must run without reading a long checklist.

## 5-Rung Why-Ladder (Fundamental Limit: **Narrow Tries**)
1. **What changed:** Reflective prompt evolution (GEPA) reads full run traces, including reasoning, tool calls, and tool outputs. It diagnoses errors in plain language, edits written instructions, and combines complementary edits along a best-tradeoff frontier instead of relying only on pass-or-fail group-average score updates or blind prompt search.
2. **Why it helps:** Reading a full failure trace and writing a verbal diagnosis pinpoints the exact bad step from a single attempt. A single pass-or-fail score only tells a weight update that the entire run succeeded or failed.
3. **Why that matters:** It overcomes narrow tries when labeled runs are scarce. Across six tasks in arXiv:2507.19457, reflective prompt evolution beats group-average score updates by 6% on average (up to 20%) while using up to 35x fewer rollouts, and beats MIPROv2 by over 10%.
4. **Simple picture:** A coach watching game film can fix a player's footwork in ten plays by naming the exact misstep in words. A trainer who only flashes a red or green light after each game needs hundreds of games to nudge the same habit.
5. **What would disprove it:** Give reflective prompt evolution and pass-or-fail group-average score updates the same small rollout budget (50 to 200 trajectories) on multi-step tool tasks. If group-average score updates match or exceed GEPA's held-out pass rate without verbal feedback, this narrow-tries explanation is disproved.

## Layer 2 — Real-World Example, Break Point & Transfer Check
- **Real-world example:** A clinic updates a nurse's triage checklist in plain text after reviewing five missed billing-and-referral cases, rather than sending the staff back through a year-long training program.
- **Where a Simple Mental Model Breaks Down:** A human worker turns written notes into muscle memory over time. A frozen language model forgets the checklist the moment it leaves the prompt and pays token cost to re-read it on every call.
- **Boundary / counterexample:** Prompt editing hits a ceiling when the frozen base model cannot execute the required skill even with clear instructions, or when strict latency budgets block long prompts. Weight updates fail when tasks lack reliable checkers or enough graded rollouts.
- **Transfer puzzle:** A small hospital team has only 40 hand-graded clinical triage cases and wants a strong model to stop missing a rare billing-and-referral rule. A consumer search team has 50,000 verifiable coding tasks and wants to serve a tiny 7B model cheaply at scale. *Which optimization lever should each team choose first, and what breaks if they swap strategies?*
  - *Strong answer:* Assigns reflective prompt evolution over the 40 cases to the hospital team because tries are scarce. Assigns supervised fine-tuning, group-average score updates, or on-policy distillation to the 7B search team because they have 50,000 verifiable tasks and a strict size limit. Swapping them starves weight training on 40 cases and leaves the 7B model paying long-prompt latency without building habits.
  - *Common misconception:* Assumes weight updates always beat prompt editing because they change model parameters, even when only 40 labeled examples exist.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **GEPA (Genetic Best-Tradeoff Prompt Evolution)** (evolving written checklists using verbal failure notes while keeping a frontier of complementary winners). **MIPROv2** (proposing task-grounded instructions and worked examples, then searching combinations with a surrogate model). **Group-Average Score Updates** (updating model habits by comparing a group of attempts on the same task using normalized outcome scores without a separate value model). **On-Policy Distillation** (giving per-step teacher coaching on the exact mistakes the student makes during its own practice runs). **BetterTogether** (alternating checklist optimization and habit retraining so each stage strengthens the other).
- **Source:** `knowledge/stanford-cs329z/research/deep-surveys/05-prompt-vs-weight-optimization-and-gepa.md` (SHA-256: `0d8d43b81d95b346…`)
- **What proof does not establish:** Does not prove that reflective prompt evolution replaces weight training when a base model lacks core skills or when deployment requires a small, fast model without long system prompts. It also does not prevent reward hacking if the grading metric is flawed.
