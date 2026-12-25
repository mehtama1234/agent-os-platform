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

Run the local M4 check set after reviewing the target commit and worktree
changes. The runner records a digest of the commit, tracked diff, and untracked
source files, then recomputes it after the stages; it fails if repository source
state changes during the rehearsal. The protected receipt contains only source
state hashes and untracked file count, not source contents or path names. The
receipt verifier can compare that snapshot to the current checkout with
`--check-current-source-state`. The runner renders fresh SQLite and PostgreSQL migration DDL, audits
staging and production route classifications against the checked-in OpenAPI
contract, checks tenant-table retention inventory coverage, exact-token
request/OpenAPI schemas, and the signed M4 field-evidence packet contract, then
runs source-import, tenant provisioning, SLO, kill
and outbox, purpose withdrawal, retention, restore-quarantine, and pilot dry-run
checks. It passes a minimal subprocess environment that strips database/provider
credentials and Python import-path overrides. It stores only each command/output
digest and a short summary, then writes a new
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

Before accepting or archiving the receipt, verify its digest and canonical
stage names, exact per-stage scopes, and external-gate inventory:

```sh
python3 -m scripts.verify_m4_synthetic_rehearsal_receipt \
  /secure/path/m4-synthetic-rehearsal.json
```

The verifier exits successfully only for a valid receipt whose complete
repo-synthetic stage inventory passed. A valid receipt with a failed stage is
reported with failure status and retains its evidence digest for review.
This verifies receipt structure and internal digest consistency only; the digest
is not a signature and does not authenticate who created the file. Keep the
receipt in access-controlled owner custody, and require the separately recorded
review evidence for any external readiness decision.

The receipt binds each result to the repository commit, Alembic head, Python
implementation/version, project manifest and lockfile digests, and a digest of
installed distribution names/versions. The runner rechecks this toolchain
fingerprint before writing the receipt and lists remaining external owner
actions. `repo_synthetic_status: pass` means
only that the complete canonical synthetic stage inventory passed; an empty,
shortened, or reordered inventory cannot produce a passing receipt. The
protected receipt includes the expected stage-name sequence and canonical
scope for each stage, binding both into its evidence digest. The builder
snapshots nested stage and external-gate data before hashing so later caller
mutations cannot silently alter a receipt.
Hosted restore, live alert
delivery, provider authorization, consecutive-cohort completeness, and partner
adjudication remain `not_run` until their actual evidence exists.

The account owner must approve per-tenant authorization-receipt retention and
configure `PURPOSE_CONSENT_USE_RETENTION_DAYS` before hosted CiteDesk queries
are enabled. The query gate denies receipt creation when a tenant has no
configured policy. Review purge candidates with
`python3 -m scripts.purge_purpose_consent_uses --tenant-id TENANT` in dry-run
mode first. Apply only after the approved operations review; each deletion
leaves an immutable digest tombstone. The report includes digest-only holds
when an expired receipt is still cited by a retained exact-token training job or its
lineage is malformed. In that case, resolve the hold through the coordinated
VaultOps retention sweep, then rerun the receipt purge; do not treat a blocked
apply as completed. Reconcile backups, logs, exports, and other external copies
separately.
If the report marks candidates changed during apply, reconcile the candidate,
purged, and changed ID digests. Some earlier candidates may already have
immutable tombstones; rerun dry-run and review the remaining candidates before
another apply.
Restore quarantine follows this dependency order too: validate exact-token source
lineage and scrub ineligible jobs while receipts are present, then purge expired
receipts before releasing runtime access.
Each VaultOps finance outcome receipt must retain evaluation and retention grant
bindings for every exact support and billing source snapshot. Missing, duplicate,
or malformed purpose groups, or a receipt whose source pairs differ from the
sealed study, are lineage-review holds; do not recreate a grant binding from
current policy or release restored dependent jobs until the owner reconciles the
original receipt and authority.

ADR-113 also keeps tenant-authenticated `DELETE
/v1/citedesk/pilot/evidence/{evidence_id}` and `POST
/v1/citedesk/pilot/evidence/retention/purge` available during the hosted data
hold. The first tombstones one tenant-owned evidence record; the second removes
records with expired bound deadlines or inactive exact grants and returns only
cleanup counts. Both are no-store local-store controls. They do not release
evidence create/read routes or prove deletion from providers, backups, logs, or
exports.

### External gate handoff (receipt v5)

