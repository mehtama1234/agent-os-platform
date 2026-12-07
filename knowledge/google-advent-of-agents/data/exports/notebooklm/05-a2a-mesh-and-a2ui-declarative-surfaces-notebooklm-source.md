# google-advent-of-agents — Why should assistants share typed cards and screen blueprints instead of raw chat text?

# Deep Survey 05: A2A Mesh, Protocol Disambiguation, and A2UI Declarative Surfaces

- **Knowledge Base:** Google Cloud Advent of Agents (Seasons 1–4, Dec 2025 – Dec 2026)
- **Primary Inspected Sources:**
  - `knowledge/google-advent-of-agents/seasons/season-1-index.md` (`sha256`: `1b3a8d1c6f9cbb1673461faf8c07089cc2e3ec9779758b82887e7078cc9859aa`) — Days 14, 15, 16, 19, 20, 24
  - `knowledge/google-advent-of-agents/seasons/season-2-index.md` (`sha256`: `3ac762d2d324c5f40e185220bbfb20da3556a3d5a7ec301e78b062f92ee10011`) — Days 21, 28, 31
  - `knowledge/google-advent-of-agents/seasons/season-3-index.md` (`sha256`: `5269ca6b29c64bc6be9ea95b82fcfe69628bef9e67b45c8f53f5f048674de437`) — Days 18, 19, 31
  - `knowledge/google-advent-of-agents/raw-digests/llms.txt` (`sha256`: `e772fbce69f3457b89201a75011cac522fd3717b1e0684385837db60aa758697`)

---

## 1. Executive Synthesis: The Information Boundary in Multi-Agent & Human-Agent Systems

As agentic systems grow beyond a single framework and a plain text chat window, they run directly into an **information** limit: unstructured prose and framework-specific glue drop machine-readable metadata about what an agent can do, what typed inputs/outputs it expects, and how a human can interact with its results.

Across Seasons 1–3 of Google Cloud's *Advent of Agents*, this information bottleneck is addressed by separating three distinct communication planes rather than overloading one chat stream:
1. **Agent-to-Tool plane (MCP / WebMCP / Cloud API Registry):** Standardizes how a single agent discovers and invokes external tools and services (S1 Day 11, S1 Day 18, S2 Day 04, S3 Day 19).
2. **Agent-to-Agent mesh plane (A2A + A2A Extensions):** Standardizes cross-framework, cross-language discovery, task delegation, and typed sidecar payloads between autonomous agents (S1 Days 14, 16, 20, 24; S2 Day 28; S3 Day 31).
3. **Agent-to-User declarative surface plane (A2UI / AG-UI):** Decouples UI specification from client rendering by streaming declarative JSONL payloads that host applications render natively (S1 Day 15; S2 Days 21, 31).

---

## 2. The Agent2Agent (A2A) Mesh: Discovery, Decoupling, and Sidecar Extensions

### 2.1 Cross-Framework & Cross-Language Interoperability
- **Connecting heterogeneous agents (S1 Day 14, *Connecting Agents with A2A*):** Introduces the Agent2Agent (A2A) Protocol to connect agents across different teams, frameworks, and programming languages, with native support in Google's Agent Development Kit (ADK).
- **Framework-agnostic adoption (S1 Day 16, *LangGraph + A2A*; S1 Day 24, *A2A-ify Anything*):** Demonstrates that A2A is not locked to ADK. Using the Agent Starter Pack, LangGraph agents gain A2A discoverability (S1 Day 16), and existing ADK or LangGraph samples can be wrapped with A2A capabilities via a single flag (S1 Day 24).
- **Decoupling reasoning from execution (S2 Day 28, *A2A Protocol: Decoupling Reasoning from Execution*):** Uses the universal A2A 1.0 protocol to separate the reasoning engine from execution runtimes—specifically bridging a **Python LangGraph orchestrator** and a **Go ADK service**. Instead of rewriting services into one language, each runtime exposes a uniform A2A contract.

### 2.2 Strict Core Schema + Flexible Sidecar Extensions
- **Preserving backward compatibility (S1 Day 20, *A2A Extensions: The Flexible Sidecar for Custom Data*):** A strict core protocol prevents ambiguity during cross-team handoffs, but real enterprise workflows require domain-specific metadata. **A2A Extensions** solve this tension with a **"Sidecar" pattern**: custom data rides alongside the core A2A envelope without breaking backward compatibility for agents that only understand the base protocol.

