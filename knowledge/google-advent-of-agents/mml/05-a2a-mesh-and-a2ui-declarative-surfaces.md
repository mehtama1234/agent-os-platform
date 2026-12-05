# Why should assistants share typed cards and screen blueprints instead of raw chat text?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** directory, envelope, sidecar, blueprint, screen, rules

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** When several helpers and a person must work together across different apps, why does plain chat text break down?

Plain chat hides what each helper can do and forces people to read walls of text. A shared directory and a standard envelope let helpers in different languages hand off work cleanly, while a sidecar carries extra details without breaking old rules. For people, streaming a screen blueprint lets the host app draw safe buttons and tables itself. This answer changes when one small helper only talks to one person with a short text reply.

## 5-Rung Why-Ladder (Fundamental Limit: `information`)
1. **What changed:** Agents stop exchanging unstructured prose or bespoke glue code and instead adopt Agent2Agent (A2A) with sidecar extensions for cross-framework handoffs, plus A2UI streaming declarative JSONL payloads that host apps render natively.
2. **Why it helps:** Separating agent discovery, typed task envelopes, optional sidecar metadata, and declarative UI descriptions preserves machine-readable structure across language boundaries without letting an untrusted model execute arbitrary frontend code.
3. **Why that matters:** It removes the information loss created when capabilities, schemas, and interactive UI state are flattened into ambiguous chat paragraphs across heterogeneous frameworks such as Python LangGraph orchestrators and Go ADK services.
4. **Simple picture:** Instead of shouting a complex shipping order across a noisy warehouse, workers attach a standard packing slip with an optional customs pouch and hand the customer a printed form to check boxes on.
5. **What would disprove it:** If two teams running different agent frameworks can discover each other, exchange custom domain fields without breaking older clients, and render interactive micro-apps safely using only raw unstructured chat text with zero schema errors, the information-plane explanation is disproved.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** A restaurant kitchen using standard printed order tickets between stations (grill, pastry, expediter) and giving diners a structured menu card rather than asking waiters to shout free-form essays.
- **Where the analogy breaks:** Human cooks can ask a quick clarifying question when a paper ticket is smudged, whereas automated cross-language agent services and UI renderers fail immediately or misroute actions if a field schema or component type is malformed.
- **Boundary / counterexample:** Protocol layers add schema negotiation, registry upkeep, and client renderer contracts; for a single local script returning a brief text summary, A2A and A2UI add ceremony without solving a real cross-boundary information bottleneck.
- **Transfer puzzle:** A logistics company has a Python routing planner, a Go warehouse inventory service, and a mobile app where drivers need interactive pickup checklists rather than chat paragraphs. One engineer proposes having all three exchange free-form markdown and letting the planner emit raw HTML for the mobile screen. *What information and safety failures will appear, and which two protocol planes prevent them?*
  - *Strong answer:* Identifies that free-form markdown drops typed task contracts between Python and Go (requiring A2A with sidecar extensions for custom shipment fields) and that raw HTML mixes untrusted generation with client execution (requiring A2UI declarative JSONL rendered natively by the mobile host).
  - *Common misconception:* Assumes a single stronger language model can reliably parse markdown between services and write safe frontend HTML/JS on the fly without protocol separation.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **A2A (Agent2Agent Protocol)** (the standard cross-framework envelope for discovering agents and delegating tasks across languages), **A2A Extensions (Sidecar pattern)** (an optional sidecar carrying custom domain data without breaking older A2A clients), **A2UI (Agent-to-User Interface)** (streaming declarative JSONL screen blueprints that the host app renders natively), **Six-Protocol Stack (MCP, A2A, UCP, AP2, A2UI, AG-UI)** (separate rules for tools, agent handoffs, commerce, payment mandates, declarative UI, and app lifecycle), **Agent Registry / Gemini Enterprise** (the shared organizational directory for discovering and governing agents and tools)
- **Source:** `knowledge/google-advent-of-agents/research/deep-surveys/05-a2a-mesh-and-a2ui-declarative-surfaces.md` (SHA-256: `34551d0e72c13129…`)
- **What proof does not establish:** Does not establish quantitative latency or throughput benchmarks for A2A 1.0 or JSONL A2UI versus direct gRPC/REST or plain markdown streaming, because the inspected season indices summarize architecture and capabilities without benchmark tables.
