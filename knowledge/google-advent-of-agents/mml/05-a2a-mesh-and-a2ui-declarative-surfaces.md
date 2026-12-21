# Why should assistants share typed cards and screen blueprints instead of raw chat text?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** directory, envelope, sidecar, blueprint, screen, rules

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** When several helpers and a person must work together across different apps, why does plain chat text break down?

Plain chat hides what each helper can do and forces people to read walls of text. A shared directory and a standard envelope let helpers in different languages hand off work cleanly. A sidecar carries extra fields without breaking old rules. For people, streaming a screen blueprint lets the host app draw safe buttons and tables itself. This answer changes when one small helper only sends a short text reply to one person.

## 5-Rung Why-Ladder (Fundamental Limit: Missing Facts)
1. **What changed:** Agents stop exchanging unstructured prose or custom glue code. They adopt Agent2Agent (A2A) with sidecar extensions for cross-framework handoffs, plus A2UI streaming declarative JSONL payloads that host apps render natively.
2. **Why it helps:** Separating agent discovery, typed task envelopes, optional sidecar metadata, and declarative UI descriptions preserves machine-readable structure across language boundaries. It also prevents an untrusted model from executing arbitrary frontend code.
3. **Why that matters:** Flattening capabilities, schemas, and UI state into chat paragraphs drops required facts across mixed stacks, such as Python LangGraph orchestrators calling Go ADK services. Typed envelopes and blueprints preserve every field cleanly.
4. **Simple picture:** A Python planner looks up a Go inventory agent in the shared registry and sends a typed A2A task envelope with a custom sidecar field for cold-chain limits. The Go service streams back an A2UI JSONL blueprint, and the mobile app renders native checkboxes on screen.
5. **What would disprove it:** Test two teams running different agent frameworks that exchange only raw chat text. If they discover capabilities, pass custom fields without breaking older clients, and render interactive micro-apps safely with zero schema errors, this explanation is disproved.

## Layer 2 — Real-World Example, Break Point & Transfer Check
- **Real-world example:** Web services publish OpenAPI schemas for machine-to-machine calls and return JSON payloads that a mobile app renders with native UI widgets instead of raw executable scripts. A2A and A2UI bring that same contract separation to multi-agent systems.
- **Where a Simple Mental Model Breaks Down:** A human teammate can ask a quick clarifying question when a message is vague. Automated cross-language agent services and UI renderers fail immediately or misroute actions if a field schema or component type is malformed.
- **Boundary / counterexample:** Protocol layers add schema negotiation, registry upkeep, and client renderer contracts. For a single local script returning a brief text summary, A2A and A2UI add ceremony without solving a real cross-boundary problem.
- **Transfer puzzle:** A logistics company runs a Python routing planner, a Go warehouse inventory service, and a mobile app for drivers. Drivers need interactive pickup checklists rather than chat paragraphs. One engineer proposes having all three exchange free-form markdown and letting the planner emit raw HTML for the mobile screen. *What facts and safety failures will appear, and which two protocol planes prevent them?*
  - *Strong answer:* Free-form markdown drops typed task contracts between Python and Go, so services need A2A with sidecar extensions for custom shipment fields. Raw HTML mixes untrusted generation with client execution, so the mobile host needs A2UI declarative JSONL rendered natively.
  - *Common misconception:* A stronger language model can parse free-form markdown between services and write safe frontend HTML and JavaScript on the fly without protocol separation.

## Layer 3 — Technical Names & Provenance
- **Technical names:**
  - **A2A (Agent2Agent Protocol):** The standard cross-framework envelope for discovering agents and delegating tasks across languages.
  - **A2A Extensions (Sidecar pattern):** An optional sidecar carrying custom domain data without breaking older A2A clients.
  - **A2UI (Agent-to-User Interface):** Streaming declarative JSONL screen blueprints that the host app renders natively.
  - **Six-Protocol Stack (MCP, A2A, UCP, AP2, A2UI, AG-UI):** Separate rules for tools, agent handoffs, commerce, payment mandates, declarative UI, and app lifecycle.
  - **Agent Registry / Gemini Enterprise:** The shared organizational directory for discovering and governing agents and tools.
- **Source:** `knowledge/google-advent-of-agents/research/deep-surveys/05-a2a-mesh-and-a2ui-declarative-surfaces.md` (SHA-256: `34551d0e72c13129…`)
- **What proof does not establish:** The inspected season indices summarize architecture and capabilities without benchmark tables. They do not establish latency or throughput numbers for A2A 1.0 or JSONL A2UI versus direct gRPC, REST, or plain markdown streaming.