The rehearsal receipt's `external_gates` array is an owner-action checklist, not
a status ledger. For each gate, use `owner`, `owner_action`, and
`evidence_required` to open a separate protected operations record with the
accountable people, evidence references/digests, reviewer, and outcome. Keep
receipt statuses at `not_run`; do not edit the receipt or its evidence digest to
record external progress. The receipt remains `hosted_field_readiness: not_assessed`
even after a checklist item is complete; a field-readiness
decision must cite the actual independently reviewed evidence packet and
deployed revision.

The exact-token inference gate applies only if an exact-token learning workflow is
proposed. The hostile-code sandbox gate applies only if ForgeProof will execute
untrusted code. Keep both conditional unless the corresponding workflow is in
scope; their synthetic adapters do not count as provider qualification.

### Signed M4 field evidence packet

The repository now provides a protected packet workflow for the five required
M4 external gates and the two conditional gates. It binds the repository and
deployed revisions, gate outcomes, accountable role identities, evidence file
digests, and reviewer decision. It verifies Ed25519 signatures using a trust
store that must be supplied and protected outside the repository; no key or
trust-store entry is trusted merely because it appears in the packet.

Each owner, operator, provider, custodian, and reviewer generates and keeps
their own private key. Exchange public PEM keys through an approved channel;
the account owner independently verifies each identity and key fingerprint
before assigning roles. Build the trust store using only those verified public
keys:

```sh
python3 -m scripts.create_m4_field_trust_store \
  --signer ACCOUNT_OWNER_KEY_ID \
  --roles account_owner,evidence_custodian \
  --public-key /secure/keys/account-owner-public.pem \
  --signer FIELD_REVIEWER_KEY_ID \
  --roles field_readiness_reviewer \
  --public-key /secure/keys/field-reviewer-public.pem \
  --out /secure/keys/m4-trust-store.json
```

Repeat `--signer`, `--roles`, and `--public-key` for every identity. A public
key can appear only once; the builder rejects duplicate keys and unsupported
roles. The tool does not establish identity or trust; an owner must verify the
key exchange out of band. Never provide private keys to the trust-store tool.

Create a mode-0600 starter packet outside the repository after selecting the
exact code and deployed revisions:

```sh
python3 -m scripts.create_m4_field_evidence_template \
  --repository-commit FULL_GIT_SHA \
  --deployed-revision DEPLOYED_GIT_SHA \
  --environment staging \
  --out /secure/evidence/m4-packet-unsigned.json
```

For each completed gate, set the status and role-to-signer IDs. For `pass`, add
exactly the required evidence items from the synthetic receipt's M4 gate
inventory. Each item names a file relative to the protected evidence root, its
SHA-256, capture time, and trusted custodian ID. Refresh `created_at` after
assembling the packet; every evidence capture must predate it. Keep raw evidence
in protected custody. A conditional gate can be `out_of_scope` only with a
written reason; all uncompleted gates remain `not_run` or `stop` with an
owner-action reason.

Each accountable owner, operator, provider, custodian, and reviewer signs the
same packet with a distinct trusted Ed25519 key. The signer requires an
encrypted PEM private key and writes a new mode-0600 packet without overwriting
the previous version:

For every passing gate, map each role in the gate's `actors` object to a
different signer identity. One person or key cannot fill more than one actor
role within that gate. The independent-reviewer and evidence-custody checks
remain additional constraints. The verifier rejects actor maps that reuse a
signer identity.

```sh
python3 -m scripts.sign_m4_field_evidence_packet \
  --packet /secure/evidence/m4-packet-unsigned.json \
  --trust-store /secure/keys/m4-trust-store.json \
  --signer-id OWNER_KEY_ID \
  --private-key /secure/keys/owner-ed25519.pem \
  --out /secure/evidence/m4-packet-owner-signed.json
```

Repeat with the latest signed packet as input and a new output path for every
signer. Then verify all referenced artifact digests, signatures, gate coverage,
and role separation:

```sh
python3 -m scripts.verify_m4_field_evidence_packet \
  --packet /secure/evidence/m4-packet-final.json \
  --evidence-root /secure/evidence/artifacts \
  --trust-store /secure/keys/m4-trust-store.json \
  --report-out /secure/evidence/m4-verification-report.json
```

