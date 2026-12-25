# Coding Agent Loop & HTTP Trace Dissection

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:coding-agent-loop-and-trace-dissection`
- **Kind:** `course_concept`
- **Source:** `raw-material/assignments/fall2026/week1/assignment.md`
- **SHA-256:** `690229137e566f4bd81ee591c71711ca6a965a089a2a5eb518d6a030d47e0ff8`
- **Inspection scope:** `complete_source_read`

## Deep Why Chain: From Symptom to Root Limit

1. **What changed:** CS146S Fall 2026 replaced introductory prompting lectures with a 200-line coding agent loop. In Week 1, students use a reverse proxy (`mitmweb`) to capture live `POST /v1/messages` traffic from Claude Code. They directly dissect system prompts, mid-turn `<system-reminder>` injections, tool lists, and recovery turns.
2. **Why it helps:** Reading the exact JSON payloads sent over the wire separates model behavior from harness scaffolding. It exposes reminder injections, tool descriptions acting as guardrails, and task-state replay. Developers can then fix the actual control loop instead of guessing at hidden behavior.
3. **Why that matters (**Missing Facts** limit):** It removes the **Missing Facts** bottleneck of treating a production coding agent as an opaque chat box. Every failure in tool selection or error recovery leaves a concrete trace in messages, tool schemas, and response turns.
4. **Simple picture:** Instead of guessing why a coding agent called the wrong tool from its final reply, you inspect the raw HTTP log of every prompt, tool schema, and tool response sent on each turn.
5. **Disproof test:** Suppose two coding agents with identical base models behaved identically regardless of system-prompt structure, tool schemas, and mid-turn reminders. Or suppose inspecting raw HTTP traces never surfaced harness bugs hidden by chat transcripts. Then trace dissection would not explain agent behavior.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `notes`, `hidden`, `steps`, `wire`, `order`
- **Question & purpose:** When a coding helper goes off track, why is watching only its chat replies not enough to see what broke?
- **Plain answer:** A chat screen hides most of what the helper actually reads. Behind the scenes, the app sends long notes, tool lists, and fresh reminders over the wire on every turn. Watching those hidden steps in exact order shows whether the mistake came from bad instructions or a bad choice.
- **Answer-changing condition:** Capturing raw wire traffic also records secrets, tokens, and private source files, so you must sanitize every excerpt before sharing or committing it.

## MML Layer 2 — Real-World Example, Boundary & Transfer

- **Real-world example:** A developer sees Claude Code repeatedly ignore a local test script. Capturing the `POST /v1/messages` wire trace reveals a mid-turn `<system-reminder>` and a truncated tool output that never appeared in the terminal UI.
- **Where a Simple Mental Model Breaks Down:** A standard API log reflects deterministic server code. An AI text model coding agent re-reads a growing conversation history every turn and can still take different paths even on the exact same trace prefix.
- **Unfamiliar transfer puzzle:** An automated customer-refund bot occasionally issues duplicate credits during busy hours, yet its chat transcript looks polite and normal. Support engineers keep tweaking the greeting text with no effect. What should they capture and inspect first, and what risk must they guard against when saving those captures?
- **Same mechanism:** Both cases hit the **Missing Facts** limit. The visible chat hides the structured tool calls, retry payloads, and system reminders sent between the app harness and the model. Meanwhile, raw captures can expose sensitive user credentials or payment data.

### Transfer Rubric

- **Strong:** Recommends intercepting the raw API request and response payloads (system blocks, tool schemas, tool results, and retry turns) to separate harness bugs from model errors. Labels findings as observed vs. inferred and mandates redacting customer secrets before storing captures.
- **Partial:** Suggests logging tool calls behind the chat UI, but misses either the role of injected system reminders and prompt structure or the credential-leak risk of raw trace files.
- **Misconception:** Assumes rewriting the visible greeting prompt will fix duplicate refunds without checking the underlying API calls and tool-execution loop.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **Reverse-Proxy Trace Capture (mitmweb)** | Routing local API calls through an inspection proxy to record exact JSON request and response bodies. |
| **Mid-Turn <system-reminder> Injection** | Extra control notes inserted into the message stream during a long session so rules stay fresh near the end of context. |
| **[OBSERVED] vs. [INFERRED] Evidence Tagging** | Marking whether a claim points to an exact captured message turn or is reasoned from definitions without direct observation. |

### Evidence Boundaries

- **Boundaries:** Assignment instructions specify the dissection method and rubric for Fall 2026 Week 1; they do not publish a specific proprietary Claude Code system prompt.
- **Verification script:** `experiments/run_all.py`
- **Source spans:**
  - week1/assignment.md lines 5-11: Reverse-proxy capture of live Claude Code POST /v1/messages requests to dissect system prompt, tool schemas, and recovery.
  - week1/assignment.md lines 76-84: Sanitization rule warning that HTTP headers and tool results inside request bodies contain secrets and .env data.
  - week1/assignment.md lines 97-119: Dissection of mid-turn <system-reminder> blocks, exact tool counts (built-in vs. MCP vs. deferred), and mandatory [OBSERVED]/[INFERRED] labeling.
