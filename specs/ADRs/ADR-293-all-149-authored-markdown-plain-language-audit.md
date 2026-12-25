# ADR-293: Expand Plain-Language Editorial Audit & Permanent CI Gate to All 149 Authored Markdown Files

- **Status:** Accepted
- **Date:** 2026-12-25
- **Supersedes / Extends:** ADR-292 (105 primary reader-facing Markdown files)

## Context

ADR-292 established a Markdown-first single source of truth and gated all 105 primary reader-facing Markdown files (`docs/` flagship reports/decks + `knowledge/` surveys, briefs, whitepapers, and conference decks) through `scripts/recursive_editorial_audit.py`.

A complete repository inventory of all 200 Markdown files across `docs/` and `knowledge/` (excluding `reference-code/`) revealed two remaining buckets:
1. **44 authored internal, strategy, partner, deployment, runbook, README/INDEX, and frontier-source Markdown files** that were not yet covered by `discover_reader_markdown_files()`.
2. **51 verbatim upstream primary-source archives** (`slides-digests/`, `assignments/`, `raw-digests/`, `seasons/`, `*-notebooklm-source.md`, `BACKFILL-QUEUE.md`, `EDITORIAL_REVIEW_SCORECARD.md`, `videos/`) that MUST remain untouched to preserve SHA-256 Evidence Pinning provenance.

## Decision

1. **Expand `discover_reader_markdown_files()` in `scripts/recursive_editorial_audit.py` to all 149 authored Markdown files** across `docs/` and `knowledge/`:
   - Adds `docs/EXECUTIVE-DECK.md`, `docs/EXECUTIVE-WHITEPAPER.md`, `docs/vision/` (15), `docs/partners/` (6), `docs/deployment/` (3), `docs/runbooks/` (1), `knowledge/*/frontier-sources/` (12), and 5 course `README.md`/`INDEX.md` files.
   - Keeps the 51 verbatim upstream primary-source archives untouched for SHA-256 provenance.
2. **Handcraft-clean all 29 failing newly added files to 0 jargon, 0 analogies, 0 clichés, and 0 raw `snake_case` limits** while preserving:
   - Exact backticked code symbols, database table names, CLI flags, environment variables, and HTTP routes (so `scripts.audit_retention_inventory` and all API/DB contracts remain 100% intact).
   - Verbatim published arXiv paper titles (wrapped in backticks where they contain acronyms like `LLM` or `GRPO`).
3. **Raise the permanent CI gate in `tests/unit/test_content_quality_gate.py`** from `>= 105` to `>= 149` audited authored Markdown files with `0` failures.

## Consequences

- **149/149 PASS (`0` failed)** across every authored Markdown document in `docs/` and `knowledge/`.
- Any future authored Markdown file added to `docs/vision/`, `docs/partners/`, `docs/deployment/`, `docs/runbooks/`, or `knowledge/*/frontier-sources/` is automatically audited in CI against unexplained acronyms, analogies, marketing clichés, and raw `snake_case` limits.
- All 51 verbatim upstream primary-source archives retain bit-for-bit SHA-256 provenance.