Acceptance requires every mandatory gate to pass, each conditional gate to
pass or be explicitly out of scope, all gate owners and evidence custodians to
sign, and a separate trusted field-readiness reviewer to sign. The reviewer
must differ from all gate actors and evidence custodians. This proves packet
integrity and key attribution against the supplied trust store; it does not
prove an owner's statement or a provider artifact is truthful. Independent
review of source evidence remains required, and this M4 packet does not satisfy
the separate partner-study M5 acceptance gate. Preserve the verifier's
minimized report with the complete packet digest, unsigned payload digest,
trust-store digest, signer IDs, deployed revision, and gate statuses. The
optional report output is created mode 0600, never overwrites an existing file,
and must be outside the repository; choose a new protected path for each
verification attempt. Stdout remains available when no report path is given.
The verifier reads packet and trust-store JSON with a 2 MiB cap; the reported
trust-store digest is calculated from the same parsed bytes used to verify
signatures, so the report cannot silently describe a later replacement file.
PEM public/private key inputs are capped at 64 KiB, and synthetic receipt JSON
is capped at 8 MiB before parsing. The signed packet, trust-store, and synthetic
receipt parsers reject duplicate JSON keys, non-finite number constants, and
excessive nesting.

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

For the separate M5 source-coverage attestation, the authorized coverage owner
must supply the ordered, opaque SHA-256 identities of every eligible case and
group each omitted eligible identity under one predeclared omission reason.
The API and economics handoff require enrolled cases to equal the eligible
order's prefix and omitted identities to partition the remainder. These checks
catch count-only and non-consecutive handoffs, but the identities, order, source
query, and eligibility rule remain owner-attested until the independent
reviewer reconciles them with protected provider evidence.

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

Before using any purpose grant, read its tenant-scoped grant record. A status of
`invalid` means its stored ID, immutable purpose/source/expiry intent, or
timezone-aware expiry is malformed; the grant cannot authorize work. Preserve
only its opaque grant ID, status, and observation time in the protected
operations record. Do not edit the grant row or infer authorization from the
agreement locator. The account owner must
reconcile the source and written purpose/retention terms. If authorization is
still valid, create a new immutable grant with a fresh ID and a valid timezone-
aware expiry, then withdraw the invalid grant and complete its normal cleanup
fanout. Keep the workflow held until reconciliation and cleanup are reviewed.
For VaultOps enrollment, at least one exact-source retention grant for each
snapshot must remain valid through the study's configured `retention_until`
deadline. The enrollment route checks this before writing the study, and finance
outcome issuance selects and rechecks a qualifying grant while locking it. If no
grant covers the deadline, reconcile it with the owner; do not shorten the study
deadline or infer extended retention authority.
The owner retention dry-run reports an existing study without sufficient
deadline coverage as consent-invalid. Review the minimized candidate digests
before apply; the hosted study loader also compare-and-deletes such a study and
returns `410`. A malformed or timezone-free deadline remains a review item and
is not treated as expired.
Hosted reads validate the registered VaultOps family members, purpose grants,
and study revision in one transaction. A concurrent study update returns `409`
for retry; a withdrawal or invalid grant returns `410` after local dependent
data cleanup. This control does not prove external provider or backup deletion.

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
For any new exact-token completion, turn capture, or upstream ingest, use the matching
prepare route to compute its canonical digest and issue separate exact
inference, provider-processing, and retention grants. Withdraw each grant and
verify the bound turn and linked local provider response are scrubbed to
no-resample tombstones before the withdrawal returns. Legacy turn/ingest rows
without exact grant bindings must appear in retention review; do not invent
grants for them. For an expired grant before its cleanup sweep, confirm an
individual run read returns `403` and the run is omitted from the list with only
the unavailable-run count incremented. All exact-token hosted routes remain held
pending external authority and provider deletion evidence.
For repository/local transport rehearsal, verify the six API capture/completion
endpoints, `/v1/rl/jobs`, and CiteDesk query, policy, verification, and evidence
routes reject raw bodies above 16 MiB. The standalone shim must reject bodies
above 2 MiB, including streamed bodies without `Content-Length`. Responses must
be `413` with `Cache-Control: no-store`, and rejection must happen before
provider dispatch or persistence. Record any configured self-hosted proxy body
limit and confirm it does not exceed the app limit. A hosted provider or platform
edge limit remains an owner evidence item; the application ASGI cap does not
establish upstream proxy buffering behavior.
For an `invalid` purpose grant, confirm the owner retention dry-run reports
lineage review and does not count the dependent turn as an ordinary expired
grant candidate. Keep the payload inaccessible, reconcile the source and written
terms with the account owner, and do not repair the immutable grant row. If new
authority is issued, create a fresh grant ID, withdraw the invalid grant, repeat
the idempotent cleanup, and verify the resulting tombstone and review counts.
The grant ledger marks an intent-digest mismatch invalid on every read. A live
withdrawal still fans out all purpose-specific cleanup by immutable grant ID,
returns `202` for review, and reports `grant_integrity` until the owner reconciles
the original authority and row lineage.
When an exact-token request derives from a registered source family, include its
`source_family_id` on preparation and execution. The registration digest is
then bound into the request digest and all three grant bindings. Family
withdrawal reports `tito_family_payload_purge`; turns and cached provider
responses are scrubbed while request identities remain blocked against replay.
If the report is `review_required`, inspect its pending/ambiguous provider
counts. A provider call left in `ambiguous` must be abandoned and independently
reviewed using the existing named-operator workflow before cleanup can report
complete. Hosted exact-token routes remain held throughout this rehearsal.
Record `X-TITO-Completion-Needs-Review` and its candidate-key digest from grant
withdrawal. HTTP `202` means the grant is revoked but exact-token cleanup remains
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

