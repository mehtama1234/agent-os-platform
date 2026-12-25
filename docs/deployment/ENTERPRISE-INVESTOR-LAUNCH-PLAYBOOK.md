# Agent OS Platform — Enterprise, Investor & Community Production Launch Playbook

This operational guide walks engineering, security, and go-to-market teams from a verified local build to a live, multi-tenant production deployment and 30-day design-partner rollout. Every step is written in plain language and anchored to the actual scripts, environment variables, and safety gates in this repository.

---

## 1. Production SSO/OIDC & Multi-Tenant RBAC Checklist

Before onboarding any external enterprise workspace, replace static demo credentials with scoped, named operator identities and enforced tenant boundaries.

### Identity & Access Prerequisites
- [ ] **Disable demo auth**: Set `AGENT_ENV=production` so demo bypasses are hard-disabled at startup (`apps/api/runtime_config.py`).
- [ ] **SSO/OIDC edge termination**: Place an OIDC-compliant identity proxy (e.g., Okta, Microsoft Entra ID, Auth0, or Cloudflare Access) in front of the API and React console to issue short-lived signed session tokens and map IdP groups to tenant operator roles.
- [ ] **Provision per-tenant credentials offline**: Generate distinct, high-entropy (32+ byte) operator keys outside source control using:
  ```bash
  python3 scripts/provision_tenant.py \
    --tenant-id <partner-slug> \
    --operator Coordinator \
    --operator Reviewer \
    --operator FinanceOwner \
    --operator PartnerOwner \
    --release-operator Coordinator \
    --cohort-source-owner PartnerOwner \
    --output /secure/pilot-secrets/<partner-slug>.json
  ```
- [ ] **Assemble separated role maps**: Build the four-eyes RBAC maps (`AGENT_TENANT_KEYS`, `VAULTOPS_RELEASE_OPERATORS`, `VAULTOPS_COHORT_SOURCE_OWNERS`, `VAULTOPS_STUDY_REVIEWERS`, `VAULTOPS_FINANCE_ADJUDICATORS`) using `python3 -m scripts.prepare_tenant_secret_config` so routing reviewers, finance adjudicators, and source-coverage owners are provably distinct identities.
- [ ] **Gate data-purpose consent**: Configure `AGENT_PURPOSE_GRANTORS` only after the partner's signed data-authority record is on file. Keep unapproved hosted data routes fail-closed (`503`) until purpose grants are active.
- [ ] **Verify database-level isolation**: Confirm the API runs under the restricted `agent_os_app` PostgreSQL role (`NOSUPERUSER`, `NOBYPASSRLS`, `NOINHERIT`) and that Row-Level Security (RLS) is forced on every tenant-owned table.
- [ ] **Rehearse kill switches**: Confirm any named operator can trip `PUT /v1/vaultops/writes/kill-switch` and `PUT /v1/rl/kill-switch`, and that only a designated release operator can resume them.

---

## 2. Public HTTPS / CDN / PostgreSQL Deployment & OpenTelemetry Observability

### Network, TLS & Edge Caching
- [ ] **Public HTTPS & strict TLS**: Serve the unified API + React console container behind a TLS 1.3 load balancer or managed PaaS (see `render.yaml` and `docs/deployment/SELF-HOSTED-COMPOSE-AND-RENDER.md`).
- [ ] **CDN split for static vs. tenant routes**:
  - Cache immutable frontend assets (`/assets/*`) and static press-kit exports (`/exports/*.html`) at the CDN edge.
  - Never cache tenant-scoped API routes (`/v1/*`); the API enforces `Cache-Control: no-store` on all tenant data and control paths.
  - Keep public read-only studio endpoints (`GET /api/v1/public/press-kit`, `POST /api/v1/public/roi-estimate`) and infrastructure probes (`GET /healthz`, `GET /readyz`) reachable without tenant credentials.
- [ ] **Reverse-proxy body limits**: Set edge request-body caps at or below the application's 16 MiB cap (and 2 MiB on the exact-token capture shim) so oversized payloads fail fast with `413`.

### PostgreSQL Capacity & Backup Rehearsal
- [ ] **Connection pool budget**: Size Uvicorn workers and SQLAlchemy pools using `AGENT_WORKERS`, `AGENT_DB_POOL_SIZE`, `AGENT_DB_MAX_OVERFLOW`, and `AGENT_DB_MAX_CONNECTIONS`. Startup fails closed via `scripts/run_api.py` if peak connections exceed the cluster budget.
- [ ] **Run migrations out-of-band**: Execute Alembic migrations via the one-shot migration role (`MIGRATION_DATABASE_URL`) before rolling API containers. Never pass migration credentials to the runtime API container.
- [ ] **Rehearse logical restore before go-live**: Run `python3 -m scripts.verify_postgres_backup` against at least two seeded tenants, verify cross-tenant denial on the restored scratch database, and seal the custody record with `python3 -m scripts.register_recovery_manifest_custody`.

