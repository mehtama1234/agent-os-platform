# stanford-cs329z — Why can two assistants have the exact same average score yet behave completely differently in real life?

# Deep Survey 07: Four-Tuple Agent Evaluations, `pass@k` vs. `pass^k`, and Calibrated Judges (AutoMetrics)

- **Course:** Stanford CS329Z: Engineering AI Agents (Diyi Yang, Michael Ryan, John Yang; Guest Lecture by Alex Shaw & Ryan Marten)
- **Primary Slide Digests:**
  - `knowledge/stanford-cs329z/slides-digests/lecture10.md` (*Evaluating Agents: Terminal-Bench and Harbor*, `digest_sha256`: `4fb029833993f8f8d86fc1df6c095b07217ce979f1388dc45d57b03d6e17cafb`; PDF `pdf_sha256`: `500eacde6b67f9120073db8e78f5834e9799914dd122c6c1a2070c0be14e8d14`, 64 pages)
  - `knowledge/stanford-cs329z/slides-digests/lecture13.md` (*Evaluation Fundamentals & Benchmark Design*, `digest_sha256`: `14ef7619874f6905a81a46534dd0e933716a289891a779dc7a490f00f913dbcd`; PDF `pdf_sha256`: `d5c3b6da37e0651c2467d886fae68435d9f59b285e07ac6ae868c43f969fe114`, 71 pages)
  - `knowledge/stanford-cs329z/slides-digests/lecture15.md` (*LLM-as-Judge & Evaluation Infrastructure*, `digest_sha256`: `afe349d75409602e08d30e5b95e09ffc7d4b4a1c37bbd457cc27edc4376c8de5`; PDF `pdf_sha256`: `545ac41688dbea919ca471c93ba3dbf89ee71f85fcfd19d0a4ad65fc073f950e`, 88 pages)
- **Pinned Reference Harnesses (`reference-code/manifest.json`):**
  - `knowledge/stanford-cs329z/reference-code/assignment1-harness/README.md` (`sha256`: `73ca22a1806e1e96dc1d587f83ed69e5b8584cc6d9856cfe5eb4a3721290626a`) & `cs329z_hw1/simulation/README.md` (`sha256`: `00824d4be5c2aa3185b1e88dc09dd9285962606c7d0da2f12061c112ce51d219`)
  - `knowledge/stanford-cs329z/reference-code/assignment2-harness/README.md` & `check_submission.py` (Harbor tasks: `humaneval-0`, `django__django-11099`, `model-extraction-relu-logits`, `MODEL_ATTEMPTS = 5`)
- **Pinned Primary Papers (`papers/manifest.json`):**
  - `arXiv:2407.01502` — Kapoor et al. (2024), *AI Agents That Matter* (`abstract_sha256`: `7c67699cfc21fc5ce4bafdaa57dd5b1191b89095bd86a4dbfcc066fef6833e26`)
  - `arXiv:2507.02825` — Zhu et al. (2025), *Establishing Best Practices for Building Rigorous Agentic Benchmarks* (ABC, `abstract_sha256`: `2a55c6ccded8854701c0f07a235cd6b5021d99f33df64faf457329f3f317f8ea`)
  - `arXiv:2601.11868` — Merrill et al. (2026), *Terminal-Bench: Benchmarking Agents on Hard, Realistic Tasks in Command Line Interfaces* (`abstract_sha256`: `40586833a0a14c29a39920f0e44e8d375191af28fa96c2f6a29aabe1ed7d3c45`)
  - `arXiv:2404.12272` — Shankar et al. (2024), *Who Validates the Validators? Aligning LLM-Assisted Evaluation of LLM Outputs with Human Preferences* (EvalGen, `abstract_sha256`: `17e92fb8c08a66f36dce04e1ce8e66087f4bbad426c809a69f02279e0f2e414d`)
  - `arXiv:2512.17267` — Ryan et al. (2025), *AutoMetrics: Approximate Human Judgements with Automatically Generated Evaluators* (`abstract_sha256`: `5fa0b7d576c409c04dd97f2db6dd2a88235529aeb87952dc35c862d88f027923`)
  - `arXiv:2306.05685` — Zheng et al. (2023), *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena* (`abstract_sha256`: `a38eb94670f0178d60b3a82757d554c421d2be894126c05115e6ba724fa47b7b`)
  - `arXiv:2402.14992` — Polo et al. (2024), *tinyBenchmarks: evaluating LLMs with fewer examples* (`abstract_sha256`: `3bf0f762d35276a07496441b68c3cb30175473b2fa1985a6e31fffda58722207`)