For an exact-token provider call linked to a withdrawn source family, export the current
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
checks, forced RLS, all inventoried immutable delete guards, tenant
fingerprints, quarantine behavior, and scratch database cleanup. Restore
verification fails closed if an expected guard is absent or disabled; the
protected manifest records the checked guard count and inventory digest. Run
with `--purpose-use-review-out /secure/recovery/purpose-use-review.json`. This
path must be new and outside the repository; it is created mode 0600 only when
receipt lineage fails review. The file contains tenant/use identifiers and
reason codes but no grant/source content. Keep it in restricted recovery
custody, reconcile each candidate against owner evidence, then repeat restore
verification against the corrected source snapshot. The stdout report and
general recovery manifest contain only counts and digests.
The standalone `scripts.purge_restored_training_jobs` command accepts the same
`--purpose-use-review-out` option when applying quarantine; use a new protected
path outside the repository for that command as well.
`python3 -m scripts.register_recovery_manifest_custody`
only after
the account owner has placed the artifacts in approved storage and reviewed its
controls. The command accepts only the current v7 recovery manifest with a
consistent, review-free exact-token and source-family quarantine summary, matching
candidate/purge counts for every registered restore-quarantine path, and the
current immutable delete-guard inventory evidence. It also checks that all
source-family purge totals are valid and that their aggregate agrees with the
`clean` or `purged` status; older manifests must be regenerated before creating
a new custody attestation.
Custody registration reads at most 16 MiB before strict JSON parsing; duplicate
keys, non-finite constants, and excessive nesting are rejected.

