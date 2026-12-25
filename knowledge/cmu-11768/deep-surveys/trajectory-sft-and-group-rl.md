# Deep Survey: Action-Masked Trajectory SFT & Group-Relative RL (CMU 11-768 L8, L9, L11, A3 Parts 1–2)

## Verified Local Sources
- `raw-material/slides/text/lecture-08-sft.txt` (49 pages, Yueqi Song — Recorded runs as training data, action vs. observation loss masking, rejection sampling)
- `raw-material/slides/text/lecture-09-rl-basics.txt` (46 pages — Number Search running example, zero-update failure of uncentered 0/1 REINFORCE, reward baselines, group-compared updates)
- `raw-material/slides/text/lecture-11-rl-advanced.txt` (58 pages — Advanced trial-and-error training algorithms, bug-fixing RL task, older-weight ratio clipping and credit assignment)
- `raw-material/assignments/assignment-3/ASSIGNMENT.md` (`scottyrl/advantages.py`, `scottyrl/datagen.py`, Number Search exact binary-search budget `ceil(log2(high-low+2))`, TextCraft-Synth, `p2a_number_search_reinforce` vs. `p2b_number_search_grpo`)
- `analysis/why-ladder/trajectory_sft_action_masking.json`
- `analysis/why-ladder/sparse_reward_baseline_and_grpo.json`

## Core Technical Findings (Grounded in Local Files)
1. **Observation Loss Masking in Imitation Fine-Tuning (L8, A3):** Multi-turn logs interleave model actions with environment observations. Computing training loss on observation word pieces wastes capacity and teaches the model to invent fake tool outputs; masking observations restricts weight updates strictly to assistant choices.
2. **Why Raw 0/1 REINFORCE Stalls on Failures (L9, A3):** With binary outcome reward `r in {0, 1}`, a failed timeout run multiplies the gradient by `0`, giving zero signal to suppress bad moves, while easy tasks (95% solve rate) dominate positive updates.
3. **Group-Relative Advantage Centering (L9, L11, A3):** Sampling `G` attempts per task and subtracting the group average (`A_i = r_i - mean(r)`) turns failed attempts on solvable tasks into negative updates and adjusts for task difficulty without training a separate value-scoring model.
4. **Zero-Variance Degeneracy (L9, L11):** When all `G` attempts fail (0% pass) or all succeed (100% pass), every group-centered advantage is identically `0`, requiring a task curriculum, imitation warm-start, or denser intermediate scoring.

## Evidence Boundaries
- Group-relative binary outcome training removes separate value-model memory overhead, but assigns uniform credit across all turns in a long run unless paired with turn-level credit assignment.
<!-- DEEP-ENRICHMENT -->
## Code-Level Walkthrough (`raw-material/assignments/code/assignment-3/scottyrl/`)
- **`scottyrl/advantages.py` (`compute_group_advantages(rewards, method)`):** Computes per-run advantages over a group of `G` attempts for one task, supporting raw `reinforce` (binary 0/1 reward) vs. group-centered reward subtraction (`r_i - mean(r)`), isolating why uncentered 0/1 rewards stall on failed attempts and why all-zero groups collapse gradient variance to 0.
- **`scottyrl/train/sync.py` (`SyncTrainer`):** Implements `collect_batch(policy)` → `build_batch(groups)` → `update(seqs)` → `evaluate_now(policy)` over `Qwen/Qwen3.5-4B` (with low-rank add-on weight adapters of rank 32) on Number Search and TextCraft-Synth.

## Primary arXiv Literature (Pinned from `raw-material/readings/arxiv-papers-digest.json`)
- **`[2308.08998]` (2023-08-17) ReST** — *Reinforced Self-Training (ReST) for Language Modeling* (Caglar Gulcehre, Tom Le Paine, Srivatsan Srinivasan): Reinforcement learning from human feedback (RLHF) can improve the quality of AI text model outputs by aligning them with human preferences. We propose a simple algorithm for aligning AI text models with human prefer…
- **`[2511.19399]` (2025-11-24) DR Tulu** — *DR Tulu: Reinforcement Learning with Evolving Rubrics for Deep Research* (Rulin Shao, Akari Asai, Shannon Zejiang Shen): Deep research agents perform multi-step research to produce long-form, well-attributed answers. However, most open deep research agents are trained on easily verifiable short-form QA tasks via reinforcement learning with…
- **`[2402.03300]` (2024-02-05) DeepSeekMath** — *DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models* (Zhihong Shao, Peiyi Wang, Qihao Zhu): Mathematical reasoning poses a significant challenge for language models due to its complex and structured nature. In this paper, we introduce DeepSeekMath 7B, which continues pre-training DeepSeek-Coder-Base-v1.5 7B wit…
- **`[2503.20783]` (2025-03-26) DrGRPO** — *Understanding R1-Zero-Like Training: A Critical Perspective* (Zichen Liu, Changyu Chen, Wenjun Li): DeepSeek-R1-Zero has shown that reinforcement learning (RL) at scale can directly enhance the reasoning capabilities of AI text models without supervised fine-tuning. In this work, we critically examine R1-Zero-like training by an…
- **`[2312.06585]` (2023-12-11) ReST-EM** — *Beyond Human Data: Scaling Self-Training for Problem-Solving with Language Models* (Avi Singh, John D. Co-Reyes, Rishabh Agarwal): Fine-tuning language models~(LMs) on human-generated data remains a prevalent practice. However, the performance of such models is often limited by the quantity and diversity of high-quality human data. In this paper, we…
