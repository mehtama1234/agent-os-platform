# ADR 007 · Independent adjudication of VaultOps pilot cases

**Accepted.** The operator scorecard captures the judgment of someone who has seen VaultOps findings. To compare VaultOps with a customer's existing workflow, an independent reviewer needs source evidence, and both workflows need to be scored against the same judgment.

## Enrollment and access

The coordinator supplies immutable support and billing exports, the eligibility rule, a cohort reference, the existing workflow name and contemporaneous observations keyed by merchant and charge (or the unlinked ticket ID). Enrollment includes all cases in the exports, including apparent matches and cases with missing observations. It freezes the deterministic rules decision for each case. A digest binds the tenant, source contents and cutoffs. Reordering export rows preserves the digest. Enrollment accepts up to 128 cases per cohort.

The journal holds case and source references, judgments, reasons, routing decisions and handling-time measurements. Raw source records are reimported to view evidence. The API exposes them to the assigned tenant only. Coordinators and independent reviewers use distinct named credentials. Reviewer credentials can open evidence and record judgments, with ordinary reconciliation, model runs and study results restricted at the API. The evidence response uses an explicit field allowlist. It orders cases independently of routing and hides other reviewers’ conclusions.

The first reviewer to judge a case owns its corrections. Each correction records actor, reason, time and revision. A coordinator seals the study against its observed revision and supplies a reason. Results open only after sealing. Exact retries return the original receipt.

## Interpretation

The sealed report counts the entire enrolled cohort. A paired comparison requires an observed incumbent decision and a definitive independent judgment. Pending and uncertain judgments stay visible. Missing incumbent decisions may overlap either group. Each workflow has its own confusion counts, MCC, precision and recall on the same cases. Wilson intervals are marginal intervals for individual rates under independent sampling. Merchant breakdowns expose concentration. The report supplies no paired significance test.

Handling time is the sum of active support and finance seconds. The comparison includes an adjudicated exception only if both workflows have measurements for both roles. A recorded zero is valid. The report gives the number of measured exceptions, signed difference and relative reduction when the incumbent total is positive. Work shifted between teams stays visible. Observational times require a prospective assignment or timing protocol to support a causal savings claim.

The partner must define eligibility before selection, export consecutive cases, assign genuinely independent staff and remove upstream annotations that reveal either prediction. Credential history can identify a named operator who previously recorded a decision on these cases, but it cannot establish what someone saw outside the application. The sample files exercise the workflow with synthetic observations. Real accuracy, savings, adoption and willingness to pay require partner evidence.