Expected result: quarantined training/release artifacts cannot be served by a
restored runtime. Confirm each restore candidate count equals its corresponding
purged count in the v7 manifest before owner custody registration. Review the
`source_family_split_quarantine` report for
`citedesk_evidence_candidates`, `forgeproof_bundle_candidates`,
`forgeproof_lineage_review_candidate_count` and its candidate-ID digest,
ScottyStudio run candidate/review digests, and the candidate-ID digests for
VaultOps studies and receipts. For VaultOps, inspect the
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
`review_required`. The restore quarantine also reconciles withdrawn-family
ScottyStudio records against their registered run digest/version; exact matches
are tombstoned before run-journal deletion, while missing, mismatched, or
contradictory rows require review and hold release. It also purges expired
CiteDesk query-use receipts to digest tombstones; missing or
malformed receipt deadlines require owner review and keep the restore blocked.
It also tombstones legacy CiteDesk ciphertext without an exact operation digest
before access release. Malformed operation bindings or schema/version conflicts
remain in the minimized review inventory and block release. Review
`citedesk_evidence_candidate_reasons` (including
`source_family_member_mismatch`),
`citedesk_evidence_legacy_unbound_candidates`, and their ID digests; malformed
retention or grant deadlines require owner review and keep restore blocked.
Before registering v7 recovery custody, require the source-family quarantine
status to be `clean` or `purged`, its aggregate lineage-review count and digest
to be clear, and both Closed-Loop intent and outcome-review counts to be zero.
The custody registrar validates and hashes this complete sanitized summary.
Review `tito_payload_quarantine` in both the verifier output and the protected
recovery manifest for turn counts and candidate/purged ID digests. Expired or withdrawn exact-token
purpose grants and withdrawn source families cause local turns and linked
provider response payloads to be scrubbed while preserving request identity.
Review `withdrawn_family_candidate_count` alongside the total candidate count.
The quarantine validates the family registration digest and exact
source-reference/content-digest membership against the restored registry before
purging. Pending, unbound, or mismatched exact-token lineage and orphan provider
responses block restore for owner review. This report does not verify
provider-side deletion.
Review `tito_training_source_quarantine` in the verifier output and protected
recovery manifest. It reports training-source manifest counts and hashes. The
restore pass revalidates the persisted manifest, exact turn row and payload
digests, capture/training/retention grants, registered family member, and current
VaultOps finance receipt. Expired or inactive bindings are removed to immutable
digest tombstones; malformed or mismatched bindings block restore. Recovery
manifest and custody records use format v7 and custody rejects a missing or
unresolved training-source report or missing/stale immutable delete-guard
inventory evidence. It also rejects any unresolved training-job grant, exact-token
binding, orphan-binding, or source-manifest review count. It rejects nonzero
`product_artifact_retention_missing_policy` or
`product_artifact_retention_invalid_deadlines` counts. Resolve those rows
before creating custody evidence; an archive with unknown retention remains
under owner review. For zero counts, confirm their corresponding
`product_artifact_retention_missing_policy_ids_sha256` and
`product_artifact_retention_invalid_deadline_ids_sha256` are the canonical
empty-set digest. The v7 manifest also records
`purpose_bound_run_invalid_lineage_count` and
`purpose_bound_run_invalid_lineage_ids_sha256`; custody requires zero and the
canonical empty-set digest. Malformed JSON and invalid exact-purpose bindings
stay blocked for owner review and are identified only through hashed run IDs.
Review `release_tombstone_retry_candidates` and
`release_tombstones_reconciled` in the restore quarantine report. Apply retries
dependent release cleanup for older revoked-job tombstones lacking the current
cleanup version before restore access is released. In the owner retention report, also
record `release_retry_candidates` and `release_artifacts_reconciled`; the owner
sweep retries local release cleanup for revoked job tombstones across source
families. Tombstones without `release_cleanup_version: 1` are rechecked even if
they carry an older timestamp marker. Malformed job or release tombstones,
active release records, routing-state documents, or exhausted concurrent update
retries leave cleanup unresolved and restore quarantined; do not set the current
version until job lineage, release records, and routing state are reconciled.
Concurrent owner retries count a job purge as complete only after the same
tenant/key-bound tombstone validation succeeds.
Live cleanup scrubs routing history before tombstoning release evaluations so a
retry can recover the exact identifiers from any remaining active release
records.
Grant and trajectory withdrawal also report review-required when a job has a
malformed source manifest, unsupported source kind, missing run/source/grant
identity, malformed legacy source-ID list, or legacy grant lineage that cannot
be attributed. An exact-token source-kind/use-marker/binding mismatch is also review
work in both revocation sweeps. They continue processing other well-formed
jobs.
For the restore-time training-job purge, inspect
`grant_lineage_review_candidates` and its candidate-ID digest. A malformed,
missing, or mismatched exact-purpose grant is recorded as `grant_invalid`; the
local checkpoint/job payload is tombstoned, while the purge result remains
`review_required` and runtime access stays closed. Reconcile the original
authority and expiry evidence with the owner; do not treat the tombstone as
repairing the grant or proving external checkpoint deletion.
Also inspect `tito_lineage_review_candidates` and its candidate-ID digest.
Restore requires the durable exact-token-use record, binding digest, and
`source_kind` entries to agree; a missing or mismatched marker is quarantined
and keeps the result `review_required` after local payload scrubbing.
Inspect `source_manifest_review_candidates` separately for malformed
non-exact-token source manifests; these are tombstoned locally but retain a
`review_required` result for owner reconciliation.
Preserve the archive, manifest, and custody attestation under
approved retention. The custody record is owner-attested; it does not
independently verify remote encryption, access controls, retention enforcement,
or deletion. Keep external-copy deletion `not_verified` until separately
evidenced.

### 8. Retention, tenant offboarding, and final review

Run `python3 -m scripts.purge_vaultops_retention`,
`python3 -m scripts.purge_purpose_consent_uses --tenant-id TENANT`, and each
applicable owner purge in dry-run mode first. Configure
`CITEDESK_ARTIFACT_KEY` from the protected secret store for CiteDesk evidence
creation and reads. The combined retention command can still purge expired or
inactive-grant CiteDesk ciphertext without that key and reports
`encryption_available: false`; keyless deletion does not make evidence readable
or establish external deletion.

