# Production North Star and Execution Roadmap

Decision memo — 3 December 2026

## Company thesis

Build the system that lets an operations team delegate a bounded, recurring decision and know whether the intended outcome actually occurred. The accountable person should see the authority granted, evidence used, action attempted, authoritative result, and unresolved disagreement.

The first commercial wedge is VaultOps for subscription businesses reconciling customer-support promises with billing outcomes. Begin with consecutive, read-only exports and a finance-adjudicated baseline. Earn a live connector grant only after shadow-mode value is demonstrated and the customer can revoke the grant immediately.

The business metric is cost per independently verified resolution, shown with eligible-case denominator, reviewer labor, model and infrastructure spend, reversals, and unauthorized-action count. The hard safety target for unauthorized writes is zero. Higher automation or model scores are not success if work is reopened or wrong actions become harder to recover.

## Product choices

1. Lead with VaultOps. Validate recurring volume, access, integration burden, and budget with design partners before treating the market thesis as proven.
2. Use ForgeProof as a verification proving ground. Fund a separate engineering product only if buyers show a review or assurance job that existing CI and agent controls do not solve.
3. Use CiteDesk as evidence infrastructure. Preserve temporal source identity and verified spans; a correct hash alone does not establish semantic truth.
4. Keep ScottyStudio internal until buyers demonstrate demand for evaluation and learning infrastructure as a standalone product.
5. Keep all future course and research material in this monorepo under knowledge/.

The durable asset is reusable authorization, evidence lineage, idempotent recovery, and calibrated verification across workflows. Model access, prompt tricks, dashboards, and traces alone are not a moat.

## Target architecture

Start with a modular monolith: one authenticated API and one shared production database, with explicit product and plane boundaries. Extract services only when load, fault isolation, or deployment ownership justifies the operational cost.

Tenant operator → API / identity / grants / audit → product adapters and four planes → PostgreSQL source of truth and transactional outbox → private object storage for large immutable artifacts → workers and external support, billing, inference, and sandbox providers.

PostgreSQL is the production source of truth. SQLite remains supported for local development and CI. Relational records carry tenant ownership, lineage, schema version, and retention state. Large artifacts may move to private object storage only when a tenant-scoped database receipt binds content digest, location, retention, and access policy. A database commit that initiates an external action records a durable intent and outbox event; retries reuse the same idempotency identity and reconcile against authoritative provider state.

Every tenant-owned table has a non-null tenant key, tenant-scoped uniqueness, and restrictive PostgreSQL row-level security. Authenticated tenant identity is installed transaction-locally; connection-pool reuse must not retain identity. Application database roles cannot bypass row security. Repository filters remain mandatory. SQLite has no equivalent RLS and relies on tenant-filtered repositories and isolation tests.

Inference and sandbox adapters declare their evidence and isolation guarantees. An API that returns text logprobs but not exact sampled token IDs cannot produce a TITO-complete training record. Mark that call non-trainable or reject it from a TITO-required path; never reconstruct token identity by retokenizing text. Local Docker is not automatically a hostile multi-tenant isolation boundary. Hosted execution requires an approved runtime with egress, resource, filesystem, credential, and cleanup controls.

## Repository review and starting evidence

Reviewed repository: main at e7dc26f562d7a7f322b802d0dede67032494a5c8. The checkout was clean before this roadmap was written.

The repository has meaningful offline product breadth: four product adapters and UI flows, auth-hardened APIs, tenant-oriented journal/release code, simulated VaultOps write recovery, temporal CiteDesk provenance, ForgeProof subprocess verification, and fast/slow flywheel components. The current baseline confirms the deterministic implementation and browser flows. It does not establish hosted integration or buyer value.

Specific production gaps found during review:

