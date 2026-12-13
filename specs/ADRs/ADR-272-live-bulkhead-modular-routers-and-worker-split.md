# ADR-272: Live Bulkhead Middleware, Modular API Routers & Dedicated Background Worker Split

- **Status:** Accepted
- **Date:** 2026-12-13
- **Extends:** ADR-271 (Modular 4-Plane Boundary Gate & Scalability Controls)

## Context
ADR-271 introduced `TenantConcurrencyBulkhead`, `PoolScaleProfile`, and AST 4-plane modularity checks, while `apps/api/main.py` remained a ~4,480-line monolith that spawned background maintenance loops inside every HTTP worker process.

## Decision
1. **Live Bulkhead Backpressure (`apps/api/production_middleware.py`):**
   - `TenantBulkheadMiddleware` wires `packages.core.scalability.TenantConcurrencyBulkhead` directly into the FastAPI request pipeline, enforcing per-tenant + global in-flight concurrency caps (`503`) and 60s sliding-window rate limits (`429`) while exempting `/healthz` and `/readyz`.
2. **Modular Domain Routers (`apps/api/routers/`):**
   - Extracted 5 cohesive FastAPI routers out of `apps/api/main.py` while keeping `create_app` as a clean dependency-injection composition root and preserving 100% OpenAPI schema parity:
     - `apps/api/routers/health.py` (`/healthz`, `/readyz`)
     - `apps/api/routers/platform_slo.py` (`/v1/platform/slo`)
     - `apps/api/routers/session.py` (`GET/POST /v1/session`)
     - `apps/api/routers/vaultops_shadow.py` (`/v1/vaultops/shadow/*`)
     - `apps/api/routers/proxy_evals_skills.py` (`/v1/proxy/execute`, `/v1/evals/score`, `/v1/skills/ablate`)
3. **Multi-Worker Pool Budget & Dedicated Worker Split (`scripts/run_api.py`, `scripts/run_worker.py`, `compose.yaml`):**
   - `scripts/run_api.py` validates `PoolScaleProfile` against `AGENT_WORKERS` and `AGENT_DB_MAX_CONNECTIONS` before spawning Uvicorn workers.
   - `AGENT_DISABLE_IN_PROCESS_WORKERS=1` disables in-process background loops on stateless HTTP replicas, paired with `scripts/run_worker.py` (and optional `worker` profile in `compose.yaml`).

## Consequences
- Zero new public API routes; all 101 OpenAPI operations and hosted fail-closed boundaries remain unchanged.
- `tests/unit/test_architecture_boundaries.py`, `tests/unit/test_scalability_and_readiness.py`, and `tests/unit/test_production_hardening.py` enforce all guarantees in CI.
