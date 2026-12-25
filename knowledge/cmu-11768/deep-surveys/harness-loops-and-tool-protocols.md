# Deep Survey: Harness Loops, Typed Tool Protocols & CodeAct (CMU 11-768 L1–L2, A1)

## Verified Local Sources
- `raw-material/slides/text/lecture-01-agents.txt` (39 pages — Agent loop, harness vs. AI text model training)
- `raw-material/slides/text/lecture-02-tool-use.txt` (60 pages — Tool definitions, chat-template encoding, stack-based grammar-constrained output, programmatic tool calling)
- `raw-material/assignments/assignment-1/ASSIGNMENT.md` (Parts 1.1–1.3 and Part 3 — `Agent.build_prompt`, `Agent.run`, parallel tool calls with recoverable error observations, sandboxed `ChessAgent` + `run_python`)
- `analysis/why-ladder/harness_vs_weights_loop.json`
- `analysis/why-ladder/tool_protocols_and_constrained_decoding.json`

## Core Technical Findings (Grounded in Local Files)
1. **Harness-First Migration (L1):** Agents pair a language model with an outer observe-think-act loop (`ReAct`). Builders solve failures in the harness first (minutes of code edits) and absorb recurring patterns into model weights later when training compute is justified.
2. **Syntactic Boundaries via Constrained Output (L2):** Tool calls cross the boundary from free-form text pieces to typed tool interfaces. Stack-based grammar masks track nested brackets and quotes across subword text pieces (where one piece can cross multiple syntax symbols). Lecture 2 states explicitly: *"Constraints ensure form—not truth, permissions, tool choice, or task success."*
3. **Recoverable Tool Errors & Parallel Dispatch (A1 Part 1.3):** Rather than crashing the run on malformed JSON or unknown tool names, the harness converts tool-parsing errors into structured `tool` observations so the model can self-correct on the next turn.
4. **Code as a Meta-Tool (L2, A1 Part 3):** Programmatic tool calling (`CodeAct` / sandboxed `run_python` in `ChessAgent`) composes loops, filtering, and multi-tool orchestration inside one sandboxed execution turn, cutting round-trip latency and intermediate token bloat.

## Evidence Boundaries
- Grammar masks enforce syntax only and require cached CPU stack work overlapped with GPU inference; they never verify factual truth or authorization.
- Harness loops cannot substitute for base model capability when the model cannot follow simple tool feedback.
<!-- DEEP-ENRICHMENT -->
## Code-Level Walkthrough (`raw-material/assignments/code/assignment-1/`)
- **`src/assignment/agent/base.py` (`Agent`):**
  - `Agent.run(self)` implements the domain-agnostic ReAct loop: calls `build_prompt()`, invokes `query_language_model()`, dispatches `execute_tool_calls(tool_calls)`, enforces `step_limit` (`StepLimitError`), and guarantees trajectory saving + Modal sandbox teardown (`auto_stop_environment`) in a `finally` block so leaked sandboxes never burn credits.
  - `format_tool_output(output)` wraps terminal stdout/stderr/exit-code into a compact tagged observation instead of dumping raw shell noise.
- **`src/assignment/agent/code_agent.py` (`CodeAgent`):**
  - Inherits `Agent` without duplicating the ReAct loop; overrides `execute_tool_calls()` strictly for `execute` and `send_message` inside the remote Modal sandbox, returning malformed JSON or unknown-tool errors as recoverable `tool` messages.

## Primary arXiv Literature (Pinned from `raw-material/readings/arxiv-papers-digest.json`)
- **`[2403.15452]` (2024-03-18) What Are Tools Anyway?** — *What Are Tools Anyway? A Survey from the Language Model Perspective* (Zhiruo Wang, Zhoujun Cheng, Hao Zhu): Language models (LMs) are powerful yet mostly for text generation tasks. Tools have substantially enhanced their performance for tasks that require complex skills. However, many works adopt the term "tool" in different w…
- **`[2210.03629]` (2022-10-06) ReAct** — *ReAct: Synergizing Reasoning and Acting in Language Models* (Shunyu Yao, Jeffrey Zhao, Dian Yu): While AI text models have demonstrated impressive capabilities across tasks in language understanding and interactive decision making, their abilities for reasoning (e.g. chain-of-thought prompting) and act…
- **`[2411.15100]` (2024-11-22) XGrammar** — *XGrammar: Flexible and Efficient Structured Generation Engine for Large Language Models* (Yixin Dong, Charlie F. Ruan, Yaxing Cai): The applications of AI text model agents are becoming increasingly complex and diverse, leading to a high demand for structured outputs that can be parsed into code, structured function calls, and embodied agent commands. These de…
- **`[2302.04761]` (2023-02-09) Toolformer** — *Toolformer: Language Models Can Teach Themselves to Use Tools* (Timo Schick, Jane Dwivedi-Yu, Roberto Dessì): Language models (LMs) exhibit remarkable abilities to solve new tasks from just a few examples or textual instructions, especially at scale. They also, paradoxically, struggle with basic functionality, such as arithmetic…
- **`[2402.01030]` (2024-02-01) CodeAct** — *Executable Code Actions Elicit Better AI Text Model Agents* (Xingyao Wang, Yangyi Chen, Lifan Yuan): AI text model agents, capable of performing a broad range of actions, such as invoking tools and controlling robots, show great potential in tackling real-world challenges. AI text model agents are typically prompted…
- **`[2406.12045]` (2024-06-17) τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains** — *$τ$-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains* (Shunyu Yao, Noah Shinn, Pedram Razavi): Existing benchmarks do not test language agents on their interaction with human users or ability to follow domain-specific rules, both of which are vital for deploying them in real world applications. We propose $τ$-benc…