- packages/core/database.py creates its schema at application open with metadata.create_all and has no Alembic migration history.
- Closed-loop, ForgeProof, fast-loop, and VaultOps intents create separate SQLite stores. The API currently passes several independent database paths to test runs.
- PostgreSQL is accepted by the smoke contract, but the baseline used SQLite and did not exercise PostgreSQL RLS, concurrent migrations, connection-pool tenant reset, backups, or restore.
- Modal readiness is optional in live smoke. The default ForgeProof path is subprocess execution; no hosted hostile-code isolation was proven.
- The TITO API currently validates token arrays supplied by its caller; it is not an upstream inference proxy. No live provider has been qualified for exact sampled IDs and aligned probabilities or provider request receipts.
- The Modal sandbox adapter blocks network access and terminates the sandbox, but has no recorded image digest, explicit CPU/memory limits, tenant-scoped sandbox identity, artifact-integrity receipt, or hostile-code test evidence. No Compose or maintained cloud deployment manifest is present.
- Live smoke validates endpoint HTTPS and authentication but does not provision the service, exercise a real inference provider, or prove exact token-ID capture.
- CI runs Python tests, dry-run smoke, and the frontend build; it does not run the 40 Playwright E2E cases.
- Existing tests and fixtures are synthetic. There are no partner connector credentials, real paired exports, adjudicated customer cohorts, or commercial outcomes in the repository.

These findings make M1 (migration-backed shared state and PostgreSQL enforcement) the first implementation milestone. M2 remains gated on explicit provider and sandbox capability evidence. M4 cannot be declared complete from repository tests alone.

The starting baseline was run in this cloud session:

- python3 -m pytest specs/acceptance/ tests/ -q — 128 passed.
- python3 scripts/pilot_smoke.py --mode dry-run — ok=true.
- pnpm --dir apps/web build — passed.
- pnpm --dir apps/web test:e2e — 40 passed.

### Current execution status

