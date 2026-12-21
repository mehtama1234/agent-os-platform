# Why mask computer replies during log imitation and center binary scores in group training?

> **Status:** Draft awaiting human meaning review · Claims not yet approved · **Everyday words:** choice, reply, score, group, flat

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why does grading a helper on computer replies teach fake outputs, and why does a plain 0-or-1 score fail to punish bad moves?

In saved logs, the helper controls only its own choice, never the computer reply, so grading replies trains it to fake outputs. With a plain 0-or-1 score, failed runs multiply updates by zero and leave bad habits flat. Comparing a small group of tries against the group average pushes winners up and losers down.

**Answer-changing condition:** If a task has no external tool replies and provides a signed positive-or-negative score on every single step, action masking and group centering are unnecessary.

## 5-Rung Why-Ladder (Fundamental Limit: **Bad Grader Score**)
1. **What changed:** Agent post-training masks out environment reply tokens during supervised log imitation. It also replaces raw 0-or-1 pass-or-fail updates with group-average centered advantages across multiple tries per task.
2. **Why it helps:** Action-only masking focuses every weight update on controllable decisions instead of noisy tool output. Subtracting the group average turns failed tries on solvable tasks into negative updates without a separate value-estimator model.
3. **Why that matters:** It tightens the **Bad Grader Score** limit of sparse binary rewards. Uncentered 0-or-1 scores cannot penalize bad moves and over-weight easy tasks, while group centering extracts directional signal from both wins and losses.
4. **Simple picture:** A chess student studies only the grandmaster's moves instead of memorizing the opponent's replies. The student then compares eight timed runs on the same hill against that hill's average.
5. **What would disprove it:** Suppose unmasked log imitation never produced fake tool outputs. And suppose raw 0-or-1 updates matched group-centered training speed on Number Search and TextCraft-Synth. Then action masking and group baselines would be unnecessary.

## Layer 2 — Real-World Example, Break Point & Transfer Check
- **Real-world example:** An actor memorizes only their own lines, never their partner's. They then grade each rehearsal take against the average take of that same scene.
- **Where a Simple Mental Model Breaks Down:** A director can still coach an actor when every take fails. Group-average trial-and-error training produces zero update whenever all `G` tries on a hard task score `0`.
- **Boundary / counterexample:** When a task is too hard (`0/G` solve) or too easy (`G/G` solve), group spread is zero and updates vanish. End-of-run scores also assign uniform credit across all turns.
- **Transfer puzzle:** A team fine-tunes a terminal agent on 5,000 logs without masking command output. They then run group-average training (`G=8`) on a benchmark where the base model solves 0% of tasks. *What two failure modes will occur, and how should they fix the recipe?*
  - *Strong answer:* Unmasked imitation causes fabricated command output, and all-zero groups cause zero-update stalling. Apply strict action-only masking plus an easier curriculum or warm-start to create score spread inside each group.
  - *Common misconception:* Assumes raising the learning rate or training longer will break out of all-zero batches.

## Layer 3 — Plain Technical Map & Provenance
- **Core mechanisms:**
  - **Action-Only Update Masking:** Grade only the helper's own choices during log imitation while masking computer replies.
  - **Group-Average Trial-and-Error Training:** Compare a small group of tries on the same puzzle against their group average without a separate critic model.
- **Source:** `research/deep-surveys/trajectory-sft-and-group-rl.md` (SHA-256: `305cfdef09d9c9d9…`)
- **What proof does not establish:** When a task is too hard (`0/G` solve) or too easy (`G/G` solve), group spread is zero and updates vanish. End-of-run scores also assign uniform credit across all turns.
