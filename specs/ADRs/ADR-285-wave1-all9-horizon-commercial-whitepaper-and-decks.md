# ADR-285: Wave 1 — All-9-Fields 3–5 Year Horizon, Commercial Opportunities, Flagship Whitepaper & Distributable Coffee-Cream Decks

- **Status:** Accepted
- **Date:** 2026-12-21
- **Scope:** `apps/web/src/generated/sota-research-map.json`, `docs/ALL-9-FIELDS-WHITEPAPER.md`, `scripts/export_marketing_decks.py`, `apps/web/public/exports/agent-os-investor-deck.html`, `apps/web/public/exports/agent-os-enterprise-deck.html`, `apps/web/public/exports/all-9-fields-whitepaper.html`, `tests/unit/test_content_quality_gate.py`

## Context
Our 9-Pillar SOTA Research Map and 67/67 plain-English writeups already covered current research problems, the 6 Hard Limits, and 81 solution approaches, but lacked two strategic layers needed for investors, enterprise buyers, and long-term builders:
1. Where each of the 9 engineering fields is headed over the next 3–5 years (`2026–2027` near-term shifts vs. `2028–2030` structural shifts).
2. What commercial opportunities exist per field (who buys, what budgets unlock, what product shape wins, and where durable moats form).
3. Standalone, distributable Coffee-Cream HTML/Print-to-PDF decks tailored separately for **Investors (12 slides)** and **Enterprise Buyers & Community Leaders (10 slides)**, plus a single unified **All-9-Fields End-to-End Whitepaper**.

## Decision
1. **Enrich All 9 Pillars & 27 Subtopics (`apps/web/src/generated/sota-research-map.json`):**
   - Added `future_3_to_5_years` (`near_term_2026_2027`, `long_term_2028_2030`) and `commercial_opportunity` (`who_buys`, `business_value`, `winning_product_shape`, `durable_moat`) to all 9 Pillars and all 27 Subtopics, plus `why_it_is_hard` to all 27 Subtopics (243 new zero-assumption plain-English fields).
2. **Author the Unified Flagship Whitepaper (`docs/ALL-9-FIELDS-WHITEPAPER.md`):**
   - Covers all 9 fields end-to-end (Problem → Why Challenging → What Must Be Addressed → Today's Solutions → What Still Breaks → Next 3–5 Years → Commercial Opportunities) with an 8-Term Plain-English Glossary and zero jargon, zero analogies, and zero clichés.
3. **Build Distributable Coffee-Cream HTML/PDF Exporter (`scripts/export_marketing_decks.py`):**
   - Generates three self-contained offline Coffee-Cream (`#FAF6F0`/`#EFE6D8`) + Espresso (`#2A211C`) + occasional Burnt Rust (`#B84A27`) artifacts with `Notes (N)`, `Glossary (G)`, keyboard navigation, Print/Save as PDF, bespoke inline SVG charts, and embedded 2.5D illustrations:
     - `apps/web/public/exports/agent-os-investor-deck.html` (12 slides)
     - `apps/web/public/exports/agent-os-enterprise-deck.html` (10 slides)
     - `apps/web/public/exports/all-9-fields-whitepaper.html` (Flagship Whitepaper)
4. **Permanent CI Quality Gate:**
   - Added `test_adr285_wave1_horizon_commercial_whitepaper_and_decks` in `tests/unit/test_content_quality_gate.py` verifying all 9 Pillars & 27 Subtopics carry complete plain-English 3–5 year & commercial fields, and all 3 new distributable exports pass our zero-jargon/zero-analogy/zero-cliché checks.

## Verification
- `python3 scripts/export_marketing_decks.py` → exit 0, all 3 standalone exports generated.
- `pytest tests/unit/test_content_quality_gate.py tests/unit/test_knowledge_index.py -v` → all tests pass.