- **M0 — reviewable architecture:** complete for the proposed plan and ADRs.
- **M1 — unified persistence:** in progress. Four pilot stores now share the SQLAlchemy persistence adapter and the API configures them from one DATABASE_URL. Alembic creates the shared schema; PostgreSQL RLS and transaction-local tenant context cover journal, pilot, review, release, recovery-lease, TITO turn, and TITO completion-intent records. VaultOps identity and idempotency constraints are tenant-scoped, and an upgrade migration converts the previous global constraints. Closed-loop cycle IDs and ForgeProof bundle IDs now also use tenant-composite primary keys; a follow-on migration preserves legacy records and permits cross-tenant ID reuse. A legacy SQLite upgrade test starts from globally unique VaultOps keys, preserves the existing intent, and verifies that claim/idempotency uniqueness becomes tenant-scoped. The PostgreSQL integration test exercises migrations, all four pilot stores, row isolation, spoofed writes, connection reuse, cross-tenant key reuse, duplicate-claim races, simultaneous cumulative-cap reservations, concurrent recovery claims, and TITO turn/request-intent isolation under RLS. SQLite covers cap races, reservation release, lease expiry, competing recovery workers, completed attempt telemetry, TITO recovery after API restart, and completion retries. Trusted TITO turn payloads persist by tenant/run/turn and run telemetry is reconstructed from stored rows. A durable inference request intent commits before the provider call, binds a deterministic upstream request ID to the input hash, and commits the turn and succeeded state together. A retry reuses the same identity or returns the committed result; changing input for the same turn is rejected. VaultOps uses its durable intent/event row as the initial outbox; recovery reads authoritative provider state before retrying with the same idempotency key. Recovery claims use tenant-scoped expiring leases; attempt counts/outcomes are visible in intent detail and error telemetry stores exception class only. Restart-before-dispatch and provider-commit-before-process-crash paths have SQLite coverage. The polling worker is implemented but is not activated while the app still has only a simulator provider; staging/production write and recovery routes return 503 until a live provider adapter exists. The migration runner now creates or hardens a restricted runtime role separately from the migration role, rejects runtime-owned databases/schemas/relations/functions, removes public-schema CREATE, and excludes Alembic state writes from application grants. A follow-on migration `5c28d1e6a904` adds separate durable learning-stop state and append-only events with tenant RLS. Live provider qualification remains open. A repeatable `pg_dump`/scratch-database restore verification utility is implemented and exercised against a disposable PostgreSQL 17.12 fixture; it restored a sample table and row and removed its scratch database. This is utility evidence only; a production-shaped application backup/restore and hosted-provider backup evidence remain outstanding. CI currently targets PostgreSQL 17; compatibility evidence for other supported versions remains open.
- **M2 — qualified adapters and deployment:** in progress. The API's TITO proxy negotiates identity and validates exact prompt/output IDs, aligned logprobs, finish reason, and usage. A separate vLLM shim now adapts `/inference/v1/generate`, persists tenant-scoped idempotency intents and successful responses in PostgreSQL, rejects ambiguous retries without resampling, and applies configured per-tenant response retention. Named operators can inspect safe call metadata and auditably abandon an unresolved call into a terminal no-resample tombstone. Its contract tests are green; no live vLLM endpoint has qualified it yet. The shim probes the configured model at startup and uses the shared Docker image; Render defines it as a separate HTTPS service. The shared image remains non-root and pinned; Compose runs PostgreSQL and a restricted app role. Render has not been deployed, and its hosted TLS, backups, restore and logs remain unverified. The current workspace has no `PILOT_SMOKE_BASE_URL`, `PILOT_SMOKE_TOKEN`, live `DATABASE_URL`, `AGENT_TENANT_KEYS`, `TITO_UPSTREAM_URL`, or `TITO_SHIM_OPERATOR_KEYS`, so no live deployment probe can run from this session. The selected Cloud environment status was rechecked on 2026-12-04: `runtime_variables` and `secrets` are both empty, the selected source configuration is unset, and only an unrelated generic port-3000 portal is declared; no pilot endpoint or deployment binding is available. A live deployment probe therefore requires a provisioned hosted target plus tenant and operator tokens, database credentials, pinned model/tokenizer and qualifying provider configuration. The GitHub connector can access the named public repository with push permission, but repo write access does not supply deployment secrets or customer evidence. The Modal sandbox path has not passed hostile-code/resource/egress/credential/cleanup checks. Both ForgeProof HTTP verification and ForgeProof product runs now fail closed with 503 in staging/production, because the existing subprocess and Modal paths are not qualified hostile-code boundaries.
- **M3 — governed loop:** proposal capture, conservative record-integrity checks, and contract groundwork. A Pydantic trajectory manifest requires versioned evidence references for all four products, shared tenant/source-family lineage, separate evaluation/training consent, retention/revocation state, TITO and verifier identity, disposition, and all five cost components. Tenant-scoped API endpoints persist and retrieve manifests with shared SQLAlchemy storage and PostgreSQL RLS. They label every submission `proposed_unverified` and hard-code evaluation/training eligibility to false; submitted metadata is not admitted into scoring or training. Library-level eligibility/accounting functions exclude stale, revoked, unverified, expired, or unconsented inputs from their cohort calculations; unit tests cover these rules, denominator disclosure, and failed-attempt cost. The read-only `/v1/trajectories/{trajectory_id}/integrity` endpoint now checks tenant-scoped ScottyStudio run-journal identity, canonical document digest, and revision. This establishes record integrity only: independent verification and evaluation/training eligibility remain false. ForgeProof, VaultOps, and CiteDesk references report unavailable because trusted product-specific checks are not implemented. VaultOps intent state is not a finance adjudication receipt, and CiteDesk corpus overrides and query results are transient, so neither product currently has a trusted persisted reference for admission. There is no common trusted evidence index binding product records to a trajectory. Keep all proposals unverified until trusted server-side references, independent adjudication, purpose consent, retention, and deletion are available across all four products. Do not add database persistence for raw CiteDesk corpus text or source exports until private tenant-scoped artifact storage, purpose consent, retention enforcement, and deletion are implemented; hashes and model-produced citation spans alone are not recoverable source evidence. The trajectory API therefore continues to label every submission `proposed_unverified` and ineligible. A deterministic grouped-split contract and tenant-scoped durable split registry freeze assignments by source family and reject cross-tenant cohorts or missing holdout families. A durable tenant-scoped revocation event prevents proposal reuse, marks dependent splits invalid, blocks later training, hides affected jobs, and rejects VaultOps release evaluation using revoked sources. This is local eligibility enforcement; external deletion and provider propagation remain unimplemented. These artifacts remain unverified and cannot admit data into scoring or training. External-reference verification and partner evidence remain open. M3 remains incomplete.
- **M4 — field readiness:** in progress, still not field-ready. Staging/production now require configured tenant credentials, reject credentials shorter than 24 characters or reused across operators/tenants, and never allow the unauthenticated demo identity; these checks are covered by tests. A bounded, no-persistence normalized CSV import command turns read-only ticket/refund exports into the existing VaultOps study input contract; it is a manual import seam, not a provider-native support or billing connector. There are no production support/billing connectors or design-partner outcome evidence. A tenant credential helper now creates unique named-operator bundles in a new mode-0600 file outside the repository, with release-operator membership validation and no token output; operators must still merge the bundle into an external secret manager, and automated tenant/role provisioning remains open. Incident/deletion workflow exercises remain open. Durable service request telemetry now aggregates per-minute request counts, 5xx counts, and mean/max latency by bounded route for each tenant; the authenticated snapshot endpoint supports 1–1,440 minute windows and metrics expire after 30 days. Study event counters now use a tenant-keyed SQLAlchemy table with atomic upserts, PostgreSQL RLS, and SQLite migration parity; a restart test confirms values persist. The request metrics provide a first service-level latency/error signal. The audited, tenant-scoped VaultOps kill switch stops new supervised refund dispatch and outbox retries; a request already submitted may finish. A separate durable tenant-scoped model/learning stop endpoint now blocks new jobs, interrupts fresh-rollout sampling through its active-job check, and prevents checkpoint publication if disabled before persistence. It records operator/reason events under PostgreSQL RLS, permits any named operator to stop and only a configured release operator to resume, and has restart, tenant-isolation, authorization, and training-block tests. This is local software coverage; exercise the operational stop path during a hosted incident rehearsal. Queue/import freshness measurements remain open. Optional, tenant-specific SLO limits for server-error rate, mean latency, and telemetry age are now validated from deployment config and evaluated by the tenant SLO endpoint without inventing defaults. External paging/notification delivery and explicit on-call ownership remain open. The VaultOps simulator reset route now returns 503 in staging/production, matching the execution, recovery, and chaos guards; regression coverage verifies both environments. M4 needs provider-native read-only connectors, alert delivery and an agreed SLO owner, queue/import freshness measurements, incident/deletion exercises, and hosted rehearsal of the write/learning stop paths before field readiness.

