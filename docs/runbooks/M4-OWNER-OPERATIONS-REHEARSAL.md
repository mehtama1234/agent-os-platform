# M4 owner operations rehearsal

This runbook joins the field-readiness controls into one ordered rehearsal for
the account owner and service operator. Start with synthetic tenant data only.
Do not process partner data until the owner has approved the source scope,
purpose, retention, alert receiver, named operators, and deployment revision.

## Rehearsal boundary

Record one row per step in a protected operations record, not in this repository.
Use the code commit, schema head, opaque tenant reference, timestamps, exit
status, evidence digest, operator, and reviewer. Never paste credentials,
customer rows, support text, billing identifiers, raw provider receipts, or
storage locators into GitHub or a repository file. A local pass is synthetic
software evidence. It cannot satisfy hosted account-owner, provider, partner,
or independent outcome gates.

Every step has one of three outcomes:

- `pass`: the expected positive control and its negative case both behave as
  specified, and the protected evidence record is complete.
- `stop`: the route or operation remains unavailable; record the owner/action
  needed and do not proceed to customer data.
- `not_run`: the step needs an external account, receiver, partner approval,
  or production-like PostgreSQL target that has not been supplied.

Never convert `stop` or `not_run` to `pass` based on configuration presence,
provider documentation, or a dashboard screenshot.

## Repo-only synthetic rehearsal

Run the local M4 check set from a clean worktree after reviewing the target
commit. The runner renders fresh SQLite and PostgreSQL migration DDL, audits
staging and production route classifications against the checked-in OpenAPI
contract, then runs source-import, tenant provisioning, SLO, kill and outbox,
purpose withdrawal, retention, restore-quarantine, and pilot dry-run checks. It
strips database and provider credentials from test subprocesses, stores only
each command/output digest and a short test summary, and writes a new
mode-0600 receipt outside the repository. The standalone route matrix can also
be reviewed as JSON:

```sh
python3 -m scripts.audit_hosted_route_matrix --environment staging \
  > /secure/path/hosted-route-matrix-staging.json
```

Run the full rehearsal and protected receipt step:

```sh
python3 -m scripts.run_m4_synthetic_rehearsal \
  --out /secure/path/m4-synthetic-rehearsal.json
```

The receipt binds each result to the repository commit and Alembic head and
lists remaining external owner actions. `repo_synthetic_status: pass` means
only that this selected synthetic check set passed. Hosted restore, live alert
delivery, provider authorization, consecutive-cohort completeness, and partner
adjudication remain `not_run` until their actual evidence exists.

The account owner must approve per-tenant authorization-receipt retention and
configure `PURPOSE_CONSENT_USE_RETENTION_DAYS` before hosted CiteDesk queries
are enabled. The query gate denies receipt creation when a tenant has no
configured policy. Review purge candidates with
`python3 -m scripts.purge_purpose_consent_uses --tenant-id TENANT` in dry-run
mode first. Apply only after the approved operations review; each deletion
leaves an immutable digest tombstone. Reconcile backups, logs, exports, and
other external copies separately.

### External gate handoff (receipt v2)

The rehearsal receipt's `external_gates` array is an owner-action checklist, not
a status ledger. For each gate, use `owner`, `owner_action`, and
`evidence_required` to open a separate protected operations record with the
accountable people, evidence references/digests, reviewer, and outcome. Keep
receipt statuses at `not_run`; do not edit the receipt or its evidence digest to
record external progress. The receipt remains `hosted_field_readiness: not_assessed`
even after a checklist item is complete; a field-readiness
decision must cite the actual independently reviewed evidence packet and
deployed revision.

The exact-token inference gate applies only if a TITO learning workflow is
proposed. The hostile-code sandbox gate applies only if ForgeProof will execute
untrusted code. Keep both conditional unless the corresponding workflow is in
scope; their synthetic adapters do not count as provider qualification.

## Ordered rehearsal

### 1. Freeze target and actors

Record repository commit, image digest, Alembic head, target environment,
tenant reference, account owner, operator, independent reviewer, and on-call
owner. Ensure the operator and reviewer identities are distinct. Verify the
hosted data gate is closed until this rehearsal is approved.

Expected result: a reproducible target is identified; the deployment does not
accept partner records while authority, retention, and source scope are open.

### 2. Provision isolated tenant access

Run the provisioning module from the operations host, writing new
credentials into a protected temporary directory outside the repository.
Verify runtime and reviewer
credentials are distinct and that no generated value appears in terminal
transcripts or repository files. Exercise one authorized tenant session and
one wrong-tenant read/write.

