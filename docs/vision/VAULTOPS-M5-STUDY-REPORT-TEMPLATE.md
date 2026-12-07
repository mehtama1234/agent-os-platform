# VaultOps M5 Study Report

Use this template for one partner-authorized, read-only study. Keep partner exports and identifying details in the partner's protected evidence store; this repository should contain only approved opaque references and aggregate results. Mark unavailable evidence `not_run`, `not_available`, or `unresolved`; never infer a pass from missing evidence.

## 1. Study identity and authority

- Study ID:
- Partner alias:
- Workflow and purpose:
- Partner agreement / data-use record reference and digest:
- Account owner and operations operator:
- Partner support owner:
- Independent finance adjudicator:
- Study coordinator:
- Evaluation grant IDs, exact source references, source digests, expiry:
- Separate retention grant IDs, exact source references, approved deletion deadline:
- Protocol version and digest (frozen before selection):
- Registered source-family reference: (hosted enrollment requires an active registration; the registration is an owner claim, not independent proof of source authority)
- Opened / sealed timestamps:
- Held-out window and outcome maturity cutoff:
- Live writes: `disabled` (required for this study)
- Training: `disabled` (required absent a separate purpose grant and held-out gate)

## 2. Cohort and denominator accounting

Record the source-system query, eligibility rule, cutoff timestamps, and consecutive sampling method in the protected protocol. Do not replace consecutive cases with a hand-picked sample.

The VaultOps report's `finance_outcome_coverage.enrolled_cases` and
`overall.score_denominator` describe only the cases enrolled in this service and
the paired subset used for routing scores. They do not establish the source's
eligible denominator or consecutive cohort completeness. The deprecated
`eligible_cases` response field is only an alias for enrolled cases. Keep the
source-system counts and reconciliation in the table below.

| Stage | Count | Evidence reference / digest | Notes |
|---|---:|---|---|
| Source support records in declared window | | | |
| Source billing records in declared window | | | |
| Eligible cases under frozen rule | | | This is the primary denominator |
| Omitted after eligibility, by predeclared reason | | | List every reason family |
| Unmatchable / unresolved source cases | | | Keep in denominator accounting |
| Imported and digest-bound cases | | | |
| Adjudicated cases | | | |
| Held-out cases reaching maturity cutoff | | | |
| Pending / uncertain / not yet mature | | | Do not score as correct |

Attach normalized source digests and the import manifest fingerprint. Record any mismatch between eligible, imported, adjudicated, and mature counts; explain every difference. A gap without a source-backed explanation makes the result inconclusive.

The API preserves a separate `source_coverage` attestation before sealing. The
configured partner source-coverage owner records the ordered eligible case
identity list, the identities omitted under each predeclared reason, the source
query and protected evidence-manifest digests, the source window, and the exact
study snapshot digest. Case identities are opaque SHA-256 values. The service
requires the enrolled cases to equal the prefix of the attested eligible order;
omission identities must exactly partition the remaining eligible cases. The
attestation binds those identities to the study snapshot and rejects count-only
coverage claims. The API labels this `attested_by`; it does not authenticate
the owner or independently prove the source query, source order, completeness,
or claimed eligibility. Keep the protected source evidence and independent
review outside the API, and report a missing attestation as `not_available`.
Once stored, identity-bound coverage is immutable for that study; any cohort
correction requires a new study ID and fresh review/outcome lineage. Record it
before routing reviewers submit any judgments; the API rejects a late cohort
freeze.

## 3. Frozen comparisons

The exact same held-out eligible cases must be scored for each track. Freeze policy versions, input fields, and thresholds before outcomes are opened.

Study enrollment now runs a frozen `vaultops-baseline/review-all.v1` rule: route
every enrolled case to human review. The rule digest is pinned in the protocol;
each case reference binds that decision to the study snapshot and case ID. The
local handoff verifier recomputes these references from the exported cases.
This is a deliberately simple lower-bound control, not a realistic model of
the partner's existing deterministic process. Its `three_track` report uses the
common subset with a final review/matched judgment and all three decisions, and
reports the denominator and coverage explicitly. This routing comparison is
separate from independent finance outcomes and cannot establish partner value.

| Track | Version / digest | Evidence source | Status |
|---|---|---|---|
| Partner's current workflow | | Contemporaneous workflow decision and timing records | |
| Deterministic baseline | `vaultops-baseline/review-all.v1` | Frozen rule digest and per-case snapshot-bound decision references | |
| VaultOps pilot | | Read-only decision export and run receipt | |

