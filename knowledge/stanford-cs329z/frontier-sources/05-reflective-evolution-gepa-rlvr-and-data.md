# Frontier Source Digest 05: Reflective Prompt Evolution, Automated-Test Reward Training, and Agentic Data Scaling

- **Course Anchor:** Stanford CS329Z — Lecture 9 (`lecture09.md`, Digest SHA-256 `690164213dd2efff2d38881f60c60be2e8eebe9140a3fd8a6319dab2dd0e87e8`), Lecture 11 (`lecture11.md`, Digest SHA-256 `6462f208dee83dfbea25682a670196f81830cfe189a1d0d402d2477606a723da`), Lecture 12 (`lecture12.md`, Digest SHA-256 `5b946c02ff73db7aabe6adb2e0f5835fd791a106a465b9f3cd98f8440466499f`)
- **Pinned arXiv Sources:**
  - `2507.19457` — Agrawal et al., *GEPA: Reflective Prompt Evolution Can Outperform Reinforcement Learning* (2025-07-25, Abstract SHA-256 `85ae5fbe1c9224cbb385eb0f077c64042e35f9a18f17009cca7319fb1ecbd337`)
  - `2406.11695` — Opsahl-Ong et al., *Optimizing Instructions and Demonstrations for Multi-Stage Language Model Programs* (MIPRO, 2024-06-17, Abstract SHA-256 `28f478649c52a9ee5f23efebcee80e0bb978fccb125ce78528429462a0f50eac`)
  - `2402.03300` — Shao et al., *DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models* (`GRPO`, 2024-02-05, Abstract SHA-256 `4fed6c71f1cec67b5fee3713693e85335a61d650b545278c5ea42e32c23984e4`)
  - `2504.21798` — Yang et al., *SWE-smith: Scaling Data for Software Engineering Agents* (2025-04-30, Abstract SHA-256 `1226ee71cb2d2093a4b33010a68dfe445058edab8ffa7444eff0260178e2a67d`)
  - `2305.11206` — Zhou et al., *LIMA: Less Is More for Alignment* (2023-05-18, Abstract SHA-256 `3a9af87fe39745f24117e1b8f49865ab78dd2f437e93ae2f3c9776ccdc9e3177`)
- **Inspection Scope:** `selected_sections_read` (ingested CS329Z slide digests + arXiv metadata/abstracts)

## 1. Academia Signal
- **Language Reflection vs. Scalar Policy Gradients (`2507.19457`, `2406.11695`, `2402.03300`):** DeepSeekMath introduces group-ranked reward training (comparing candidate answers inside a batch without a separate critic network), eliminating the value-model memory overhead of PPO and reaching 51.7% on MATH (60.9% with self-consistency over 64 samples). However, scalar RL requires thousands of rollouts. MIPRO (`2406.11695`) jointly optimizes multi-stage instructions and few-shot demos (+13% on Llama-3-8B), and GEPA (`2507.19457`) uses natural-language trajectory reflection plus best trade-off frontier prompt evolution to outperform group-ranked reward training by 6% on average (up to 20%) using up to 35x fewer rollouts, and beats MIPROv2 by >10% (+12% on AIME-2025).
- **Synthetic Verifiable Agent Data (`2504.21798`, `2305.11206`):** LIMA showed that 1,000 curated examples suffice to elicit alignment from a pretrained 65B model (43% equivalent/preferred vs. GPT-4). For interactive agents, SWE-smith scales verifiable task synthesis to 50k instances across 128 GitHub repositories by synthesizing bugs that break existing test suites, enabling SWE-agent-LM-32B to hit 40.2% Pass@1 on SWE-bench Verified.

## 2. Industrial Lab Signal
- **Automated-Test Reward Training & Midtraining (`lecture02.md` Slides 108–118):** Frontier labs pair domain-focused midtraining with automated-test reward training grounded in unit tests, Lean proofs, exact match, and verifiable system states—avoiding noisy human preference labels that induce sycophancy.
- **Trajectory Minting at Scale (`lecture11.md` Slide 3):** CS329Z attributes the past two years of agent capability jumps largely to minting executable agentic trajectories paired with deterministic verifiers.

## 3. Industry Production Signal
- **Sample-Budget Economics:** Most enterprise teams lack the rollout budget and sandbox fleet required for online automated-test reward training. Reflective prompt/program optimization (DSPy, MIPRO, GEPA) offers a practical path when only dozens to hundreds of labeled rollouts exist, while synthetic environment generation (SWE-smith style) is reserved for high-value vertical domains with automated test suites.

## 4. Gap Diagnosis & Fundamental Limit
- **Gap Diagnosis:** Scalar automated-test reward training excels where cheap, tamper-proof verifiers and massive rollout budgets exist (math, code), but stalls in open-ended enterprise workflows where rollouts are costly and rewards are sparse; conversely, prompt evolution cannot inject missing base capabilities that never appeared in pretraining/midtraining.
- **Fundamental Limit:** `sample_support` — the number, diversity, and verifiable signal density of real or synthesized interaction trajectories available to shape policy weights or prompts.