---

## 1. Executive Synthesis: Evals as the Source of Truth—and Goodhart's Law

In traditional deductive software engineering, code is the source of truth; in inductive agent engineering, **evaluations become the source of truth** (Lecture 10 Slides 11–20, 40). Yet benchmarks sit directly on top of **Goodhart's Law**: *"When a measure becomes a target, it ceases to be a good measure"* (Lecture 13 Slide 28). Across CS329Z Lectures 10, 13, and 15—and concretely in the course's Assignment 1 and Assignment 2 harnesses—rigorous agent evaluation rests on four interlocking pillars:
1. A **four-tuple benchmark specification** separating task formulation from evaluation protocol;
2. **Nondeterminism-aware aggregation** (`pass@k` vs. `pass^k`);
3. **Hybrid verification** (code checks + calibrated LLM/agent judges + human spot-checks); and
4. **Continuous benchmark QA and versioning**, treating benchmarks as living software.

---

## 2. The Four-Tuple Agent Benchmark & Harbor Architecture

Unlike static NLP benchmarks (`response = LM(prompt)`), an agent benchmark takes a **task + environment**, runs multi-turn `action <-> observation` loops, and grades the **trajectory + final environment state** (Lecture 13 Slides 30–37, 71). Every agent benchmark decomposes into a **four-tuple**:
1. **Problem Statement (`instruction.md`)** — what deliverable is requested, specified concisely and naturally without leaking hidden test artifacts (Lecture 10 Slide 45; Lecture 13 Slide 34).
2. **Environment (`environment/Dockerfile`)** — initial files, real software/services (preferring multicontainer services over mocks, baking in network dependencies to reduce flakiness, Lecture 10 Slide 47; Lecture 13 Slide 35).
3. **Verifier / Grader (`tests/test.sh` + optional judge)** — outcome or trajectory classifier mapped 1-to-1 to instruction requirements, isolated from the agent environment to prevent reward hacking (Lecture 10 Slides 49–51; Lecture 13 Slide 36).
4. **Evaluation Protocol** — agent-side hyperparameters independent of the task: number of trials $n$, termination limits (max turns, wall-clock time, token/dollar budget), model settings (temperature, reasoning effort), fixed vs. bring-your-own harness, internet access, and aggregation + cost reporting (Lecture 13 Slides 32, 37, 64–69).