The current baseline always routes to review, so it does not resolve missing,
conflicting, late, or ambiguous evidence. Record differences in information
access across tracks and do not interpret this lower-bound control as a
replacement for an independently specified partner-process baseline.

API `precision` and `recall` values include two-sided 95% Wilson score
intervals and their metric-specific denominator `n`. These intervals describe
sampling uncertainty in routing agreement with the final operator judgment.
They are not calibrated model probabilities, a paired significance test, or
finance-outcome evidence; small cohorts produce wide intervals and may remain
inconclusive.

## 4. Independent adjudication and outcome reconciliation

The current VaultOps `vaultops-adjudication.v1` receipt proves lineage for a
reviewer's routing judgment only. It is not a finance outcome receipt and must
not be used to populate this section's authoritative outcome labels. ADR-076
adds a separate finance-adjudicator API and immutable receipt. Before using
operator-supplied outcomes in economics, reconcile the sealed study export and
cost ledger with `scripts.verify_vaultops_economics_handoff`. The handoff
verifies the source-coverage attestation digests and denominator arithmetic,
then checks that every service-enrolled case has one active finance receipt and
that each ledger outcome and `adjudication_ref` matches that receipt. It reports
source-eligible, enrolled, and post-eligibility omitted counts separately.
The API export carries an `evidence_assurance` object with the same explicit
limitations. The handoff rejects exports with missing or altered assurance
labels, and those labels are covered by the export digest. Both API export and
handoff mark `external_m5_acceptance: not_established` until the required
account-owner, partner, and independent-review evidence has been collected.
The cost ledger must include one row for every source-eligible case. Rows for
attested omissions must be labeled `not_verified`; they contribute to full
denominator cost accounting but do not have finance receipts or independent
outcome verification in the API export. The handoff reconciles omitted row
identities against the attested eligible population and reports only digests
and omission counts; this attestation still does not replace independent
source-record reconciliation.
The local check does not authenticate the export, source authority, or
adjudicator independence. Until those facts are independently reviewed, report
outcomes as operator-attested and keep the M5 result inconclusive. The handoff
also emits `external_m5_acceptance: not_established` as a stable signal for
downstream consumers to distinguish local reconciliation from external acceptance.
The output's `evidence_assurance` object separately marks source authority and
sampling as owner-attested, finance labels as adjudicator-attested, and cost
and reviewer-time evidence as operator-attested; all remain unverified until
their protected source evidence is independently reviewed. Its
`independent_external_review` field remains `not_run` for this local command.

- Source-of-truth event(s) used by finance:
- Adjudication protocol reference / digest:
- Evidence that the adjudicator was blinded to all three predictions:
- Evidence that the adjudicator had no prior case decisions or conflicts:
- Outcome maturity and reconciliation method:
- Reversal definition and lookback window:

| Outcome across the eligible denominator | Partner workflow | Deterministic baseline | VaultOps |
|---|---:|---:|---:|
| Independently verified resolution | | | |
| Not verified / incorrect | | | |
| Unresolved or uncertain | | | |
| Pending / immature | | | |
| Reversed within the declared window | | | |
| Missing decision | | | |
| Unauthorized action | | | Must be zero for any future authority expansion |

Do not discard pending, uncertain, omitted, or reversed cases from denominator reporting. Show per-track confusion counts and supported confidence intervals only where assumptions are appropriate; sparse or incomplete evidence remains inconclusive.

## 5. Error families, reviewer labor, and cost

Define error families before unblinding. Report counts against the eligible denominator, not only the subset each workflow decided.

| Error family (predeclared) | Partner workflow | Deterministic baseline | VaultOps | Example evidence reference |
|---|---:|---:|---:|---|
| False match / missed exception | | | | |
| Unnecessary review | | | | |
| Stale or missing source evidence | | | | |
| Incorrect amount, status, or linkage | | | | |
| Other (describe without customer identifiers) | | | | |

| Labor / cost measure | Partner workflow | Deterministic baseline | VaultOps |
|---|---:|---:|---:|
| Support reviewer time (seconds; total and per eligible case) | | | |
| Finance reviewer/adjudicator time (seconds; separate study adjudication from operating cost) | | | |
| Integration and support hours | | | |
| Inference, sandbox, storage, and connector costs (USD) | | | |
| Total cost across all eligible attempts (USD) | | | |
| Independently verified resolutions | | | |
| Cost per independently verified resolution (USD) | | | |