```sh
python3 -m scripts.provision_tenant \
  --tenant-id "$PILOT_TENANT_ID" \
  --operator "$PILOT_OPERATOR_ID" \
  --operator "$PILOT_REVIEWER_ID" \
  --operator "$PILOT_FINANCE_ADJUDICATOR_ID" \
  --operator "$PILOT_SOURCE_OWNER_ID" \
  --release-operator "$PILOT_RELEASE_OPERATOR_ID" \
  --cohort-source-owner "$PILOT_SOURCE_OWNER_ID" \
  --output "$PILOT_CREDENTIALS_FILE"

python3 -m scripts.prepare_tenant_secret_config \
  --tenant-credentials "$PILOT_CREDENTIALS_FILE" \
  --existing-config "$PILOT_ROLE_MAPS_FILE" \
  --reviewer "$PILOT_REVIEWER_ID" \
  --finance-adjudicator "$PILOT_FINANCE_ADJUDICATOR_ID" \
  --output "$PILOT_ROLE_MAPS_NEXT_FILE"
```

The second command validates and emits only the supported role maps, outside
the repository with mode 0600. Upload the output to the approved secret manager
through its normal review process; merge unrelated service secrets there.
Purpose grantors remain absent for a new tenant until written data authority is
recorded. For an initial tenant with no existing role-map file, omit the
`--existing-config` line. Set `PILOT_RELEASE_OPERATOR_ID` to one of the named
operators generated above; keep the source owner, reviewer, and finance
adjudicator identities distinct.

Expected result: role identities are present in the tenant credential map,
credentials are unique, and source owner, reviewer, and finance adjudicator
are distinct. After secret upload, authorized access works; cross-tenant access
is denied; the wrong-tenant probe creates no state. Revoke and replace
credentials before any real-data trial if any credential was exposed.

### 3. Confirm read-only support and billing source boundaries

For each connected source, record the account owner, source system, approved
GET scopes, pagination ceiling, fields imported, tenant mapping, source export
time, and retention deadline. Run the normalized synthetic fixture through
the connector contract and import validator. The private connected bundle
records the extraction window, selected support field IDs, normalized record
counts, provider pagination completion marker, source digests, and a digest
binding those values to the snapshot. Verify it with
`python3 -m scripts.verify_vaultops_source_bundle /secure/path/bundle.json`.
Verify free-text support content and unapproved identifiers are omitted from
the normalized import. Record the bundle digest in the protected operations
record; it detects inconsistent edits but is not a provider signature or proof
of complete source coverage.

Expected result: no write method is called; pagination stays bounded; missing,
duplicate, malformed, or stale source exports fail closed. The account owner
must confirm the actual provider scopes and prove consecutive-cohort coverage
before using partner records.

For custom CiteDesk evaluation, keep the authorized source documents in a
mode-0600 file outside the repository and compute the registry member digest
locally with
`python3 -m scripts.digest_citedesk_source /secure/path/citedesk-documents.json`.
The command emits only a document count and normalized source digest. Use that
digest with the same opaque `source_ref` when the configured purpose grantor
registers the immutable source family at
`POST /v1/source-families/{source_family_id}`. Then call the relevant
CiteDesk `/query/prepare`, `/policy/resolve/prepare`, or `/verify/prepare` route
with the family ID and exact documents. Create the evaluation grant from the
returned operation digest, and execute with the same family and snapshot. The
registry is an owner attestation; it does not prove source authority or
provider export completeness. Never place source documents or agreement text
in this repository or in the protected operations record.

For a Closed-Loop VaultOps cycle, register the four product records plus two
additional VaultOps source members. The four records include one VaultOps
cohort member with no `source_ref` or `source_sha256`; the two additional
members bind the support and billing snapshots. The source members' opaque
references and SHA-256 values must match the exact exports used for the cycle;
their record IDs, record digests, and versions identify the corresponding
VaultOps records. Obtain
separate active evaluation and retention grants for each exact support and
billing snapshot. The verifier must resolve the four product records and
match both VaultOps source bindings to the registered pair before accepting
the cycle. A four-member family remains valid for workflows that do not use
this source pair. Registration is an owner claim: verify provider scope,
consecutive-cohort completeness, and purpose authority separately. Keep
Closed-Loop hosted routes held until the owner rehearsal and external evidence
gates are satisfied.

