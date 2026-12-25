# ADR-290: Human Editorial Headers & Zero Internal Clichés Across Decks, Whitepapers & Live Web App

- **Status:** Accepted
- **Date:** 2026-12-25
- **Scope:** Standalone HTML exports (`agent-os-state-of-field-startups-patents-deck.html`, `all-9-fields-whitepaper.html`, `agent-os-investor-deck.html`, `agent-os-enterprise-deck.html`, `cmu-11768-conference-deck.html`, `cmu-11768-whitepaper.html`), flagship Markdown documents (`docs/ALL-9-FIELDS-WHITEPAPER.md`, `docs/STARTUP-PATENT-WHITESPACE-LANDSCAPE.md`, `knowledge/cmu-11768/WHITEPAPER.md`, `knowledge/cmu-11768/CONFERENCE_DECK.md`, `knowledge/cmu-11768/conference-deck.json`), exporter scripts, and live React landing/blueprint pages.

## Context
Earlier editorial passes removed technical jargon, marketing clichés, and analogies, and upgraded all visual plates and SVG data graphs to the restrained 95% Coffee-Cream & Espresso + single Burnt Rust focal accent palette. However, headers, eyebrows, stat pills, TOC entries, and figure captions across our decks, whitepapers, and landing cards still carried internal structural labels and self-referential inventory counts (`KEYNOTE DECK`, `ACT 1..5`, `Field 01..09`, `Part 1 (Execution)`, `FIRST-PRINCIPLES QUESTION`, `DEEP-WHY QUESTION`, `Category Deep Dive`, `Patent Intelligence`, `Visual Anchor`, `9 Fields · 36 Firms`, `36 Active Startups`, `4 Prime Targets`, `5 Courses · 47 Briefs`, `01 / THE BASICS`).

External conference audiences, investors, and engineering leaders care about ideas, concrete claims, and real-world outcomes—not internal document scaffolding or repo inventory counts.

## Decision
1. **Idea-First Human Headers Everywhere:**
   - Replace every internal structural/numbered label (`ACT 1..5`, `Field 01..09`, `Category 01..09`, `Part 1..4`, `Wedge 01..04`, `01 / THE BASICS`) with crisp, essay-grade, Stripe-Press / Economist-style topic titles and claims.
   - Replace `KEYNOTE DECK`, `FIRST-PRINCIPLES QUESTION`, `DEEP-WHY QUESTION`, and `Visual Anchor` with quiet title-case human labels (`2026–2030`, `The Real Question`, `The Question That Matters`, `Key Question`, magazine-style italic captions).
2. **Real-World Outcome Stats Over Inventory Counts:**
   - Replace self-referential inventory pills (`9 Fields · 36 Firms`, `36 Active Startups`, `4 Prime Targets`, `5 Courses · 47 Briefs`, `36 Zero-GPU Labs`) with concrete external outcomes (`Escapes drop 38% → 1.5%`, `84.6% less repeated work`, `Filings up 84% in 2026`, `~11% Overhead Cut`, `Proof beats fluency`).
3. **Preserve 100% of Visual & Schema Invariants:**
   - Re-anchor all 9 bespoke 2.5D Field plates, 9 editorial SVG icons, 4 inline SVG data graphs, and 3 CMU whitepaper charts to the new human chapter titles so zero visual assets are dropped.
   - Keep `conference-deck.json` schema keys intact and rebuild `apps/web/src/generated/knowledge-index.json`.

## Verification
- `python3 scripts/export_landscape_keynote_deck.py`: 0 editorial violations, 18 slides, 6 embedded 2.5D plates, 12 inline SVGs, 54 takeaway icons.
- `python3 scripts/export_marketing_decks.py`: 9 Field 2.5D plates, 9 editorial icons, 4 SVG data graphs, 0 banned internal clichés across Investor Deck, Enterprise Deck, and All-9-Fields Whitepaper.
- `python3 scripts/export_conference_artifacts.py` + `python3 scripts/build_knowledge_index.py`: 16 slides, 3 inline whitepaper charts, Start Here card verified.
- `python3 scripts/review_writeups_and_decks.py --all-courses --write-scorecard`: **67/67 PASS**.
- `pytest tests/unit/test_content_quality_gate.py tests/unit/test_knowledge_index.py tests/unit/test_public_studio_endpoints.py -v` and `npm --prefix apps/web run build`: green.
- Visual pixel verification at `1440×900` via Playwright across the updated Keynote Deck, All-9-Fields Whitepaper, and CMU Technical Deck.