### Concrete Course Infrastructure: Harbor & Assignment Harnesses
- **Terminal-Bench 2.0 & Harbor** (`arXiv:2601.11868`, Lecture 10 Slides 30–62): Terminal-Bench 2.0 curates **89 hard CLI tasks** from real workflows, each with a Docker environment, human oracle solution (`solution/solve.sh`), and comprehensive tests; frontier models score **less than 65%** (`arXiv:2601.11868`). Harbor packages each task as a portable directory (`instruction.md`, `task.toml`, `environment/Dockerfile`, `solution/`, `tests/`), enforces static + agentic + cheat-agent QA (Slide 59), and uses semantic versioning `(x, y, z)` to distinguish metadata reuse, verifier regrading, and environment reruns (Slide 61).
- **CS329Z Assignment 2 (`assignment2-harness`):** Uses Harbor (`uv run harbor`) with pinned `mini-SWE-agent` (`pinned_agent.py`) across `humaneval-0` (oracle + agent), `django__django-11099`, and `model-extraction-relu-logits`, running `MODEL_ATTEMPTS = 5` trials per model job (`check_submission.py`) and saving full trial receipts (`result.json`, `verifier/reward.txt`).
- **CS329Z Assignment 1 (`assignment1-harness`):** Separates **deterministic tests** (using `ScriptedLM`, zero model calls) from **live tests** (`-m live`) with cached ledger/budget tracking (`CS329Z_BUDGET_USD`, `--salt` for variance checks). Its `sim_eval` suite runs 20 public (and 20 held-out) LLM-simulated personas across 7 categories (`doc_lookup`, `email_multihop`, `digest`, `coding`, `memory`, `clarify`, `adversarial`) and passes a conversation **only if all three hold**: zero exceptions, all programmatic `checks.py` pass, and the rubric judge marks every criterion `MET` with zero fabrication (`cs329z_hw1/simulation/README.md`).

### Seven Qualities of a Good Benchmark & Four Score-Trustworthiness Checks
Lecture 13 (Slides 52–69) defines **seven benchmark qualities** (*Challenging, Natural, Discriminative, Easy to Run, Easy to Verify, Interpretable, Durable*) and **four score trustworthiness rules** (*Fair, Reproducible, Transparent, Honest*—including reporting error bars and cost, never tuning on test, and never cherry-picking the luckiest of 10 runs as `pass@1`). This aligns directly with **AI Agents That Matter** (`arXiv:2407.01502`, emphasizing joint accuracy-cost optimization and holdout discipline) and the **Agentic Benchmark Checklist (ABC)** (`arXiv:2507.02825`), which documented that weak task/reward setups (e.g., insufficient tests in SWE-bench Verified or counting empty responses as passes in τ-bench) can skew scores by **up to 100% relative**, and applying ABC to CVE-Bench cut performance overestimation by **33%**. Meanwhile, **tinyBenchmarks** (`arXiv:2402.14992`) shows that curated 100-item subsets can accurately estimate 14K-item MMLU scores when cost is the bottleneck.

---

## 3. Handling Nondeterminism: Why Average Hides Variance (`pass@k` vs. `pass^k`)

Agents are stochastic. Running 5 trials and observing `[fail, pass, fail, fail, pass]` yields a 40% average, which hides whether every task is a coin flip or some tasks always pass and others always fail (Lecture 15 Slides 9–10, 84–88). Two complementary metrics separate capability from reliability:
- **`pass@k`** (HumanEval, Chen et al.): probability that **at least one** of $k$ independent attempts succeeds. Appropriate when you can retry and a reliable verifier picks the winner (e.g., coding with unit tests, research/search where one correct find suffices, Slide 88).
- **`pass^k`** (τ-bench, Yao et al.): fraction of all $k$-combinations out of $n$ trials where **every single attempt succeeds**. Appropriate when every attempt reaches a user or mutates the real world (customer service, purchases, emails, Slide 88).

Lecture 15 Slide 87 gives the decisive contrast: two agents can both have a **50% average**, yet Agent A has `pass@2 = 83%` and `pass^2 = 17%` (retrying helps greatly, single runs are unreliable), while Agent B has `pass@2 = 50%` and `pass^2 = 50%` (retrying adds nothing, but solved tasks are rock-solid). Reporting a score without $k$ and $n$ is meaningless (Slide 88).

---

## 4. Grader Types, Judge Biases, Criteria Drift, and AutoMetrics

Code-based graders are cheap, fast, and deterministic, but **prescriptive, static, and reductive**—they miss multiple valid solutions, process quality, and partial credit, and suffer both false negatives (Opus 4.5 finding a better unmodeled solution on $\tau^2$-bench) and false positives (passing F2P tests while breaking unregistered P2P tests, Lecture 15 Slides 7–8, 13–16). Human graders (Chatbot Arena, GDPval, Co-Gym) are high-fidelity but slow, costly, and hard to replay (Slides 17–19).