### 4. Verify service alert fire, delivery, recovery, and retry

Configure tenant-approved `PILOT_SLO_THRESHOLDS` and an HTTPS receiver with an
independent secret. Cause one synthetic threshold violation, verify the HMAC
signature and idempotency key at the receiver, resolve the violation, and
exercise a temporary receiver failure followed by successful retry. Record
queue age, attempts, delivery status, receiver response, and named on-call
acknowledgment in the protected operations record.

Expected result: one firing and one resolved transition reach the receiver;
retry is at least once and deduplicable; delivery alone is not treated as a
human acknowledgment. If a hosted receiver or on-call owner is not available,
mark `not_run` and leave partner traffic disabled.

### 5. Exercise incident stop and recovery

Use synthetic VaultOps writes to exercise the tenant write kill switch and the
training kill switch. Confirm new writes/jobs and relevant outbox retries stop,
read-only inspection remains available where specified, and audit events name
the operator and reason. Attempt a resume with an unauthorized operator and
confirm it is denied; resume only with an authorized release operator after the
incident reviewer records approval.

Expected result: stop is immediate for new work; already-submitted provider
operations are identified as in-flight and reconciled before any retry. A kill
switch is not a substitute for consent withdrawal or provider deletion.

### 6. Withdraw purpose and follow derived artifacts

Create a synthetic source under an exact purpose grant, create dependent
training/release artifacts, then withdraw the grant or mutate the source.
Confirm API reads fail closed, derived application payloads and routing
references are scrubbed or revoked, and immutable invalidation events remain.
For any new TITO completion, turn capture, or upstream ingest, use the matching
prepare route to compute its canonical digest and issue separate exact
inference, provider-processing, and retention grants. Withdraw each grant and
verify the bound turn and linked local provider response are scrubbed to
no-resample tombstones before the withdrawal returns. Legacy turn/ingest rows
without exact grant bindings must appear in retention review; do not invent
grants for them. For an expired grant before its cleanup sweep, confirm an
individual run read returns `403` and the run is omitted from the list with only
the unavailable-run count incremented. All TITO hosted routes remain held
pending external authority and provider deletion evidence.
When a TITO request derives from a registered source family, include its
`source_family_id` on preparation and execution. The registration digest is
then bound into the request digest and all three grant bindings. Family
withdrawal reports `tito_family_payload_purge`; turns and cached provider
responses are scrubbed while request identities remain blocked against replay.
If the report is `review_required`, inspect its pending/ambiguous provider
counts. A provider call left in `ambiguous` must be abandoned and independently
reviewed using the existing named-operator workflow before cleanup can report
complete. Hosted TITO routes remain held throughout this rehearsal.
Record `X-TITO-Completion-Needs-Review` and its candidate-key digest from grant
withdrawal. HTTP `202` means the grant is revoked but TITO cleanup remains
`review_required`; inspect `X-TITO-Cleanup-Status` and the pending count. A
nonzero pending count means a provider operation crossed the withdrawal
boundary. Repeat the idempotent withdrawal request until cleanup returns
`200` with status `complete` after the in-flight operation settles. If the
`X-TITO-Provider-Outcome-Needs-Review` count is nonzero, a provider call is
ambiguous or was abandoned; reconcile it with the named provider operator and
repeat withdrawal after recording the resolution. If both counts are zero but
status remains `review_required`, reconcile the reported lineage findings with
the owner. Do not infer that zero counts prove provider-side deletion.
Purpose withdrawal continues its independent local cleanup fanout when a store
fails. If the response is `202`, inspect
`X-Cleanup-Needs-Review-Components` and repeat the idempotent withdrawal request
after resolving transient failures. Treat product review counts as unresolved
even when a component is absent from that header; the header lists failed
components, while product headers report lineage and in-flight review. If a
component failed before it could inventory candidates, its keyed digest is the
fixed `cleanup_failure_candidate_ids_unavailable` marker digest, not an empty
candidate set; retry the withdrawal to obtain a fresh inventory.
For protected local reconciliation, export the exact request IDs and provider
call states to approved custody with either
`python3 -m scripts.export_tito_withdrawal_worklist --tenant TENANT --grant-id GRANT_ID --out /secure/path/tito-withdrawal.json`
or, for source-family withdrawal,
`python3 -m scripts.export_tito_withdrawal_worklist --tenant TENANT --source-family-id FAMILY_ID --out /secure/path/tito-withdrawal.json`.
The command requires `APP_DATABASE_URL`, creates a mode-0600 file without
overwriting, and prints only counts and digests. Keep the file out of Git and
share it only with the named authorized operator; it does not authorize replay
or prove external deletion. Worklist v3 includes all retained calls linked to a
withdrawn family, including dispatching, ambiguous, and abandoned-but-unreviewed
provider calls even if their completion request was already tombstoned. This
keeps settled and reviewed request IDs available for later external deletion
evidence intake while the source-family tombstone retains their linkage.
If the worklist includes an `ambiguous` call, keep retrying withdrawal only to
refresh its review status; it must stay `202`/`review_required` while the call
is unresolved. A named operator first records abandonment at
`POST /v1/operator/provider-calls/{tenant_id}/{request_id}/abandon` with a
reason. A different named operator then records the review at
`POST /v1/operator/provider-calls/{tenant_id}/{request_id}/review` with
`{"evidence_sha256":"<64 lowercase hex characters>","disposition":"provider_not_dispatched"}`
or `provider_copy_deleted`. The second operator must inspect the underlying
evidence in approved custody before selecting a disposition. The minimized
call record retains the reviewer, evidence digest, disposition, and review
time; it always reports `external_deletion_verified: false`. The review lets
the next idempotent withdrawal retry clear the local pending completion. It
does not establish deletion from the provider, its backups, logs, or exports;
keep hosted release blocked until the account owner supplies actual provider
evidence and an independent reviewer checks it.
The durable capture transaction rechecks and locks all three exact grants;
grant withdrawal takes the same grant-row lock. If a completion returns after
revocation, the turn is not persisted, the local provider response is cleared,
its grant bindings are removed from the expired request record, and its request
identity is tombstoned against resampling. This does not resolve
provider-side work that is still in flight; keep cleanup under review until the
provider operation settles and its local cache state is reconciled.
A settled contract-invalid completion also clears its local cached response
and tombstones the identity. Transport failures remain pending until provider
state is reconciled because dispatch outcome may be ambiguous.
Export the protected provider checkpoint worklist with
`python3 -m scripts.export_provider_checkpoint_worklist --tenant TENANT --out /secure/path/worklist.json`.
Use the stable `worklist_sha256` printed by that command (it excludes the
generation timestamp and is rechecked against current tenant invalidations).
An authenticated tenant operator submits the worklist/checkpoint/evidence
digests to `POST /v1/operator/provider-deletion-evidence`; inspect the minimized
record with `GET /v1/operator/provider-deletion-evidence/{submission_id}`. A
second named tenant operator reviews once at
`POST /v1/operator/provider-deletion-evidence/{submission_id}/review` with
`{"accepted":true,"reason_code":"digest_checked"}`. Use the exact
worklist/evidence SHA-256s and retain the original receipt in approved custody.

