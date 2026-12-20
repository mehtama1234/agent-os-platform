# ADR-280: Plain Everyday Language, Zero Analogies, and Deep First-Principles Rewrite

- **Status:** Accepted (Implemented on `feat/adr-280-plain-everyday-no-analogy-deep-principles`)
- **Date:** 2026-12-20
- **Extends:** ADR-277 (Deep 5-Whys Synthesis, 2.5D Isometric Visuals, Conference Whitepaper & 16-Slide Interactive Deck), ADR-268 (Permanent Content-Quality CI Gate)

## Context

Direct user review of the CMU 11-768 whitepaper and 16-slide conference deck identified three readability barriers:
1. **Metaphors and analogies** stood in place of direct explanations of what the computer, math, or human reviewer actually does.
2. **Acronym-first writing** led sections with unexplained technical labels instead of explaining the physical or mathematical mechanism in plain everyday words first.
3. **Long, dense sentences** and vague filler verbs slowed reading and hid the real causal chain behind each agent failure.

## Decision

We completely rewrote `knowledge/cmu-11768/WHITEPAPER.md`, `knowledge/cmu-11768/conference-deck.json`, and `knowledge/cmu-11768/CONFERENCE_DECK.md` under four strict writing rules:

1. **Zero analogies or metaphors:** Every explanation states the real computer, math, probability, or human-attention mechanism directly.
2. **Plain everyday words before technical labels:** Every mechanism opens with what physically or mathematically happens (for example: why editing line 1 forces the computer to redo math for every word after it; why turning token number codes into text and back splits words differently; why a lazy grader gets 78.2% raw accuracy while missing every bug; why waiting on one slow worker leaves 70% of GPUs idle; and why a 70% single-step rate collapses to 16.8% over 5 consecutive steps).
3. **Zero marketing clichés, vague verbs, or circular result phrases:** All 21 banned phrases are absent across all four deliverables, verified automatically by script.
4. **Short, direct sentences:** Prose keeps average sentence length at or below 20 words, with every section answering *why it fails*, *why the obvious fix fails*, and *why the real fix holds*.

## Preserved Contracts & Boundaries

- **Deck schema & E2E title preserved:** `knowledge/cmu-11768/conference-deck.json` keeps `schema_version: "conference-deck/v1"`, exact title `"From Prompts to Proof-Carrying Agent Systems"`, `total_slides: 16`, all 11 bespoke `visual_type` values, and all 5 custom 2.5D illustration paths under `/illustrations/`.
- **1-to-1 Markdown parity:** `knowledge/cmu-11768/CONFERENCE_DECK.md` is generated directly from `knowledge/cmu-11768/conference-deck.json`.
- **Evidence boundary preserved (ADR-238):** Every quantitative figure remains pinned to repository-local specs and zero-GPU verification labs (`labs/lab01`–`labs/lab08`) with zero invented claims.
- **No app, script, or test mutations:** `apps/web/`, `scripts/`, and `tests/` remain untouched in this change.
