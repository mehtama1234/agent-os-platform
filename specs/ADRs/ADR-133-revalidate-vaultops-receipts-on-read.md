# ADR-133: Revalidate VaultOps receipts against the current study on read

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-043, ADR-076, ADR-123, ADR-129, ADR-131

## Context

VaultOps routing and finance receipt creation already locked the current study
row and checked its sealed revision, snapshot, source family, case evidence, and
active exact-purpose grants. The list operations later verified each receipt's
own digest and grant status but did not compare the receipt with the current
study row or active family registry. A stale but internally digest-valid receipt
could therefore be returned after study lineage changed outside normal routes.

## Decision

Before listing either receipt family or directly retrieving a routing receipt,
recheck the receipt tenant/study/case
identity, sealed revision, snapshot digest, source-family reference, current
case evidence digest, matching active retention deadline, exact evaluation and
retention grant source set, two exact VaultOps source-family members, active
source-family registration, and absence of withdrawal. Malformed or stale bindings fail with
an owner-review conflict. Receipt creation also rejects expired study retention;
finance receipt persistence independently enforces role separation and checks
the current source-coverage snapshot binding and attestation digest. Routing
receipt creation and reads also bind the receipt to the exact latest routing
history entry, including reviewer, judgment digest, enrollment, and seal
identities. The reviewer must differ from the enrollment owner, sealer, and all
current or historical source-coverage attesters.
Finance outcome list reads also recheck outcome and digest field shapes,
snapshot-bound source-coverage attestation integrity, and adjudicator separation
from enrollment, sealing, all routing reviewers, and all current/prior coverage
attesters. These checks validate stored role and digest bindings only; they do
not independently verify the finance source or evidence represented by those
digests. Receipt lists distinguish explicitly expired/withdrawn grants, which
omit the receipt from active results, from missing or malformed grant lineage,
which raises a conflict and prevents silently understating study outcomes.
Routing judgment and finance adjudication timestamps must also be valid
timezone-aware values before receipts are returned.

## Consequences

Receipt integrity now depends on both the immutable receipt digest and the
current study, exact family members, grant, and retention state. This prevents stale local
records from appearing current after a lineage change. It does not verify
external finance evidence, source authority, or identity beyond configured
operator IDs. As with other role checks, distinct configured IDs do not prove
distinct people or organizational independence.
