# ADR-274: Zero Inline HTTP Routes in `apps/api/main.py` (Pure Composition Root)

- **Status:** Accepted
- **Date:** 2026-12-13
- **Extends:** ADR-273 (Router Decomposition Wave 2 & Render Dedicated Worker)

## Context
After ADR-272 and ADR-273, 14 inline HTTP routes across 3 large domains (`consents`, `source_families`, and `rl_jobs`) remained inside `apps/api/main.py` (`3,712` lines).

## Decision
1. **Final Modular Router Extraction (`apps/api/routers/`):**
   - Extracted the final 3 domain route groups out of `apps/api/main.py`:
     - `apps/api/routers/consents.py` (5 routes: `/v1/consents/grants*`)
     - `apps/api/routers/source_families.py` (5 routes: `/v1/source-families*`)
     - `apps/api/routers/rl_jobs.py` (4 routes: `/v1/rl/tito-training-sources`, `/v1/rl/jobs*`)
   - `apps/api/main.py` shrunk from `4,481` → **`1,956` lines (-56.4%)** and now serves strictly as the FastAPI composition root (middleware, lifespan, shared stores, and `app.include_router(...)` wiring across **12 modular routers covering all 42 routes**).
2. **Permanent CI AST Gate (`tests/unit/test_architecture_boundaries.py`):**
   - Added `test_main_py_has_zero_inline_http_routes` to permanently prevent any new `@app.{get,post,put,patch,delete}` route from being added inline to `apps/api/main.py`.

## Consequences
- Zero new public API routes; 100% OpenAPI schema parity across all 101 operations and hosted fail-closed boundaries preserved.
- Any future vertical product or domain endpoint must be mounted cleanly through `apps/api/routers/`.
