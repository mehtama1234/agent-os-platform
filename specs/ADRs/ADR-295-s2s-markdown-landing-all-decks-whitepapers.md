# ADR-295: Markdown-Driven Sense-to-Silicon Landing Page, Global Self-Hosted Editorial Fonts, Handcrafted Visuals, and Complete 8-Artifact Export Suite

- **Status:** Accepted
- **Date:** 2026-12-25
- **Extends:** ADR-291 (Sense-to-Silicon Design System), ADR-292 (Markdown-First Content Engine), ADR-294 (Insightful Headlines & Zero Internal Numbers)

## Context

Previously, only the standalone HTML exports and `/guide` loaded the self-hosted Sense-to-Silicon editorial fonts (`Fraunces`, `Inter Tight`, `JetBrains Mono`), leaving the main web app and landing page (`/`) on system fallback fonts. Additionally, `Landing.tsx` hardcoded its hero and section copy instead of compiling from a canonical plain-English Markdown file, lacked handcrafted Sense-to-Silicon SVG visual plates, and `docs/EXECUTIVE-WHITEPAPER.md` and `docs/EXECUTIVE-DECK.md` did not yet have standalone Sense-to-Silicon HTML exports.

## Decision

1. **Global Self-Hosted Sense-to-Silicon Typography & Palette (`apps/web/src/style.css`):**
   - Loaded all 8 self-hosted `.woff2` fonts (`Fraunces` 400/500 normal & italic, `Inter Tight` 400/500, `JetBrains Mono` 400/500) directly from `/guide/fonts/` in `apps/web/src/style.css` with zero external CDN requests.
   - Unified light-mode tokens to exact Sense-to-Silicon cream & coffee values (`#f4ede1` cream canvas, `#fbf8f2` ivory paper, `#ece4d5` sand, `#dccfba` hairline, `#211a16` espresso ink, `#54493f` muted roast, `#3a2e26` deep espresso, `#9b4019` occasional terracotta rust).
2. **Markdown-Driven Landing Page (`docs/LANDING-PAGE.md` → `scripts/build_landing_content.py` → `apps/web/src/generated/landing-content.json` → `apps/web/src/Landing.tsx`):**
   - Authored `docs/LANDING-PAGE.md` with standalone headings and subheadings in plain everyday English.
   - Compiled it deterministically into `apps/web/src/generated/landing-content.json` with SHA-256 verification in CI.
   - Added handcrafted Sense-to-Silicon editorial SVG visual plates (`apps/web/src/LandingVisuals.tsx`): *Chained-Step Reliability Cliff & Sandbox Escape Wall* and *Inside a Proof-Carrying Agent Loop*.
3. **Complete 8-Artifact Sense-to-Silicon Whitepaper & Slide Deck Suite:**
   - Extended `scripts/export_marketing_decks.py` to compile `docs/EXECUTIVE-WHITEPAPER.md` → `apps/web/public/exports/agent-os-executive-whitepaper.html` and `docs/EXECUTIVE-DECK.md` → `apps/web/public/exports/agent-os-executive-deck.html` with handcrafted Sense-to-Silicon SVG visuals.
   - Surfaced all 8 offline Sense-to-Silicon whitepapers and slide decks on `Landing.tsx`.
4. **Permanent CI Gate:**
   - Added `test_adr295_s2s_markdown_landing_and_all_eight_exports` to `tests/unit/test_content_quality_gate.py`.

## Consequences

- Every landing page section, whitepaper, and slide deck now pulls from an audited plain-English Markdown source and renders in the exact Sense-to-Silicon cream-and-coffee editorial aesthetic with handcrafted SVG visuals and zero external font requests.
