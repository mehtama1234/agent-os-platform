# Deep Survey: Progressive-Disclosure Skills, Episodic Memory & Affordance Planning (CMU 11-768 L4–L5, A1 Part 1.4)

## Verified Local Sources
- `raw-material/slides/text/lecture-04-memory-and-skills.txt` (46 pages — Episodic memory retrieval ExpeL/Synapse/Agent S, `SKILL.md` progressive disclosure, SkillsBench empirical gains and failure cases, automated skill induction Voyager/DreamCoder/Stitch/LILO, OpenHands PR-review skill loop)
- `raw-material/slides/text/lecture-05-planning.txt` (48 pages — Plans vs. skills, revisable proposals, affordance grounding / SayCan value functions, Plan Mode approval gates)
- `raw-material/assignments/assignment-1/ASSIGNMENT.md` (Part 1.4 — Discover `SKILL.md`, parse YAML frontmatter, expose only name+description until `invoke_skill`)
- `analysis/why-ladder/progressive_disclosure_skills_and_induction.json`
- `analysis/why-ladder/affordance_grounded_planning.json`

## Core Technical Findings (Grounded in Local Files)
1. **Progressive Disclosure (`SKILL.md`, L4 & A1 Part 1.4):** Only compact YAML `name` and `description` metadata live in the base system prompt; full skill instructions and scripts load on demand via `invoke_skill`.
2. **SkillsBench Empirical Tradeoff (L4):** Focused skills lift average pass rate from `33.9%` to `50.5%`, and tasks with `1–3` skills improve more than tasks with `>=4` skills. Crucially, skills still **hurt on 13 of 87 tasks** by displacing a better default strategy.
3. **Automated Skill Induction (L4):** Agents extract reusable parameterized workflows or code functions from verified past trajectories (Voyager, DreamCoder, Stitch, LILO, OpenHands post-PR failure analysis updating `SKILL.md`).
4. **Plans as Revisable Affordance-Grounded Proposals (L5):** A skill is reusable across tasks, whereas a plan is a task-specific proposal that must be grounded against what the environment can currently execute (affordances) and revised as observations arrive.

## Evidence Boundaries
- SkillsBench metrics reflect its 87-task evaluation suite; self-induced skills can codify brittle habits unless gated by outcome verification and human or automated regression checks.
<!-- DEEP-ENRICHMENT -->
## Code-Level Walkthrough (`raw-material/assignments/code/assignment-1/src/assignment/agent/base.py`)
- **`Agent.load_skills(self, skills_path)`:** Scans skill directories for one `SKILL.md` per folder, parses YAML frontmatter (`name`, `description`), and exposes *only* the compact metadata catalog in the system prompt (progressive disclosure). Full procedural bodies stay unloaded until the agent explicitly calls `invoke_skill`, verified by unit tests checking that unloaded skill tokens (e.g., `patch.txt`) never appear in the base prompt.

## Primary arXiv Literature (Pinned from `raw-material/readings/arxiv-papers-digest.json`)
- **`[2210.02406]` (2022-10-05) Decomposed Prompting** — *Decomposed Prompting: A Modular Approach for Solving Complex Tasks* (Tushar Khot, Harsh Trivedi, Matthew Finlayson): Few-shot prompting is a surprisingly powerful way to use AI text models to solve various tasks. However, this approach struggles as the task complexity increases or when the individual reasoning steps of th…
- **`[2310.08560]` (2023-10-12) MemGPT** — *MemGPT: Towards AI Text Models as Operating Systems* (Charles Packer, Sarah Wooders, Kevin Lin): AI text models have reshaped software work, but are constrained by limited context windows, hindering their utility in tasks like extended conversations and document analysis. To enable using context beyond limi…
- **`[2205.10625]` (2022-05-21) Least-to-Most Prompting** — *Least-to-Most Prompting Enables Complex Reasoning in Large Language Models* (Denny Zhou, Nathanael Schärli, Le Hou): Chain-of-thought prompting has demonstrated remarkable performance on various natural language reasoning tasks. However, it tends to perform poorly on tasks which requires solving problems harder than the exemplars shown…
- **`[2409.07429]` (2024-09-11) Agent Workflow Memory (AWM)** — *Agent Workflow Memory* (Zora Zhiruo Wang, Jiayuan Mao, Daniel Fried): Despite the potential of language model-based agents to solve real-world tasks such as web navigation, current methods still struggle with long-horizon tasks with complex action trajectories. In contrast, humans can flex…
- **`[2504.06821]` (2025-04-09) Agent Skill Induction (ASI)** — *Inducing Programmatic Skills for Agentic Tasks* (Zora Zhiruo Wang, Apurva Gandhi, Graham Neubig): To succeed in common digital tasks such as web navigation, agents must carry out a variety of specialized tasks such as searching for products or planning a travel route. To tackle these tasks, agents can bootstrap thems…
- **`[2602.16699]` (2026-02-18) Calibrate-Then-Act** — *Calibrate-Then-Act: Cost-Aware Exploration in AI Text Model Agents* (Wenxuan Ding, Nicholas Tomlin, Greg Durrett): AI text model agents are deployed in environments where they must interact to acquire information. In these scenarios, the agent must reason about inherent cost-uncertainty tradeoffs in how to act, such as when to stop exploring a…
- **`[2204.01691]` (2022-04-04) SayCan** — *Do As I Can, Not As I Say: Grounding Language in Robotic Affordances* (Michael Ahn, Anthony Brohan, Noah Brown): Large language models can encode a wealth of semantic knowledge about the world. Such knowledge could be extremely useful to robots aiming to act upon high-level, temporally extended instructions expressed in natural lan…
