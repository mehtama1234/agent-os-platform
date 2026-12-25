# ADR-296: Platform System Design, Reusable Modular Building Blocks, and 2026–2030 SOTA Conference Keynote & Companion Whitepaper

- **Status:** Accepted
- **Date:** 2026-12-25
- **Extends:** ADR-291 (Sense-to-Silicon Design System), ADR-294 (Insightful Headlines & Zero Internal Numbers), ADR-295 (Markdown-Driven Landing & Complete Export Suite)

## Context

To present the overall Agent OS platform architecture, its eight reusable modular building blocks, multi-product composition (VaultOps, ForgeProof, CiteDesk, ScottyStudio), and the broader 2026–2030 State of the Field (six structural trends and eighteen subtrends) at premier technical conferences, we needed a dedicated Markdown-first Conference Keynote Deck and matching Companion Technical Whitepaper rendered in the exact Sense-to-Silicon cream-and-coffee editorial aesthetic with handcrafted SVG architecture diagrams.

## Decision

1. **Canonical Plain-English Markdown Sources:**
   - Authored `docs/decks/PLATFORM-ARCHITECTURE-SOTA-KEYNOTE.md` (12 conference slides) and `docs/PLATFORM-ARCHITECTURE-SOTA-WHITEPAPER.md` (matching technical whitepaper) with standalone headings and subheadings, zero clichés, zero jargon, zero analogies, and zero internal numbering clichés.
2. **Six Handcrafted Sense-to-Silicon Editorial SVG Visuals (`scripts/s2s_platform_visuals.py`):**
   - `svg_platform_four_layer_blueprint` — Four Separated Operating Layers schematic.
   - `svg_modular_building_blocks_grid` — Eight Composable Platform Primitives grid.
   - `svg_product_composition_matrix` — Shared Module Reuse across Finance, Code, Research, and Audits.
   - `svg_silicon_to_software_stack` — Full stack from chip math & memory pipes up to human review.
   - `svg_trends_subtrends_horizon_map` — Six Macro Trends × Eighteen Subtrends (2026–2030).
   - `svg_verification_flywheel_loop` — Two-Speed Improvement Loop (Fast Workflow Edits + Slow Async Weights).
3. **Standalone Sense-to-Silicon HTML Exports & Landing Page Integration:**
   - Extended `scripts/export_marketing_decks.py` to compile `apps/web/public/exports/agent-os-platform-architecture-sota-keynote.html` and `apps/web/public/exports/agent-os-platform-architecture-sota-whitepaper.html` (bringing the offline Sense-to-Silicon suite to **10** complete whitepapers & decks) and surfaced both at the top of `apps/web/src/Landing.tsx`.
4. **Permanent CI Gate:**
   - Added `test_adr296_platform_architecture_sota_keynote_and_whitepaper` to `tests/unit/test_content_quality_gate.py`.
