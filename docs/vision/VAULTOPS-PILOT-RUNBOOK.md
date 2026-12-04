# VaultOps pilot runbook

This runbook describes the smallest deployment that can support a real read-only shadow pilot. It assumes the API and browser bundle are deployed behind HTTPS and that the support and billing systems can produce tenant-scoped JSON exports.

The [production north star and execution roadmap](PRODUCTION-NORTH-STAR-AND-EXECUTION-ROADMAP.md) defines the three-partner progression and the gates that must be passed before expanding beyond this read-only runbook.

## Before a tenant is enabled

1. Set `AGENT_ENV=production`. The service refuses to start without `AGENT_TENANT_KEYS` in this environment.
2. Configure unique credentials of at least 24 characters for each named coordinator, independent reviewer, and VaultOps operator. A reviewer credential must be unique across every tenant credential. Set `VAULTOPS_STUDY_REVIEWERS` and `VAULTOPS_RELEASE_OPERATORS` to the tenant-to-role-name mappings. A release operator can re-enable refund dispatch after a kill-switch stop.
3. Choose `VAULTOPS_STUDY_RETENTION_DAYS` between 1 and 3650. The default is 90 days. Choose `VAULTOPS_AUDIT_PAGE_SIZE` between 10 and 1000.
4. Use one PostgreSQL DATABASE_URL for the shared application schema and terminate TLS before the API. The runtime role must be a non-superuser without BYPASSRLS; use a separate migration role and set APP_DATABASE_ROLE to the runtime role name. The migration runner creates or hardens the runtime role and grants schema access using APP_DATABASE_PASSWORD.
5. Before serving, apply reviewed migrations with MIGRATION_DATABASE_URL set to the migration-role URL and run python -m scripts.db_migrate. The API checks that its schema is current and refuses to serve on a stale schema. Keep the migration URL and app-role password out of the API process.
6. Keep provider credentials in the host-side proxy. Never put them in an export or a browser upload.
7. Probe `/healthz` for liveness and `/readyz` for database readiness. The readiness route is for deployment health checks and returns 503 while the shared database is unavailable.

The shared container and Render release blueprint are documented in the [Compose and Render deployment guide](../deployment/SELF-HOSTED-COMPOSE-AND-RENDER.md). This is deployment preparation only; do not enable a tenant until live HTTPS smoke, recovery drills, support ownership, and consented data procedures are complete.

The migration command creates and grants access to the shared tables; it does not import records from the former standalone CLOSED_LOOP_DB, FORGEPROOF_DB, FAST_LOOP_DB, or VaultOps SQLite files. The first pilot must use a clean shared database. For disposable synthetic development data, reset by recording which old files are being retired, confirming they contain no tenant/customer evidence, preserving any required snapshot outside the application directory under the repository retention policy, and pointing every service at the new DATABASE_URL. Keep retired databases out of the serving path. For any file that may contain customer data, stop and obtain the tenant's retention, export, and deletion instructions; do not reset it or load it into the shared database. A reviewed importer with per-tenant mapping and reconciliation evidence is required before carrying such records forward.

## Coordinator procedure

1. Define the eligible population, cutoff timestamps, existing-workflow routing, and the support and finance timing protocol before opening the study.
2. Export all eligible support and billing rows, including ordinary matches, unresolved cases, failures, and pending refunds. Keep the original files in the tenant’s controlled evidence store.
3. Open **VaultOps → Pilot comparison**, upload both exports and the protocol, and enroll the cohort. The enrollment digest binds the source contents and tenant. Repeating the same request is idempotent. A changed request with the same study ID is rejected.
4. Use **View pilot telemetry** to check that evidence opens, judgments, seals, exports, and rejected requests are moving as expected. Tenant request SLO metrics are available at `GET /v1/platform/slo`; they report recent request counts, 5xx rates, and latency aggregates. Neither endpoint currently pages an operator.
5. Ask the independent reviewer to inspect every enrolled case. The reviewer sees the source evidence and records a routing judgment and reason without seeing the two workflow predictions.
6. Reconcile any reviewer correction before the coordinator seals. Seal with a reason after the planned window. The derived export contains no support or billing rows and is safe to place in the pilot evidence store.

## Recovery and incident handling

- Any named tenant operator can stop refund dispatch with `PUT /v1/vaultops/writes/kill-switch` and a non-empty incident reason. Read the current state and recent audit events with `GET /v1/vaultops/writes/kill-switch`. While disabled, new dispatch and outbox retry are held; authoritative provider readback remains available. A request already submitted to the provider may finish. Only a configured `VAULTOPS_RELEASE_OPERATORS` identity can re-enable dispatch.
- A stale evidence digest or revision is a recoverable conflict. Reopen the original export and refresh the study before retrying.
- A reviewer cannot open a study if that named credential enrolled the study or previously recorded a decision on one of its cases. Assign a genuinely independent reviewer.
- An expired study returns `410` and cannot be reopened through the API. Retain only the derived report and audit evidence required by the tenant’s agreed policy. Start a new study for a new evidence window.
- A reviewer, tenant, or source mismatch returns `403`. Treat repeated mismatches as a configuration incident and rotate the affected credential.
- Source systems are never written by this pilot. A support or billing mutation requires a separate, explicitly approved workflow and the credential proxy.

## What the report proves

The report proves that the two recorded routing policies were compared on the same frozen cohort and that each independent judgment has an actor, reason, revision, timestamp, and evidence digest. It reports pending and uncertain cases, missing incumbent decisions, merchant concentration, MCC, precision, recall, and paired handling-time measurements.

The bundled exports and protocol are synthetic. They prove the lifecycle, isolation, idempotency, retention boundary, and UI behavior. They do not establish a customer’s accuracy, time savings, causal effect, adoption, or willingness to pay. Those outcomes require consecutive partner cases, baseline observations, independent adjudication, and a pre-agreed maturity window.
