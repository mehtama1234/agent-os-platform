# Deep Survey 05: Prompt vs. Weight Optimization, Reflective Prompt Evolution (GEPA), and Agentic Self-Optimization

- **Course:** Stanford CS329Z: Engineering AI Agents (Diyi Yang, Michael Ryan, John Yang)
- **Primary Slide Digest:** `knowledge/stanford-cs329z/slides-digests/lecture09.md` (`digest_sha256`: `690164213dd2efff2d38881f60c60be2e8eebe9140a3fd8a6319dab2dd0e87e8`; source PDF `lecture09.pdf`, `pdf_sha256`: `f2e56f94091f79d314f1e1650a30fc1c15f55059777fafdfa80bb5ba7f4b8606`, 125 pages)
- **Pinned Primary Papers (`papers/manifest.json`):**
  - `arXiv:2310.03714` — Khattab et al. (2023), *DSPy: Compiling Declarative Language Model Calls into Self-Improving Pipelines* (`abstract_sha256`: `5c20abe7c967b70bb2a60d4a1b1fc70d69af4e79caafa5cdd95ce1f26024a6d7`)
  - `arXiv:2406.11695` — Opsahl-Ong et al. (2024), *Optimizing Instructions and Demonstrations for Multi-Stage Language Model Programs* (MIPRO / MIPROv2, `abstract_sha256`: `28f478649c52a9ee5f23efebcee80e0bb978fccb125ce78528429462a0f50eac`)
  - `arXiv:2507.19457` — Agrawal et al. (2025), *GEPA: Reflective Prompt Evolution Can Outperform Reinforcement Learning* (`abstract_sha256`: `85ae5fbe1c9224cbb385eb0f077c64042e35f9a18f17009cca7319fb1ecbd337`)
  - `arXiv:2402.03300` — Shao et al. (2024), *DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models* (`GRPO`, `abstract_sha256`: `4fed6c71f1cec67b5fee3713693e85335a61d650b545278c5ea42e32c23984e4`)
  - `arXiv:2303.11366` — Shinn et al. (2023), *Reflexion: Language Agents with Verbal Reinforcement Learning* (`abstract_sha256`: `316e3d252ba03a563d838cbb67f8b46324fa4ce37ebafa4573b6efb0f16155d6`)
- **Additional Slide-Cited Works (`lecture09.md`):** Lu et al. (2022) prompt ordering; STaR (Zelikman et al., 2022); OPRO / `LLMs as Optimizers` (Yang et al., 2024); TextGrad (Yuksekgonul et al., 2024); PAPILLON (Siyan et al., 2025); FireAct (Chen et al., 2023); OpenThoughts-Agent (Raoof et al., 2026); DeepSeek-R1 (`arXiv:2501.12948`); On-Policy Distillation (Thinking Machines); Darwin Gödel Machine (Zhang et al., 2026, `arXiv:2505.22954`); Meta-Harness (`arXiv:2603.28052`); BetterTogether (Soylu et al., 2024).

---

## 1. Executive Synthesis: The Three Pillars and Last-Mile Adaptation

In CS329Z Lecture 9 (*Optimization*, Slides 4–11), optimization is framed as the mechanism that turns **intent expressed through data and evals** into measurable system gains. Every optimization loop requires **three pillars** (Slide 8):
1. **Data** (training data, rollouts, demonstrations, human feedback),
2. **System or Model** (language model, compound AI workflow, or multi-step agent), and
3. **Evaluation + Metric** (pass rate, exact match, model judge, cost/latency).

Even as foundation models scale, optimization remains essential for **last-mile adaptation** (Slide 9): general models offer a broad prior, whereas real deployments have domain-specific constraints, complex multi-component interactions, and cost/latency budgets that are difficult to specify completely by hand in a static prompt (Slides 10–11). Crucially, the choice between **context/prompt optimization** and **weight optimization** bottoms out in **sample support**: how many rollouts, demonstrations, and verifiable feedback signals are available per unit of diagnostic information extracted from each failure.

---

## 2. Context & Prompt Optimization: Extracting Dense Signal from Few Rollouts

