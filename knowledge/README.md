# Unified Agentic Knowledge Library (`knowledge/`)

All agentic AI courses, paper matrices, MML Why-Ladder briefs, and reference code patterns live here so we never need to spawn another standalone course repo.

## Current Curated Courses
- **`cmu-11768/`** — CMU 11-768: AI Agents (Fall 2026, Graham Neubig & Daniel Fried): 61-paper arXiv matrix (`papers/`), 8 enriched deep surveys (`deep-surveys/`), 8 validated MML briefs (`mml/`), and 9 A1–A3 Python/Jinja reference source files (`reference-code/`).
- **`stanford-cs146s/`** — Stanford CS146S: Modern Software Developer (Fall 2026): 15 validated MML briefs on demand-side coding harnesses, MCP ergonomics, Authority Maps, and software factories.
- **`stanford-cs329a/`** — Stanford CS329A: Self-Improving AI Agents: 4 validated MML briefs on process supervision, repeated sampling, and verifier selection gaps.
- **`stanford-cs329z/`** — Stanford CS329Z: Engineering AI Agents (Fall 2026, Diyi Yang, Michael Ryan, John Yang): 17 slide digests (1,491 pages, `slides-digests/`), 38-paper arXiv matrix (`papers/`), 93 reference code files (`reference-code/`), and 8 deterministic Zero-GPU Python verification labs (`labs/`).
- **`google-advent-of-agents/`** — Google Advent of Agents (Seasons 1–4, 91 published days, anchored on S4 Day 04 "AI harnesses and production agents"): SHA-256 pinned season indices & digests (`seasons/`, `raw-digests/`), frontier sources & deep surveys, Investigation Radar (`analysis/survey/topics-to-investigate.md`), and 8 deterministic Zero-GPU Python verification labs (`labs/`).

## Rule for Adding Future Agentic Courses (e.g., CS329Z, 2027 Workshops)
1. Create `knowledge/<course-slug>/` with ONLY lightweight Markdown/JSON digests and reference code (never commit raw multi-MB PDFs or generated HTML sites).
2. Pin every claim to a source URL + SHA-256 hash and classify new findings as `durable_law`, `active_systems_moat`, or `temporary_harness_patch`.
3. Update `docs/vision/durable-laws-vs-hacks.md` and `specs/ADRs/` whenever a new course introduces a new durable engineering law.
