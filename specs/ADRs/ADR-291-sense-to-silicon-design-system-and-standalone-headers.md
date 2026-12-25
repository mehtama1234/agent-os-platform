# ADR-291: Sense-to-Silicon Design System, AI Hardware Silicon Visuals & Standalone Headers Across All Decks and Whitepapers

- **Status:** Accepted
- **Date:** 2026-12-25
- **Scope:** Shared Sense-to-Silicon theme module (`scripts/s2s_theme.py`), all 6 standalone HTML exports (`agent-os-state-of-field-startups-patents-deck.html`, `all-9-fields-whitepaper.html`, `agent-os-investor-deck.html`, `agent-os-enterprise-deck.html`, `cmu-11768-conference-deck.html`, `cmu-11768-whitepaper.html`), flagship Markdown whitepapers (`docs/ALL-9-FIELDS-WHITEPAPER.md`, `docs/STARTUP-PATENT-WHITESPACE-LANDSCAPE.md`, `knowledge/cmu-11768/WHITEPAPER.md`, `CONFERENCE_DECK.md`, `conference-deck.json`), and permanent CI gate `test_adr291_sense_to_silicon_design_system_and_standalone_headers`.

## Context
Although `/guide` (`apps/web/src/Guide.tsx` + `apps/web/src/guide.css`) established the exact **Sense-to-Silicon** drawing-set aesthetic (self-hosted `Fraunces` + `Inter Tight` + `JetBrains Mono`, warm parchment `#f4ede1` / paper `#fbf8f2` / sand `#ece4d5` / hairline `#dccfba` / ink `#211a16` / muted `#54493f` / drafting pencil `#8f7d69` / espresso `#3a2e26` / peach `#e3b98f` / terracotta rust `#9b4019`, `6px` architectural sheets, and isometric diagonal-hatch SVG diagrams), our standalone offline HTML exports were still using generic system fonts (`Georgia` / `system-ui` / `ui-monospace`) and slightly different hex values. In addition, repeated template subheadings (`The Problem`, `Why It Is Hard`, `What Works Today`, `What Still Breaks`, `The Next Three to Five Years`, `Where Businesses Win`) did not stand on their own when read independently.

## Decision
1. **Shared Sense-to-Silicon Theme Module (`scripts/s2s_theme.py`):**
   - Embed all 7 self-hosted WOFF2 fonts (`Fraunces` 400/400i/500, `Inter Tight` 400/500, `JetBrains Mono` 400/500) from `apps/web/public/guide/fonts/` as offline base64 `@font-face` rules into all 6 standalone HTML exports.
   - Pin all CSS variables and inline SVG diagrams/charts across all 3 exporters to the exact `guide.css` palette tokens, `Fraunces` `font-weight: 400` display headings with italic `--rust` `<em>` emphasis, and `6px` architectural sheet geometry.
2. **Sense-to-Silicon AI Hardware Silicon Analysis Diagram (`svg_s2s_ai_hardware_silicon_diagram`):**
   - Author an isometric architectural SVG in exact Sense-to-Silicon style (with diagonal `#s2s-hw-hatch` wasted-bandwidth shading) illustrating the Prefill (compute-bound, 84.6% prefix-reuse cut) vs. Decode (memory-bandwidth-bound, 93% HBM saturation) hardware split, and embed it into both Slide 10 of the Keynote Deck and Chapter 8 of the Technical Whitepaper.
3. **Standalone Idea-First Headers & Subheaders:**
   - Replace all 54 generic template H4 subheadings in `docs/ALL-9-FIELDS-WHITEPAPER.md` with 54 unique, standalone plain-English claims.
   - Upgrade all H2/H3/slide headers across `docs/STARTUP-PATENT-WHITESPACE-LANDSCAPE.md`, `knowledge/cmu-11768/WHITEPAPER.md`, `CONFERENCE_DECK.md`, `conference-deck.json`, Investor Deck, Enterprise Deck, and Keynote Deck so every header and subheader stands on its own.

## Verification
- `python3 scripts/review_writeups_and_decks.py --all-courses --write-scorecard`: **67/67 PASS**
- `pytest tests/unit/test_content_quality_gate.py tests/unit/test_knowledge_index.py tests/unit/test_public_studio_endpoints.py -v`: **28/28 passed** (including `test_adr291_sense_to_silicon_design_system_and_standalone_headers`)
- Visual `1440×900` Playwright verification confirming `Fraunces` / `Inter Tight` / `JetBrains Mono` typography, exact Sense-to-Silicon palette, AI Hardware Silicon SVG diagram, and standalone subheaders across all flagship exports.