Attach the protected, complete per-case cost ledger and `scripts/pilot_economics.py` output by opaque reference and digest. Include costs for unresolved, reversed, failed, and not-verified eligible attempts. Separate one-time study adjudication effort from recurring production review cost. If verified resolutions are zero, report cost per resolution as undefined.

For a study with finance receipts, run
`python3 -m scripts.verify_vaultops_economics_handoff --study-export STUDY_EXPORT.json --ledger COST_LEDGER.json --output HANDOFF.json`.
Keep the study export and ledger as regular mode-0600 files outside the
repository (maximum 16 MiB each). The handoff report must be written to a new
mode-0600 file outside the repository; it will not overwrite an existing file.
The verifier rejects duplicate JSON keys, non-finite constants, and excessive
nesting. Standard output contains only status and the report digest. Store the
report in the approved protected evidence location.
The command refuses partial finance receipt coverage over enrolled cases,
partial ledger coverage over the source-eligible denominator, or any
case/outcome/receipt-digest mismatch. Its output distinguishes the source
eligible denominator from service-enrolled cases and labels source coverage as
operator-attested. For new study exports, it also recomputes the common
three-track routing scores from per-case rows and rejects a mismatch with the
sealed aggregate. The `three_track_routing_comparison` section reports coverage
against enrolled and attested source-eligible denominators; a complete status
means coverage matches that attestation, not that the source query was
independently verified. Its `baseline_execution` field identifies when the
built-in review-all rule and per-case references were recomputed locally. These
scores use the final routing-review judgment, not the finance outcome. Save its
mode-0600 output in the approved evidence store and include its digest here. It
does not prove that the export was issued by the deployed service or that its
sources, adjudicator, costs, omitted-case identities, or sampling attestation
are independently valid.

The ledger's optional `reviewer_time` object is required for an M5 report. Record
nonnegative integer seconds and an evidence reference per case for
`support_seconds`, `finance_operating_seconds`, and
`finance_adjudication_seconds`. Report every eligible case or none; mixed
coverage is invalid. Keep study adjudication time separate from operating
review time. The calculator totals each category but does not authenticate its
time evidence; absent time data is `not_reported` and leaves this M5 criterion
open. Its `operator_attested_m5_accounting_status` must be
`complete_with_reviewer_time` for the ledger accounting portion to be
structurally complete; this status is still operator-attested, not an M5 pass.
The calculator's `operator_attested_verified_resolutions` and
`cost_per_operator_attested_verified_resolution_usd` use the ledger's submitted
outcome labels. Reconcile those labels to the independent adjudication evidence
before reporting independently verified resolutions. Compatibility fields with
older names do not prove verification. Both the economics report and the
handoff emit `external_m5_acceptance: not_established`; external acceptance
requires the independent partner-study decision and its evidence packet.

## 6. Operations and withdrawal evidence

Link each rehearsal receipt, operator, timestamp, revision, and result. These must be owner-operated against the hosted candidate before any partner cohort is loaded.

| Rehearsal | Receipt / digest | Operator | Result / unresolved issues |
|---|---|---|---|
| HTTPS deployment, readiness, tenant auth, migrations | | | |
| PostgreSQL backup and restore | | | |
| Scheduled retention purge dry-run and apply | | | |
| Exact-source withdrawal and access denial | | | |
| Deletion of application, export, backup, and provider copies | | | |
| Incident stop / kill-switch and recovery ownership | | | |
| Zero-write audit for the study window | | | |

Any missed deletion location, failed stop, cross-tenant effect, or unaccounted write is an unresolved safety incident. Stop the study and preserve the incident record under the agreement.

## 7. Decision

- Result: `continue`, `stop`, or `inconclusive`
- Decision owner and date:
- Evidence reviewed (report, protocol, cost ledger, operations receipts):
- What the held-out evidence supports:
- What it does not support:
- Integration/support burden and partner intent:
- Unresolved cases, limitations, and residual risks:
- Next action, accountable owner, due condition, and evidence criterion:
- Any future write or training proposal: separate grant and gates required; no approval is implied here.

A negative or inconclusive result can satisfy the learning objective. Do not claim product-market fit, causal savings, safe automation, or generalization beyond the observed cohort. M5 is complete only when the partner study, owner-operated rehearsals, deletion/withdrawal evidence, and this decision are reviewable together.