### Observability, Rate Limiting & OpenTelemetry
- [ ] **Structured JSON access logs & correlation**: Verify `X-Request-ID` propagation and structured logs (`AGENT_STRUCTURED_LOGS=1`, automatically enabled in `staging` and `production`).
- [ ] **Per-tenant concurrency & rate bulkhead**: Set `AGENT_RATE_LIMIT_RPM`, `AGENT_MAX_INFLIGHT_PER_TENANT`, and `AGENT_MAX_GLOBAL_INFLIGHT` so a noisy neighbor receives `429`/`503` with `Retry-After` without starving other tenants or health probes.
- [ ] **OpenTelemetry tracing & decision replay**: Export traces from the API and decision-replay pipeline to your OTLP collector (Grafana Tempo, Honeycomb, Datadog, or Jaeger) with `request_id`, `tenant_id` (hashed/scoped), `route`, and `status_code` attributes—never raw prompts or customer payloads.
- [ ] **Service SLO alerts**: Configure `PILOT_SLO_THRESHOLDS` and `PILOT_SLO_ALERT_WEBHOOKS` (HTTPS + 32+ char HMAC secret) and verify firing/resolved delivery to the on-call receiver.
- [ ] **Pre-flight readiness check**: Run `python3 scripts/check_production_readiness.py` and `python3 scripts/audit_hosted_route_matrix.py --environment production` before every release tag.

---

## 3. Community Open-Lab & Benchmark Contribution Workflow

Agent OS ships with 9 research fields, 27 open problems, 81 approaches, 47 course briefs, and 36 zero-GPU deterministic verification labs. External researchers and engineers can add new labs or benchmark slices using a strict four-step gate:

1. **Fork & pick a bounded mechanism**:
   - Choose one open problem or failure mode (e.g., prefix-cache eviction, verifier gaming, multi-step reliability compounding, or tool-call idempotency).
   - Keep every lab **zero-GPU and deterministic** (fixed random seed, pure Python / NumPy, runtime under 5 seconds on a standard CPU).
2. **Author the plain-language brief + lab together**:
   - Every lab must ship with a plain-language explanation stating: (a) what changed, (b) the exact causal mechanism without circular result-words, (c) which fundamental limit it hits, (d) an everyday physical picture, and (e) the exact disproof test.
   - Pin all primary sources with exact file paths or URLs and SHA-256 digests.
3. **Run the local verification gates**:
   ```bash
   pytest tests/unit/test_architecture_boundaries.py \
          tests/unit/test_content_quality_gate.py \
          tests/unit/test_public_studio_endpoints.py -v
   ```
   - Confirm zero inline routes in `apps/api/main.py` and zero upward imports across the 4-plane package boundaries.
4. **Open a Pull Request for Meaning Review**:
   - Automated CI runs the architecture boundary check, content quality gate, and unit test suite.
   - A maintainer completes Meaning Review (`Accept / Revise / Reject`) before new benchmark claims are promoted from draft to verified status.

---

## 4. 30-Day Enterprise Design-Partner & Investor Demo Runbook

### Week 1 (Days 1–7): Readiness Verification & Press-Kit Distribution
- **Verify live stack**: Confirm `GET /healthz`, `GET /readyz`, `GET /api/v1/public/press-kit`, and `POST /api/v1/public/roi-estimate` return `200 OK` over HTTPS.
- **Distribute tailored Coffee-Cream HTML briefings** (all listed with live SHA-256 digests at `/api/v1/public/press-kit`):
  - **Investors**: `agent-os-investor-deck.html` + `all-9-fields-whitepaper.html`
  - **Enterprise Buyers & CISOs**: `agent-os-enterprise-deck.html` + this Launch Playbook
  - **Academic / Research Advisors**: `cmu-11768-conference-deck.html` + `cmu-11768-whitepaper.html`
- **Lock 2–3 design-partner discovery calls** focused on one measurable workflow (e.g., VaultOps refund reconciliation or CiteDesk grounded policy verification).

### Week 2 (Days 8–14): Live Executive & Technical Demo Script (20 Minutes)
1. **Minutes 0–4 — Plain-Language Problem & ROI Estimator**:
   - Open the landing page ROI calculator backed by `POST /api/v1/public/roi-estimate`.
   - Plug in the partner's real monthly task volume, average turns per task, and current single-step reliability to show deterministic prefix-rework savings, 5-step checkpointed reliability lift, and monthly human review hours saved.
2. **Minutes 4–10 — 4-Plane Architecture & Safety Controls**:
   - Walk through Plane 1 (execution & prefix-cache reuse), Plane 2 (deterministic verifiers & policy gates), Plane 3 (consent-bound flywheel & rollback), and Plane 4 (human review console).
   - Demonstrate fail-closed behavior (`401`/`503` without consent grant) and live kill-switch stop/resume separation of duties.
3. **Minutes 10–16 — Zero-GPU Lab & Evidence Replay**:
   - Run one deterministic lab relevant to the partner's domain and inspect the replayable decision trace and SHA-256 receipt.
4. **Minutes 16–20 — Shadow Pilot Scoping**:
   - Agree on shadow-only success metrics, retention window (`PRODUCT_ARTIFACT_RETENTION_DAYS`), SLO thresholds, and named operator roles.

### Week 3 (Days 15–21): Shadow Pilot Provisioning
- Provision isolated partner tenant credentials (`scripts/provision_tenant.py` + `scripts/prepare_tenant_secret_config.py`).
- Run a dry-run backup/restore rehearsal with the partner's tenant ID included (`scripts/verify_postgres_backup.py`).
- Begin read-only shadow reconciliation with daily SLO reviews via `GET /v1/platform/slo`.

### Week 4 (Days 22–30): Scorecard Review & Conversion Gate
- Export the 14-day shadow scorecard: avoided failures, reviewer agreement rate, latency p95, and zero cross-tenant or policy violations.
- Present the verified evidence packet alongside the investor/enterprise briefing to convert the design partner to a paid annual workspace or trigger a clean offboarding using `docs/deployment/TENANT-DATABASE-OFFBOARDING.md`.
