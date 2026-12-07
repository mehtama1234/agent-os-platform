# Design Partner Intake and Study Template

Use one copy per prospective partner. Record decisions and references, not raw customer exports or credentials. Store source data only in the approved tenant environment under the agreed retention policy.

## 1. Partner fit

- Partner ID:
- Organization and segment:
- Subscription billing system:
- Support system:
- Approximate monthly support cases:
- Approximate monthly billing discrepancies:
- Named support owner:
- Named finance owner:
- Named security/privacy contact:
- Budget owner and purchase path:
- Proposed pilot coordinator:
- Decision date:

Proceed only when support and finance share an accountable owner, the discrepancy recurs, the records can be linked lawfully, and a buyer can fund a successful continuation.

## 2. Pilot scope and authority

- Workflow and customer-visible promise in scope:
- Included case types:
- Excluded case types:
- Read-only systems and scopes:
- Named coordinator(s):
- Named independent reviewer(s):
- Audit recipient:
- Incident contact and escalation path:
- Kill-switch owner and contact method:
- Proposed start and end dates:
- Retention duration and deletion date:
- Data processing/security review reference:

Initial imports and shadow runs are read-only. Any write trial requires a separate bounded grant, provider idempotency, authoritative readback, rehearsed interruption, and zero unauthorized writes in fault testing.

## 3. Data and linkage contract

| Source | Export/API | Required fields | Linkage key | Freshness target | Owner |
|---|---|---|---|---|---|
| Support |  |  |  |  |  |
| Billing |  |  |  |  |  |
| Policy/history |  |  |  |  |  |

- Lawful basis and approved use:
- Redaction/minimization rules:
- Fields excluded from import:
- Import method and verification:
- Snapshot digest/reference:
- Missing-link handling:
- Consent required for evaluation:
- Separate consent required for training:
- Withdrawal and deletion contact:
- Revocation propagation destinations:

Do not put customer names, payment credentials, access tokens, or unredacted exports in this template.

## 4. Frozen study protocol

- Consecutive sampling start/end and eligibility rule:
- Planned eligible-case count:
- Inclusion/exclusion reasons captured:
- Incumbent/native workflow control:
- Rules-only control:
- VaultOps shadow workflow version:
- Blinding method and reviewer separation:
- Independent adjudicator:
- Authoritative outcome source:
- Disagreement and pending-label procedure:
- Source-family grouping rule for train/holdout:
- Frozen split ID and digest, if applicable:
- Protocol owner and approval date:

Freeze inclusion, control, adjudication, and split rules before reviewing outcomes. Treat undersized cohorts as insufficient evidence; do not convert sparse accuracy into a green result.

## 5. Outcome and cost ledger

Track every eligible case, including unresolved, reversed, and failed attempts. Keep the eligible denominator and exclusions visible.

| Metric | Baseline/control | Pilot | Source of truth |
|---|---:|---:|---|
| Eligible cases |  |  |  |
| Independently verified resolutions |  |  |  |
| Unresolved cases |  |  |  |
| Reopened/reversed outcomes |  |  |  |
| False negatives |  |  |  |
| Unnecessary flags |  |  |  |
| Unauthorized actions |  |  |  |
| Support reviewer minutes |  |  |  |
| Finance reviewer minutes |  |  |  |
| Integration/support hours |  |  |  |

| Cost component | Amount (USD) | Evidence/source |
|---|---:|---|
| Inference |  |  |
| Sandbox |  |  |
| Storage |  |  |
| Connector upkeep |  |  |
| Human review |  |  |
| Integration/support |  |  |

- Cost per verified resolution = eligible attempt costs ÷ independently verified resolutions:
- If verified resolutions are zero, report the ratio as undefined:
- Data gaps and caveats:

Never omit failed-attempt or reviewer costs from the numerator. Do not treat an unverified disposition as a verified resolution.

For a reproducible calculation, prepare a protected JSON ledger with the study ID and snapshot digest, frozen protocol reference, independent adjudicator role reference, `sampling_complete: true`, and one row for every eligible case. Validate its structure against [`vaultops-pilot-economics-ledger-v1.schema.json`](../../specs/contracts/vaultops-pilot-economics-ledger-v1.schema.json). Each row records an opaque case reference, adjudicated outcome (`verified`, `unresolved`, `reversed`, or `not_verified`), judgment reference, and USD amounts plus evidence references for all six cost categories above. Use `0.00` with a reference explaining no cost for an empty category; do not omit a category. For M5 reporting, also record a `reviewer_time` object on every case with nonnegative integer seconds and an evidence reference for `support`, `finance_operating`, and `finance_adjudication`; do not mix timed and untimed rows. Then run:

```sh
python3 -m scripts.pilot_economics --input /secure-input/pilot-cost-ledger.json \
  --report-out /secure-output/pilot-economics-report.json
```

The ledger must be a mode-0600 file outside the repository and is capped at 4
MiB. The calculator writes a create-only mode-0600 report outside the
repository; stdout contains only the report digest and `not_established` M5
status, not per-case references or costs. Duplicate keys, non-finite constants,
and excessive nesting are rejected.

The calculator includes every case's costs in the numerator and counts only operator-supplied `verified` labels in the denominator. Use `operator_attested_verified_resolutions` and `cost_per_operator_attested_verified_resolution_usd`; these are calculations over submitted labels, not independent verification. Older field names remain as compatibility fields and carry the same limitation. The calculator reports `null` when the denominator is zero, emits a SHA-256 digest of the input ledger, and totals per-case reviewer seconds by role when supplied. If the time ledger is absent it reports `reviewer_time_status: not_reported` and `operator_attested_m5_accounting_status: incomplete_missing_reviewer_time`; this does not satisfy M5 reviewer-time accounting. `complete_with_reviewer_time` means only that every case in this submitted ledger has all required time categories and evidence references; it does not clear adjudication or cohort-completeness gates. The calculator checks structure and arithmetic; it does not verify that the cohort is consecutive, the evidence references are authentic, or the adjudicator is independent. Treat its cohort-completeness flag as an operator attestation, not an audit result. Keep both files outside the repository and remove them under the agreed retention schedule.

## 6. Reliability and incident record

- Import freshness SLO and measured result:
- Queue availability/age SLO and measured result:
- Reconciliation age SLO and measured result:
- Provider error and retry rate:
- Duplicate suppression count:
- Recovery attempt count and outcomes:
- Review wait time:
- Unauthorized-action count:
- Kill-switch test date/result:
- Incidents, owner, severity, and resolution:
- Deletion/revocation exercise date/result:

Any cross-tenant exposure, unauthorized write, duplicate write, unresolvable provider state, or failed kill switch stops the pilot until independently reviewed.

## 7. Investment decision

- Discovery gate: pass / revise / stop
- Shadow comparison gate: pass / revise / stop
- Tenant readiness gate: pass / revise / stop
- Supervised-write gate, if separately authorized: pass / revise / stop
- Learning gate, if separately consented: pass / revise / stop
- Paid continuation evidence:
- Buyer and budget confirmation:
- Expected ongoing support/integration effort:
- Decision owner and date:
- Approved next action:
- Reasons to stop or change segment:

Synthetic fixtures establish software behavior only. Commercial conclusions require consecutive partner cases, independent adjudication, transparent controls, and measured operating cost.
