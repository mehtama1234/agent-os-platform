# MCP Tool Ergonomics, Structured Errors & OAuth Lifecycles

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:mcp-tool-ergonomics-and-oauth`
- **Kind:** `course_concept`
- **Source:** `raw-material/assignments/fall2026/week2/assignment.md`
- **SHA-256:** `ea590fa307a23f2768067f3bb594432ecb07e14ab9093488fcc4873df2d69651`
- **Inspection scope:** `complete_source_read`

## 5-Rung Why-Ladder

1. **What changed:** Week 2 shifts MCP server design from thin API wrappers to agent-ergonomic contracts: schema-level Literal constraints instead of prose, shaped minimal outputs, structured retryable vs. fatal errors, write-tool brakes (readOnlyHint, dry_run), and cached silent OAuth refresh.
2. **Why it helps:** Because a coding agent only ever sees tool schemas, docstrings, and return payloads, putting constraints into typed schemas prevents silent parameter mismatches, shaping responses avoids flooding the context window with raw vendor JSON, and structured errors let the loop recover without crashing the turn.
3. **Why that matters (`information` limit):** It addresses the waiting_or_movement and information limits simultaneously: raw API dumps waste context bandwidth, while unstructured tracebacks or browser-popup OAuth prompts stall autonomous tool chains mid-flight.
4. **Simple picture:** A control panel for a blindfolded operator replaces a 50-page manual with notched dials that only click into valid stops, short status lights, and a red safety cover over the launch switch.
5. **Disproof test:** If passing raw vendor JSON and Python stack traces to a coding agent produced the same tool-chaining completion rate and token cost as typed schemas, shaped outputs, and structured errors, agent-ergonomic MCP design would add no value.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `shapes`, `labels`, `brakes`, `errors`, `quiet`
- **Question & purpose:** Why does wrapping a web service directly for a coding helper fail even when every API call works by hand?
- **Plain answer:** A helper sees only the input shapes, short labels, and reply text you expose. Raw service dumps bury the needed facts in noise, and raw crash traces stop the work cold. Clear input limits, plain errors that say whether to retry, safety brakes on changes, and quiet sign-in renewal keep the chain moving.
- **Answer-changing condition:** If your written labels ever disagree with the strict input shapes, the helper hits confusing rejections that neither side can fix cleanly.

## MML Layer 2 — Analogy, Boundary & Transfer

- **Familiar situation:** Think of designing a kitchen order ticket with checkboxes for valid toppings instead of a blank line, plus a clear note saying 'out of basil, pick another herb' instead of walking away silently.
- **What the analogy does NOT preserve:** A human cook can walk out and ask a waiter to clarify an odd order, whereas a long-running tool server cannot pop up a browser window for sign-in mid-call and must return structured recovery data.
- **Unfamiliar transfer puzzle:** A data team wraps its warehouse query API for an internal assistant. The wrapper takes free-text SQL flags, dumps 400-column raw JSON rows, and raises raw HTTP 401 exceptions when tokens expire after an hour. The assistant constantly loops and stalls. What four interface fixes solve the root cause?
- **Same mechanism:** Both cases hit the information limit at the tool boundary: unshaped payloads and vague prose schemas force guesswork, while raw exceptions and unhandled token expiry strip the agent of actionable recovery signals.

### Transfer Rubric

- **Strong:** Specifies typed enum/Literal input schemas, shaped minimal output fields, structured retryable vs. fatal error objects, a dry-run or read-only brake on mutations, and cached silent OAuth token refresh with an actionable error if refresh fails.
- **Partial:** Fixes raw JSON output or token caching, but leaves free-text parameters, raw tracebacks, or unguarded write actions in place.
- **Misconception:** Assumes adding longer prose instructions to the system prompt will compensate for raw JSON dumps and crashing tool exceptions.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **Schema-Level Constraints (Literal / Enum)** | Encoding allowed values directly in the tool's typed input schema rather than burying them in prose docstrings. |
| **Write-Tool Brake (readOnlyHint / dry_run)** | Metadata and preview-before-commit controls that stop an agent from mutating external state blindly. |
| **Silent OAuth Refresh** | Caching and renewing expired access tokens in the background without opening an interactive browser during a tool call. |

### Evidence Boundaries

- **Boundaries:** Source specifies the Fall 2026 Week 2 engineering contract and grading rubric; exact token savings depend on the wrapped third-party API payload size.
- **Verification script:** `experiments/run_all.py`
- **Source spans:**
  - week2/assignment.md lines 29-37: Five agent-ergonomics rules—constraints in schema not prose, shaped outputs, structured retryable vs. non-retryable errors, chaining docstrings, and write-tool brakes.
  - week2/assignment.md lines 39-46: Full OAuth 2.0 code exchange with cached tokens, silent refresh, minimal scopes, no committed secrets, and non-blocking mid-session expiry handling.
