# Robust Verification: Outcome vs. Process Supervision

> **ID:** `course_lecture:robust-verification-process-supervision` · **Kind:** `course_lecture`  
> **Review Status:** `draft_awaiting_meaning_review` · **Claims Allowed:** `false`  
> **Source:** `raw-material/youtube/transcripts/stanford-cs329a-self-improving-ai-agents/clean/003-p7TdPUcPoik-Stanford CS329A Self-Improving AI Agents Part 3 Robust Verification.txt`  
> **SHA-256:** `1b88edaef3a3c9a38a3602db4f4b77cba1d35aadeebd098ad542dd7cd58cb2d4` · **Inspection Scope:** `selected_sections_read`
> **Arena:** `course` · **Date:** `2025-01` · **Org:** `Stanford CS329A` · **Theme / Subtheme:** `self-improving-agents-and-verification` / `verification-and-process-supervision`

---

## 5-Rung Why-Ladder

1. **What changed:** Instead of training a verifier solely on whether a completed solution matches the final ground-truth answer, process supervision labels each intermediate reasoning step (positive, negative, or neutral) and scores a candidate solution by multiplying its step-level correctness probabilities.
2. **Why it helps:** Checking each intermediate step pinpoints the exact early misstep that derails a multi-step solution and filters out false-positive chains that hallucinate broken math yet stumble onto the right final number.
3. **Why that matters (`incentive_or_proxy_gap`):** It narrows the incentive_or_proxy_gap between a cheap proxy signal (final-answer match) and true valid reasoning, preventing verifiers from rewarding lucky hallucinations and keeping candidate ranking reliable as more samples are drawn.
4. **Simple picture:** Imagine grading a long bridge-design calculation: checking only whether the last number on the page matches the answer key passes a lucky guess with a broken middle formula, whereas checking every line catches the bad step before anyone builds the bridge.
5. **Disproof test:** If a step-scored verifier fails to reject solutions with broken intermediate algebra that still end in the right number—or if its selection rate drops as steeply as an outcome-only verifier when scaling from 400 to 800 candidates on multi-step math—the step-level credit-assignment claim would be falsified.

---

## Layer 1 — Plain-Language Answer (Everyday Words First)

**Everyday words used:** `steps`, `lucky`, `mistake`, `score`, `final`

**Question & purpose:** Why is checking only the final answer not enough when picking the best multi-step solution?

**Plain answer:** A model can make a serious mistake in the middle and still land on a lucky right final number. A checker trained only on the final number cannot tell a sound path from a flawed one. Scoring each step catches early errors and keeps fake winners out.

**Answer-changing condition:** Suppose a problem takes only one step and has no hidden path risk. With abundant labeled final values, checking every step adds cost without changing which answer wins.

---

## Layer 2 — Analogy, Limits, and Transfer Puzzle

**Familiar situation:** Think of a driving instructor deciding whether a student is ready for a license. Looking only at whether the car arrived at the parking lot without a crash misses the fact that the student ran a red light on empty streets; grading each intersection catches the dangerous habit.

**What the analogy does NOT preserve:** A driving instructor observes clear traffic laws in real time, whereas step-by-step math annotation requires costly human labeling (such as 800,000 step labels) and still relies on a learned model whose precision can slip when choosing the max score among hundreds of very similar candidates.

**Transfer puzzle:** A hospital deploys an AI triage assistant that writes a 6-step clinical workup before outputting a diagnosis code. They have 10,000 historical cases with final diagnosis codes, and notice the model sometimes gets the right code for the wrong clinical reasons. How should they redesign their automated checker, and what sampling trick saves doctor labeling time?

**Transfer rubric:**
- **Strong:** Recommends grading each clinical reasoning step (multiplying step scores) rather than only the final code, and prioritizes doctor review on 'convincing wrong' cases where the final diagnosis matched despite flawed intermediate reasoning.
- **Partial:** Suggests having doctors check intermediate steps instead of only the final diagnosis, but misses how to combine step scores or how to target annotation budget on deceptive false positives.
- **Misconception:** Claims generating 1,000 candidate workups and picking the highest outcome-verifier score will eliminate wrong clinical reasoning.

---

## Layer 3 — Precise Terms & Evidence Boundaries

| Technical Term | Anchored Plain Meaning |
| --- | --- |
| `outcome-based reward model (ORM)` | A checker trained only on whether the final answer of a completed solution matches the ground truth. |
| `process-based reward model (PRM)` | A checker trained on step-by-step labels that scores each intermediate reasoning step and multiplies those scores to judge the whole path. |
| `credit assignment` | Pinpointing which specific step in a long chain caused success or failure instead of blaming or crediting the whole solution equally. |
| `convincing wrong answers` | Candidate solutions where the final answer is correct (or looks plausible) even though an intermediate step is wrong—prioritized during PRM800K collection for 2.6x higher data efficiency. |

**Source anchors:**
- Lines 36-168: OpenAI (2021) 'Training Verifiers to Solve Math Word Problems' introduces GSM8K (8,500 grade-school multi-step math problems) and trains a language-model verifier with a scalar head on 100 sampled completions per problem using both binary correctness loss and next-token language modeling loss.
- Lines 458-559: Outcome verifier accuracy rises up to ~400 samples (outlasting majority voting's ~50-sample plateau) but drops after 400 samples (e.g., at 800) as verifier precision degrades among closely competing wrong and right solutions.
- Lines 642-789: OpenAI 'Let's Verify Step by Step' contrasts ORM (single reward for the whole solution) against PRM (per-step human labels, combined as the product of stepwise rewards), directly curbing false positives where hallucinated steps still yield a correct final answer.
- Lines 790-850: PRM800K contains 800k step-level labels (positive, negative, neutral); prioritizing 'convincing wrong' samples made human data collection 2.6x more data-efficient than random selection.

**Evidence boundaries:** Evidence comes from lines 1–250 and 450–850 of the CS329A Part 3 lecture transcript (selected_sections_read). The later papers in Lecture 3 (lines 851–2187) are outside this packet's inspected slice.

**Verification note:** If a 6-step chain has five valid steps (score 0.95 each) and one invalid step (score 0.10), the multiplicative PRM score drops to 0.95^5 * 0.10 = 0.077, cleanly rejecting the flawed chain even when its final number matches.
