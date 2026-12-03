# VaultOps pilot runbook

This runbook describes the smallest deployment that can support a real read-only shadow pilot. It assumes the API and browser bundle are deployed behind HTTPS and that the support and billing systems can produce tenant-scoped JSON exports.

## Before a tenant is enabled

1. Set `AGENT_ENV=production`. The service refuses to start without `AGENT_TENANT_KEYS` in this environment.
2. Configure one high-entropy credential per named coordinator and independent reviewer. A reviewer credential must be unique across every tenant credential. Set `VAULTOPS_STUDY_REVIEWERS` to the tenant-to-reviewer-name mapping.
3. Choose `VAULTOPS_STUDY_RETENTION_DAYS` between 1 and 3650. The default is 90 days. Choose `VAULTOPS_AUDIT_PAGE_SIZE` between 10 and 1000.
4. Use a tenant-owned database URL and terminate TLS before the API. Keep provider credentials in the host-side proxy. Never put them in an export or a browser upload.
5. Verify `/healthz` from the deployment monitor. It reports liveness and the configured environment without tenant data.

## Coordinator procedure

1. Define the eligible population, cutoff timestamps, existing-workflow routing, and the support and finance timing protocol before opening the study.
2. Export all eligible support and billing rows, including ordinary matches, unresolved cases, failures, and pending refunds. Keep the original files in the tenant’s controlled evidence store.
3. Open **VaultOps → Pilot comparison**, upload both exports and the protocol, and enroll the cohort. The enrollment digest binds the source contents and tenant. Repeating the same request is idempotent. A changed request with the same study ID is rejected.
4. Use **View pilot telemetry** to check that evidence opens, judgments, seals, exports, and rejected requests are moving as expected. These counters are in-memory operational signals and should be scraped or correlated with the deployment’s request logs.
5. Ask the independent reviewer to inspect every enrolled case. The reviewer sees the source evidence and records a routing judgment and reason without seeing the two workflow predictions.
6. Reconcile any reviewer correction before the coordinator seals. Seal with a reason after the planned window. The derived export contains no support or billing rows and is safe to place in the pilot evidence store.

## Recovery and incident handling

- A stale evidence digest or revision is a recoverable conflict. Reopen the original export and refresh the study before retrying.
- A reviewer cannot open a study if that named credential enrolled the study or previously recorded a decision on one of its cases. Assign a genuinely independent reviewer.
- An expired study returns `410` and cannot be reopened through the API. Retain only the derived report and audit evidence required by the tenant’s agreed policy. Start a new study for a new evidence window.
- A reviewer, tenant, or source mismatch returns `403`. Treat repeated mismatches as a configuration incident and rotate the affected credential.
- Source systems are never written by this pilot. A support or billing mutation requires a separate, explicitly approved workflow and the credential proxy.

## What the report proves

The report proves that the two recorded routing policies were compared on the same frozen cohort and that each independent judgment has an actor, reason, revision, timestamp, and evidence digest. It reports pending and uncertain cases, missing incumbent decisions, merchant concentration, MCC, precision, recall, and paired handling-time measurements.

The bundled exports and protocol are synthetic. They prove the lifecycle, isolation, idempotency, retention boundary, and UI behavior. They do not establish a customer’s accuracy, time savings, causal effect, adoption, or willingness to pay. Those outcomes require consecutive partner cases, baseline observations, independent adjudication, and a pre-agreed maturity window.