Verification snapshot before the vLLM shim extension (3 December 2026): `TEST_POSTGRES_ADMIN_URL=... python3 -m pytest specs/acceptance/ tests/ -q` — that PostgreSQL-backed full run on disposable PostgreSQL 17 passed 193 tests with no skips against a disposable PostgreSQL 17 instance; the SQLite run passed 192 with its optional PostgreSQL-only test skipped; auth, API, and study regressions passed 38 tests including missing/weak/reused hosted tenant credential rejection; the VaultOps write suite passed 8 tests including staging/production simulator-reset rejection and missing-control fail-closed behavior; the legacy SQLite upgrade test confirms existing global VaultOps keys and data migrate to tenant-scoped constraints. The PostgreSQL integration run now provisions the runtime role through the migration runner and verifies no superuser/create-role/create-database/inherit/BYPASSRLS attributes, no ownership or memberships, no public-schema CREATE, and no Alembic DML; it also covers trajectory, grouped split, revocation, study telemetry, and service request telemetry migrations; forced RLS; tenant isolation; atomic durable telemetry; and forged cross-tenant insert denial. The smoke harness tests validate `/readyz` success and database-not-ready failure using a mock transport; `python3 scripts/pilot_smoke.py --mode dry-run` — passed. SQLite API tests confirm tenant-scoped trajectory/split persistence, idempotent replay, content conflict, family grouping, concurrent revocation audit convergence, dependent split invalidation, training/job/release invalidation, and ineligible-by-default responses; normalized VaultOps CSV import tests validate typed snapshots and errors do not echo row content; M3 manifest/accounting tests cover revoked and missing product evidence, missing evaluation consent, expired retention, and conflicting family lineage; staging/production ForgeProof execution returns 503 until sandbox qualification, covered by API tests; `alembic heads` — one head at `5c28d1e6a904`; the disposable PostgreSQL RLS test passed for the new learning state and audit tables; `pnpm --dir apps/web test:e2e` — build passed, all 40 browser cases passed; OpenAPI parity check — 66 paths and 64 operations match the generated FastAPI schema after normalizing parameter names; the bounded TITO prompt maxItems limit also matches the published schema; the latest Docker image build passed after the SLO threshold evaluator was added and `docker image inspect` reports user `10001:10001`; `docker compose config -q` and a fresh `docker compose build api migrate` passed with temporary local placeholders. A disposable Compose PostgreSQL instance applied the latest migrations, and the API returned successful `/healthz`, `/readyz`, and authenticated `/v1/session` responses; the test stack and volume were removed afterward. The Render blueprint remains validated configuration only; the PostgreSQL integration role was created with `NOSUPERUSER NOBYPASSRLS`, and tenant policies were exercised on `vaultops_recovery_attempts`, `tito_turns`, `tito_completion_requests`, `trajectory_manifests`, `trajectory_splits`, `trajectory_revocations`, `study_telemetry`, `service_request_telemetry`, `vaultops_write_controls`, `vaultops_write_control_events`, `learning_controls`, and `learning_control_events`; API process had no migration credential variables; backup rehearsal against disposable PostgreSQL 17.12 previously created a 3,386-byte archive with sample row restore, and the latest rehearsal created a 3,304-byte archive, restored it to a scratch database, and confirmed scratch cleanup; TITO proxy contract tests reject incomplete finish/usage/choice evidence, text-only provider responses without exact output token IDs, and oversized provider bodies; the proxy bounds prompt length and streams responses up to 1 MiB; API tests verify provider error bodies are redacted from client responses; study and service request telemetry persist across API restarts and are directly tested under PostgreSQL RLS; the learning stop control blocks training with 423, persists its audit across app restart, is tenant-isolated, and requires the configured release operator to resume; service SLO tests cover tenant-specific threshold configuration, firing/clear states, and rejection of unknown tenants; tenant credential provisioning tests verify token size/uniqueness, operator eligibility, mode-0600 output, repo-path rejection, and no-overwrite behavior; `git diff --check` — passed. The TITO proxy has mock contract evidence, not live provider qualification. No actual Render deployment or customer/partner evidence exists.

