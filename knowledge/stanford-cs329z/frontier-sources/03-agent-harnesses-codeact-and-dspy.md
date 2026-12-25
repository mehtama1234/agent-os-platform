# Frontier Source Digest 03: Agent Frameworks, Scaffolds, CodeAct, and the Harness Tax

- **Course Anchor:** Stanford CS329Z — Lecture 5 (`lecture05.md`, PDF SHA-256 `51c0176f7956e88339e083c5a404d45fea56af66a5c320aff6e1affd1a454055`, Digest SHA-256 `36752a523dbf6acdc33cd0d722658101c27c97706b993615b355df31dcdbe0b5`), Lecture 6 (`lecture06.md`, Digest SHA-256 `1b3c270673075443ff20dd12735be8f7976cd0dc76d66517da57a3cffbaa74d4`)
- **Pinned arXiv Sources:**
  - `2310.03714` — Khattab et al., *DSPy: Compiling Declarative Language Model Calls into Self-Improving Pipelines* (2023-10-05, Abstract SHA-256 `5c20abe7c967b70bb2a60d4a1b1fc70d69af4e79caafa5cdd95ce1f26024a6d7`)
  - `2402.01030` — Wang et al., `Executable Code Actions Elicit Better LLM Agents` (2024-02-01, Abstract SHA-256 `7e053453816217e97c5909f22f49b67c2a007b69d1148761e0a83017200f035e`)
  - `2405.15793` — Yang et al., *SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering* (2024-05-06, Abstract SHA-256 `ea972f3764419aa209152b1bb8ba9b7d2688da1cb009cbdd4aa62664c263911a`)
  - `2407.16741` — Wang et al., *OpenHands: An Open Platform for AI Software Developers as Generalist Agents* (2024-07-23, Abstract SHA-256 `cb94bd5d52d4abf7ff8511a64ac49d4699c795baa0446cd47e2b79616cc10408`)
- **Inspection Scope:** `selected_sections_read` (ingested CS329Z slide digests + arXiv metadata/abstracts)

## 1. Academia Signal
- **Declarative Pipelines (`2310.03714`):** DSPy replaces hand-crafted prompt strings with typed `Signatures`, composable `Modules`, and metric-driven `Optimizers`. Compiled DSPy pipelines outperform standard few-shot prompting by >25% (GPT-3.5) and >65% (Llama2-13b-chat), and allow 770M T5 / Llama2-13b-chat to compete with expert prompt chains on GPT-3.5.
- **Unified Action Spaces (`2402.01030`, `2405.15793`):** CodeAct consolidates tool calls into executable Python code rather than rigid JSON schemas, achieving up to +20% higher success rate across 17 AI text models while solving tasks in fewer turns via loops and composition. SWE-agent demonstrates that the Agent-Computer Interface (ACI) itself drives major gains (12.5% pass@1 on SWE-bench and 87.7% on HumanEvalFix vs. non-interactive language models).
- **Plan-Then-Execute Compilation (`lecture06.md` Slides 47–52):** ReWOO (`arxiv:2305.18323`) and `LLMCompiler` (`arxiv:2312.04511`) decouple planning from tool execution to cut sequential round-trips and enable parallel execution with dynamic replanning.

## 2. Industrial Lab Signal
- **Minimalist vs. Full-Featured Harnesses (`lecture05.md` Slides 81–88, `lecture06.md` Slides 76–83):** CS329Z contrasts four concrete harnesses:
  - *Mini SWE-Agent*: bash-only tool, linear message history, stateless `subprocess.run`.
  - *OpenHands (`2407.16741`)*: append-only JSON event log on disk, persistent `tmux` session, stuck-loop detector halting after 4 identical action/result repeats.
  - *Pi Agent*: 4 tools (`read`, `write`, `edit`, `bash`), system prompt <1,000 tokens, tree-structured history, progressive disclosure via skill files, zero built-in permission checks.
  - *OpenClaw*: 30-minute heartbeat schedule (`NO_REPLY` when idle), single long-lived gateway, Markdown identity files (`AGENTS.md`, `MEMORY.md`), nightly 3 AM memory consolidation.
- **Harness Tax & Meta-Harness (`lecture05.md` Slides 86–88):** Identical frontier models show large outcome swings across harnesses ("harness tax", Arena AI), motivating automated harness search (`Meta-Harness`, `arxiv:2603.28052`).

## 3. Industry Production Signal
- **Durable Execution & Telemetry (`lecture05.md` Slides 90–122):** Long-running agents require durable workflow engines (Temporal: activities, workflows, task queues, persisted execution history, automatic retries of flaky steps) and trace observability (MLflow, LangSmith, LangFuse).
- **Abstraction Risk (`lecture05.md` Slides 124–130):** Heavy frameworks hide prompt formatting, retries, and state transitions, making failure attribution hard. CS329Z's engineering rule: start with the simplest workflow or minimal harness, inspect raw traces, and only add abstractions justified by custom domain evals.

## 4. Gap Diagnosis & Fundamental Limit
- **Gap Diagnosis:** Teams frequently over-invest in heavyweight multi-layer agent frameworks before measuring where latency and failures actually originate—paying a "harness tax" in extra round-trips, brittle JSON tool wrappers, and opaque state instead of optimizing the action interface (ACI / CodeAct) and execution durability.
- **Fundamental Limit:** `waiting_or_movement` — sequential tool round-trips, repeated context serialization, stateless environment resets, and unbatched orchestration overhead consume wall-clock latency, tokens, and failure budget on every turn.
