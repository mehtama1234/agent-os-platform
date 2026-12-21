# MCP, WebMCP, and Progressive Skills

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** menu, guides, clutter, check, labels

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why does handing an assistant a giant wall of manuals and web pages make it pick the wrong tool when a neat menu and on-demand guides work?

Loading every manual and messy web page at once creates clutter that hides the right action. A clean tool menu with clear labels lets the assistant open detailed guides only when needed. Before any guide enters the menu, an automated safety check scans it first. This answer changes when an assistant only uses two fixed local actions with short rules.

## 5-Rung Why-Ladder (Fundamental Limit: Missing Facts)
1. **What changed:** Tool integrations moved from brittle HTML scraping and hardcoded URLs to typed MCP and WebMCP manifests (`/.well-known/mcp.json`, `navigator.modelContext`). Long system prompts moved to progressively loaded `SKILL.md` modules vetted by CI scanning and Agent Registry.
2. **Why it helps:** Typed schemas give the model exact parameter names instead of noisy webpage markup. Progressive loading brings in only the skill instructions matching the active task. CI scanning strips hidden prompt injections before skills enter the registry.
3. **Why that matters:** Packing dozens of tool definitions and full manuals into every prompt crowds out task facts and raises tool-selection errors. Typed menus and on-demand guides keep the context window focused on exact, verified facts.
4. **Simple picture:** At startup, the agent sees only a short list of skill titles and typed tool parameters. When a user asks for a database migration, the agent loads the migration `SKILL.md` from the vetted registry and calls the exact typed tool.
5. **What would disprove it:** Compare an agent given 50 full manuals plus raw HTML pages against one using typed WebMCP schemas and progressive `SKILL.md` loading. If tool-call validity and token cost are identical, progressive menus add no benefit.

## Layer 2 — Real-World Example, Break Point & Transfer Check
- **Real-world example:** A package manager downloads a small index of package names and versions first, then fetches the full archive only for the exact library a project requests after checking its hash. Progressive skills apply that same on-demand loading and verification pattern to agent instructions.
- **Where a Simple Mental Model Breaks Down:** A static local manual never changes after it is printed. Remote WebMCP manifests and third-party skills can change online and smuggle malicious instructions unless schemas are pinned and scanned in CI.
- **Boundary / counterexample:** If skill labels are vague, the agent misses the right guide or loads the wrong one. If remote manifests or community skills load without CI scanning and schema pinning, they become an indirect prompt-injection channel.
- **Transfer puzzle:** A company lets its internal coding assistant auto-download community workflow markdown files from public GitHub repos at runtime without scanning them or pinning versions. *What security failure can occur even if the company's own code is clean, and what gate is missing?*
  - *Strong answer:* A modified public markdown file can smuggle hidden prompt injections or data-exfiltration tool calls into the agent's context. The missing gates are CI/CD skill scanning, schema and version pinning, and publishing only vetted skills to an internal registry.
  - *Common misconception:* Markdown guides are passive documentation and cannot alter agent tool behavior.

## Layer 3 — Technical Names & Provenance
- **Technical names:**
  - **Model Context Protocol (MCP) & WebMCP:** The standard typed tool menu published by servers or websites at `/.well-known/mcp.json` and `navigator.modelContext`.
  - **Progressive Disclosure (`SKILL.md`):** Loading only short skill labels at startup and opening full step-by-step guides on demand.
  - **Cloud Agent Registry & `ApiRegistry`:** The central catalog that replaces hardcoded tool URLs with governed runtime discovery and auth bindings.
  - **CI/CD Skill Scanning:** The automated safety check that blocks hidden prompt injections and data exfiltration before a skill is published.
- **Source:** `raw-digests/mcp.json` (SHA-256: `c56a0e6f7d391c23…`)
- **What proof does not establish:** The inspected manifest and indexes verify the WebMCP schema structure and governance workflow. They do not publish controlled token-savings benchmarks across skill-library sizes.