For an owner-approved scheduled invocation, pass `--report-out` with a new
path in protected storage. The command reserves that mode-0600 destination
outside the repository before it connects or begins an `--apply` purge. Its
report binds mode, timestamp, result, and a canonical evidence digest; expected
review conditions are retained in the report, and an unexpected exception
leaves a bounded failure record containing only the exception class. The
process prints only mode and report digest, not tenant IDs or candidate details.
The report itself contains tenant IDs and candidate digests, so store it in
encrypted, access-controlled custody and do not send it to ordinary build or
application logs. Configure the scheduler with the owner's reviewed
tenant-specific retention values and a unique report destination per run. Keep
the invocation in dry-run mode until the owner has reviewed candidate counts,
the evidence-retention location, and the deletion horizon; add `--apply` only
after that recorded approval. This interface supports an externally managed
scheduler; it does not configure or prove a hosted schedule.

Example scheduled dry-run command (replace the opaque tenant and approved
retention horizon through the protected scheduler configuration):

```sh
python3 -m scripts.purge_vaultops_retention \
  --report-out "/secure/retention/purge-$(date -u +%Y%m%dT%H%M%SZ).json" \
  --product-artifact-retention-days TENANT=DAYS
```

After review and approval, the scheduled command may add `--apply`; preserve
the unique protected report for every invocation.

Verify the custody mode, report contract, and digest before reviewing the
contents in protected storage:

```sh
python3 -m scripts.verify_retention_run_report \
  "/secure/retention/purge-$STAMP.json"
```

The verifier checks regular-file mode on the opened report and reads at most
8 MiB plus one overflow byte before parsing. It rejects duplicate JSON keys,
non-finite number constants, and excessive nesting.
The accepted top-level statuses are `complete`, `review_required`,
`partial_failure`, and the bounded `failed` record; unknown statuses are
rejected even when the report digest is internally consistent.

Verification confirms report integrity only. A valid report with
`review_required` or `partial_failure` is not an approval to continue; reconcile
its owner actions before the next apply run.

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
grant is already withdrawn but dependent cleanup needs owner review. Read
`X-VaultOps-Study-Purge-Needs-Review` to distinguish unresolved study-grant
checks or compare-and-delete races from receipt-lineage review. Retain the
response digests in the protected operations record and reconcile the
corresponding tombstones there. Exact grants remain required on every result
read, so receipts bound to a withdrawn grant are not returned. For
ForgeProof, inspect `forgeproof_bundles.lineage_review.candidate_count`,
`candidate_bundle_ids_sha256`, and bounded `reason_counts`; the repository
report intentionally omits bundle IDs, proof digests, schema versions, and
timestamps. The inventory still includes partial source bindings,
unregistered families, exact source/member mismatches, and malformed payloads;
those rows remain unavailable for product reads until resolved. Reconcile
v1/unbound bundles with the account owner; do not infer a grant from their
family ID. A `proof_row_integrity_mismatch` also covers payload/column identity,
canonical proof digest, current curated-test digest, status, and diff-count
parity; keep these rows in review until the owner reconciles the protected
source and current verifier definition. Keep any authorized record-level lookup
in approved protected operations storage, outside this repository. Apply only
against the explicitly
approved tenant and target after the owner has confirmed the retention horizon
and review disposition. Expired bundles are deleted to hash-only tombstones;
unexpired legacy bundles remain unavailable for governed use and retain their
existing deadline.
For Closed-Loop, inspect `product_artifacts.lineage_review.candidate_count`,
`candidate_cycle_ids_sha256`, and bounded `reason_counts` in the protected
operations record. Repository reports omit cycle IDs and payload digests.
Reconcile each cycle only against authoritative source-family evidence.
Missing, malformed, or mismatched bindings, unregistered families, and cycles left behind after a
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
`complete` and lineage review is clear. `withdrawal_cleanup_retryable` is true
for any incomplete aggregate result because the same idempotent fanout can be
retried; it does not mean the underlying lineage issue will resolve without
owner review. If the purpose-use receipt summary is unavailable, the coordinator
still runs the data cleanup fanout, reports the summary as unavailable, and
keeps the aggregate result at `review_required`.