### 2.3 Organizational Discovery and Fleet Composition
- **Enterprise registration (S1 Day 19, *Register to Gemini Enterprise*; S3 Day 18, *Agent Registry: Single Source of Truth for Agents & Tools*):** Individual A2A endpoints become an organizational mesh when registered in Gemini Enterprise and Agent Registry, providing a centralized directory to discover, connect, and govern agents, MCP servers, Skills, and endpoints.
- **Autonomous fleet synthesis (S3 Day 31, *Halloween Finale: The Autonomous Night Watch*):** Combines ADK, A2A, WebMCP, and Cloud Run into a self-monitoring autonomous engineering fleet where specialized agents coordinate over standard protocols rather than bespoke RPC glue.

---

## 3. Protocol Disambiguation: Six Protocols Working Together

In **S2 Day 21 (*Developer's Guide to AI Agent Protocols*)**, the curriculum explicitly disambiguates **six protocols** and shows how they compose in a production supply-chain agent built with ADK:

| Protocol | Boundary / Role | What Information It Preserves |
| :--- | :--- | :--- |
| **MCP** | Agent ↔ Tool / Data | Standard tool schemas, invocations, and external context (also extended to browser/web via WebMCP in S3 Day 31). |
| **A2A** | Agent ↔ Agent | Cross-framework agent discovery, task delegation, and sidecar extensions (S1 Days 14, 20; S2 Day 28). |
| **UCP** | Agent ↔ Commerce / Merchants | Structured merchant catalog and shopping interactions (also paired with AP2 in S3 Day 16). |
| **AP2** | Agent ↔ Payment Mandates | Explicit payment authorization and cart mandates so funds move only on user-approved carts (S3 Day 16). |
| **A2UI** | Agent ↔ Declarative UI Surface | Streaming JSONL UI definitions decoupled from host rendering (S1 Day 15; S2 Day 31). |
| **AG-UI** | Agent ↔ Application UI Lifecycle | Real-time frontend/application protocol bridging agent execution events to interactive clients (S2 Day 21). |

Separating these six concerns prevents protocol overload: an agent does not have to smuggle payment approvals, UI widgets, and cross-service RPC calls inside raw markdown paragraphs.

---

## 4. A2UI: Decoupling UI Definition from Rendering via Streaming JSONL

### 4.1 Breaking the Chat-Box Ceiling Safely
- **Declarative JSONL payloads (S1 Day 15, *Introducing A2UI*):** A2UI (Agent-to-User Interface) is an open project that enables agents to stream dynamic, generative user interfaces as **JSONL payloads**. Crucially, it **decouples UI definition from rendering**: the agent emits structured declarative descriptions of components and state updates, while the host client renders them using its own trusted native component library.
- **Native micro-apps in enterprise hosts (S2 Day 31, *A2UI & A2A: Building the Dog Weather App*):** Combines A2A and A2UI to transform static text responses into interactive micro-apps rendered natively inside Gemini Enterprise.

### 4.2 Why Declarative Surfaces Beat Raw Text and Raw HTML/JS
1. **Vs. Plain Chat Text:** Plain text forces users to parse structured options, tables, and multi-field forms manually and reply in ambiguous prose, discarding structured state on every turn.
2. **Vs. Agent-Generated Executable Code (HTML/JS):** Letting an untrusted model emit arbitrary client-side scripts creates a severe security and styling boundary problem. Streaming declarative JSONL lets the host application enforce its own component catalog, accessibility rules, theme, and execution safety while still giving the agent dynamic layout control.

---

## 5. Evidence Boundaries & Open Tensions

1. **Inspection scope:** This survey is grounded in the exact episode titles, summaries, and protocol taxonomies recorded in `seasons/season-1-index.md`, `seasons/season-2-index.md`, `seasons/season-3-index.md`, and `raw-digests/llms.txt` (`selected_sections_read` relative to the upstream full day-by-day markdown pages not mirrored locally for Seasons 1–3).
2. **Protocol overhead vs. single-agent simplicity:** A2A and A2UI add schema negotiation, registry maintenance, and client renderer contracts. For a single-team script talking only to one local tool and returning a short text answer, the protocol boundary provides little benefit until cross-framework delegation or rich structured user interaction is needed.
3. **What the source does not establish:** The inspected season indices do not publish quantitative latency benchmarks comparing A2A 1.0 + JSONL A2UI against direct REST/gRPC or raw markdown streaming, nor do they quantify adoption rates across non-Google enterprise hosts.

---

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
