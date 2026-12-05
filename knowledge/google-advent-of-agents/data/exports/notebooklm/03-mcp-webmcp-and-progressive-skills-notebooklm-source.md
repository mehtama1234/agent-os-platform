# google-advent-of-agents — MCP, WebMCP, and Progressive Skills

# Deep Survey 03: MCP, WebMCP, and Progressive Skills (`SKILL.md`)

- **Theme ID:** `03-mcp-webmcp-and-progressive-skills`
- **Fundamental Limit:** `information`
- **Primary Ingested Sources:**
  - `knowledge/google-advent-of-agents/raw-digests/mcp.json` (SHA-256: `c56a0e6f7d391c23c858f4a5228bcf4a0ef1d5adf0343f7899504536e034f374`, `selected_sections_read`)
  - `knowledge/google-advent-of-agents/raw-digests/llms.txt` (SHA-256: `e772fbce69f3457b89201a75011cac522fd3717b1e0684385837db60aa758697`, `complete_source_read`)
  - `knowledge/google-advent-of-agents/raw-digests/s4-day04.md` (SHA-256: `bc586b05fc0572d69218dd2260c141fa05ccf3d95544f86567a8ce603eadd502`, `complete_source_read`)
  - `knowledge/google-advent-of-agents/seasons/season-1-index.md` (SHA-256: `1b3a8d1c6f9cbb1673461faf8c07089cc2e3ec9779758b82887e7078cc9859aa`, `complete_source_read`) — S1 Days 11 & 18
  - `knowledge/google-advent-of-agents/seasons/season-2-index.md` (SHA-256: `3ac762d2d324c5f40e185220bbfb20da3556a3d5a7ec301e78b062f92ee10011`, `complete_source_read`) — S2 Days 04, 06, 07, 21, 29
  - `knowledge/google-advent-of-agents/seasons/season-3-index.md` (SHA-256: `5269ca6b29c64bc6be9ea95b82fcfe69628bef9e67b45c8f53f5f048674de437`, `complete_source_read`) — S3 Days 14, 18, 19

## 1. Problem Statement: Tool Friction and Context Bloat
Season 1 Day 18 states the enterprise reality directly: *"The biggest friction in enterprise agent development isn't the model—it's the tools."* Connecting an agent to dozens of internal APIs, web apps, and team playbooks creates two compounding bottlenecks:
1. **Integration & credential sprawl:** Hardcoding tool URLs, custom wrappers, and scattered API keys breaks whenever endpoints rotate or permissions change (S3 Day 19).
2. **Prompt bloat:** Loading every tool schema and every domain runbook into the base system prompt wastes tokens and causes the model to mis-select tools or overlook critical rules (S2 Day 06).

## 2. Standardizing the Tool Boundary: MCP, WebMCP, and Registries
Across Seasons 1–4, Google Cloud standardizes tool access around three layers:
- **Python Functions & MCP Servers (S1 Day 11, S2 Day 04, S4 Day 04 `03:37`):** Expose local actions (editing files, running tests) as typed Python functions and external systems (Linear, GitHub PRs, build logs, BigQuery, Google Workspace) through Model Context Protocol (MCP) servers.
- **WebMCP & Agent-Native Web Discovery (`raw-digests/mcp.json` & `raw-digests/llms.txt`):** Websites publish a machine-readable manifest at `/.well-known/mcp.json` (schema version `2026-03-01`) alongside `navigator.modelContext` in the browser and HTTP markdown content negotiation (`Accept: text/markdown`, `.md` URL suffix, bot User-Agent auto-markdown). In `raw-digests/mcp.json`, this exposes typed `webMcpTools` (`search_advent_days`, `get_day_markdown`, `list_seasons`) directly without fragile HTML scraping.
- **Dynamic Governance via Agent Registry & `ApiRegistry` (S1 Day 18, S2 Day 29, S3 Days 18–19):** Replace hardcoded MCP URLs and local secrets with runtime discovery through Cloud Agent Registry and centralized `AuthProvider` bindings so admins approve and revoke tools from one control plane.

## 3. Progressive Disclosure with `SKILL.md` (`google/skills`)
Even with clean tool schemas, agents need procedural instructions for recurring workflows. Season 2 Days 06–07 and Season 4 Day 04 (`https://github.com/google/skills`, plus 150+ curated skills in the Google Cloud Developer Plugin) solve prompt bloat with **progressive disclosure**:
- The agent sees only short skill names and triggers at startup.
- When a task matches a trigger, the harness loads the full `SKILL.md` instructions on demand.
- Season 2 Day 07 codifies five structural `SKILL.md` patterns: **Tool Wrapper, Generator, Reviewer, Inversion, and Pipeline**.

## 4. Supply-Chain Security: Skill Scanning & Schema Pinning
Dynamic discovery introduces a new attack surface: a poisoned third-party `SKILL.md` or mutated remote MCP tool description can smuggle hidden prompt injections or data-exfiltration instructions. Season 3 Day 14 (*Skill Scanning*) and Owain Lewis's companion perspective (`raw-digests/mcp.json`, lines 460–484) mitigate this by:
- Scanning `SKILL.md` packages in CI/CD before publishing to Agent Registry.
- Pinning MCP tool schemas and verifying manifests before runtime loading to prevent supply-chain drift and STDIO command injection.

