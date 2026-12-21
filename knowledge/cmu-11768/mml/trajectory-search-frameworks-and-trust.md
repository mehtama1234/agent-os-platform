# When does extra sampling hit a ceiling, and why does fast generation slow human teams down?

> **Status:** Draft awaiting human meaning review · Claims not yet approved · **Everyday words:** tries, picker, ceiling, cheap, check

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why does trying sixty-four times still hit a wall, and why can faster AI output actually slow down the human team reviewing it?

More tries almost guarantee one right answer, yet a noisy picker gets fooled by neat wrong tries and hits a hard ceiling. Meanwhile, generating huge drafts is now cheap while human checking stays scarce. Asking one quick question early, sharing summaries across tries, and attaching clear proof keeps feedback fast.

**Answer-changing condition:** When an exact automated test suite verifies 100% of correctness with zero human reading, silent multi-try scaling beats pausing for human clarification.

## 5-Rung Why-Ladder (Fundamental Limit: **Late Signal**)
1. **What changed:** Test-time search and human-agent workflows moved from flat best-of-N picking and silent code dumps to merging distilled summaries across tries, reversible tree search from saved midpoints, fixed deterministic workflows for known paths, and plan-first clarification with attached verification evidence.
2. **Why it helps:** Distilling candidate summaries combines partial wins instead of betting everything on a noisy picker. Reversible branching avoids replaying earlier steps from scratch. Upfront clarification prevents twenty-turn wasted runs that clog human review queues.
3. **Why that matters:** It resolves the **Late Signal** bottleneck when writing is cheap and checking is slow: verification precision and human review bandwidth—not raw sample count—determine real throughput.
4. **Simple picture:** Hiring sixty-four lockpickers fails if a careless guard picks broken locks, and a junior architect who confirms a five-line sketch before drafting a hundred blueprints saves weeks of review.
5. **What would disprove it:** If scaling best-of-N from 16 to 256 overcame a 15% verifier false-positive rate, and if dumping 50 unclarified 800-line pull requests daily sped up human merge velocity, verifier calibration and upfront clarification would add pure friction.

## Layer 2 — Real-World Example, Break Point & Transfer Check
- **Real-world example:** A developer uses git branches to test two small refactors and attaches a passing test log to a concise pull request instead of emailing a 2,000-line unverified patch.
- **Where a Simple Mental Model Breaks Down:** Git branches are exact and free to undo, whereas live web apps, emails, and production services carry irreversible side effects that prohibit naive tree search without a simulator.
- **Boundary / counterexample:** When an exact automated verifier covers 100% of correctness with zero human reading, silent autonomous scaling beats pausing for human clarification.
- **Transfer puzzle:** A team scales best-of-64 sampling with a language-model judge (20% false-positive rate) and lets background agents open 40 large pull requests per day without upfront plan approval. Merge velocity drops and bugs slip through. *What two bottlenecks collided here, and what three concrete workflow changes fix them?*
  - *Strong answer:* Diagnoses both the noisy-picker ceiling (replaces naive best-of-64 with executable checks or cross-try summary merging) and human review overload (adds upfront plan clarification, scoped diffs, and attached test and evidence bundles).
  - *Common misconception:* Assumes scaling to best-of-256 and opening more pull requests will raise engineering velocity.

## Layer 3 — Plain Technical Map & Provenance
- **Core mechanisms:** **Multi-Try Picker Ceiling & Cross-Try Summary Merging** (The selection cap caused by noisy judges, eased by distilling and combining summaries across candidate runs), **Reversible Tree Search** (Branching from saved midpoints only when actions can be undone or simulated), **Generation-Verification Gap** (Cheap, fast generation colliding with scarce human checking bandwidth)
- **Source:** `research/deep-surveys/trajectory-search-frameworks-and-trust.md` (SHA-256: `816c96775ce0f452…`)
- **What proof does not establish:** When an exact automated verifier covers 100% of correctness with zero human reading, silent autonomous scaling beats pausing for human clarification.