Follow-up verification on 4 December 2026: `python -m pytest specs/acceptance/ tests/ -q` — 204 passed, 1 PostgreSQL-only test skipped in SQLite mode; `TEST_POSTGRES_ADMIN_URL=... python -m pytest tests/integration/test_postgres_persistence.py -q` — 1 passed on disposable PostgreSQL 17, including migrations, RLS and cross-tenant record-ID reuse; the SQLite legacy migration suite passed both the VaultOps-key and pilot-record-ID upgrades; `python scripts/pilot_smoke.py --mode dry-run` — passed; `pnpm --dir apps/web build` — passed; `pnpm --dir apps/web test:e2e` — 40 passed. Operator controls have tests for named authentication, metadata-only inspection, audited abandonment, payload clearing, active-versus-stale dispatch handling, rejection of repeat abandonment, and unique shim/operator/upstream credentials. GitHub Actions runs #8–#14 passed. Current Alembic head: `b9435a0176cd`. Hosted deployment and live provider/customer evidence remain open.

Modal configuration follow-up: official SDK documentation confirms `Sandbox.create` supports CPU/memory requests, hard limits, tags and termination receipts; the adapter requires `AGENT_SANDBOX=modal`, an explicit environment and digest-pinned image, sends hashed tenant/run provider tags, disables egress, caps CPU/memory/time, and terminates with `wait=True`. ForgeProof proof evidence records sandbox ID, environment, image, identity tags, output/program hashes, exit status, configured limits, timestamps and termination confirmation. The live smoke preflight catches incomplete Modal settings and labels a complete configuration `configured_unqualified`; it performs no provider qualification. Mocked adapter and preflight tests pass; the full backend suite is 212 passed with one PostgreSQL-only skip. GitHub Actions runs #20 and #21 passed all five jobs. No Modal account execution or hostile-code qualification has occurred, so production remains fail-closed.

