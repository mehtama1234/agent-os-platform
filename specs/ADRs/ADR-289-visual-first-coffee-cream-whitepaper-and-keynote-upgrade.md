# ADR-289: Visual-First Coffee-Cream & Espresso Whitepaper & Zero-Jargon 18-Slide Keynote Upgrade

- **Status:** Accepted
- **Date:** 2026-12-24
- **Scope:** `apps/web/public/illustrations/field-*.jpg`, `scripts/export_marketing_decks.py`, `apps/web/public/exports/all-9-fields-whitepaper.html`, `scripts/export_landscape_keynote_deck.py`, `apps/web/public/exports/agent-os-state-of-field-startups-patents-deck.html`

## Context
Visual inspection of the All-9-Fields Whitepaper and 18-Slide Keynote Deck highlighted three opportunities to elevate visual communication and plain-English clarity:
1. Every single one of the 9 Fields in `all-9-fields-whitepaper.html` should carry its own bespoke 2.5D illustration + custom editorial icon + handcrafted SVG data graphs rather than relying on long text stretches.
2. Residual technical shorthand (`GenAI`, `LLM`, `VM`, `SHA-256`, `CISO`, `Async`, `UI`, `USPTO`) should be replaced with direct everyday words in visible slide and whitepaper text.
3. Burnt Rust (`#B84A27`) should be strictly restrained to an occasional single focal point per visual while Coffee-Cream (`#FAF6F0`/`#EFE6D8`) and Espresso (`#2A211C`/`#5A4D44`) carry 95% of the visual weight.

## Decision
1. **4 New Ultra-Restrained 95% Coffee-Cream & Espresso 2.5D Plates (19 Total):**
   - Generated `field-memory-context-25d.jpg`, `field-multiagent-control-25d.jpg`, `field-search-compute-25d.jpg`, and `field-security-walls-25d.jpg`.
2. **Visual-First All-9-Fields Whitepaper (`scripts/export_marketing_decks.py`):**
   - Embedded 10 bespoke 2.5D illustrations (overview + 1-to-1 plates across all 9 Fields), 9 custom editorial SVG section icons, and 4 handcrafted inline SVG data graphs (Turn-Rework Savings, Escape Drop, Raw vs. Balanced Grader, Training Speedup & Chip Use) in Coffee-Cream & Espresso with single focal Rust highlights.
3. **Visual-First Zero-Jargon 18-Slide Keynote Deck (`scripts/export_landscape_keynote_deck.py`):**
   - Scrubbed all remaining shorthand (`GenAI`, `LLM`, `VM`, `SHA-256`, `CISO`, `Async`, `UI`, `USPTO`, `IP`) from visible copy, added custom inline Coffee-Cream & Espresso SVG takeaway icons next to every left-hand takeaway, and restrained Rust to occasional focal highlights.

## Verification
- `python3 scripts/export_marketing_decks.py` & `python3 scripts/export_landscape_keynote_deck.py` → exit 0, 0 editorial violations.
- `pytest tests/unit/test_content_quality_gate.py tests/unit/test_public_studio_endpoints.py -v` → all passed.
- Fresh `1440×900` Playwright screenshots visually inspected and embedded inline.
