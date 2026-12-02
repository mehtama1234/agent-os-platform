# When does extra sampling hit a ceiling, and why does fast generation slow human teams down?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** tries, picker, ceiling, cheap, check

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why does trying sixty-four times still hit a wall, and why can faster AI output actually slow down the human team reviewing it?

More tries almost guarantee one right answer, yet a noisy picker gets fooled by neat wrong tries and hits a hard ceiling. Meanwhile, generating huge drafts is now cheap while human checking stays scarce. Asking one quick question early, sharing summaries across tries, and attaching clear proof keeps feedback fast.

## 5-Rung Why-Ladder (Fundamental Limit: `feedback_or_delay`)
1. **What changed:** Test-time and interaction designs moved from flat best-of-N and silent autonomous code dumps to trajectory distillation (PDR/RTV), reversible tree search, deterministic workflows for fixed paths, and plan-first clarification with attached verification evidence.
2. **Why it helps:** Distilling candidate summaries merges partial wins instead of relying on a noisy picker, reversible branching avoids replaying prefixes, and upfront clarification prevents twenty-turn wasted runs that clog human review queues.
3. **Why that matters:** It resolves the feedback_or_delay bottleneck of generation-verification asymmetry: when generation is cheap, verification precision and human review bandwidth—not raw sample count—determine real throughput.
4. **Simple picture:** Hiring sixty-four lockpickers fails if a careless guard picks broken locks, and a junior architect who confirms a five-line sketch before drafting a hundred blueprints saves weeks of review.
5. **What would disprove it:** If scaling best-of-N from 16 to 256 overcame a 15% verifier false-positive rate, and if dumping 50 unclarified 800-line PRs daily sped up human merge velocity, verifier calibration and upfront clarification would add pure friction.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** Using git branches to test two small refactors and attaching a green test log to a concise pull request instead of emailing a 2,000-line unverified patch.
- **Where the analogy breaks:** Git branches are exact and free to undo, whereas live web apps, emails, and production APIs carry irreversible side effects that prohibit naive tree search without a simulator.
- **Boundary / counterexample:** When an exact automated verifier covers 100% of correctness with zero human reading, silent autonomous scaling beats pausing for human clarification.
- **Transfer puzzle:** A team scales best-of-64 sampling with an LLM judge (20% false-positive rate) and lets background agents open 40 large PRs per day without upfront plan approval. Merge velocity drops and bugs slip through. *What two bottlenecks collided here, and what three concrete workflow changes fix them?*
  - *Strong answer:* Diagnoses both the verifier false-positive ceiling (replaces naive best-of-64 with executable checks / PDR-RTV) and generation-verification review overload (adds upfront plan clarification, scoped diffs, and attached test/evidence bundles).
  - *Common misconception:* Assumes scaling to best-of-256 and opening more PRs will raise engineering velocity.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **Pass@k Verifier Ceiling & PDR/RTV** (Selection cap from noisy pickers, eased by distilling summaries across tries), **Reversible Tree Search** (Branching from saved midpoints only when actions can be undone or simulated), **Generation-Verification Asymmetry** (Cheap fast generation colliding with scarce human checking bandwidth)
- **Source:** `research/deep-surveys/trajectory-search-frameworks-and-trust.md` (SHA-256: `816c96775ce0f452…`)
- **What proof does not establish:** When an exact automated verifier covers 100% of correctness with zero human reading, silent autonomous scaling beats pausing for human clarification.
