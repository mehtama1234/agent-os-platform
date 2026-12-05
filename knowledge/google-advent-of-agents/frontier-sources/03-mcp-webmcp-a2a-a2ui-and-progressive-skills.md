# Frontier Source 03: MCP, WebMCP, A2A, A2UI, and Progressive Skills

- **Primary Ingested Anchors:**
  - `knowledge/google-advent-of-agents/raw-digests/mcp.json` (SHA-256: `c56a0e6f7d391c23c858f4a5228bcf4a0ef1d5adf0343f7899504536e034f374`, `selected_sections_read`)
  - `knowledge/google-advent-of-agents/raw-digests/llms.txt` (SHA-256: `e772fbce69f3457b89201a75011cac522fd3717b1e0684385837db60aa758697`, `complete_source_read`)
  - `knowledge/google-advent-of-agents/raw-digests/s4-day04.md` (SHA-256: `bc586b05fc0572d69218dd2260c141fa05ccf3d95544f86567a8ce603eadd502`, `complete_source_read`)
  - `knowledge/google-advent-of-agents/seasons/season-1-index.md` (SHA-256: `1b3a8d1c6f9cbb1673461faf8c07089cc2e3ec9779758b82887e7078cc9859aa`, `complete_source_read`) — S1 Days 11, 14, 15, 16, 18, 20, 24
  - `knowledge/google-advent-of-agents/seasons/season-2-index.md` (SHA-256: `3ac762d2d324c5f40e185220bbfb20da3556a3d5a7ec301e78b062f92ee10011`, `complete_source_read`) — S2 Days 04, 06, 07, 21, 28, 29, 31
  - `knowledge/google-advent-of-agents/seasons/season-3-index.md` (SHA-256: `5269ca6b29c64bc6be9ea95b82fcfe69628bef9e67b45c8f53f5f048674de437`, `complete_source_read`) — S3 Days 14, 18, 19, 31
- **Fundamental Limit:** `information`

## 1. Core Thesis from Inspected Sources

Advent of Agents treats tool access, inter-agent collaboration, UI rendering, and reusable procedural instructions as **explicit, discoverable protocols** rather than ad-hoc prompt glue:
- **Six-protocol stack (S2 Day 21):** Disambiguates **MCP** (agent-to-tool), **A2A** (agent-to-agent), **UCP** and **AP2** (agent commerce and payment mandates, S3 Day 16), **A2UI** (declarative JSONL agent-to-UI streaming, S1 Day 15, S2 Day 31), and **AG-UI**.
- **WebMCP & Agent-Native Web Discovery (`raw-digests/llms.txt` & `raw-digests/mcp.json`):** The Advent of Agents site itself exemplifies WebMCP discovery via `/.well-known/mcp.json` (schema version `2026-03-01`) and `navigator.modelContext`, exposing typed `webMcpTools` (`search_advent_days`, `get_day_markdown`, `list_seasons`) alongside HTTP content negotiation (`Accept: text/markdown`, `.md` suffix, and bot User-Agent auto-markdown).
- **Progressive Disclosure via `SKILL.md` (S2 Day 06, S2 Day 07, S4 Day 04):** Instead of stuffing every domain instruction into the base system prompt, ADK Skills (`https://github.com/google/skills`) load complex procedural modules only when relevant, structured around five design patterns: **Tool Wrapper, Generator, Reviewer, Inversion, and Pipeline** (S2 Day 07). S4 Day 04 also cites the Google Cloud Developer Plugin (150+ curated skills).
- **Dynamic Governance & Supply-Chain Scanning (S1 Day 18, S2 Day 29, S3 Day 14, S3 Day 18–19):** Hardcoded tool endpoints and unscanned third-party skills introduce credential sprawl and prompt-injection supply-chain risk. Cloud Agent Registry and `ApiRegistry` replace hardcoded URLs with runtime MCP discovery, centralized `AuthProvider` bindings, and CI/CD skill scanning before publication.
- **Cross-Framework A2A Federation (S1 Days 14/16/20/24, S2 Day 28):** A2A 1.0 decouples reasoning from execution—bridging Python LangGraph orchestrators and Go ADK services—with A2A Extensions providing a backward-compatible "Sidecar" pattern for custom payloads.

## 2. Three-Lens Synthesis

### Academia Signal
Tool-augmented language model research shows that dumping dozens of tool schemas and long procedural manuals into context degrades tool-selection accuracy and increases token cost. Formalizing discovery, typed input schemas, and on-demand skill loading reduces prompt entropy and isolates interface contracts from model weights.

### Industrial Lab Signal
Google Cloud's protocol suite standardizes each boundary separately: MCP/WebMCP for tools and web surfaces, `SKILL.md` for progressive procedural context, A2A 1.0 for cross-framework agent delegation, and A2UI for streaming declarative UIs without letting agents inject raw executable frontend code.

### Industry Production Signal
Enterprises face "tool friction" (S1 Day 18): scattered API keys, hardcoded STDIO/HTTP MCP servers, schema drift, and poisoned community skills (S3 Day 14, companion perspective by Owain Lewis in `raw-digests/mcp.json`). Production adoption requires centralized registries, schema pinning, and CI scanning prior to runtime binding.

## 3. Gap Diagnosis
While open protocols (WebMCP, `SKILL.md`, A2A, A2UI) dramatically lower integration friction, **dynamic discovery expands the untrusted input surface**. Loading remote tool descriptions, web context, or third-party `SKILL.md` files without cryptographic pinning and CI scanning turns protocol interoperability into an indirect prompt-injection vector.

## 4. Evidence Boundaries
- WebMCP tool schemas and content-negotiation flags are directly inspected from `raw-digests/mcp.json` (lines 1–79) and `raw-digests/llms.txt` (lines 1–6).
- `google/skills` and 150+ curated developer plugin skills are cited directly from `raw-digests/s4-day04.md` (lines 75–76).
- Individual Season 1–3 day bodies beyond their index summaries and `mcp.json` metadata were not fetched in full.
