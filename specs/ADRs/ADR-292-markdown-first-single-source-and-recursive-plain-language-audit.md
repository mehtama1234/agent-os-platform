# ADR-292: Markdown-First Single Source of Truth & Recursive First-Principles Plain-Language Audit (105/105 PASS)

- **Status:** Accepted
- **Date:** 2026-12-25
- **Scope:** Canonical Markdown deck sources (`docs/decks/INVESTOR-PITCH-DECK.md`, `docs/decks/ENTERPRISE-ROLLOUT-DECK.md`, `docs/decks/STATE-OF-FIELD-STARTUPS-PATENTS-KEYNOTE.md`), flagship reports (`docs/ALL-9-FIELDS-WHITEPAPER.md`, `docs/STARTUP-PATENT-WHITESPACE-LANDSCAPE.md`), all reader-facing course writeups across all 5 courses (`knowledge/**`), Markdown-driven exporters (`scripts/export_marketing_decks.py`, `scripts/export_landscape_keynote_deck.py`), and permanent recursive auditor (`scripts/recursive_editorial_audit.py`).

## Context
Previously, three of our six standalone HTML decks (`agent-os-investor-deck.html`, `agent-os-enterprise-deck.html`, `agent-os-state-of-field-startups-patents-deck.html`) stored their slide prose inline inside Python exporter scripts rather than pulling from canonical, human-authored `.md` source files. In addition, a recursive scan across all 102 reader-facing Markdown files surfaced 56 files with residual jargon (`LLM`, `RAG`, `GenAI`, `USPTO`, `BM25`, `RRF`, `KV-cache`, `GRPO`, `TITO`, `MicroVM`, `Pareto`, `RLVR`, `Macro-MCC`, `stochastic`, `off-policy`), analogy headings, raw `snake_case` limit names, or clichés.

## Decision
1. **Markdown-First Single Source of Truth (100% of Exports Pull from `.md`):**
   - Authored canonical handcrafted Markdown deck files under `docs/decks/`:
     - `docs/decks/INVESTOR-PITCH-DECK.md` (12 slides) → parsed directly by `scripts/export_marketing_decks.py`
     - `docs/decks/ENTERPRISE-ROLLOUT-DECK.md` (10 slides) → parsed directly by `scripts/export_marketing_decks.py`
     - `docs/decks/STATE-OF-FIELD-STARTUPS-PATENTS-KEYNOTE.md` (18 slides) → parsed directly by `scripts/export_landscape_keynote_deck.py`
   - Combined with `docs/ALL-9-FIELDS-WHITEPAPER.md`, `knowledge/cmu-11768/WHITEPAPER.md`, and `knowledge/cmu-11768/CONFERENCE_DECK.md`, **all 6 standalone HTML decks and whitepapers** now pull directly from handcrafted `.md` source files.
2. **Recursive Plain-Language & First-Principles Audit (`scripts/recursive_editorial_audit.py`):**
   - Hand-cleaned all 56 failing Markdown files across `docs/` and all 5 courses (`knowledge/cmu-11768/`, `knowledge/stanford-cs146s/`, `knowledge/google-advent-of-agents/`, `knowledge/stanford-cs329z/`, `knowledge/stanford-cs329a/`) while preserving verbatim published arXiv paper titles in bibliography tables per Evidence Pinning.
   - Achieved **105/105 PASS (0 failed)** on `scripts/recursive_editorial_audit.py` and added permanent CI gate `test_adr292_markdown_first_single_source_and_recursive_audit`.

## Verification
- `python3 scripts/recursive_editorial_audit.py`: **105/105 PASS (0 failed)**
- `python3 scripts/review_writeups_and_decks.py --all-courses --write-scorecard`: **67/67 PASS**
- `python3 scripts/export_marketing_decks.py`, `python3 scripts/export_landscape_keynote_deck.py`, `python3 scripts/build_knowledge_index.py`: exit 0
- `pytest tests/unit/test_content_quality_gate.py tests/unit/test_knowledge_index.py tests/unit/test_public_studio_endpoints.py -v`: **29/29 passed**
