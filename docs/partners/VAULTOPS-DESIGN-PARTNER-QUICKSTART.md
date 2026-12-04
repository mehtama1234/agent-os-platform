# VaultOps design-partner pilot quickstart

This is the owner sequence for a first read-only study. It links the existing intake, import, deployment, and comparison procedures in the order they are used. It is an operating plan, not evidence that a customer has consented or that the hosted service is ready. No design partner or production tenant is currently recorded in the repository.

## 1. Qualify one workflow

Start with a subscription business where support records a refund or billing promise and finance owns the authoritative billing outcome. Name a support owner, a finance adjudicator, a security/privacy contact, a pilot coordinator, and a budget owner. Confirm that the two data owners can lawfully link and export consecutive eligible cases, including ordinary matches, pending items, failures, and unresolved cases. Stop if the workflow is rare, the records cannot be linked lawfully, or no owner can fund a continuation.

Use the [design-partner intake template](DESIGN-PARTNER-INTAKE-AND-STUDY-TEMPLATE.md) to record decisions and references only. Find candidate introductions through the [external acquisition plan](../vision/EXTERNAL-DEPENDENCIES-AND-ACQUISITION-PLAN.md); a directory listing or conversation is not a partner commitment.

## 2. Agree the study before data moves

Write down the workflow, consecutive sampling window, inclusion and exclusion rules, source-of-truth outcome, manual/native baseline, reviewer blinding, retention deadline, deletion contact, incident owner, and kill-switch owner. Obtain written authority for the minimized export and the evaluation purpose. Training consent is separate and is not implied by this study. Freeze the comparison and materiality/sample-size rules before reviewing results. If the cohort is too small or lacks rare-case support, report it as inconclusive.

Keep the partner's original exports in its approved evidence store. Never commit them, the normalized payload, credentials, or customer content to this repository.

## 3. Provision the tenant and verify deployment

Use a clean shared PostgreSQL database, named operator credentials, an explicitly named independent reviewer, and tenant-specific retention. Follow [tenant credential provisioning](../deployment/SELF-HOSTED-COMPOSE-AND-RENDER.md#tenant-credential-provisioning) and the [pilot deployment runbook](../vision/VAULTOPS-PILOT-RUNBOOK.md#before-a-tenant-is-enabled). Before importing partner data, record successful HTTPS smoke, database readiness, migration status, backup/restore rehearsal, reviewer separation, support/on-call owner, and kill-switch exercise. A Render blueprint or local test does not establish hosted readiness.

## 4. Normalize and compare read-only exports

The current partner interface is a manual CSV mapping step; there is no Zendesk, Intercom, or Stripe API connector. Follow the [CSV import contract](VAULTOPS-READ-ONLY-CSV-IMPORT.md), validate the output in protected storage, then use **VaultOps → Pilot comparison** to enroll the cohort. The importer validates structure and timing; it cannot prove the exports are authentic or complete.

Have the independent reviewer inspect each enrolled case and record a judgment and reason without seeing either workflow's prediction. The coordinator checks coverage and pending cases, reconciles corrections, then seals the comparison. Sealing is final. Follow the [VaultOps pilot runbook](../vision/VAULTOPS-PILOT-RUNBOOK.md#coordinator-procedure).

This compares the incumbent routing with the current VaultOps workflow on the same adjudicated cohort. It is not a held-out model qualification result. Cross-product trajectory proposals remain ineligible for scoring and training, even when the ScottyStudio journal integrity check reports `matched`.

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