## Product lifecycle

Read-only import → shadow discrepancy queue → blinded paired adjudication → measured value and fit → narrow supervised grant → uncertain-write recovery → sustained quality and support economics → repeatable commercial deployment.

Each transition has a separate release decision, owner, evidence threshold, rollback, and kill condition. Synthetic fixtures never authorize customer writes. Learning from customer data requires a separate purpose, tenant control, minimization, lineage, deletion/revocation handling, and training grant.

## First three design partners

Recruit three subscription businesses with a support promise, a separate billing authority, recurring discrepancies, and an operations owner who can sponsor a joint support/finance/security pilot. Do not recruit for brand value alone.

Record each study with the [design-partner intake and study template](../partners/DESIGN-PARTNER-INTAKE-AND-STUDY-TEMPLATE.md). Keep actual exports and credentials outside this repository.

### Partner 1: prove the job exists

- Walk the last five customer-visible “resolved” cases that still needed finance work.
- Obtain lawful, redacted support exports and Stripe or equivalent billing exports.
- Map an export to the [VaultOps read-only CSV contract](../partners/VAULTOPS-READ-ONLY-CSV-IMPORT.md) and validate it without persisting source files in the repository.
- Agree on eligibility, matching keys, authoritative states, policy cutoffs, and independent adjudication before import.
- Run consecutive read-only cases and record reviewer time, exception classes, workflow outcomes, and missing data.
- Stop if there is no accountable owner, linked records, repeat volume, or measurable rework.

### Partner 2: prove the workflow beats its control

- Start with the normalized CSV import. Add Zendesk or Intercom export/webhook adapters and Stripe export/read APIs after the partner-specific field mappings and access grants are reviewed.
- Compare VaultOps with the customer's configured native workflow on identical eligible cases.
- Blind the independent adjudicator; preserve pending and uncertain labels.
- Measure false negatives, unnecessary flags, role-specific handling time, unresolved cases, integration effort, and uncertainty.
- Stop or revise the segment if value disappears under consecutive sampling or the native control performs as well with materially less effort.

### Partner 3: prove safe repeatability and willingness to pay

- Reuse the first partners' normalized connector contracts and document customer-specific branches.
- Provision an isolated tenant, named coordinator/reviewer roles, retention policy, revocation path, and audit export repeatably. Generate named credentials with `scripts/provision_tenant.py`, transfer them into the deployment secret manager, and validate the merged tenant and operator maps before pilot access.
- Start with read-only scopes. Any write trial needs a separate narrow grant, amount/currency/claim bounds, provider idempotency, signed callbacks when available, fresh readback, and rehearsed kill switch.
- Agree on import freshness, queue availability, and recovery visibility SLOs before production support.
- Seek a paid continuation against measured value. Never price per approval.

## Release gates and kill criteria

| Gate | Required evidence | Stop condition |
|---|---|---|
| Discovery | Named support and finance owners, repeated cases, lawful paired records, buyer path | No recurring costly job or shared pilot authority |
| Shadow | Consecutive denominator, blinded adjudication, rules-only and incumbent controls, reviewer time | No material improvement in correct disposition or labor after integration cost |
| Tenant readiness | Provisioning, least privilege, retention/deletion, audit, SLO owner, incident contact | Cross-tenant exposure, missing owner, or untested recovery |
| Supervised writes | Expiring grant, idempotent intent, authoritative reconciliation, zero unauthorized actions in fault tests | Duplicate or out-of-scope write, or inability to stop and reconcile |
| Learning | Separate consent, adequate independent support, exact lineage, held-out uplift over harness and base model | No reliable held-out gain, poor cost, or consent/revocation gap |
| Commercial | Repeatable integration and support economics, paid continuation, measured outcome | Customer-specific maintenance consumes expected margin or no renewal intent |