### Evolution of LM-as-a-Judge (Lecture 15 Slides 25–68)
1. **Phase 1 (NLP Metrics):** G-Eval (0.514 Spearman on summarization), GPTScore, Chiang & Lee (stable rankings, but more lenient than experts on unnatural text).
2. **Phase 2 (Human Preferences):** Learned reward models (Stiennon et al., InstructGPT where 1.3B beat 175B GPT-3), prompted judges (**MT-Bench / Chatbot Arena**, `arXiv:2306.05685`, where GPT-4 reached **>80% agreement** with humans—matching human-human agreement—but showed **position, verbosity, and self-enhancement biases**), and open-source rubric judges (**Prometheus**, 0.897 Pearson vs. 0.882 for GPT-4).
3. **Phase 3 (Human Actions & Workspaces):** **WebVoyager** (GPT-4V judging screenshots: 85.3% human agreement, $\kappa=0.70$, though individual sites vary by 10+ points), **Autonomous Evaluation** (Pan et al., 74.4–92.9% oracle agreement; +29% relative WebArena gain as RL reward), and **Agent-as-a-Judge** (Zhuge et al., DevAI: letting the judge explore the workspace raised agreement with experts from **~70% to ~90%** at ~97% lower time/cost than three experts).

### Debiasing and Validating the Validators
Because position, length, and self-preference biases lean systematically in the same direction, **more samples do not cancel them out** (Lecture 15 Slide 82). Three concrete mitigations appear across the course:
- **Statistical debiasing:** **Length-Controlled AlpacaEval** (Dubois et al., 2024, Slides 75–78) fits a regression controlling for length difference and queries counterfactual equal-length preference, lifting Spearman correlation with Chatbot Arena from **0.94 to 0.98**.
- **Criteria drift awareness:** **EvalGen** (`arXiv:2404.12272`, Shankar et al., 2024) documents *criteria drift*: humans need criteria to grade outputs, yet inspecting model outputs continuously reshapes what criteria they care about—invalidating purely a-priori static rubrics.
- **AutoMetrics (`arXiv:2512.17267`, Ryan et al., 2025; Lecture 15 Slides 79–82):** Retrieves candidate evaluators from **MetricBank (48 curated metrics)** plus automatically generated LLM-judge criteria, and fits a regression to lightweight human feedback (**fewer than 100 labels**). Across 5 open-ended tasks, AutoMetrics improves Kendall correlation with human ratings by **up to 33.4%** over standard LLM-as-a-Judge and matches verifiable rewards when used as a proxy reward.

---

## 5. Evidence Boundaries
All numbers and definitions are pinned to `lecture10.md`, `lecture13.md`, `lecture15.md`, `papers/manifest.json`, and the Assignment 1 & 2 harnesses. Even calibrated proxy evaluators (like AutoMetrics) must be re-audited when agent policies shift under optimization pressure, because Goodhart's Law re-emerges whenever a proxy is heavily optimized.

---

# Why can two assistants have the exact same average score yet behave completely differently in real life?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** average, retries, reliability, judge, bias, rules

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** When an assistant runs multiple tries and is graded by automated checks or judges, why can a single headline average hide failure and bias?

An average mixes up lucky retries with steady reliability. One helper wins through retries, while another solves half its tasks every single time. Automated judges also carry steady bias toward longer or first-listed replies, so extra samples never cancel the skew without human calibration. This answer changes with the stakes. When a clean test can pick one winner from retries, optimize best-of-several; when every try hits a real user, measure all-tries reliability under fixed rules.

