# ADR-273: Router Decomposition Wave 2 & Render Dedicated Background Worker

- **Status:** Accepted
- **Date:** 2026-12-13
- **Extends:** ADR-272 (Live Bulkhead Middleware, Modular API Routers & Dedicated Worker Split)

## Context
Following ADR-272's extraction of 5 initial routers (`health`, `platform_slo`, `session`, `vaultops_shadow`, `proxy_evals_skills`), `apps/api/main.py` still held ~4,317 lines of inline route handlers and `render.yaml` did not yet declare the dedicated `agent-os-worker` background service.

## Decision
1. **Modular Domain Routers Wave 2 (`apps/api/routers/`):**
   - Extracted 18 additional routes (~680 lines) out of `apps/api/main.py` into 4 domain-bounded FastAPI routers:
     - `apps/api/routers/operator_deletion.py` (3 routes: `/v1/operator/provider-deletion-evidence*`)
     - `apps/api/routers/trajectories.py` (8 routes: `/v1/trajectories*`, `/v1/trajectory-splits*`)
     - `apps/api/routers/rl_kill_switch.py` (2 routes: `GET/PUT /v1/rl/kill-switch`)
     - `apps/api/routers/runs.py` (5 routes: `/v1/runs`, `/v1/runs/{key}`, `/clarify`, `/approve`, `/stream`)
   - Total modular routers under `apps/api/routers/`: **9 routers covering 28 routes**, keeping `apps/api/main.py` as the composition root with zero OpenAPI schema drift.
2. **Render Dedicated Worker Service (`render.yaml`):**
   - Set `AGENT_DISABLE_IN_PROCESS_WORKERS=1` on `agent-os-pilot` so stateless HTTP replicas do not compete on in-process maintenance loops.
   - Added dedicated `agent-os-worker` (`type: worker`, `python -m scripts.run_worker`, bounded `5+5` DB pool) in `render.yaml`.

## Consequences
- Zero new public API routes; all 101 OpenAPI operations, hosted fail-closed boundaries, and AST 4-plane modularity invariants remain intact.