## 5. Mechanism & Fundamental Limit (`information`)
- **What changes:** Tools move from ad-hoc HTML scraping and hardcoded endpoints to typed MCP/WebMCP manifests, while procedural instructions move from monolithic system prompts into progressively disclosed `SKILL.md` modules.
- **Why it helps:** The model receives exact typed parameter schemas instead of noisy DOM markup, and loads only the procedural rules needed for the active task rather than crowding its context window with irrelevant manuals.
- **Why it bottoms out at `information`:** Both typed tool contracts and progressive skill disclosure raise the signal density of the context window—delivering the exact schema and instructions required at the moment of action without drowning the model in unused specifications.

## 6. Failure Modes & Boundaries
- **Trigger mismatch:** If a skill's short description is vague, the agent fails to load the `SKILL.md` when needed (false negative) or loads the wrong skill (false positive).
- **Unpinned dynamic manifests:** Fetching remote `/.well-known/mcp.json` or community skills without CI scanning and schema pinning opens an indirect prompt-injection channel.
- **Over-fragmentation:** Splitting tightly coupled instructions across too many micro-skills increases tool-call round-trips before work starts.

## 7. Evidence Boundaries
- Grounded directly in `raw-digests/mcp.json` (lines 1–79, 448–485, 529–555), `raw-digests/llms.txt` (lines 1–6), `raw-digests/s4-day04.md` (lines 45, 56, 75–76), and Season 1–3 index summaries.
- Exact token-reduction percentages for progressive disclosure depend on skill library size and are not numerically reported in the ingested digests.

---

# MCP, WebMCP, and Progressive Skills

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** menu, guides, clutter, check, labels

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why does handing an assistant a giant wall of manuals and web pages make it pick the wrong tool when a neat menu and on-demand guides work?

Loading every manual and messy web page at once creates clutter that hides the right action. A clean tool menu with clear labels lets the assistant load detailed guides only when needed, after a safety check scans them first. This answer changes when an assistant only ever uses two fixed local actions with short rules.

## 5-Rung Why-Ladder (Fundamental Limit: `information`)
1. **What changed:** Tool integrations moved from brittle HTML scraping and hardcoded URLs to typed MCP/WebMCP manifests (`/.well-known/mcp.json`, `navigator.modelContext`), while long system prompts moved to progressively disclosed `SKILL.md` modules vetted by CI skill scanning and Agent Registry.
2. **Why it helps:** Typed schemas give the model exact parameter names instead of noisy webpage markup, progressive disclosure loads only the skill instructions matching the active task, and CI scanning strips hidden prompt injections before skills enter the registry.
3. **Why that matters:** Packing dozens of tool definitions and full manuals into every prompt crowds out task information and raises mis-selection errors; typed menus and on-demand guides keep the context window focused on exact, verified information.
4. **Simple picture:** Think of a repair shop with a labeled pegboard of tools and a tabbed binder where you open only the brake chapter when fixing brakes, after a manager inspects new pages for bad instructions.
5. **What would disprove it:** Compare an agent given 50 full manuals plus raw HTML pages against the same agent using typed WebMCP schemas and progressive `SKILL.md` loading; if tool-call validity and token cost are identical, progressive menus add no benefit.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** A pilot uses a short index card to locate the exact emergency checklist tab rather than reading the entire aircraft manual from page one during a flight.
- **Where the analogy breaks:** An aircraft manual is locked and pre-printed before takeoff, whereas remote WebMCP manifests and third-party skills can change online and smuggle malicious instructions unless schemas are pinned and scanned in CI.
- **Boundary / counterexample:** If skill labels are vague, the agent misses the right guide or loads the wrong one; if remote manifests or community skills are loaded without CI scanning and schema pinning, they become an indirect prompt-injection channel.
- **Transfer puzzle:** A company lets its internal coding assistant auto-download community workflow markdown files from public GitHub repos at runtime without scanning them or pinning versions. *What security failure can occur even if the company's own code is clean, and what gate is missing?*
  - *Strong answer:* Predicts that a modified public markdown guide can smuggle hidden prompt injections or data-exfiltration tool calls into the agent's context, and names CI/CD skill scanning, schema/version pinning, and publishing only vetted skills to an internal registry.
  - *Common misconception:* Assumes markdown guides are passive documentation and cannot alter agent tool behavior.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **Model Context Protocol (MCP) & WebMCP** (the standard typed tool menu published by servers or websites at `/.well-known/mcp.json` and `navigator.modelContext`), **Progressive Disclosure (`SKILL.md`)** (loading only short skill labels at startup and opening full step-by-step guides on demand), **Cloud Agent Registry & `ApiRegistry`** (the central catalog that replaces hardcoded tool URLs with governed runtime discovery and auth bindings), **CI/CD Skill Scanning** (the automated safety check that blocks hidden prompt injections and data exfiltration before a skill is published)
- **Source:** `raw-digests/mcp.json` (SHA-256: `c56a0e6f7d391c23…`)
- **What proof does not establish:** The inspected manifest and indexes verify the WebMCP schema structure and governance workflow, but do not publish controlled token-savings benchmarks across skill-library sizes.