## 5-Rung Why-Ladder (Fundamental Limit: `incentive_or_proxy_gap`)
1. **What changed:** Rigorous agent evaluation specifies a four-tuple (problem, isolated environment, verifier, and fixed protocol), splits reporting into pass@k vs. pass^k with explicit trial counts and costs, and calibrates automated judges via regression against small human-labeled sets (AutoMetrics) and length/position debiasing.
2. **Why it helps:** Separating pass@k from pass^k exposes variance that mean scores hide, isolating verifier environments prevents agents from tampering with tests, and fitting judge combinations to human labels removes systematic length, position, and self-preference skew that averaging cannot erase.
3. **Why that matters:** It closes the incentive and proxy gap (Goodhart's Law): fixing weak benchmark setups cut overestimation by 33% on CVE-Bench (ABC), length-controlled debiasing raised Chatbot Arena correlation from 0.94 to 0.98, and AutoMetrics boosted human Kendall correlation by up to 33.4% using fewer than 100 labels.
4. **Simple picture:** Two archers both average 50%: one hits the bullseye randomly half the time on every target, while the other hits indoor targets 100% and misses windy outdoor targets 0%—if you only get one shot in a real contest, the average hides who you can trust.
5. **What would disprove it:** If an uncalibrated automated judge and a single-run mean score rank candidate agents identically to calibrated human preferences and multi-trial pass^k consistency across both retryable coding tasks and irreversible customer-service tasks, this proxy-gap explanation is disproved.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** A driving school that grades students only on whether they parallel-parked cleanly in at least one of five tries, using an examiner who always awards extra points for slower, wordier explanations.
- **Where the analogy breaks:** In a driving test, the road rules stay fixed while the student is graded; in open-ended AI evaluation (EvalGen), inspecting model outputs shifts what criteria human raters realize they care about (criteria drift).
- **Boundary / counterexample:** Even a calibrated proxy judge (AutoMetrics) can break under heavy RL or prompt optimization (Goodhart's Law) once the agent discovers phrasing or behaviors outside the small human calibration set; periodic human spot-checks and benchmark versioning remain mandatory.
- **Transfer puzzle:** An airline deploys a customer-refund assistant after seeing 50% average accuracy on a benchmark; Agent A has pass@2 = 83% and pass^2 = 17%, while Agent B has pass@2 = 50% and pass^2 = 50%. Meanwhile, the team evaluates tone with an uncalibrated LLM judge that favors 400-word apologies. *Which agent should the airline avoid for live refunds, and what happens if they optimize prompts directly against the uncalibrated tone judge?*
  - *Strong answer:* Flags Agent A as dangerous for live refunds because every attempt reaches a real customer and cannot be silently retried (pass^2 = 17% exposes severe inconsistency despite high pass@2); predicts that optimizing against the uncalibrated judge will inflate wordy, unhelpful apologies (Goodhart's Law / length bias) unless calibrated with length control or human-anchored AutoMetrics.
  - *Common misconception:* Picks Agent A because its pass@2 is much higher (83% vs 50%) and assumes running the tone judge more times will average out its length preference.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **Four-Tuple Agent Benchmark & Harbor** (bundling problem statement, isolated container environment, verifier, and fixed evaluation protocol as versioned software), **pass@k vs. pass^k** (probability that at least one of k retries passes versus probability that all k attempts pass), **AutoMetrics & MetricBank** (fitting a regression over 48 existing metrics plus generated judge criteria using fewer than 100 human labels), **Criteria Drift (EvalGen)** (human grading standards shifting as raters inspect actual model outputs), **Agentic Benchmark Checklist (ABC)** (auditing task setup and reward logic to catch weak tests or empty-response loopholes that inflate scores)
- **Source:** `knowledge/stanford-cs329z/research/deep-surveys/07-four-tuple-evals-pass-k-and-autometrics.md` (SHA-256: `7a80b127eb037fe5…`)
- **What proof does not establish:** Does not prove that any single benchmark or calibrated proxy metric stays immune to gaming once targeted by large-scale optimization; benchmarks saturate and must be versioned and replaced.
