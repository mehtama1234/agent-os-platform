# ADR-282: Customized Editorial Review Engine and Full 31-Artifact Writeup Polish

- **Status:** Accepted
- **Date:** 2026-12-20
- **Scope:** `scripts/review_writeups_and_decks.py`, `knowledge/cmu-11768/**/*.md`, `knowledge/cmu-11768/EDITORIAL_REVIEW_SCORECARD.md`, `tests/unit/test_content_quality_gate.py`

## Context
Following ADR-280 and ADR-281, the flagship whitepaper (`WHITEPAPER.md`), 16-slide conference deck (`CONFERENCE_DECK.md`, `conference-deck.json`), course guide (`LECTURES_AND_ASSIGNMENTS.md`), durable-laws brief (`papers/durable-laws-vs-hacks.md`), and both standalone Coffee-Cream HTML exports met the zero-assumption, zero-jargon, zero-analogy editorial standard.

However, a full repository audit revealed that 19 supporting reader-facing Markdown writeups in `knowledge/cmu-11768/`—specifically 5 `deep-surveys/*.md` files, `papers/MATRIX.md`, `LECTURES_AND_ASSIGNMENTS.md` link text, and all 12 rendered `mml/*.md` briefs—still contained raw `snake_case` limit identifiers (e.g., `waiting_or_movement`, `boundary_constraint`), unexplained ML/systems acronyms (`KV-cache`, `TITO`, `GRPO`, `Dr.GRPO`, `LoRA`, `Macro-MCC`, `RLVR`, `PDA`, `off-policy`, `detokenization`, `logprobs`), or analogy headings (`Where the analogy breaks`).

## Decision
1. **Build a Reusable Customized Editorial Review CLI (`scripts/review_writeups_and_decks.py`):**
   - Audits all **31 authored reader-facing artifacts** (29 Markdown writeups in `knowledge/cmu-11768/` excluding pinned upstream `refs/`, `reference-code/`, and `assignments/` handouts, plus the 2 standalone Coffee-Cream HTML exports in `apps/web/public/exports/`).
   - Evaluates 6 explicit dimensions per file:
     1. Zero raw `snake_case` limit names in readable prose.
     2. Zero unexplained ML/systems shorthand or jargon.
     3. Zero analogies or metaphors.
     4. Zero marketing clichés or circular result-words.
     5. Crisp sentence length (`<= 28.0` average words per sentence).
     6. Complete section heading structure and grounded text.
   - Emits a reproducible per-file scorecard at `knowledge/cmu-11768/EDITORIAL_REVIEW_SCORECARD.md`.
2. **Polish All 29 Authored Markdown Writeups While Preserving Provenance & JSON Contracts:**
   - Rewrote all flagged `deep-surveys/*.md`, `papers/MATRIX.md`, `LECTURES_AND_ASSIGNMENTS.md`, and all 12 `mml/*.md` briefs in direct, zero-assumption plain English with zero analogies and zero unexplained jargon.
   - Left `knowledge/cmu-11768/mml/*.json` untouched so all 47 MML JSON schema contracts, SHA-256 provenance pins, and `scripts/build_knowledge_index.py` remain 100% valid.
3. **Permanent CI Regression Gate:**
   - Added `test_adr282_all_cmu_writeups_and_decks_pass_editorial_review` in `tests/unit/test_content_quality_gate.py`, which runs `scripts/review_writeups_and_decks.py --json` and fails CI if any of the 31 artifacts regresses.

## Verification
- `python3 scripts/review_writeups_and_decks.py --write-scorecard` → **31 / 31 PASS** (exit 0).
- `pytest tests/unit/test_content_quality_gate.py tests/unit/test_knowledge_index.py -v` → all tests pass.
