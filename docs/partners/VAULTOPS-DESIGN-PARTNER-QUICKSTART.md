# VaultOps design-partner pilot quickstart

This is the owner sequence for a first read-only study. It links the existing intake, import, deployment, and comparison procedures in the order they are used. It is an operating plan, not evidence that a customer has consented or that the hosted service is ready. No design partner or production tenant is currently recorded in the repository.

## 1. Qualify one workflow

Start with a subscription business where support records a refund or billing promise and finance owns the authoritative billing outcome. Name a support owner, a finance adjudicator, a security/privacy contact, a pilot coordinator, and a budget owner. Confirm that the two data owners can lawfully link and export consecutive eligible cases, including ordinary matches, pending items, failures, and unresolved cases. Stop if the workflow is rare, the records cannot be linked lawfully, or no owner can fund a continuation.

Use the [design-partner intake template](DESIGN-PARTNER-INTAKE-AND-STUDY-TEMPLATE.md) to record decisions and references only. Find candidate introductions through the [external acquisition plan](../vision/EXTERNAL-DEPENDENCIES-AND-ACQUISITION-PLAN.md); a directory listing or conversation is not a partner commitment.

## 2. Agree the study before data moves

Write down the workflow, consecutive sampling window, inclusion and exclusion rules, source-of-truth outcome, manual/native baseline, reviewer blinding, retention deadline, deletion contact, incident owner, and kill-switch owner. Obtain written authority for the minimized export and the evaluation purpose. Training consent is separate and is not implied by this study. Freeze the comparison and materiality/sample-size rules before reviewing results. If the cohort is too small or lacks rare-case support, report it as inconclusive.

After the agreement is recorded outside this repository, the Render account owner adds the named, partner-authorized grantor to `AGENT_PURPOSE_GRANTORS`, for example `{"merchant-a":["Alex"]}`; `Alex` must already be a named credential in `AGENT_TENANT_KEYS`. The grantor may create evaluation and retention grants with `POST /v1/consents/grants`, binding an opaque source reference and the normalized export's SHA-256 digest to the external agreement reference and an expiry. Use `GET /v1/consents/grants?purpose=evaluation&source_ref=...` to inspect status; withdraw through `POST /v1/consents/grants/{grant_id}/withdraw` with a reason. Do not put agreement text, customer records, or personal data in these fields. Grant creation records the operator's attestation only. VaultOps study handlers check exact source digests and both purposes, but VaultOps study/import routes remain held in staging/production until immediate revocation, scheduled purge, provider/export deletion, and deployment evidence are complete. Separately released CiteDesk query/analysis routes and local cleanup controls do not authorize this VaultOps workflow or establish hosted study readiness.

Keep the partner's original exports in its approved evidence store. Never commit them, the normalized payload, credentials, or customer content to this repository.

## 3. Provision the tenant and verify deployment

