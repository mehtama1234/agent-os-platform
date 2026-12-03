# ADR-012: Multi-Tenant Auth Hardening Across Platform Routers

- **Status:** Accepted
- **Date:** 2026-12-03

## Context & Threat Model
Core Agent OS endpoints in `apps/api/main.py`, `apps/api/vaultops_releases.py`, and `apps/api/vaultops_studies.py` enforce tenant credentials via the `identify` and `tenant` FastAPI dependencies (`TenantAuthorization` Bearer header or `agent_session` cookie). However, four platform routers added in ADR-008 through ADR-011 (`vaultops_writes`, `tito_gateway`, `citedesk_pilot`, and `closed_loop`) were previously mounted as static `APIRouter` instances without `Depends(tenant)`.

When `AGENT_TENANT_KEYS` (or explicit `access` in `create_app`) is configured, leaving those four routers outside the auth boundary exposes three concrete risks:
1. **Unauthenticated execution & data access:** Callers without a valid tenant credential could execute live VaultOps refund writes, inspect or inject TITO inference turns, query CiteDesk provenance/policy endpoints, or trigger closed-loop cycles.
2. **Cross-tenant IDOR & write spoofing:** An authenticated caller for `tenant_b` could pass `tenant_id="tenant_a"` in a request body or query parameter, or directly reference `tenant_a`'s `intent_id` / `run_id`, reading or mutating another tenant's records.
3. **Blind-reviewer privilege escalation:** Credentials designated in `VAULTOPS_STUDY_REVIEWERS` are restricted strictly to blind adjudication (ADR-007) and must never reach operational write, telemetry, provenance, or closed-loop endpoints.

## Decision
Standardize all four routers on a uniform, fail-closed router factory pattern:

1. **Uniform Router Factory (`make_router`):**
   - `apps/api/vaultops_writes.py`: `make_router(tenant_dep: Callable[..., Any] | None = None) -> APIRouter`
   - `apps/api/tito_gateway.py`: `make_router(tenant_dep: Callable[..., Any] | None = None) -> APIRouter`
   - `apps/api/citedesk_pilot.py`: `make_router(tenant_dep: Callable[..., Any] | None = None) -> APIRouter`
   - `apps/api/closed_loop.py`: `make_router(tenant_dep: Callable[..., Any] | None = None) -> APIRouter`
   - Every module retains a module-level `router = make_router(None)` for backwards compatibility with standalone unit tests.

2. **Auth Enforcement Boundary (`app.state.auth_enforced`):**
   - `apps/api/main.py` sets `app.state.auth_enforced = bool(tokens)` and mounts all four routers via `make_router(tenant)`.
   - Every route in each router attaches `request: Request` and `owner: str = Depends(tenant_dep)` (falling back to a `"demo"` dependency only when `tenant_dep is None`).
   - When `tokens` is non-empty, `tenant_dep` automatically rejects missing or invalid credentials with `401` and rejects blind-reviewer credentials with `403`.

3. **Fail-Closed Cross-Tenant Invariants (when `app.state.auth_enforced` is `True`):**
   - **Explicit `tenant_id` check:** Any endpoint accepting `tenant_id` in the request body or query parameters verifies `tenant_id == owner` and raises `HTTPException(403, "Cross-tenant access denied")` on mismatch.
   - **VaultOps Writes (`vaultops_writes.py`):** `GET /intents` forces `tenant_id = owner` and scopes `summary` counts to `owner`. `GET /intents/{intent_id}` and `POST /intents/{intent_id}/reconcile` verify `record.mandate.tenant_id == owner` (`403` on mismatch). `POST /execute` and `POST /chaos` verify `body.tenant_id == owner`.
   - **TITO Gateway (`tito_gateway.py`):** Tracks run ownership (`_run_owners[run_id] = owner`) on `POST /turns` and `POST /ingest`, rejects cross-tenant appends or reads on `run_id` with `403`, filters `GET /runs` strictly to `owner`, and stamps `tenant_id = owner` on responses.
   - **CiteDesk Pilot (`citedesk_pilot.py`):** Enforces `tenant_dep` on all four routes, validates optional `tenant_id` against `owner` (`403` on mismatch), and stamps `tenant_id = owner` on responses.
   - **Closed-Loop Pipeline (`closed_loop.py`):** Enforces `req.tenant_id == owner` on `POST /run` and `tenant_id == owner` on `GET /cycles` (`403` on mismatch).

4. **Local Development Backwards Compatibility:**
   - When `app.state.auth_enforced` is `False` (empty `AGENT_TENANT_KEYS` or standalone `router = make_router(None)`), all existing unauthenticated local workflows and unit tests continue to operate identically.

## Verification
- `tests/integration/test_tenant_auth_hardening.py` exercises `401` unauthenticated/invalid-token rejection, `403` blind-reviewer isolation, `403` cross-tenant read/write rejection, tenant-scoped list/summary isolation, and `access={}` backwards compatibility across all four routers.
- Existing router test suites (`test_vaultops_writes.py`, `test_tito_gateway.py`, `test_citedesk_pilot.py`, `test_closed_loop.py`) continue to pass unmodified.