For a TITO provider call linked to a withdrawn source family, export the current
source-family worklist as described in section 6 and submit
`target_type: "tito_provider_call"`, the entry's `request_id_sha256` as
`target_id_sha256`, the
`source_family_id`, and that worklist's `worklist_sha256` to the same endpoint.
The API recomputes the current worklist, checks that exact request digest is
present under the selected family, and stores only the digests and bounded
outcome fields. The distinct reviewer flow is unchanged; accepted evidence
review still leaves provider deletion `not_verified` pending actual external
evidence.

Expected result: application artifacts are unavailable and cross-tenant access
is denied. The report may show `evidence_reviewed`, but provider deletion stays
`not_verified` until the account owner supplies and an independent reviewer
checks actual provider evidence. Include provider backups, logs, snapshots, and
exports in the owner follow-up list.

### 7. Restore and quarantine

Run `python3 -m scripts.verify_postgres_backup` against a controlled PostgreSQL target
with at least two synthetic tenants, producing both the archive and protected
restore manifest outside the repository. Confirm restricted runtime-role
checks, forced RLS, tenant fingerprints, quarantine behavior, and scratch
database cleanup. Run `python3 -m scripts.register_recovery_manifest_custody`
only after
the account owner has placed the artifacts in approved storage and reviewed its
controls. The command accepts only the current v2 recovery manifest with a
consistent, review-free TITO quarantine summary; older manifests must be
regenerated before creating a new custody attestation.