ADR-223 records immutable start/finish cleanup events for purpose-grant and
source-family withdrawals. A start without a finish is reported as
`interrupted`; it is unresolved, not proof of completed deletion. Inspect the
history in dry-run mode first, then apply only after reviewing the owner-scoped
target. The command repeats the authenticated withdrawal endpoint, which reruns
the local idempotent fanout and appends another attempt; it does not perform
external provider, backup, log, or export deletion.

Cleanup history retention has no default. An account owner must approve an
integer day horizon per tenant and configure the same mapping in the API's
`PURPOSE_WITHDRAWAL_CLEANUP_RETENTION_DAYS` and the owner purge command's
`--purpose-withdrawal-cleanup-retention-days TENANT=DAYS`. New attempts record
that deadline at start; changing the policy does not rewrite existing event
rows. Legacy attempts without a deadline are never age-purged. The owner purge
command is dry-run by default and may remove only expired digest-valid
`complete` start/finish pairs. Failed, interrupted, tampered, or otherwise
review-required attempts stay in the ledger. A successful purge writes an
immutable tombstone containing only event digests, attempt identity, target
type, and a target-scope digest. Paginated history reports the tombstone count
and a digest over purged attempt IDs, and binds those values into its cursor.

Provide `AGENT_CLEANUP_RETRY_TOKEN` through the protected operator environment;
do not place it in command arguments, shell history, or the report. Use a unique
report path outside the repository:

```sh
python3 -m scripts.retry_withdrawal_cleanup \
  --base-url "$PLATFORM_BASE_URL" \
  --target-type purpose_grant \
  --target-id "$GRANT_ID" \
  --mode dry-run \
  --report-out "/secure/withdrawal/cleanup-dry-run-$STAMP.json"
```

The CLI rejects a malformed history response or unknown attempt status and
returns an error without treating it as an empty or successful history. Its
response parser rejects duplicate keys, non-finite constants, and excessive
nesting. It reads no more than 1 MiB from each API response and rejects larger
bodies. It follows cursor pagination over the immutable ledger snapshot and
checks the same snapshot count on every page. If the ledger changes during
review, a cursor is malformed, a cursor repeats, the page or attempt bound is
exceeded, or the accumulated record count differs from the snapshot count, the
CLI stops with an error and writes no completeness claim. The API limits each
page to 100 attempts; the CLI uses pages of 20, with a maximum of 1,000 pages
and 20,000 attempts. A successful report records the page count and snapshot
attempt count and sets `history_truncated` to false. Its summary is `complete`
only when every attempt in the complete returned history is complete; any
unresolved or integrity-invalid attempt keeps the summary at `review_required`,
even when a newer retry completed. Use restore reconciliation to review the
full append-only ledger before claiming all historical attempts are clear.

In `--mode apply`, the CLI captures the withdrawal response's cleanup attempt ID
and event digest (response headers for purpose grants, response body for source
families). It requires exactly one record with that ID and digest in the complete
paginated history before writing the report. A successful HTTP status alone does
not count as proof that the retry event was durably recorded. The report records
the matched attempt ID, digest, and ledger status.

Review the protected attempt history and current lineage disposition before
rerunning with `--mode apply` and a new report path. An overall `complete`
result means the returned history contains no unresolved attempt; it does not
erase or validate earlier immutable attempt records.

History and restore reconciliation classify malformed or timezone-naive event
timestamps, or a finish earlier than its matching start, as
`integrity_invalid`/`review_required` even when the event digest matches. Keep
the runtime gate closed and reconcile the immutable source record in protected
owner custody; do not edit or delete the event to make the history appear
complete. A restored ledger with any such row must remain quarantined until
owner review resolves the integrity finding.
Malformed component lists are treated the same way: entries must be bounded,
sorted, unique, and disjoint between completed and failed components.

