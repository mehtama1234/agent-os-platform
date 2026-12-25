# ADR-288: Startup Landscape, USPTO Patent Terrain, Commercial Whitespace & 18-Slide Handcrafted Keynote Deck

- **Status:** Accepted
- **Date:** 2026-12-24
- **Scope:** `docs/STARTUP-PATENT-WHITESPACE-LANDSCAPE.md`, `apps/web/src/generated/startup-patent-landscape.json`, `scripts/export_landscape_keynote_deck.py`, `apps/web/public/exports/agent-os-state-of-field-startups-patents-deck.html`, `apps/web/public/illustrations/landscape-*.jpg`, `apps/web/src/StartupPatentLandscape.tsx`, `apps/web/src/KnowledgeLibrary.tsx`, `apps/web/src/CourseVisualsAndDeck.tsx`, `apps/web/src/Landing.tsx`, `apps/api/routers/public_studio.py`, `tests/unit/test_public_studio_endpoints.py`, `tests/unit/test_content_quality_gate.py`

## Context
While the platform already covered all 9 engineering fields, 27 open research problems, 81 solution approaches, 3–5 year horizons, and buyer wedges (ADR-285/286), conference, investor, and enterprise audiences also need:
1. A grounded **Startup Landscape** across all 9 AI Agent categories (real 2025–2026 startups, exact problem solved, unique value proposition, and where current products break).
2. A factual **USPTO Patent & IP Terrain** separating crowded prior-art claims from open defensible patentable whitespace.
3. A **handcrafted, visual-first 18-slide Keynote Deck** in our Coffee-Cream (`#FAF6F0`/`#EFE6D8`) + Espresso (`#2A211C`) + occasional Burnt Rust (`#B84A27`) style featuring custom 2.5D illustrations, data charts, 2×2 market quadrants, heatmaps, and editorial icons on every slide.

## Decision
1. **Grounded Research Survey (`docs/STARTUP-PATENT-WHITESPACE-LANDSCAPE.md` & `startup-patent-landscape.json`):**
   - Mapped **36 verified 2025–2026 startups across 9 categories**, **6 verified USPTO patent clusters** (`US12412138B1`, `US12450494B1`, `US20260017525A1`, `US12111859B2`, `US12346713B1`, `US20250165890A1`), the **USPTO 2023–2026 GenAI filing surge** (`939 → 1,141 → 2,754 → 4,187`, +84% YoY, 9.99% peak share), and **6 concrete commercial whitespace opportunities** in zero-jargon, zero-analogy, zero-cliché plain English (avg 14.1 words/sentence).
2. **6 New Bespoke 2.5D Coffee-Cream Illustrations (15 Total) & 18-Slide Visual-First Keynote Deck:**
   - Generated 6 new bespoke 2.5D illustrations (`landscape-startup-ecosystem-25d.jpg`, `landscape-patent-terrain-25d.jpg`, `landscape-whitespace-canyon-25d.jpg`, `landscape-research-to-startup-25d.jpg`, `landscape-compounding-moat-25d.jpg`, `landscape-2030-horizon-25d.jpg`).
   - Built `scripts/export_landscape_keynote_deck.py` generating `apps/web/public/exports/agent-os-state-of-field-startups-patents-deck.html` with 6 embedded 2.5D illustrations, 12 handcrafted Coffee-Cream SVG visuals (2×2 quadrant, 9×4 whitespace heatmap, USPTO dual-axis patent chart, grader ceiling chart, economics bars, strategic playbook), custom slide header icons, `Notes (N)`, `Glossary (G)`, and landscape Print/Save as PDF.
3. **Interactive Frontend Explorer & 6-Export Press Kit:**
   - Added `StartupPatentLandscape.tsx` wired into `/library?tab=landscape` (`Startups & Patents`), expanded `DistributableStudioStrip`, `Landing.tsx`, and `GET /api/v1/public/press-kit` to 6 distributable Coffee-Cream exports, and added permanent CI quality gates.

## Verification
- `python3 scripts/export_landscape_keynote_deck.py` → exit 0, 18 slides, 0 editorial violations, Playwright `1440×900` visual inspection passed.
- `pytest tests/unit/test_content_quality_gate.py tests/unit/test_public_studio_endpoints.py -v` → all passed.
- `npm --prefix apps/web run build` → green.
