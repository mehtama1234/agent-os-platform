# Test-Time Compute: Trading Answer-Time Work for Accuracy

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:test_time_compute`
- **Kind:** `course_concept`
- **Source:** `analysis/deep/test_time_compute.json`
- **SHA-256:** `843d6638b6d48983175a51dd411ef86885ed6f39540c72b0bf6d75bb9831acce`
- **Inspection scope:** `complete_source_read`

## Deep Why Chain: From Symptom to Root Limit

1. **What changed:** Instead of taking a single fast pass from a frozen model, test-time compute spends extra inference budget at answer time. The model either writes longer step-by-step reasoning chains or generates multiple independent candidate answers and aggregates them with majority voting or a verifier.
2. **Why it helps:** A single greedy pass commits to one noisy path early. Extra answer-time steps let the model run intermediate checks, and multiple independent rolls explore different paths so a vote or verifier can pick a reachable right answer without changing weights.
3. **Why that matters (Narrow Tries limit):** This widens **Narrow Tries** by drawing more candidate paths from a frozen model at answer time. In the source Qwen3-0.6B GSM8K runs, thinking first (avg 1449 vs 226 tokens) lifted accuracy from 14/30 (47%) to 18/30 (60%). Majority voting over 8 samples lifted 6/14 (43%) to 8/14 (57%), until curves flatten at what the frozen model can generate.
4. **Simple picture:** On a hard GSM8K problem, Qwen3-0.6B runs 8 independent sampled attempts at temperature 0.9 instead of 1 greedy pass. Five of the 8 runs land on the same final number, and majority voting selects that consensus answer without retraining the model.
5. **Disproof test:** Spend 8x more sampled attempts or 6x more reasoning tokens on a frozen model. If gains vanish on problems where the model occasionally generates a right path—or if extra sampling rescues problems where the model has zero chance of generating a right path—this explanation is disproved.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `budget`, `tries`, `steps`, `vote`, `ceiling`
- **Question & purpose:** Can a fixed model get more questions right without any retraining just by working harder on each question?
- **Plain answer:** Yes, a fixed model can spend a larger answer-time budget to raise its score. Writing out extra steps gives it room to check its work. Taking many tries lets a vote pick the answer that repeats, until both hit the model's ceiling on what it knows.
- **Answer-changing condition:** If the model is systematically wrong on every try, or if the checker rewards the wrong signal, more tries only spend extra cost to confirm the same mistake.

## MML Layer 2 — Real-World Example, Break Point & Transfer

- **Real-world example:** A chess engine with fixed evaluation weights searches deeper move trees when given extra clock time per turn. Test-time compute gives a frozen language model that same extra search budget at answer time.
- **Where a Simple Mental Model Breaks Down:** A chess engine uses exact board rules to prune illegal moves and stop when a mate is forced. Naive repeated sampling in a language model keeps burning compute on identical mistakes and depends on a vote or verifier that can itself be wrong.
- **Unfamiliar transfer puzzle:** A frozen automated code-repair tool fixes only 40% of bugs on its first single attempt. Management cannot retrain the model this quarter, but has spare server capacity and a unit-test suite. How can they raise the fix rate using the same frozen tool, and when will adding more server capacity stop paying off?
- **Same mechanism:** Both cases are governed by **Narrow Tries**. Generating multiple diverse patch candidates or longer diagnostic chains explores reachable solutions in the frozen model's distribution so unit tests can select a working fix. Extra compute flattens out on bugs whose fix the model never generates.

### Transfer Rubric

- **Strong:** Proposes sampling multiple diverse patch candidates or longer reasoning chains and using the unit-test suite to pick a passing fix. Notes diminishing returns and the hard ceiling when the model lacks the knowledge to generate any valid patch.
- **Partial:** Suggests running the tool multiple times and testing the outputs. Misses the role of sampling diversity or longer reasoning, or fails to name the ceiling where extra compute stops helping.
- **Misconception:** Believes that running enough attempts will eventually fix every bug even if the frozen tool never produces a valid repair.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **Test-Time Compute (Inference-Time Scaling)** | Spending extra tokens or multiple sampled attempts while answering a question, instead of retraining the model's weights. |
| **Pass@k vs. Selector Accuracy** | Pass@k asks whether at least one of k tries is right; selector accuracy asks whether your vote or verifier actually picks a right try to submit. |
| **Majority Voting (Self-Consistency)** | Running the same question multiple times with randomness turned on and picking the final answer that appears most often across the tries. |

### Evidence Boundaries

- **Boundaries:** The source reports two small GSM8K experiments on Qwen3-0.6B (30 problems for chain-of-thought; 14 problems for 8-sample voting) from the companion reasoning-from-scratch lab (Sessions 2 and 3). It cautions that benchmark gains in larger systems cannot be credited to test-time compute alone without ablations separating training, search, verifier design, and budget.
- **Verification script:** `none`
- **Source spans:**
  - sections[2] (run) & recipe: Qwen3-0.6B on GSM8K: direct answer 14/30 (47%, avg 226 tokens) vs thinking-first chain-of-thought 18/30 (60%, avg 1449 tokens).
  - sections[2] (run) & recipe: Qwen3-0.6B on GSM8K: single greedy answer 6/14 (43%) vs majority vote across 8 samples at temperature 0.9 giving 8/14 (57%).
  - sections[4] (weakness): If a model is systematically wrong on every try, voting makes the wrong answer more certain while multiplying GPU cost.
  - sections[5] (surprise): Pass@k measures whether at least one of k attempts is correct, which differs from the accuracy of the selector choosing the submitted answer.
