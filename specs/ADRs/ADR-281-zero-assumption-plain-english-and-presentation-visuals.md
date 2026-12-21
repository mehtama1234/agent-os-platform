# ADR-281: Zero-Assumption Plain-English Whitepaper, 16-Slide Conference Deck, and Clean Limit Labels

- **Status:** Accepted (Implemented on `feat/adr-281-zero-assumption-plain-english-all-docs-and-premium-visuals`)
- **Date:** 2026-12-21
- **Extends:** ADR-280 (Plain Everyday Language, Zero Analogies, and Deep First-Principles Rewrite), ADR-277 (Deep 5-Whys Synthesis, 2.5D Isometric Visuals, Conference Whitepaper & 16-Slide Interactive Deck)

## Context

Even after removing metaphors in ADR-280, a reader with zero prior AI or machine learning background still encountered two readability barriers in the CMU 11-768 whitepaper and 16-slide conference deck:
1. **Unexplained ML terminology:** Phrases such as "neural network weights", "tokens", "gradients", "Macro-MCC", "TITO", "rollout worker", "prefix stitching", "LoRA", "MicroVM", and "off-policy" assumed prior ML training.
2. **Raw database snake_case identifiers in prose and slides:** Internal schema keys (`waiting_or_movement`, `boundary_constraint`, `incentive_or_proxy_gap`, `sample_support`, `feedback_or_delay`, `evidence_class: "repository_local_only"`) leaked directly into reader-facing tables and slide bullets.

## Decision

We upgraded `knowledge/cmu-11768/WHITEPAPER.md`, `knowledge/cmu-11768/conference-deck.json`, and `knowledge/cmu-11768/CONFERENCE_DECK.md` to a **Zero-Assumption Plain-English** standard:

1. **Four-line "Start Here (No AI Background Needed)" opener:** `WHITEPAPER.md` now opens by defining from scratch what an AI text model is, what a tool call is, what an agent loop is, and what updating the model means—using plain everyday words and zero analogies.
2. **Clean human labels for all six hard limits:** Every reader-facing occurrence of raw snake_case limit names is replaced with plain names:
   - **Rework & Waiting**
   - **No Hard Wall**
   - **Bad Grader Score**
   - **Missing Facts**
   - **Narrow Tries**
   - **Late Signal**
3. **Direct plain-English explanations for every ML mechanism:** Concepts are stated directly in everyday words (for example: "the saved numbers inside the AI model", "small word pieces turned into ID numbers", "the math step that updates the model", "a throwaway locked computer box", and "a balanced score that checks both false passes and false fails").
4. **Zero analogies, zero clichés, and exact lab numbers preserved:** Automated checks confirm zero banned phrases, zero analogy markers, zero raw snake_case limit names, and full preservation of all grounded lab measurements (`84.6%` saved work, `99.8%` vs. `16.8%` 5-in-a-row reliability, `38.0%` → `1.5%` attack escapes, `78.2%` fake accuracy vs. `0.000` balanced score, `15%` false-pass rate capping 64 tries at `60%`, `29%` → `>90%` machine use, and `7.15×` less repeated training work).

## Preserved Contracts & Boundaries

- **Deck schema & E2E contract preserved:** `knowledge/cmu-11768/conference-deck.json` keeps `schema_version: "conference-deck/v1"`, `title: "From Prompts to Proof-Carrying Agent Systems"`, `total_slides: 16`, all 11 `visual_type` values, all 5 `/illustrations/*.jpg` paths, `key_stat`, `deep_why_callout`, `bullets`, and `speaker_notes`.
- **1-to-1 Markdown parity:** `knowledge/cmu-11768/CONFERENCE_DECK.md` is regenerated directly from `knowledge/cmu-11768/conference-deck.json`.
- **No app, script, or test mutations:** `apps/web/`, `scripts/`, and `tests/` remain untouched.
