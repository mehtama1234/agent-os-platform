# Why compare group-average training against plain pass-or-fail updates and re-weight stale parallel runs?

> **Status:** Draft awaiting human meaning review · Claims not yet approved · **Everyday words:** group, average, queue, stale, weight

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** How do you train an agent from sparse pass-or-fail outcomes without wasting chip idle time or letting old practice runs wreck the update?

Score each attempt against the average of a small group trying the same puzzle, so easy puzzles stop drowning out hard ones. Run workers in parallel through a bounded queue so training chips stop waiting, then drop runs that are too stale. Re-weight surviving older runs by how likely the current model would take those exact steps.

**Answer-changing condition:** If practice runs finish faster than a single weight update and every task gives a clear score after every step, one-at-a-time synchronous training avoids staleness complexity.

## 5-Rung Why-Ladder (Fundamental Limit: **Narrow Tries**)
1. **What changed:** Assignment 3 builds ScottyRL on the Tinker training interface using Qwen3.5-4B with rank-32 trainable adapter weights. It adds token-level sequence stitching, completion-only update masking, and group-average training (`G=2` and `G=8` versus single-try `G=1`). It also builds a bounded-queue parallel trainer that drops stale runs past an age limit and tests clipped probability-ratio re-weighting against uncorrected cross-entropy on Number Search and TextCraft-Synth.
2. **Why it helps:** Subtracting the group average removes task-difficulty noise and skips useless all-pass or all-fail groups. Masking out environment text stops the model from memorizing tool replies. Parallel queuing overlaps practice runs with weight updates to cut idle time. Clipped probability ratios then scale down stale tokens before they push weights off course.
3. **Why that matters:** It directly targets **Narrow Tries**. It extracts clean learning signal from sparse pass-or-fail episodes while keeping stale runs within a safe range of the updated model.
4. **Simple picture:** A coach films eight free-throw tries per player to judge each shot against that player's average. Assistants keep filming during review, discard week-old clips, and give slightly older clips less weight.
5. **What would disprove it:** Suppose single-try `G=1` updates matched `G=8` group-average training in validation success rate and speed. Or suppose uncorrected stale runs matched clipped re-weighting at age limit 4 without update spikes or collapse. Then group averages and ratio clipping would be unnecessary.

## Layer 2 — Real-World Example, Break Point & Transfer Check
- **Real-world example:** A grading curve compares each student's exam score against the class average on the same hard test rather than raw points alone.
- **Where a Simple Mental Model Breaks Down:** A classroom curve only ranks fixed exams. Trial-and-error training changes the model itself, so queued runs come from an older version whose step probabilities drift away from `1.0`.
- **Boundary / counterexample:** An average probability weight near `1.0` can hide a heavy tail in the largest single weight and weight spread. Cheap Number Search runs without step-by-step reasoning also do not transfer blindly to 512-token reasoning runs on TextCraft-Synth.
- **Transfer puzzle:** A team switches its coding-agent trainer to 16 parallel workers with an age limit of 4. They keep plain advantage-weighted cross-entropy, and weight update sizes explode after step 20. *Why did the parallel switch break training, and which two safeguards plus three diagnostic curves fix it?*
  - *Strong answer:* Queued runs come from older model versions, so uncorrected cross-entropy applies huge updates to low-probability stale tokens. Add clipped probability-ratio re-weighting and learner-side dropping of stale runs. Monitor max weight and weight spread, update size, and choice spread.
  - *Partial answer:* Identifies stale data as the cause and lowers learning rate or age limit. However, it omits probability-ratio clipping and tail diagnostics.
  - *Common misconception:* Assumes parallel background runs match synchronous batches as long as the average probability weight stays near `1.0`.

## Layer 3 — Plain Technical Map & Provenance
- **Core mechanisms:**
  - **Group-Average Advantage:** Subtract the group average reward on the same puzzle so winners get positive updates and losers get negative updates.
  - **Sequence Stitching:** Pack multi-turn episodes into one continuous token sequence while masking out environment replies.
  - **Age Limit & Clipped Probability Ratio:** Drop overly stale queued runs and scale surviving ones by how likely the new model is to pick those steps.
  - **Tinker Interface Decoupling:** Separate the training loop from distributed chip execution via separate gradient, weight-update, and sampling calls.
- **Source:** `knowledge/cmu-11768/assignments/assignment-3-scottyrl.md` (SHA-256: `4cd525a37999d5e6…`)
- **What proof does not establish:** Comparing the single-try `G=1` baseline against `G=2` and `G=8` changes both the advantage rule and the update formula, so it is not a pure group-size test. Number Search runs without written reasoning also do not predict TextCraft-Synth reasoning dynamics.
