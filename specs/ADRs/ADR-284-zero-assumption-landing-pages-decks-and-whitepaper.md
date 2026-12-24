# ADR-284: Zero-Assumption Plain-Language Upgrade Across Landing Pages, Web App, Whitepaper & Conference Deck

- **Status:** Accepted
- **Date:** 2026-12-21
- **Scope:** `apps/web/src/Landing.tsx`, `apps/web/src/landing.css`, `apps/web/src/PlatformBlueprint.tsx`, `apps/web/src/Guide.tsx`, `apps/web/src/KnowledgeLibrary.tsx`, `apps/web/src/SotaResearchMap.tsx`, `apps/web/src/CmuCurriculumHub.tsx`, `apps/web/src/ZeroGpuPlayground.tsx`, `apps/web/src/CourseVisualsAndDeck.tsx`, `knowledge/cmu-11768/WHITEPAPER.md`, `knowledge/cmu-11768/CONFERENCE_DECK.md`, `knowledge/cmu-11768/conference-deck.json`, `scripts/export_conference_artifacts.py`, `apps/web/public/exports/*.html`, `apps/web/src/generated/knowledge-index.json`

## Context
Even after polishing all 67 Markdown writeups and standalone HTML exports (ADR-282 and ADR-283), a first-time visitor with zero prior AI/ML or distributed-systems background still encountered unexplained acronyms and domain shorthand on the public Landing Page (`/`), Platform Blueprint (`/platform`), Drawing Set (`/guide`), Research Library (`/library`), SOTA Research Map, CMU 11-768 Hub, and 10 Interactive Simulators (`TITO`, `KV-cache`, `Pass@k vs. Pass^k`, `GRPO`, `PRM vs. ORM`, `Macro-MCC`, `RLVR`, `MFL`, `MML`, `SFT`, `RAG`, `MCP`, `A2A`, `ADK`, `SLO`).

## Decision
1. **Zero-Assumption Entry & Landing Pages (`Landing.tsx`, `PlatformBlueprint.tsx`, `Guide.tsx`):**
   - Added a 3-card **"New to AI Agents? Start Here (No AI Background Needed)"** section right below the landing hero explaining (1) What an AI Agent is, (2) Why simple demos break on real work, and (3) How this platform solves it, with direct links to the Plain-English Whitepaper (`/library?tab=whitepaper`) and 16-Slide Conference Deck (`/library?tab=deck`).
   - Updated live landing counts (`5 Courses · 47 Briefs`, `10 Simulators · 36 Verified Labs`) and replaced all unexplained landing/blueprint/Guide jargon with plain everyday English.
2. **Zero-Assumption Library, SOTA Map & CMU Curriculum Hub:**
   - Added a **"New Here? How to Read This Library (No AI Background Needed)"** orientation bar in `KnowledgeLibrary.tsx`, a plain-English explainer + 6 plain-English Hard Limits (`Missing Facts`, `Rework & Waiting`, `Late Signal`, `Narrow Tries`, `No Hard Wall`, `Bad Grader Score`) in `SotaResearchMap.tsx`, and a **"What This Course Covers (In Plain English)"** banner + acronym plainizer in `CmuCurriculumHub.tsx`.
3. **Zero-Assumption Interactive Simulators & Deck UI:**
   - Added an **"In Plain English (No Background Needed)"** helper box to all 10 simulators in `ZeroGpuPlayground.tsx` and replaced unexplained acronyms in titles, labels, and descriptions with plain everyday wording.
   - Added a collapsible **8-Term Plain-English Glossary** strip to both the Whitepaper Studio and Conference Deck viewer in `CourseVisualsAndDeck.tsx`.
4. **Whitepaper & Standalone 16-Slide Conference Deck Glossary:**
   - Embedded the **8-Term Plain-English Glossary** (*AI text model*, *Word piece*, *Context window*, *Agent loop*, *Sandbox*, *Automated checker*, *Training loop*, *Review diff*) directly into *"Start Here (No AI Background Needed)"* in `WHITEPAPER.md` and `cmu-11768-whitepaper.html`.
   - Added a **"Glossary (G)"** toggle button and Coffee-Cream slide-over drawer (bound to key `G` and `Escape`) right next to `Notes (N)` in `cmu-11768-conference-deck.html`, synced `knowledge-index.json`, and refreshed both editorial scorecards.

## Verification
- `python3 scripts/review_writeups_and_decks.py --all-courses --write-scorecard` → **67 / 67 PASS** (exit 0).
- `pytest tests/unit/test_content_quality_gate.py tests/unit/test_knowledge_index.py -v` → **19 passed**.
- `npm run build` in `apps/web` → green (zero TypeScript or Vite errors).
- All 5 GitHub Actions CI jobs (including full Playwright E2E) verified green.
