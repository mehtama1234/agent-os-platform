# Deep Survey: Vertical Agent Grounding — Coding, GUI & Deep Research (CMU 11-768 L6, L7, L10)

## Verified Local Sources
- `raw-material/slides/text/lecture-06-coding-agents.txt` (82 pages — Code pretraining/infilling, localize-reproduce-edit-verify loop, falsy `retries=0` example, diff vs. full rewrite, `SWE-Gym` / `R2E-Gym`)
- `raw-material/slides/text/lecture-07-computer-use-agents.txt` (94 pages, JY Koh — Computer Use Agents, pixel vs. accessibility/DOM grounding, Observe-Reason-Act over desktop/web GUIs)
- `raw-material/slides/text/lecture-10-deep-research-agents.txt` (124 pages, Akari Asai — Multi-hop deep research loops, offline embedding stores, domain search APIs, citation-grounded synthesis)
- `analysis/why-ladder/coding_localize_edit_verify_loop.json`
- `analysis/why-ladder/computer_use_gui_grounding.json`
- `analysis/why-ladder/deep_research_retrieval_synthesis.json`

## Core Technical Findings (Grounded in Local Files)
1. **Coding Agents (L6):** Software environments provide deterministic compilers and test suites. Reliable coding agents follow **localize → reproduce → targeted diff edit → test-verify** (repairing the faulty condition rather than tampering with the test).
2. **Computer Use Agents (L7):** Live GUIs rarely expose clean APIs. Pixel-only clicking breaks under layout shifts and banners; combining visual screenshots with structured DOM/accessibility trees resolves both unlabeled visual icons and semantic click targets.
3. **Deep Research Agents (L10):** Single-shot search-grounded reading fails on multi-hop technical questions because key search terms are unknown until the first round of documents is read. Iterative query expansion over domain vector stores and web APIs gathers cross-referenced evidence tied to exact citations.
4. **Cross-Domain Pattern:** Across all three verticals, agent reliability is bounded by **observation grounding**—whether the agent's action space and feedback channel carry enough accurate state information to verify progress.

## Evidence Boundaries
- Executable test suites bound coding agents only up to test coverage; accessibility trees are incomplete on canvas apps; multi-hop search still fails if the underlying corpus omits the truth or contains SEO spam.
<!-- DEEP-ENRICHMENT -->
## Code-Level Walkthrough (`raw-material/assignments/code/assignment-1/src/assignment/agent/code_agent.py`)
- **`CodeAgent` Sandbox Execution:** Every shell command runs remotely inside an ephemeral Modal container with `<system_information>` (machine, release, system, version) injected verbatim into the system prompt so the agent grounds environment-specific commands before editing and running `FAIL_TO_PASS` tests.

## Primary arXiv Literature (Pinned from `raw-material/readings/arxiv-papers-digest.json`)
- **`[2511.19399]` (2025-11-24) DR Tulu** — *DR Tulu: Reinforcement Learning with Evolving Rubrics for Deep Research* (Rulin Shao, Akari Asai, Shannon Zejiang Shen): Deep research agents perform multi-step research to produce long-form, well-attributed answers. However, most open deep research agents are trained on easily verifiable short-form QA tasks via reinforcement learning with…
- **`[2604.16529]` (2026-04-16) Scaling Test-Time Compute for Agentic Coding** — *Scaling Test-Time Compute for Agentic Coding* (Joongwon Kim, Wannan Yang, Kelvin Niu): Test-time scaling has become a powerful way to improve large language models. However, existing methods are best suited to short, bounded outputs that can be directly compared, ranked or refined. Long-horizon coding agen…
- **`[2207.01206]` (2022-07-04) WebShop: Towards Scalable Real-World Web Interaction with Grounded Language Agents** — *WebShop: Towards Scalable Real-World Web Interaction with Grounded Language Agents* (Shunyu Yao, Howard Chen, John Yang): Existing benchmarks for grounding language in interactive environments either lack real-world linguistic elements, or prove difficult to scale up due to substantial human involvement in the collection of data or feedback…
- **`[2310.06770]` (2023-10-10) SWE-bench: Can Language Models Resolve Real-World GitHub Issues?** — *SWE-bench: Can Language Models Resolve Real-World GitHub Issues?* (Carlos E. Jimenez, John Yang, Alexander Wettig): Language models have outpaced our ability to evaluate them effectively, but for their future development it is essential to study the frontier of their capabilities. We find real-world software engineering to be a rich,…
- **`[2503.15478]` (2025-03-19) SWEET-RL: Training Multi-Turn AI Text Model Agents on Collaborative Reasoning Tasks** — *SWEET-RL: Training Multi-Turn AI Text Model Agents on Collaborative Reasoning Tasks* (Yifei Zhou, Song Jiang, Yuandong Tian): AI text model agents need to perform multi-turn interactions in real-world tasks. However, existing multi-turn RL algorithms for optimizing AI text model agents fail to perform effective credit assignment over multipl…
- **`[2508.09123]` (2025-08-12) OpenCUA** — *OpenCUA: Open Foundations for Computer-Use Agents* (Xinyuan Wang, Bowen Wang, Dunjie Lu): Vision-language models have demonstrated impressive capabilities as computer-use agents (CUAs) capable of automating diverse computer tasks. As their commercial potential grows, critical details of the most capable CUA s…
- **`[2603.04384]` (2026-03-04) AgentIR** — *AgentIR: Reasoning-Aware Retrieval for Deep Research Agents* (Zijian Chen, Xueguang Ma, Shengyao Zhuang): Deep Research agents are rapidly emerging as primary consumers of modern retrieval systems. Unlike human users who issue and refine queries without documenting their intermediate thought processes, Deep Research agents g…
