# VaultOps Partner Discovery Tracker Template

Copy this blank template to the approved private operations workspace before
using it. Do not commit a filled copy. Keep candidate names, contact details,
email threads, call notes, customer records, and agreement text outside this
repository. In Git, record only that the owner-action template exists; never
record whether a named company was contacted or qualified.

## Funnel target

- Ten warm introductions requested across independent support, Zendesk, and
  Stripe implementation channels.
- Three businesses qualified for agreement and data-mapping review.
- One partner-authorized, consecutive, read-only cohort advanced to the M5
  study, with an independent finance adjudicator.

These are funnel targets, not evidence of introductions, partner interest,
authorization, or study completion.

## Qualification gates

Advance a candidate only after confirming all of the following in the private
record:

1. The business has recurring subscription billing and a support workflow where
   the same customer promise can be reconciled to billing outcomes.
2. It can identify the support and billing source systems, their owners, a lawful
   read-only export path, and an eligible consecutive population.
3. A support owner and independent finance adjudicator are named; the
   adjudicator will not enroll, seal, or judge cases they handled.
4. The partner can provide an incumbent workflow baseline and authoritative
   outcome evidence for a frozen maturity window.
5. Security/privacy review can approve minimization, exact purposes, retention,
   withdrawal, deletion, and external-copy custody before any import.

Fail any gate: mark `no_fit` or `hold`, record a reason code, and do not request
customer data. No candidate progresses from this tracker directly to data
ingestion.

## Private tracker columns

| Candidate ID | Intro channel | Intro requested | Intro received | Support/billing fit | Consecutive population | Independent finance owner | Baseline/outcome access | Authority/security path | Stage | Next owner/action/date | Evidence reference |
|---|---|---|---|---|---|---|---|---|---|---|
| | | | | | | | | | | | |
| | | | | | | | | | | | |
| | | | | | | | | | | | |
| | | | | | | | | | | | |
| | | | | | | | | | | | |
| | | | | | | | | | | | |
| | | | | | | | | | | | |
| | | | | | | | | | | | |
| | | | | | | | | | | | |
| | | | | | | | | | | | |

Use only these stage values: `not_started`, `intro_requested`, `discovery`,
`qualified_for_terms`, `terms_review`, `authorized`, `no_fit`, `hold`. The
`authorized` stage requires a signed, purpose-limited agreement and named
owners; an introduction or positive conversation is not authorization.

## Exit packet for a qualified partner

Before moving a candidate to `authorized`, retain in the partner-approved
private evidence store:

- Signed study/data-use terms, exact read-only scopes, purposes, deadlines, and
  withdrawal/deletion contacts.
- Source-system completeness and consecutive-sampling method, eligible counts,
  all exclusion reasons, extraction windows, freshness, and normalized digests.
- Named support owner, partner coordinator, and independent finance adjudicator
  with documented reviewer separation.
- Frozen eligibility rule, incumbent workflow, deterministic baseline,
  adjudication protocol, held-out/maturity window, reviewer-time plan, and full
  cost-ledger plan.
- Account-owner and operator signoff for the deployed revision, restricted
  PostgreSQL roles/RLS, restore, alert/on-call, stop/recovery, and deletion
  rehearsals.

After qualification, create a separate copy of
[`DESIGN-PARTNER-INTAKE-AND-STUDY-TEMPLATE.md`](DESIGN-PARTNER-INTAKE-AND-STUDY-TEMPLATE.md)
and the [M5 study report](../vision/VAULTOPS-M5-STUDY-REPORT-TEMPLATE.md) in the
approved private workspace. A `qualified_for_terms` or `authorized` tracker
entry is not proof that a study ran or produced a positive result.
