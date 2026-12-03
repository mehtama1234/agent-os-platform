# ADR-013: Live-Mode Pilot Smoke Harness & Pre-Flight Verification Contract

- **Status:** Accepted
- **Date:** 2026-12-03
- **Related:** `docs/vision/VAULTOPS-PILOT-RUNBOOK.md`, `apps/api/runtime_config.py`, `packages/core/policy.py`, `specs/ADRs/ADR-011-cross-product-closed-loop.md`

## Context

Agent OS already enforces strict runtime guardrails across its deployment boundary:

1. `apps/api/runtime_config.py` requires `AGENT_TENANT_KEYS` in `production`, validates `VAULTOPS_STUDY_RETENTION_DAYS` in `[1, 3650]` and `VAULTOPS_AUDIT_PAGE_SIZE` in `[10, 1000]`, and enforces unique, distinct credentials for independent blind reviewers in `VAULTOPS_STUDY_REVIEWERS`.
2. `packages/core/policy.py` enforces a fail-closed boundary for hosted inference (`openai`, `deepseek`, `anthropic`), requiring HTTPS `<PROVIDER>_TITO_URL`, `<PROVIDER>_MODEL`, and `<PROVIDER>_API_KEY`.
3. `packages/plane3_flywheel/closed_loop.py` (ADR-011) proves the end-to-end cross-product thesis across CiteDesk temporal policy provenance, VaultOps durable idempotent refund execution, and ScottyStudio TITO prefix reuse + contextual RL evaluation.
4. `docs/vision/VAULTOPS-PILOT-RUNBOOK.md` defines the operator pre-flight checklist before enabling any live pilot tenant (production environment, high-entropy disjoint credentials, tenant-owned PostgreSQL database, TLS termination, and tenant-free `/healthz` liveness).

Before enabling a live pilot deployment, operators need a single repeatable, zero-secret-leakage CLI harness (`scripts/pilot_smoke.py`) that verifies both environment configuration and live/in-process runtime invariants before traffic is admitted.

## Decision

Introduce a deterministic pre-flight and smoke verification harness at `scripts/pilot_smoke.py` backed by integration tests at `tests/integration/test_pilot_smoke.py`.

### 1. Pre-Flight Environment Validator (`validate_live_env`)

`validate_live_env(env, mode="live")` checks every production guardrail without mutating external state and without echoing any secret values:

- **Runtime environment:** `AGENT_ENV` MUST be `production`.
- **Tenant credentials (`AGENT_TENANT_KEYS`):** MUST be a non-empty valid JSON object mapping tenants to credential strings or named operator credential maps. Every token across all tenants and operators MUST have length `>= 24` characters (high-entropy minimum) and be globally unique.
- **Blind reviewer separation (`VAULTOPS_STUDY_REVIEWERS`):** MUST be a valid JSON object mapping `tenant_id -> list[reviewer_name]`. Each named reviewer MUST resolve to a distinct named credential under that tenant, MUST NOT duplicate another reviewer or coordinator token, and MUST satisfy `validate_reviewer_config`.
- **Retention & audit bounds:** `VAULTOPS_STUDY_RETENTION_DAYS` MUST be an integer in `[1, 3650]` (default `90`); `VAULTOPS_AUDIT_PAGE_SIZE` MUST be an integer in `[10, 1000]` (default `100`).
- **Database URL (`DATABASE_URL`):** In `live` mode, MUST use `postgresql+asyncpg://` or `postgresql://`. In `dry-run` mode, SQLite (`sqlite+aiosqlite://` or `sqlite://`) is permitted with an explicit warning. Credentials embedded in the URL are never printed.
- **Inference policy (`AGENT_POLICY`):** In `live` mode, MUST be one of `openai`, `deepseek`, or `anthropic` (`mock` is allowed only in `dry-run`). For hosted providers, `<PROVIDER>_TITO_URL` MUST start with `https://`, and `<PROVIDER>_MODEL` and `<PROVIDER>_API_KEY` MUST be non-empty.
- **ForgeProof Modal sandbox readiness (optional):** Checks `MODAL_TOKEN_ID` and `MODAL_TOKEN_SECRET`. Both present marks Modal sandbox readiness as configured; neither present emits a non-blocking warning; partial configuration (only one set) fails validation.
- **Zero-secret-leakage invariant:** Raw tenant keys, API keys, bearer tokens, database passwords, and Modal tokens MUST NEVER appear in stdout, stderr, or the returned JSON report.

### 2. Dry-Run Verification Mode (`--mode dry-run`)

`run_dry_run_smoke()` executes a self-contained, zero-network production-profile verification in a temporary directory:

1. Synthesizes high-entropy coordinator and independent blind reviewer credentials (`>= 24` chars, globally unique) and validates the dry-run environment.
2. Boots an isolated FastAPI app via `create_app(url=..., access=...)` driven over `httpx.AsyncClient(transport=ASGITransport(app=app))` inside the ASGI lifespan with `AGENT_ENV=production`.
3. Verifies `GET /healthz` returns HTTP `200` with `status == "ok"`, `environment == "production"`, and zero tenant data.
4. Verifies unauthenticated `GET /v1/session` fails closed with HTTP `401`.
5. Verifies authenticated coordinator `GET /v1/session` returns HTTP `200` with expected `tenant_id` and `study_role == "coordinator"`.
6. Verifies authenticated blind reviewer `GET /v1/session` returns HTTP `200` with `study_role == "reviewer"`.
7. Executes the ADR-011 closed-loop smoke cycle (May 2026 `$60` blocked under `refund_policy_v1` `$50` cap; August 2026 `$60` confirmed once under `refund_policy_v2` `$75` cap with `timeout_after_commit` and duplicate ticket simulation) and verifies SHA-256 policy provenance, idempotent execution (`total_refunded_cents == 6000`), TITO prefix reuse (`extends_prev_turn == True`, `kv_cache_hit_ratio > 0.5`), RL learner uplift (`candidate_minus_baseline_nll < -0.1`, `holdout_mcc > 0.7`), and tenant-isolated persistence across reload.
8. Emits a structured JSON readiness report to stdout and exits `0` on pass, `1` on failure.

### 3. Live Verification Mode (`--mode live --base-url https://...`)

`run_live_smoke(base_url, ...)` runs `validate_live_env(os.environ, mode="live")`, requires an HTTPS `base_url`, probes `<base_url>/healthz` for production liveness with zero tenant data, verifies unauthenticated `<base_url>/v1/session` fails closed with `401`, and—when `--bearer-token` or `PILOT_SMOKE_TOKEN` is supplied—verifies authenticated `<base_url>/v1/session` returns `200` with a `tenant_id`.

## Consequences

- Operators have a single deterministic command (`python3 scripts/pilot_smoke.py --mode dry-run` or `--mode live --base-url https://...`) aligned with every production guardrail in the codebase.
- Misconfigured credentials, non-HTTPS TITO endpoints, weak tokens, SQLite-in-production accidents, or reviewer/coordinator token collisions are caught before pilot launch.
- Because the JSON report is strictly redacted, it can be archived safely in deployment logs and pilot evidence stores.
