# ADR-294: Insightful Headlines and Zero Internal Numbers Across All Decks, Whitepapers, Course Writeups, and Web UI

- **Status:** Accepted
- **Date:** 2026-12-25
- **Supersedes / Extends:** ADR-292 (Markdown-First Single-Source Content Engine), ADR-293 (Full 149-File Authored Corpus Plain-Language Coverage)

## Context

Even after eliminating jargon, marketing clichés, analogies, and passive phrasing across all 149 authored Markdown files (ADR-293), readers still encountered mechanical internal numbering across slide decks, whitepapers, course briefs, and the live web application:

- Slide titles prefixed with `## Slide 1:`, `## Slide 01 —`, or count badges like `12-Slide`, `10-Slide`, `16-Slide`, `18-Slide`, `All-9-Fields`, `5-Course Bespoke Visual Atlas`, `6 Fundamental Limits × 4 Agent OS Planes`.
- Section headings prefixed with `## 1.`, `### 2.1`, `## Layer 1 —`, `## 5-Rung Why-Ladder`, `## Layer 2 —`, `## Layer 3 —`, and `# Frontier Source Digest 01:`.
- Live React UI tabs, cards, and callouts exposing internal project shorthand (`01 / COMMUNITY`, `01 — 04`, `Plane 1 ·`, `Pillar 1 ·`, `SOTA Research Map (9 Pillars)`, `ADR-259 ·`, `ADR-249/252`, `ADR-256`, `ADR-008`).

External readers, conference audiences, investors, and enterprise buyers do not care about internal ADR numbers, plane numbers, or slide counts — they want every headline and section title to stand on its own and immediately teach an "Aha!" insight.

## Decision

1. **Pure Insightful Headlines in Deck Parsers:**
   - Upgraded `scripts/export_marketing_decks.py` and `scripts/export_landscape_keynote_deck.py` so `## <Headline>` is parsed natively as a slide without requiring a `Slide N:` prefix.
   - Regenerated all 6 standalone HTML exports in `apps/web/public/exports/` from their updated canonical Markdown sources.
2. **All Flagship Decks & Whitepapers Rewritten for Standalone "Aha!" Headlines:**
   - Cleaned `docs/ALL-9-FIELDS-WHITEPAPER.md`, `docs/EXECUTIVE-DECK.md`, `docs/EXECUTIVE-WHITEPAPER.md`, `docs/decks/INVESTOR-PITCH-DECK.md`, `docs/decks/ENTERPRISE-ROLLOUT-DECK.md`, `docs/decks/STATE-OF-FIELD-STARTUPS-PATENTS-KEYNOTE.md`, `knowledge/cmu-11768/CONFERENCE_DECK.md`, `knowledge/cmu-11768/conference-deck.json`, and `knowledge/cmu-11768/WHITEPAPER.md`.
3. **All 149 Authored Markdown Files Cleaned of Mechanical Numbered & Template Headings:**
   - Upgraded 470 mechanical headings across 122 authored Markdown files (`## Layer 1` → `## Plain Answer: Why This Matters`, `## 5-Rung Why-Ladder` → `## Deep Why Chain`, `## Layer 2` → `## Real-World Check: Where It Holds and Where It Breaks`, `## Layer 3` → `## Technical Proof & Primary Sources`, stripped `Frontier Source Digest 0N:` and `## 1.` / `### 2.1` prefixes) while keeping all 51 verbatim upstream primary-source archives untouched for SHA-256 Evidence Pinning.
4. **Live React Frontend & Playwright E2E Lockstep Cleanup:**
   - Cleaned `Landing.tsx`, `CourseVisualsAndDeck.tsx`, `PlatformBlueprint.tsx`, `KnowledgeLibrary.tsx`, `SotaResearchMap.tsx`, `DecisionReplay.tsx`, `WriteRecovery.tsx`, and `ConstellationAtlas.tsx`, and updated `knowledge_library.spec.ts`, `platform_blueprint.spec.ts`, and `constellation_studio.spec.ts` in lockstep.
   - Rebuilt `apps/web/src/generated/knowledge-index.json`.
5. **Permanent CI Gate:**
   - Added `test_adr294_insightful_headlines_zero_internal_numbers` to `tests/unit/test_content_quality_gate.py` so mechanical internal numbering cannot regress in any authored Markdown file, flagship deck, whitepaper, or core React page.

## Consequences

- Every deck slide, whitepaper chapter, course writeup heading, and live UI tab communicates a clear, standalone insight in plain everyday English.
- Zero upstream primary-source files are modified, preserving SHA-256 provenance guarantees.
- CI enforces this standard permanently on every pull request.