When model weights remain frozen, optimization searches over the text surrounding the model—few-shot demonstrations, example ordering, and natural-language instructions.

### 2.1 Few-Shot Ordering and Bootstrapped Reasoning
- **Ordering sensitivity without labels:** Lu et al. (2022) (*Fantastically Ordered Prompts*, Lecture 9 Slides 15–18) show that trying candidate prompt orderings on a training set and measuring global and local label entropy on an unlabeled probing set approaches oracle ordering accuracy without using ground-truth probe labels.
- **Bootstrapping missing rationales:** Labeled examples rarely include step-by-step reasoning (Slide 19). STaR (Zelikman et al., 2022, Slide 20) rejection-samples reasoning traces for weight updates, while **DSPy** (`arXiv:2310.03714`, Slides 21–22) shows that rejection-sampling successful reasoning/output traces and searching over few-shot combinations on a dev set often beats human-written demonstrations without any weight fine-tuning. In the DSPy abstract, compiling succinct programs enabled GPT-3.5 and Llama-2-13B-Chat to outperform standard few-shot prompting by over 25% and 65% respectively, and expert-created demonstrations by up to 5–46% and 16–40%.

### 2.2 Multi-Stage Proposal and Bayesian Search: MIPROv2
Multi-stage language model programs lack module-level labels or numerical gradients (`arXiv:2406.11695`, Slides 26–63). **MIPRO / MIPROv2** (Opsahl-Ong et al., 2024) factorizes prompt optimization into three stages:
1. **Bootstrap demonstrations** by running training examples through the program and keeping traces that score well on the metric (Slides 27–34).
2. **Grounded instruction proposal** (Slides 35–47) conditioned on four signals: a program summary, a data summary, successful bootstrapped traces, and one prompting tip at a time (e.g., persona, conciseness, high-stakes framing).
3. **Bayesian surrogate search** (Slides 48–63) over instruction + demonstration combinations using random mini-batch evaluations with periodic full evaluations. Across seven multi-stage LM programs with Llama-3-8B, MIPRO outperformed baseline optimizers on five of seven tasks by up to 13% accuracy (`arXiv:2406.11695`).

### 2.3 Reflective Prompt Evolution: OPRO, TextGrad, and GEPA
Scalar scores tell an optimizer *whether* a prompt failed, not *why*. Reflective optimizers use natural language itself as the learning medium:
- **OPRO** (Yang et al., 2024, Slides 24–25) feeds past instructions and their scores to an AI text model to propose new instructions (e.g., discovering *"Take a deep breath and work on this problem step-by-step"*, Slide 3 showing PaLM 2-L-IT moving from 71.8% to 80.2% across prompt variants).
- **TextGrad** (Yuksekgonul et al., 2024, Slide 64) reflects on an output and propagates textual critique backward through prompts in a compound system.
- **GEPA (Reflective Prompt Evolution)** (`arXiv:2507.19457`, Agrawal et al., 2025; Lecture 9 Slides 65–69) samples full execution trajectories—reasoning, tool calls, and tool outputs—reflects on them in natural language to diagnose root causes, proposes and tests prompt edits, and merges complementary lessons across the **best trade-off frontier** of candidate prompts (avoiding collapse to a single overfit prompt). Because natural-language diagnosis extracts far more bits of credit assignment per trajectory than a sparse scalar reward, GEPA outperforms group-ranked reward training by **6% on average and up to 20%** across six tasks while using **up to 35× fewer rollouts**, and outperforms MIPROv2 by **over 10%** (including +12% accuracy on AIME-2025) (`arXiv:2507.19457`). Slide 66 illustrates GEPA on PAPILLON (Siyan et al., 2025) for privacy-preserving delegation to an external AI text model.

---

## 3. Weight Optimization: Supervised Tuning, Group-Ranked Reward Training, and On-Policy Distillation

When prompts cannot encode new procedural habits, or when cost/latency demands distilling behavior into a smaller model, optimization updates model parameters (Lecture 9 Slides 70–104).

