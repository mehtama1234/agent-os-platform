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
