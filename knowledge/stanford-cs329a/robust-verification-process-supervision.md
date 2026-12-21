# Robust Verification: Outcome vs. Process Supervision

> **ID:** `course_lecture:robust-verification-process-supervision` · **Kind:** `course_lecture`  
> **Review Status:** `draft_awaiting_meaning_review` · **Claims Allowed:** `false`  
> **Source:** `raw-material/youtube/transcripts/stanford-cs329a-self-improving-ai-agents/clean/003-p7TdPUcPoik-Stanford CS329A Self-Improving AI Agents Part 3 Robust Verification.txt`  
> **SHA-256:** `1b88edaef3a3c9a38a3602db4f4b77cba1d35aadeebd098ad542dd7cd58cb2d4` · **Inspection Scope:** `selected_sections_read`
> **Arena:** `course` · **Date:** `2025-01` · **Org:** `Stanford CS329A` · **Theme / Subtheme:** `self-improving-agents-and-verification` / `verification-and-process-supervision`

---

## 5-Rung Why-Ladder

1. **What changed:** Outcome verifiers train only on whether a finished solution matches the final ground-truth answer. Process supervision labels each intermediate reasoning step (positive, negative, or neutral) and scores a candidate by multiplying its step-level correctness probabilities.
2. **Why it helps:** Checking each intermediate step pinpoints the exact early misstep that derails a multi-step solution. It also filters out false-positive chains that invent broken math yet stumble onto the right final number.
3. **Why that matters (Bad Grader Score):** This narrows the **Bad Grader Score** gap between a cheap final-answer match and valid reasoning. It stops verifiers from rewarding lucky errors and keeps candidate ranking steady as sample counts grow.
4. **Simple picture:** A 6-step math candidate gets scored line by line. Five solid steps earn 0.95 each, while one broken middle step earns 0.10, dropping the multiplied chain score to 0.077 even though the final number matches the key.
5. **Disproof test:** Test a step-scored verifier on multi-step math solutions with broken middle algebra that still end in the right number. If it fails to reject them—or if its selection rate drops as steeply as an outcome-only verifier when scaling from 400 to 800 candidates—the step-level credit claim is falsified.

---

## Layer 1 — Plain-Language Answer (Everyday Words First)

**Everyday words used:** `steps`, `lucky`, `mistake`, `score`, `final`

**Question & purpose:** Why is checking only the final answer not enough when picking the best multi-step solution?

**Plain answer:** A model can make a serious mistake in the middle and still land on a lucky right final number. A checker trained only on the final number cannot tell a sound path from a flawed one. Scoring each step catches early errors and keeps fake winners out.

**Answer-changing condition:** Suppose a problem takes only one step and has no hidden path risk. With abundant labeled final values, checking every step adds cost without changing which answer wins.

---

## Layer 2 — Real-World Example, Break Point & Transfer

**Real-world example:** A compiler and unit-test suite check each function and intermediate assertion in a build pipeline rather than inspecting only whether the final binary exits with code zero. Process supervision applies that same intermediate verification to multi-step reasoning chains.

**Where a Simple Mental Model Breaks Down:** Code assertions are deterministic and cheap to run. Step-by-step math annotation requires costly human labeling (such as 800,000 step labels) and still relies on a learned model whose precision can slip when choosing the top score among hundreds of close candidates.

**Transfer puzzle:** A hospital deploys an AI triage assistant that writes a 6-step clinical workup before outputting a diagnosis code. They have 10,000 historical cases with final diagnosis codes and notice the model sometimes gets the right code for the wrong clinical reasons. How should they redesign their automated checker, and what sampling trick saves doctor labeling time?

**Transfer rubric:**
- **Strong:** Recommends grading each clinical reasoning step and multiplying step scores instead of checking only the final code. Prioritizes doctor review on "convincing wrong" cases where the final diagnosis matched despite flawed intermediate reasoning.
- **Partial:** Suggests having doctors check intermediate steps instead of only the final diagnosis. Misses how to combine step scores or how to focus annotation budget on deceptive false positives.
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
- Lines 36-168: OpenAI (2021) "Training Verifiers to Solve Math Word Problems" introduces GSM8K (8,500 grade-school multi-step math problems). It trains a language-model verifier with a scalar head on 100 sampled completions per problem using binary correctness loss and next-token language modeling loss.
- Lines 458-559: Outcome verifier accuracy rises up to ~400 samples, outlasting majority voting's ~50-sample plateau. It then drops after 400 samples (for example, at 800) as verifier precision degrades among closely competing wrong and right solutions.
- Lines 642-789: OpenAI "Let's Verify Step by Step" contrasts ORM (single reward for the whole solution) against PRM (per-step human labels combined as the product of stepwise rewards). That product directly curbs false positives where flawed steps still yield a correct final answer.
- Lines 790-850: PRM800K contains 800k step-level labels (positive, negative, neutral). Prioritizing "convincing wrong" samples made human data collection 2.6x more data-efficient than random selection.

**Evidence boundaries:** Evidence comes from lines 1–250 and 450–850 of the CS329A Part 3 lecture transcript (`selected_sections_read`). The later papers in Lecture 3 (lines 851–2187) are outside this packet's inspected slice.

**Verification note:** Take a 6-step chain with five valid steps (score 0.95 each) and one invalid step (score 0.10). Its multiplicative PRM score drops to 0.95^5 * 0.10 = 0.077, rejecting the flawed chain even when its final number matches.
