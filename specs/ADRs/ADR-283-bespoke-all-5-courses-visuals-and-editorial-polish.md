# ADR-283: Bespoke All-5-Courses Editorial Polish, 16/16 Deck Visuals & 5-Course 2.5D Coffee-Cream Art

- **Status:** Accepted
- **Date:** 2026-12-20
- **Scope:** `scripts/review_writeups_and_decks.py`, `knowledge/EDITORIAL_REVIEW_SCORECARD.md`, `knowledge/google-advent-of-agents/mml/*.md`, `knowledge/stanford-cs146s/*.md`, `knowledge/stanford-cs329a/*.md`, `knowledge/stanford-cs329z/mml/*.md`, `knowledge/stanford-cs329z/papers/cs329z-38-paper-matrix.md`, `apps/web/public/illustrations/*-25d.jpg`, `scripts/export_conference_artifacts.py`, `apps/web/public/exports/*.html`, `apps/web/src/**`, `tests/unit/test_content_quality_gate.py`

## Context
ADR-282 established a 6-dimension editorial reviewer and achieved 31/31 PASS across CMU 11-768. Extending that same bespoke standard across the entire platform revealed two remaining gaps:
1. **36 reader-facing writeups** across the other 4 courses (`google-advent-of-agents`, `stanford-cs146s`, `stanford-cs329a`, `stanford-cs329z`) still contained raw `snake_case` limit identifiers, unexplained technical shorthand (`KV-cache`, `BM25`, `RRF`, `GRPO`, `Pareto`, `off-policy`), analogy headings (`Where the analogy breaks`, `Familiar situation`), or run-on sentences (`>28` words/sentence).
2. **Visual completeness:** Only CMU 11-768 had bespoke 2.5D Coffee-Cream + Espresso + occasional Burnt Rust artwork (5 illustrations), and some slides in the 16-slide standalone HTML conference deck lacked a dedicated bespoke visual centerpiece.

## Decision
1. **All-5-Courses Editorial Reviewer (`--all-courses`):**
   - Extended `scripts/review_writeups_and_decks.py` to audit all **67 authored reader-facing artifacts** across all 5 courses (all 47 MML Markdown briefs, all 12 CMU deep surveys, both paper matrices, all flagship writeups, and both standalone HTML exports) and emit `knowledge/EDITORIAL_REVIEW_SCORECARD.md`.
   - Bespoke-polished all 36 remaining Markdown writeups across `google-advent-of-agents` (8), `stanford-cs146s` (15), `stanford-cs329a` (4), and `stanford-cs329z` (9) to **67/67 PASS** while keeping all 47 `*.json` schema contracts and SHA-256 provenance pins untouched.
2. **Bespoke 2.5D Coffee-Cream Art for All 5 Courses (9 Total Illustrations):**
   - Generated 4 new bespoke 2.5D Coffee-Cream (`#FAF6F0`/`#EFE6D8`) + Espresso (`#2A211C`) + occasional Burnt Rust (`#B84A27`) illustrations in `apps/web/public/illustrations/`:
     - `cs329z-compound-ai-25d.jpg` (Stanford CS329Z)
     - `cs146s-software-factory-25d.jpg` (Stanford CS146S)
     - `cs329a-verifier-compute-25d.jpg` (Stanford CS329A)
     - `advent-protocols-mesh-25d.jpg` (Google Advent of Agents)
   - Wired all 5 bespoke 2.5D course illustrations into the Knowledge Library and Visual Gallery UI in `apps/web/src/`.
3. **Bespoke Visual Centerpiece on All 16/16 Conference Deck Slides:**
   - Upgraded `scripts/export_conference_artifacts.py` so every single slide (Slides 01–16) in `cmu-11768-conference-deck.html` carries either a bespoke 2.5D Coffee-Cream illustration or a bespoke inline Coffee-Cream SVG diagram/chart (zero text-only slides).
4. **Permanent All-5-Courses CI Gate:**
   - Added `test_adr283_all_five_courses_pass_bespoke_editorial_review` in `tests/unit/test_content_quality_gate.py` verifying 67/67 PASS and existence of all 9 bespoke 2.5D illustrations.

## Verification
- `python3 scripts/review_writeups_and_decks.py --all-courses --write-scorecard` → **67 / 67 PASS** (exit 0).
- `pytest tests/unit/test_content_quality_gate.py tests/unit/test_knowledge_index.py -v` → all tests pass.
- `npm run build` in `apps/web` → green.