Reliability dashboards report freshness, queue age, reconciliation age, provider errors, duplicate suppression, reviewer wait, and cost per verified resolution. These measurements must survive process restart, aggregate safely across workers, retain tenant boundaries, and page an accountable operator against agreed thresholds. A kill action must stop the affected write/learning path, record who invoked it and why, and be exercised during incident rehearsal. Quality reports confusion counts, class support, calibrated family scores, uncertainty, reversals, and missing judgments. Sparse cohorts are insufficient evidence, never “green” on accuracy alone.

## Milestones

### M0 — Reviewable architecture

Record ADR-016 through ADR-018 before major implementation. Capture baseline, tenant and artifact lifecycles, provider capability contracts, and observable acceptance gates. Preserve the offline suite.

### M1 — Unified persistence

Move closed-loop cycles, ForgeProof bundles, fast-loop patches, and VaultOps intents to shared SQLAlchemy repositories. Add Alembic migrations, PostgreSQL RLS, transaction-local tenant context, SQLite parity, outbox/idempotency, restart, and concurrency behavior. Explicitly import existing local records or document a clean reset for disposable fixtures.

### M2 — Qualified adapters and deployment

Add a TITO proxy with explicit capability negotiation and real exact-token capture only from qualifying providers. Add a hardened sandbox adapter with a written threat model. Provide local Compose and one maintained cloud target after defining secrets, migrations, health/readiness, backups, restore, TLS, limits, logs, and smoke behavior. A live smoke pass is not proof of customer readiness.

### M3 — Governed four-product loop

Define a versioned tenant-owned trajectory manifest joining source snapshots, policy, authority, model/tokenizer, verifier, provider result, and disposition. Admit only independently verified and consented records. Orchestrator may propose fast-loop harness changes or slow-loop jobs; each requires separate held-out gates, cost accounting, revocation lineage, and operator-controlled promotion.

### M4 — Field readiness

Deliver repeatable provisioning, support/billing connector contracts, SLO and kill telemetry, incident and deletion runbooks, and the first three partner studies. Partner evidence determines further investment in writes, standalone products, and managed learning.

## Architectural constitution

Keep existing release blockers: no raw credentials in sandboxes; pinned safety constraints survive compaction; prompt prefixes remain byte-stable; TITO preserves exact IDs and sampling logprobs; judges require supported calibrated reporting; high-impact actions show clear scope, bounded preview, and machine-verifiable evidence; every API route remains in OpenAPI parity.

Add these production invariants:

1. Tenant identity comes from authenticated context, never caller-supplied body authority.
2. Every external side effect has a durable intent before dispatch and a reconciliation path after ambiguity.
3. Every evidence/training record carries purpose, consent, lineage, retention, and revocation status.
4. Promotion compares frozen held-out evidence against the current control and a deterministic baseline.
5. Production readiness includes restore and incident exercises, not just a healthy endpoint.
6. Synthetic fixtures establish software behavior; commercial claims require partner evidence.

## Questions to resolve with evidence

- Which support and billing integration pair is reusable across the first segment?
- Does value remain after connector upkeep and support cost?
- Which inference providers expose exact sampled token identities and probabilities for the full interaction?
- Which hardened execution boundary meets security and latency needs at pilot scale?
- Which customer data may be used for tenant-specific improvement, and how do withdrawal and deletion propagate?
- What service level can a small team support through migrations, provider outages, callbacks, and restore?

See also PLATFORM-NORTH-STAR.md, FOUNDING-STRATEGY.md, CROSS-PRODUCT-OPERATING-MODEL.md, VAULTOPS-PILOT-RUNBOOK.md, the [Compose and Render deployment guide](../deployment/SELF-HOSTED-COMPOSE-AND-RENDER.md), and ADR-016 through ADR-018.

For concrete acquisition paths for the cloud target, exact-token inference, sandbox qualification, and partner evidence, see [External Dependencies: Where to Get Them](EXTERNAL-DEPENDENCIES-AND-ACQUISITION-PLAN.md).
