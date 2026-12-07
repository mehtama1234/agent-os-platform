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
