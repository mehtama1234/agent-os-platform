# Why compare group-baseline GRPO against REINFORCE and correct stale async rollouts with importance weights?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** group, average, queue, stale, weight

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** How do you train an agent from sparse pass-or-fail outcomes without wasting GPU idle time or letting old practice runs wreck the update?

Score each attempt against the average of a small group trying the same puzzle, so easy puzzles stop drowning out hard ones. Run workers in parallel through a bounded queue so GPUs stop waiting, then drop runs that are too stale. Re-weight surviving older runs by how likely the current policy would take those exact steps.

**Answer-changing condition:** If rollouts finish faster than a single weight update and every task has dense per-step rewards, synchronous single-rollout training avoids staleness complexity.

## 5-Rung Why-Ladder (Fundamental Limit: `sample_support`)
1. **What changed:** Assignment 3 builds ScottyRL on the Tinker API (Qwen3.5-4B LoRA rank 32) with token-space sequence stitching, completion-only loss masking, group-baseline Dr.GRPO (G=2 and G=8 vs. G=1 REINFORCE), a bounded-queue producer-consumer AsyncGRPOTrainer with max_staleness filtering, and a stale4_iw (clipped PPO) vs. stale4_noiw (uncorrected cross-entropy) ablation across Number Search and TextCraft-Synth.
2. **Why it helps:** Subtracting the group mean reward removes task-difficulty noise from advantage estimates and skips degenerate all-pass or all-fail groups, completion-only masking stops the model from fitting environment text, producer-consumer queuing overlaps sampling with updates to cut learner wait time, and clipped importance ratios re-scale off-policy stale tokens before they push weights off-distribution.
3. **Why that matters:** It directly targets sample_support—extracting usable, low-variance gradient signal from sparse binary-reward episodes while keeping off-policy stale samples inside the support of the updated policy.
4. **Simple picture:** A basketball coach films eight free-throw tries per player to judge form against each player's own average, and lets assistants keep filming during film review while discarding week-old clips and down-weighting slightly outdated ones.
5. **What would disprove it:** If G=1 REINFORCE reached the same validation success rate in the same steps as G=8 GRPO, or if stale4_noiw matched stale4_iw without gradient spikes or collapse at max_staleness=4, group baselines and importance-weight clipping would be unnecessary.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** A grading curve compares each student's exam score against the class average on the same hard test rather than judging raw points alone.
- **Where the analogy breaks:** A classroom curve only ranks fixed exams, whereas RL rollouts change the policy itself—making older queued trajectories off-policy so their probability ratios drift away from 1.0.
- **Boundary / counterexample:** A mean importance weight near 1.0 can mask a heavy tail in importance_weight_max and importance_weight_std, and cheap non-CoT Number Search settings do not transfer blindly to 512-token CoT TextCraft-Synth without watching entropy and degenerate-group rates.
- **Transfer puzzle:** An RL team switches its coding-agent trainer from synchronous to asynchronous rollouts with 16 workers and max_staleness=4, keeps plain advantage-weighted cross-entropy, and sees grad_norm explode after step 20. *Why did the async switch destabilize updates, and which two safeguards plus three diagnostic curves should they add?*
  - *Strong answer:* Explains that queued trajectories come from older policy versions (off-policy drift) and uncorrected cross-entropy applies large updates to low-probability stale tokens; adds clipped PPO importance ratios plus strict learner-side max_staleness dropping, and monitors importance_weight_max/std, grad_norm, and entropy_proxy.
  - *Partial answer:* Identifies stale data as the cause and lowers learning rate or staleness, without introducing importance-ratio clipping or tail diagnostics.
  - *Common misconception:* Assumes asynchronous rollouts are mathematically identical to synchronous batches as long as the mean importance weight stays near 1.0.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **Dr.GRPO Group Advantage** (Subtracting the group average reward without std-dev division or KL penalty), **Sequence Extension Stitching** (Packing multi-turn episodes into one token sequence with completion-only masks), **Async Staleness & Clipped Importance Ratio** (Dropping overly stale queued runs and re-weighting surviving ones by policy probability ratio), **Tinker API Decoupling** (Separating the RL loop from distributed GPU execution via forward_backward, optim_step, and sample)
- **Source:** `knowledge/cmu-11768/assignments/assignment-3-scottyrl.md` (SHA-256: `4cd525a37999d5e6…`)
- **What proof does not establish:** Comparing p2a (REINFORCE, G=1, importance_sampling) against p41/p2b (GRPO, G=2/8, ppo) alters both advantage rule and loss function, so it is not a pure group-size ablation; Number Search results with CoT disabled do not automatically predict TextCraft-Synth CoT dynamics.
