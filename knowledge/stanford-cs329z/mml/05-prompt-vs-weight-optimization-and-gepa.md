# When should you rewrite an assistant's written instructions instead of retraining its brain?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** checklist, practice, notes, score, habit, tradeoff

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** When an assistant keeps making domain mistakes, should you rewrite its checklist or retrain its habits from scratch?

When you only have a small stack of practice runs, rewriting the checklist from written notes about each mistake teaches far more per attempt than nudging habits from a single pass-or-fail score. Keeping several strong checklists that each shine on different cases protects useful tradeoffs instead of erasing old skills. This answer changes once you have thousands of graded practice runs or need a smaller, faster helper whose habits must run without reading a long checklist.

## 5-Rung Why-Ladder (Fundamental Limit: `sample_support`)
1. **What changed:** Reflective prompt evolution (GEPA) samples full execution traces—including reasoning, tool calls, and tool outputs—diagnoses errors in plain language, edits instructions, and combines complementary edits across a Pareto frontier instead of relying only on scalar RL rewards (GRPO) or blind prompt search.
2. **Why it helps:** Reading a full failure trace and writing a verbal diagnosis extracts specific causal credit assignment from a single attempt, whereas a scalar pass-or-fail reward only tells a weight update that the whole sequence succeeded or failed.
3. **Why that matters:** It overcomes scarce sample support: across six tasks in arXiv:2507.19457, reflective prompt evolution beats GRPO by 6% on average (up to 20%) while consuming up to 35x fewer rollouts, and beats MIPROv2 by over 10%.
4. **Simple picture:** A coach watching game film can fix a player's footwork in ten plays by pointing out the exact misstep in words, whereas a trainer who only flashes a red or green light after each game needs hundreds of games to nudge the same habit.
5. **What would disprove it:** If reflective prompt evolution and scalar-reward GRPO are given the exact same small rollout budget (e.g., 50 to 200 trajectories) on multi-step tool tasks and GRPO matches or exceeds GEPA's held-out pass rate without access to verbal feedback, the sample-support explanation is disproved.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** Teaching a skilled chef a new restaurant's plating rules by marking up a laminated kitchen card after five test dishes, rather than sending the chef back to culinary school for a year.
- **Where the analogy breaks:** A human chef naturally internalizes written notes into muscle memory over time, whereas a frozen language model forgets the checklist the moment it is removed from the context window and pays token cost to re-read it on every call.
- **Boundary / counterexample:** Prompt optimization hits a ceiling when the frozen base model cannot execute the required skill even with clear instructions, or when strict latency budgets prohibit long prompts; conversely, weight RL fails when tasks lack reliable verifiers or sufficient rollouts.
- **Transfer puzzle:** A small hospital team has only 40 hand-graded clinical triage cases and wants an existing strong model to stop missing a rare billing-and-referral rule, while a consumer search team has 50,000 verifiable coding tasks and wants to serve a tiny 7B model cheaply at scale. *Which optimization lever should each team choose first, and what breaks if they swap strategies?*
  - *Strong answer:* Assigns reflective prompt evolution (written diagnosis over the 40 cases) to the hospital team because sample support is tiny, and assigns SFT/GRPO/on-policy distillation to the 7B search team because they have 50,000 verifiable tasks and a latency/size constraint; explains that swapping them starves RL on 40 cases and leaves the 7B model paying long-prompt latency without internalizing habits.
  - *Common misconception:* Assumes weight RL is always superior to prompt editing because it modifies model parameters, even when only 40 labeled examples exist.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **GEPA (Genetic-Pareto Prompt Evolution)** (evolving written checklists using verbal failure notes while keeping a frontier of complementary winners), **MIPROv2** (proposing task-grounded instructions and bootstrapped examples, then searching combinations with a surrogate belief model), **GRPO (Group Relative Policy Optimization)** (updating model habits by comparing a group of attempts on the same task using z-scored outcome rewards without a separate value model), **On-Policy Distillation** (giving per-step teacher coaching on the exact mistakes the student makes during its own practice runs), **BetterTogether** (alternating checklist optimization and habit retraining so each stage amplifies the other)
- **Source:** `knowledge/stanford-cs329z/research/deep-surveys/05-prompt-vs-weight-optimization-and-gepa.md` (SHA-256: `0d8d43b81d95b346…`)
- **What proof does not establish:** Does not prove that reflective prompt evolution replaces weight training when a base model lacks core capabilities or when deployment requires a small, low-latency model without long system prompts; also does not prevent reward hacking if the underlying evaluation metric is flawed.
