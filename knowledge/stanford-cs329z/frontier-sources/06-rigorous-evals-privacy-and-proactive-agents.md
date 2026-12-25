# Frontier Source Digest 06: Rigorous Agent Evaluation, Privacy Defenses, and Proactive Agents

- **Course Anchor:** Stanford CS329Z — Lecture 10 (`lecture10.md`, Digest SHA-256 `4fb029833993f8f8d86fc1df6c095b07217ce979f1388dc45d57b03d6e17cafb`), Lecture 13 (`lecture13.md`, Digest SHA-256 `14ef7619874f6905a81a46534dd0e933716a289891a779dc7a490f00f913dbcd`), Lecture 15 (`lecture15.md`, Digest SHA-256 `afe349d75409602e08d30e5b95e09ffc7d4b4a1c37bbd457cc27edc4376c8de5`), Lecture 17 (`lecture17.md`, Digest SHA-256 `7fbd1f77ef481bb3f0290468c8045f1f9709e685f731558559a0c39e925f8f2f`), Lecture 18 (`lecture18.md`, Digest SHA-256 `2e0a90906e201f2afe3eba7e916f79172fd92680475e2c908a9755d1a163c37b`), Lecture 19 (`lecture19.md`, Digest SHA-256 `44392d49d7ec363960aa9f256153d21765d8d2fdf5d008197673a6f4176f55b2`)
- **Pinned arXiv Sources:**
  - `2407.01502` — Kapoor et al., *AI Agents That Matter* (2024-07-01, Abstract SHA-256 `7c67699cfc21fc5ce4bafdaa57dd5b1191b89095bd86a4dbfcc066fef6833e26`)
  - `2507.02825` — Zhu et al., *Establishing Best Practices for Building Rigorous Agentic Benchmarks* (ABC, 2025-07-03, Abstract SHA-256 `2a55c6ccded8854701c0f07a235cd6b5021d99f33df64faf457329f3f317f8ea`)
  - `2601.11868` — Merrill et al., *Terminal-Bench: Benchmarking Agents on Hard, Realistic Tasks in Command Line Interfaces* (2026-01-17, Abstract SHA-256 `40586833a0a14c29a39920f0e44e8d375191af28fa96c2f6a29aabe1ed7d3c45`)
  - `2404.12272` — Shankar et al., *Who Validates the Validators?* (EvalGen, 2024-04-18, Abstract SHA-256 `17e92fb8c08a66f36dce04e1ce8e66087f4bbad426c809a69f02279e0f2e414d`)
  - `2512.17267` — Ryan et al., *AutoMetrics: Approximate Human Judgements with Automatically Generated Evaluators* (2025-12-19, Abstract SHA-256 `5fa0b7d576c409c04dd97f2db6dd2a88235529aeb87952dc35c862d88f027923`)
  - `2409.00138` — Shao et al., *PrivacyLens* (2024-08-29, Abstract SHA-256 `d01fedde1aac1a0cf030291d3e152a586db8336dcb1a031e5786ca4af7a625fd`)
  - `2603.02983` — Wen et al., `Contextualized Privacy Defense for LLM Agents` (CDI, 2026-03-03, Abstract SHA-256 `f058b3f801f740435568deab0be0509e0906b6b0620875a54a4f83b6e707b0dd`)
  - `2601.05918` — Li, `Agentic LLMs as Powerful Deanonymizers` (2026-01-09, Abstract SHA-256 `73330dd34743e80ee9d0ba4b5966e222ab77c04d6628972509fc0d1a65fa364c`)
  - `2505.10831` — Shaikh et al., *Creating General User Models from Computer Use* (GUM, 2025-05-16, Abstract SHA-256 `d986ee6aa62b11759c366fa9f6a01a1a0b12eae715970eacd8053dbbb6622fe5`)
  - `2603.05923` — Shaikh et al., *Learning Next Action Predictors from Human-Computer Interaction* (LongNAP, 2026-03-06, Abstract SHA-256 `07fa86714eaeb7d8c25a7abfe4ad5baed2f88b0332f51376a426b7440dfecb4f`)
- **Inspection Scope:** `selected_sections_read` (ingested CS329Z slide digests + arXiv metadata/abstracts)

## 1. Academia Signal
- **Benchmark Rigor & Validator Drift (`2407.01502`, `2507.02825`, `2404.12272`, `2512.17267`):** Kapoor et al. show accuracy-only leaderboards hide cost/overfitting and lack holdout rigor. Zhu et al. (ABC) show flawed task/reward setups (insufficient tests in SWE-bench Verified, empty responses counted as passes in TAU-bench) distort scores by up to 100% relative; applying ABC to CVE-Bench cuts overestimation by 33%. EvalGen (`2404.12272`) documents *criteria drift*—human evaluators discover criteria while inspecting model outputs. AutoMetrics (`2512.17267`) composes 48 MetricBank evaluators with model-judge criteria via regression, improving Kendall correlation with humans by up to 33.4% using <100 feedback points.
- **Privacy & Deanonymization Risks (`2409.00138`, `2508.10880`, `2601.05918`, `2603.02983`):** On PrivacyLens, GPT-4 and Llama-3-70B leak sensitive data in 25.68% and 38.69% of agent trajectories even with privacy prompts. Li (`2601.05918`) shows off-the-shelf web-search agents re-identify 6 of 24 scientist interviews in the Anthropic Interviewer dataset by decomposing attacks into benign steps. Wen et al. (`2603.02983`) propose RL-trained Contextualized Defense Instructing (CDI), reaching 94.2% privacy preservation at 80.6% helpfulness.
- **Proactive User Modeling (`2505.10831`, `2603.05923`):** GUM infers calibrated user propositions from screenshots; LongNAP trains on 360K actions (1,800 hours, 20 users) to beat SFT and prompted baselines by 79% and 39% respectively, reaching 17.1% well-aligned trajectories (26% on high-confidence predictions).

## 2. Industrial Lab Signal
- **Hard Realistic Terminal Evals (`2601.11868`):** Terminal-Bench 2.0 curates 89 real-workflow CLI tasks with isolated environments and comprehensive verification tests; frontier models and agents still score below 65%.
- **Model-as-a-Judge Calibration (`2306.05685`, `2402.14992`):** Strong AI model judges exceed 80% agreement with humans on MT-Bench / Chatbot Arena but suffer position, verbosity, and self-enhancement biases; tinyBenchmarks estimates 14K-item MMLU scores from 100 curated items.

## 3. Industry Production Signal
- **Custom Domain Evals Over Public Leaderboards (`lecture05.md` Slide 128):** Climbing public coding benchmarks does not predict reliability on enterprise workflows; production teams must pair deterministic code checks, calibrated AI model judges, and cost/latency budgets.
- **Action-Time Guardrails:** Static system-prompt privacy rules fail under multi-step tool execution and indirect prompt injection (e.g., 87% attack success rate via pop-ups on VLM computer agents, `lecture01.md` Slide 66).

## 4. Gap Diagnosis & Fundamental Limit
- **Gap Diagnosis:** Evaluation scores and safety prompts routinely over-promise because proxy metrics drift from user intent and static guardrails cannot track contextual privacy norms across multi-step tool trajectories.
- **Fundamental Limit:** `incentive_or_proxy_gap` (for evaluation/benchmark gaming and criteria drift) and `boundary_constraint` (for contextual privacy, permission enforcement, and irreversible external actions).