Use a clean shared PostgreSQL database, named operator credentials, an explicitly named independent reviewer, and tenant-specific retention. Review the [data retention and revocation inventory](../vision/DATA-RETENTION-AND-REVOCATION-INVENTORY.md) before enabling any artifact store. Follow [tenant credential provisioning](../deployment/SELF-HOSTED-COMPOSE-AND-RENDER.md#tenant-credential-provisioning) and the [pilot deployment runbook](../vision/VAULTOPS-PILOT-RUNBOOK.md#before-a-tenant-is-enabled). Before importing partner data, record successful HTTPS smoke, database readiness, migration status, backup/restore rehearsal, reviewer separation, support/on-call owner, and kill-switch exercise. A Render blueprint or local test does not establish hosted readiness.

## 4. Normalize and compare read-only exports

Choose one of the supported read-only input paths. For connected sources, the
operator can run the bounded Zendesk ticket and Stripe refund GET-only adapters
described in [VaultOps read-only connectors](VAULTOPS-READ-ONLY-CONNECTORS.md).
Run `python3 -m scripts.verify_vaultops_source_bundle` against the resulting
protected bundle, then prepare its normalized `snapshot.tickets` and
`snapshot.billing` objects as the two JSON files expected by the study UI. Keep
the bundle and both files outside the repository. The command records bounded
extraction windows and pagination completion, but does not verify provider
permissions, source completeness, or partner authority.

If the partner provides exports instead, follow the [CSV import
contract](VAULTOPS-READ-ONLY-CSV-IMPORT.md) to normalize the files and create
the purpose-grant manifest. This is a manual mapping path, not an API
connector. There is no Intercom connector. For either path, use **VaultOps →
Pilot comparison** only with authorized data in an approved environment; the
VaultOps import and comparison routes remain at `503` until the account owner
clears deployment, purpose, retention, revocation, and deletion evidence gates.
Separately released CiteDesk operations do not clear these VaultOps gates. Neither
connector verification nor a valid bundle authorizes importing partner data.

Have the independent reviewer inspect each enrolled case and record a judgment and reason without seeing either workflow's prediction. The coordinator checks coverage and pending cases, reconciles corrections, then seals the comparison. Sealing is final. Follow the [VaultOps pilot runbook](../vision/VAULTOPS-PILOT-RUNBOOK.md#coordinator-procedure).

This compares the incumbent routing with the current VaultOps workflow on the same adjudicated cohort. It is not a held-out model qualification result. Cross-product trajectory proposals remain ineligible for scoring and training, even when the ScottyStudio journal integrity check reports `matched`.

The API has a tenant-scoped purpose-grant ledger at `POST /v1/consents/grants`, with grant listing, lookup, and withdrawal routes. It stores an opaque source reference and digest plus the external agreement locator, configured grantor, and expiry; database triggers prevent grant or withdrawal edits/deletes. A configured purpose grantor is still only an operator attestation. VaultOps study handlers now store each normalized export's source reference and digest, require active `evaluation` and `retention` grants at enrollment, and recheck them when loading a study; a missing, expired, or withdrawn grant denies access and compare-deletes the study row. The CSV importer's optional mode-0600 manifest supplies the exact normalized source digests. These VaultOps study handlers remain held in staging/production. Staging and production still return `503` for `/v1/rl/jobs` (including job reads), VaultOps study endpoints and routing evaluation reads/writes, checkpoint promotion, exact-token completion/run reads/contextual evaluation, supplied-case evaluation and ablation, CiteDesk persisted-evidence create/read and unclassified operations, Closed-Loop reads/writes, and Fast-Loop reads/mutations. CiteDesk query, policy, and grounding require exact-purpose grants; digest preparation and tenant-local purge/retention are separately classified controls. The complete VaultOps pilot workflow remains local/test only; do not import partner data to a hosted deployment. Immediate VaultOps revocation fanout, hosted scheduling of the owner purge, backup/provider/export deletion, and exact-grant enforcement for remaining route families remain open. Local development/test fixture workflows remain available.

## 5. Report outcomes and costs

For every cohort, report the eligible denominator, exclusions, independently verified resolutions, unresolved and reversed cases, misses, unnecessary flags, reviewer time, integration effort, unauthorized actions, and uncertainty. Include inference, sandbox, storage, connector, and human-review costs, including failed attempts.

Calculate:

```text
cost per independently verified resolution
  = eligible attempt costs ÷ independently verified resolutions
```

If the denominator is zero, report the ratio as **undefined**. Never treat a predicted closure, operator click, or unadjudicated disposition as a verified resolution. Record the data source for each cost and outcome in the [intake and study template](DESIGN-PARTNER-INTAKE-AND-STUDY-TEMPLATE.md).

## 6. Close, continue, or stop

Make the decision against criteria agreed before the study: incremental value over the native/rules baseline, reviewer minutes across support and finance, missed exceptions, reversals, integration/support cost, and buyer willingness to fund a continuation. Do not enable source-system writes or learning from partner data from a successful read-only comparison. Each requires separate scoped authority, qualification, purpose consent, held-out evaluation, and revocation/deletion handling.

At close, give the partner the agreed derived report and audit record, revoke temporary credentials, and verify deletion of working copies by the agreed date. Record unresolved provider state, an incident, or deletion failure as a stop condition.
