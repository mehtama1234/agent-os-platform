# ADR-286: Waves 2 & 3 — Whitepaper-as-UX, SOTA Horizon & Commercial Explorer, Live Backend ROI & Enterprise Launch Playbook

- **Status:** Accepted
- **Date:** 2026-12-21
- **Scope:** `apps/web/src/SotaResearchMap.tsx`, `apps/web/src/CourseVisualsAndDeck.tsx`, `apps/web/src/Landing.tsx`, `apps/web/src/landing.css`, `apps/api/routers/public_studio.py`, `apps/api/main.py`, `docs/deployment/ENTERPRISE-INVESTOR-LAUNCH-PLAYBOOK.md`, `tests/unit/test_public_studio_endpoints.py`

## Context
Wave 1 (ADR-285) added 243 plain-English 3–5 Year Future & Commercial Opportunity fields across all 9 Pillars / 27 Subtopics, authored the 8,401-word `docs/ALL-9-FIELDS-WHITEPAPER.md`, and generated 3 new standalone Coffee-Cream HTML/PDF exports (12-slide Investor Deck, 10-slide Enterprise Deck, and All-9-Fields Whitepaper).

Waves 2 & 3 bring that entire corpus live into the interactive web experience, connect the public landing page to real FastAPI backend endpoints, and package the enterprise/community production launch playbook.

## Decision
1. **Interactive SOTA 3–5 Year Horizon & Commercial Explorer (`apps/web/src/SotaResearchMap.tsx`):**
   - Rendered all 243 new Wave 1 fields (`why_it_is_hard`, `future_3_to_5_years`, `commercial_opportunity`) inside every Pillar header and Subtopic card with a clean Focus View Switch (`All Sections` · `Next 3–5 Years` · `Commercial Opportunity`).
2. **Whitepaper-as-UX & 5-Export Distributable Studio (`apps/web/src/CourseVisualsAndDeck.tsx`):**
   - Added a 5-card **Distributable Decks & Whitepapers (Print / Save as PDF)** bar at the top of both `ConferenceDeckPresenter` and `WhitepaperStudio`.
   - Added a scroll-synced top reading-progress bar (`#whitepaper-reading-progress`) and an embedded interactive **Live Math Check** slider widget directly inside `WhitepaperStudio`.
3. **Landing Live Backend Proof, Enterprise ROI Calculator, Press Kit & Tiers (`apps/web/src/Landing.tsx`, `landing.css`):**
   - Added an interactive 3-slider **Enterprise ROI Calculator** wired to `GET /healthz` and `POST /api/v1/public/roi-estimate` (with deterministic offline fallback), a 4-card **Distributable Press Kit** strip, and an honest 3-tier **Community / Team / Enterprise** deployment overview.
4. **Public Press-Kit & ROI Backend Router + Enterprise Launch Playbook:**
   - Added modular router `apps/api/routers/public_studio.py` (`GET /api/v1/public/press-kit` and `POST /api/v1/public/roi-estimate`) registered cleanly in `apps/api/main.py` with zero inline routes and zero regressions to hosted `503` holds or hexagonal package invariants.
   - Authored `docs/deployment/ENTERPRISE-INVESTOR-LAUNCH-PLAYBOOK.md` covering production OIDC/SSO & multi-tenant RBAC, HTTPS/Postgres/OpenTelemetry deployment, community open-lab contributions, and a 30-day enterprise design-partner runbook.

## Verification
- `pytest tests/unit/test_public_studio_endpoints.py tests/unit/test_architecture_invariants.py tests/unit/test_hosted_readiness_holds.py tests/unit/test_content_quality_gate.py -v` → all tests pass.
- `npm --prefix apps/web run build` → green (zero TypeScript or Vite errors).
- All 5 GitHub Actions CI jobs (including full Playwright E2E) pass green.