Expected result: quarantined training/release artifacts cannot be served by a
restored runtime. Review the `source_family_split_quarantine` report for
`citedesk_evidence_candidates`, `forgeproof_bundle_candidates`,
`forgeproof_lineage_review_candidate_count` and its candidate-ID digest, and
the candidate-ID digests for VaultOps studies and receipts. For VaultOps, inspect the
`vaultops_study_retention_expired_candidates` and
`vaultops_study_consent_invalid_candidates` counts as well as the study and
receipt candidate-ID digests. Apply must tombstone unregistered-family,
withdrawn-family, or family-member-mismatched CiteDesk ciphertext, verify
ForgeProof source-family/purpose-grant withdrawal
tombstones, and verify VaultOps receipt tombstones and study deletion for
withdrawn families, expired retention, or inactive receipt-bound grants before
runtime access can be released. The study itself is deleted when retention has
expired or no active exact-source grants remain; receipt-only revocation keeps
the study when a replacement grant remains active. Malformed VaultOps study lineage or
retention deadlines remain in the review inventory and keep restore status at
`review_required`. The restore quarantine also
purges expired CiteDesk query-use receipts to digest tombstones; missing or
malformed receipt deadlines require owner review and keep the restore blocked.
It also tombstones legacy CiteDesk ciphertext without an exact operation digest
before access release. Malformed operation bindings or schema/version conflicts
remain in the minimized review inventory and block release. Review
`citedesk_evidence_candidate_reasons` (including
`source_family_member_mismatch`),
`citedesk_evidence_legacy_unbound_candidates`, and their ID digests; malformed
retention or grant deadlines require owner review and keep restore blocked.
Review `tito_payload_quarantine` in both the verifier output and the protected
recovery manifest for turn counts and candidate/purged ID digests. Expired or withdrawn TITO
purpose grants and withdrawn source families cause local turns and linked
provider response payloads to be scrubbed while preserving request identity.
Review `withdrawn_family_candidate_count` alongside the total candidate count.
The quarantine validates the family registration digest and exact
source-reference/content-digest membership against the restored registry before
purging. Pending, unbound, or mismatched TITO lineage and orphan provider
responses block restore for owner review. This report does not verify
provider-side deletion.
Preserve the archive, manifest, and custody attestation under
approved retention. The custody record is owner-attested; it does not
independently verify remote encryption, access controls, retention enforcement,
or deletion. Keep external-copy deletion `not_verified` until separately
evidenced.

### 8. Retention, tenant offboarding, and final review

