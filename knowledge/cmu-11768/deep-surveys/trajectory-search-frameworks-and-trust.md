# Deep Survey: Test-Time Trajectory Search, Frameworks & Human-Agent Trust (CMU 11-768 L14–L15, L17–L22)

## Verified Local Sources
- `raw-material/slides/text/lecture-14-openhands.txt` (44 pages — OpenHands architecture, Agent Canvas, CLI/Slack/GitHub vs. legacy IDE interface shift)
- `raw-material/slides/text/lecture-15-orchestration-and-monitoring.txt` (39 pages — Single agents vs. workflows, structure around agent actions, observability)
- `raw-material/slides/text/2026-10-27-zora-wang.txt` (62 pages — Agents and the Future of Work, automation horizon doubling every ~7 months)
- `raw-material/slides/text/lecture-18-multi-agent-systems.txt` (44 pages — Multi-agent coordination tradeoffs)
- `raw-material/slides/text/2026-11-10-valerie-chen.txt` (89 pages — Human-Agent Interaction, ambiguity clarification, collaboration)
- `raw-material/slides/text/lecture-20-search-basics.txt` (31 pages — Pass@k scaling, SWE-Gym verifier, verifier false-positive ceiling, Parallel-Distill-Refine (PDR), Recursive Tournament Voting (RTV), fixed-weight harness optimization)
- `raw-material/slides/text/2026-11-17-jy-koh.txt` (100 pages — Tree search, simulation, backtracking, delegation)
- `raw-material/slides/text/2026-11-19-karthik-narasimhan.txt` (25 pages — How to Trust Your AI Agents, *"Generation is cheap"*, verification bottleneck)
- `analysis/why-ladder/pass_at_k_verifier_ceiling_and_harness_opt.json`
- `analysis/why-ladder/tree_search_and_simulation_in_environments.json`
- `analysis/why-ladder/human_multi_agent_trust_and_delegation.json`
- `analysis/why-ladder/agent_frameworks_and_interface_shift.json`

## Core Technical Findings (Grounded in Local Files)
1. **Pass@k Verifier Ceiling & Distillation (L20):** Sampling `k` rollouts lifts oracle `Pass@k = 1 - (1-p)^k`, but an imperfect verifier with false-positive rate `r` caps selection accuracy at `p*q / (p*q + (1-p)*r)` (e.g., `0.600` ceiling vs. `1.000` oracle `Pass@64` in our lab). Parallel-Distill-Refine (PDR) and Recursive Tournament Voting (RTV) break past naive best-of-N by conditioning later rollouts on summaries of earlier candidates.
2. **Tree Search & Reversibility (L21):** Branching from intermediate states saves prefix replay cost over flat restarts, but requires cheap state snapshots or offline simulation—impossible on irreversible live actions.
3. **Workflows vs. Open Loops & Post-IDE UX (L14–L15):** Predictable pipelines belong in deterministic workflow graphs; ambiguous debugging belongs in open event-stream loops supervised via CLI, diffs, and trace logs.
4. **Generation-Verification Asymmetry (L17–L19, L22):** *"Generation is cheap"* (Narasimhan, L22). When agents generate diffs faster than humans can audit them, upfront pragmatic clarification, minimal scoped diffs, and attached verification proof govern real team velocity and trust.

## Evidence Boundaries
- Best-of-N saturation assumes imperfect verifiers; exact executable test suites avoid false-accept ceilings. Optimal clarification cadence depends on task stakes and reversibility.
<!-- DEEP-ENRICHMENT -->
## Code-Level Walkthrough & Systems Synthesis (`L14–L22` + `raw-material/readings/arxiv-papers-digest.json`)
- Bridges OpenHands event-stream sandboxes (`L14`) and deterministic workflow graphs (`L15`) with test-time compute scaling (`L20` `Pass@k`, Parallel-Distill-Refine, Recursive Tournament Voting, fixed-weight harness optimization), reversible state-space tree search (`L21`), and generation-verification asymmetry (`L19` *Completion != Collaboration*, `L22` *How to Trust Your AI Agents*).

## Primary arXiv Literature (Pinned from `raw-material/readings/arxiv-papers-digest.json`)
- **`[2210.02406]` (2022-10-05) Decomposed Prompting** — *Decomposed Prompting: A Modular Approach for Solving Complex Tasks* (Tushar Khot, Harsh Trivedi, Matthew Finlayson): Few-shot prompting is a surprisingly powerful way to use Large Language Models (LLMs) to solve various tasks. However, this approach struggles as the task complexity increases or when the individual reasoning steps of th…
- **`[2205.10625]` (2022-05-21) Least-to-Most Prompting** — *Least-to-Most Prompting Enables Complex Reasoning in Large Language Models* (Denny Zhou, Nathanael Schärli, Le Hou): Chain-of-thought prompting has demonstrated remarkable performance on various natural language reasoning tasks. However, it tends to perform poorly on tasks which requires solving problems harder than the exemplars shown…
- **`[2510.25744]` (2025-10-29) Completion ≠ Collaboration: Scaling Collaborative Effort with Agents** — *Completion $\neq$ Collaboration: Scaling Collaborative Effort with Agents* (Shannon Zejiang Shen, Valerie Chen, Ken Gu): Current evaluations of agents remain centered around one-shot task completion, failing to account for the inherently iterative and collaborative nature of many real-world problems, where human goals are often underspecif…
- **`[2511.19399]` (2025-11-24) DR Tulu** — *DR Tulu: Reinforcement Learning with Evolving Rubrics for Deep Research* (Rulin Shao, Akari Asai, Shannon Zejiang Shen): Deep research agents perform multi-step research to produce long-form, well-attributed answers. However, most open deep research agents are trained on easily verifiable short-form QA tasks via reinforcement learning with…
- **`[2604.16529]` (2026-04-16) Scaling Test-Time Compute for Agentic Coding** — *Scaling Test-Time Compute for Agentic Coding* (Joongwon Kim, Wannan Yang, Kelvin Niu): Test-time scaling has become a powerful way to improve large language models. However, existing methods are best suited to short, bounded outputs that can be directly compared, ranked or refined. Long-horizon coding agen…
- **`[2407.21787]` (2024-07-31) Large Language Monkeys: Scaling Inference Compute with Repeated Sampling** — *Large Language Monkeys: Scaling Inference Compute with Repeated Sampling* (Bradley Brown, Jordan Juravsky, Ryan Ehrlich): Scaling the amount of compute used to train language models has dramatically improved their capabilities. However, when it comes to inference, we often limit models to making only one attempt at a problem. Here, we explo…
- **`[2207.01206]` (2022-07-04) WebShop: Towards Scalable Real-World Web Interaction with Grounded Language Agents** — *WebShop: Towards Scalable Real-World Web Interaction with Grounded Language Agents* (Shunyu Yao, Howard Chen, John Yang): Existing benchmarks for grounding language in interactive environments either lack real-world linguistic elements, or prove difficult to scale up due to substantial human involvement in the collection of data or feedback…