For purpose-grant and source-family withdrawal, inspect the training-job
cleanup component before downstream purge counts. Purpose-grant withdrawal runs
both training cleanup passes immediately after recording withdrawal; source-
family withdrawal scrubs dependent jobs before purpose-bound runs and family
payloads. The fan-out tombstones dependent jobs and local release artifacts
first; if that cleanup needs review, exact-token manifests and captured turns are held
for the idempotent retry while the withdrawn grant/family stays unavailable.
For family withdrawal, a failed trajectory-to-family inventory also leaves
the dependent-job set incomplete and holds the exact-token purge.
Also inspect `tito_inactive_grant_payloads`: apply only after reviewing its
candidate key digest, provider-response count, and lineage-review counts. The
report must flag unbound exact-token payloads rather than infer their source grants.
For governed exact-token training, the owner command revalidates and scrubs dependent
jobs and local release artifacts before deleting training-source manifests or
exact-token turns. The owner sweep reconciles manifest bindings while live capture
payloads still exist, deletes eligible manifests, and only then purges capture
payloads. It checks the manifest deadline and configured turn-retention
horizon during that pass. Review `tito_training_jobs` first, then review
`tito_training_source_manifests` and `tito_training_inactive_grants`, followed
by `tito_turn_payloads` and `tito_inactive_grant_payloads`. Record
`candidate_jobs`, `jobs_scrubbed`, `needs_review`,
`candidate_job_ids_sha256`, `review_job_ids_sha256`, and
`release_artifacts_reconciled`. The two manifest reports also include
`candidate_manifest_ids_sha256`, `purged_manifest_ids_sha256`, and
`review_manifest_ids_sha256`; compare candidate digests from dry-run and apply
in the protected operations record. The grant-withdrawal response exposes the
same digests in `X-TITO-Training-Sources-*-IDs-SHA256` headers. If the job
report is `review_required`, verify the tenant's finance-adjudicator and blind
reviewer maps from the protected owner configuration (`VAULTOPS_FINANCE_ADJUDICATORS`
and `VAULTOPS_STUDY_REVIEWERS`). Missing maps mean the outcome cannot be
revalidated; in apply mode the owner sweep preserves those jobs and holds all
exact-token source/turn deletion for that tenant. Source-manifest integrity review
also holds capture-payload deletion so exact grant bindings remain available
for reconciliation. Never supply
guessed role maps. After the owner-approved maps are restored, repeat dry-run
and compare the candidate digest before applying. Local checkpoint deletion
does not verify deletion of an external checkpoint. A job with a malformed
source manifest (including a non-object source entry), malformed exact-token-use
marker, invalid admission-binding digest, or mismatch between the durable
exact-token-use marker and source-kind entries is counted in `needs_review` and left
intact; reconcile its original exact-token admission and source lineage before any
cleanup decision. Restore quarantine applies the same binding-marker and
source-kind consistency check and keeps runtime access closed pending review.
The RL job read path also returns the existing no-store `503` review response
for malformed source entries or an inconsistent exact-token-use marker, even when no
checkpoint has yet been published.
ADR-118's hash-only admission registry must also match. Jobs without a registry
row or with changed use/source digests remain unavailable and are listed in
`review_job_ids_sha256`; the migration does not infer a trusted backfill from a
mutable legacy job payload. Restore also reports orphan registry identities in
`tito_orphan_binding_review_candidates` and its digest; an absent job payload
does not silently erase its admission evidence or qualify as a verified purge.
The owner retention sweep includes the same missing-job check in `needs_review`
and `review_job_ids_sha256`; it does not remove an orphaned immutable binding.
Verify remaining tenant rows, revoked credentials, and restored immutability
guards. Tenant offboarding removes purpose-use receipts and their tombstones,
as well as append-only source-family registration/member/withdrawal rows, inside
its owner-confirmed transaction. It also temporarily disables the immutable
exact-token training-job admission digest guard and the VaultOps
adjudication-receipt tombstone and purpose-bound `run_journal` deletion guards
for this full tenant erasure; this does not authorize partial row deletion. The
explicit trigger inventory includes append-only source identity, training
manifest tombstone-before-delete and source-tombstone guards, immutable exact-token
training-job admission digests, training invalidation guards, VaultOps
receipt-tombstone guards, and the immutable `scottystudio_run_tombstones`
delete guard; every guard is restored before commit. The shared inventory digest
is part of recovery evidence, so regenerate restore manifests and custody
attestations after any guard-inventory change.
External backups and copies require separate deletion evidence. Require a second
operator to check evidence digests and scope. Record
the outcome for every stage, including failures and unresolved external owners.

For an offline PostgreSQL tenant database, use
`python3 -m scripts.offboard_tenant --database DB --tenant TENANT` for a dry
run. Apply only after the command's destructive prerequisites are true and the
exact tenant ID is repeated for confirmation. Before deleting, the command
compares installed tenant-table `BEFORE DELETE` triggers with its explicit
guard list and aborts if a trigger is unclassified or not enabled in normal
origin mode. Before the operation, run
`python3 -m scripts.check_runtime_schema_head`; the offboarding command then
independently checks that the target database is at the repository's Alembic
head. Confirm that the exact-token training-source tombstone guard is present and
restored after the transaction.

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