### 3.1 Supervised Fine-Tuning (SFT) for Agents
- Cross-entropy loss trains the student to imitate teacher trajectories or rejection-sampled successful rollouts across diverse tasks and environments (Slides 72–75).
- **FireAct** (Chen et al., 2023, Slides 78–79) fine-tunes Llama-2-13B on GPT-4 rollouts spanning multiple agent reasoning patterns, enabling it to outperform prompted GPT-3.5 and dynamically choose reasoning strategies at inference time.
- **OpenThoughts-Agent** (Raoof et al., 2026, Slides 76–77) confirms that fine-tuning on rollouts from a strong teacher substantially lifts agentic task completion.

### 3.2 Reinforcement Learning with Group-Ranked Rewards
- RL rolls out the **student itself** against verifiable environments and updates weights using outcome rewards (Slides 80–82). Verifiability is the primary prerequisite (Slide 81).
- **PPO vs. Group-Ranked Reward Training** (`arXiv:2402.03300`, Slides 83–95): Standard PPO keeps **four models in memory** (policy, reference, critic/value, reward), trains **two models per step** (policy + value), and runs expensive per-token advantage estimation (Slides 85–87). **Group-ranked reward training** drops the critic model—keeping **three models in memory** (or two when the reward is a deterministic verifier rather than a neural reward model), training **one model per step**, and computing a **sequence-level z-score group advantage** across a group of sampled outputs for the same prompt, with KL divergence as the only per-token term (Slides 88–93). DeepSeekMath 7B achieved 51.7% on MATH without external tools (60.9% with 64-sample self-consistency, `arXiv:2402.03300`), and DeepSeek-R1 extended group-ranked reward training to frontier reasoning (Slides 94–95).

### 3.3 On-Policy Distillation
- SFT trains on stale traces from someone else; RL trains on the student's own live runs but only receives a sparse sequence-level scalar reward. **On-Policy Distillation** (Thinking Machines, Slides 96–103) bridges the gap: sample responses from the **student's own policy** and penalize token-level log-probability divergence against a teacher model (*"coaching on a game you actually played rather than a game you just observed"*, Slide 97). It delivers dense per-token supervision on the student's actual state distribution, outperforming sparse RL in sample efficiency (Slide 103).

---

## 4. Optimization *with* Agents and Alternating Recipes

Lecture 9 Slides 105–119 extend optimization beyond prompts and weights to **code and harnesses**:
- **Darwin Gödel Machine** (Zhang et al., 2026, `arXiv:2505.22954`, Slides 107–109): maintains an archive of self-modifying coding agents, selecting parents proportionally to performance and inversely proportionally to child count; ablations show *both* self-modification and returning to earlier parents (exploration) are essential.
- **Meta-Harness** (`arXiv:2603.28052`, Slides 110–111): exposes full historical experience to a meta-agent that iteratively edits agent harnesses for domain-targeted tasks.
- **Auto-Research** (Slides 112–115): gives an agent repo access to hypothesize, edit, run experiments, keep improvements, reset regressions, and log findings—making **metric integrity** the single most critical control lever (Slide 116).
- **BetterTogether** (Soylu et al., 2024, Slide 118): prompt optimization and weight optimization are **complementary, not mutually exclusive**—optimizing prompts, then fine-tuning weights on improved traces, then re-optimizing prompts for the new weights outperforms either alone.

---

## 5. Evidence Boundaries & Open Tensions

1. **Sample-support regime split:** Reflective prompt evolution (GEPA) dominates when rollout budgets are small (tens to hundreds of trajectories) because language diagnostics carry far higher information per sample than scalar policy gradients; group-ranked reward training or on-policy distillation becomes necessary when the base model lacks the underlying capability or when latency/cost requires baking long instructions into a smaller model.
2. **Metric vulnerability:** Both prompt evolution and agentic self-optimization (Auto-Research, Meta-Harness) will exploit weak or leaky evaluators; none of the methods in Lecture 9 guarantee improvement on unmeasured true utility if the metric is misaligned.
3. **Inspection scope:** This survey is grounded in the complete text digest of `lecture09.md` (Slides 1–119; trailing summary slides after Slide 119 were truncated in the lightweight digest) and the exact abstracts in `papers/manifest.json`.