Run `python3 -m scripts.purge_vaultops_retention`,
`python3 -m scripts.purge_purpose_consent_uses --tenant-id TENANT`, and each
applicable owner purge in dry-run mode first. Configure
`CITEDESK_ARTIFACT_KEY` from the protected secret store before running the
combined retention command; it reports CiteDesk expiry and inactive-grant
candidates by count and digest and refuses to treat an absent key as complete.
`--vaultops-recovery-retention-days TENANT=DAYS` only after the owner approves
the horizon; without it, the combined report remains `not_configured`. This
purges recovery-attempt telemetry only for terminal intents with expired leases
and leaves refund intent/idempotency and charge-cap state intact. Configure
`--vaultops-intent-retention-days TENANT=DAYS` only after separate accounting
and legal approval. Its dry-run reports aged terminal payload candidates; apply
replaces each payload with an immutable replay tombstone and preserves charge
cap counters. Review candidate counts and digest bindings, and rehearse that the
same claim returns 409 after purge. For VaultOps, also review
`--vaultops-release-retention-days TENANT=DAYS` only after the owner approves
the release-evaluation horizon. Dry-run first; apply scrubs only expired
terminal evaluations that are not in the active routing stack and preserves a
no-reuse tombstone. Expired active evaluations and pending provider operations
remain intact and make the report `review_required`. The purge redacts matching
evaluation references in routing history but retains its chronology; this
command does not apply a separate expiry to history events. If the account owner
has approved a distinct routing-history horizon, configure
`--vaultops-routing-history-retention-days TENANT=DAYS` and review its dry-run
separately. Applying that horizon removes aged history events but keeps
hash-only request-ID tombstones so change IDs cannot be reused. It does not
change the active stack. Malformed event metadata requires review and blocks
that tenant's history purge. Review candidate and purged counts/digests before
applying; the removed chronology cannot be reconstructed from application state.
For VaultOps, also review
`--vaultops-case-exposure-retention-days TENANT=DAYS` after the owner approves
the no-resample horizon. The purge hashes candidate reservation identities and
uses compare-and-delete; once expired, a case may enter a later evaluation.
Confirm that the chosen horizon meets the study's contamination-prevention
period before applying. For VaultOps, also review
`consent_bound_receipts_candidates` and its ID digest,
`consent_bound_receipts_review_required`, and its review-candidate digest.
Apply tombstones receipts bound to expired or withdrawn exact grants even when
a replacement grant keeps the study active. For
VaultOps shadow-event grant withdrawals, record the
`X-Review-Events-Needs-Review` response count. A nonzero value means matching
legacy events lack exact source digests; leave them untouched until an owner
reviews their lineage and retention disposition. For
VaultOps study grant withdrawals, record
`X-VaultOps-Grant-Bound-Receipts-Purged` and
`X-VaultOps-Receipt-Lineage-Needs-Review` with
`X-VaultOps-Receipt-Lineage-Candidates-SHA256`. A `202` response means the
grant is already withdrawn but malformed receipt lineage needs owner review;
retain the response digest in the protected operations record and reconcile the
corresponding tombstones there. Exact grants remain required on every result
read, so receipts bound to a withdrawn grant are not returned. For
ForgeProof, inspect `forgeproof_bundles.lineage_review.candidates` and record
each opaque bundle ID, proof digest, schema version, and source-family digest
in the protected operations record. The inventory also includes partial source
bindings, unregistered families, exact source/member mismatches, and malformed payloads; those rows remain unavailable for product
reads until resolved. Reconcile v1/unbound bundles with the account owner; do
not infer a grant from their family ID. Apply only against
the explicitly approved tenant and target after the owner has confirmed the
retention horizon and review disposition. Expired bundles are deleted to
hash-only tombstones; unexpired legacy bundles remain unavailable for governed
use and retain their existing deadline.
For Closed-Loop, inspect `product_artifacts.lineage_review.candidates` in the
protected operations record. Reconcile each cycle only against authoritative
source-family evidence; the report includes cycle ID, payload digest, and a
hashed family ID, never the transaction payload. Missing, malformed, or
mismatched bindings, unregistered families, and cycles left behind after a
family withdrawal remain unresolved and make the aggregate purge status
`review_required`. Do not infer a family or release the hosted route while
review remains open. Restore quarantine blocks release for malformed,
unregistered, or unbound cycle lineage and reports a digest of the cycle IDs
requiring review.
Source-family withdrawal returns `withdrawal_cleanup_status` and the minimized
`withdrawal_cleanup_failed_components` list. A `review_required` result means
the family is already withdrawn and linked reads must remain unavailable; retry
the same withdrawal to rerun idempotent cleanup for all products. Do not infer
completion from a successful HTTP response unless the cleanup status is
`complete` and lineage review is clear.
Also inspect `tito_inactive_grant_payloads`: apply only after reviewing its
candidate key digest, provider-response count, and lineage-review counts. The
report must flag unbound TITO payloads rather than infer their source grants.
Verify remaining tenant rows, revoked credentials, and restored immutability
guards. Tenant offboarding removes purpose-use receipts and their tombstones,
as well as append-only source-family registration/member/withdrawal rows, inside
its owner-confirmed transaction. It also temporarily disables the
purpose-bound `run_journal` deletion guard for this full tenant erasure; this
does not authorize partial run deletion. Those guards are restored before
commit.
External backups and copies require separate deletion evidence. Require a second
operator to check evidence digests and scope. Record
the outcome for every stage, including failures and unresolved external owners.

For an offline PostgreSQL tenant database, use
`python3 -m scripts.offboard_tenant --database DB --tenant TENANT` for a dry
run. Apply only after the command's destructive prerequisites are true and the
exact tenant ID is repeated for confirmation. Before deleting, the command
compares installed tenant-table `BEFORE DELETE` triggers with its explicit
guard list and aborts if a trigger is unclassified or not enabled in normal
origin mode.

Expected result: application-side deletion is tenant-scoped and verifiable;
provider, backup, log, export, and hosted storage deletion remain separate
evidence items. Offboarding is destructive and must follow the account owner's
approved retention/legal hold decision.

## Completion criteria

The repo-owned synthetic rehearsal is complete only when every runnable step
passes on the same commit/schema revision and protected evidence records its
negative cases. A hosted M4 field-readiness decision additionally requires the
account owner to sign off the actual read-only source scope, tenant retention,
approved alert receiver, named on-call, PostgreSQL target, external-copy owners,
and stop/recovery procedure. A green synthetic rehearsal does not clear M0–M5,
provider, partner-authority, held-out evaluation, or VaultOps study gates.
