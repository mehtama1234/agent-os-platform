# Active Platform Goal: Local Feasibility to North Star

## Persistent objective

Carry `mehtama1234/agent-os-platform` from its current local/CI evidence to the
end-state in [Platform North Star](PLATFORM-NORTH-STAR.md): a secure multi-tenant
four-plane substrate and four vertical products whose bounded decisions are tied
to authority, source evidence, independently checked outcomes, human control, and
recoverable operations. The commercial proof is one externally verified VaultOps
delegation, measured against the partner's current process and deterministic
baseline.

This objective spans multiple substantial milestones and remains active across
turns. A passing repository suite, ADR, release, or synthetic study is progress; it
does not complete the objective. Complete it only when M0–M5 acceptance evidence is
present, including a real partner-authorized consecutive cohort, an independent
finance adjudicator, held-out comparison, full denominator/reviewer-time/cost
accounting, rehearsed retention/withdrawal/deletion, and a documented continue/stop
decision. Any production claim must be tied to a deployed revision and its actual
provider/account evidence.

## Working rule for blockers

Close repository-owned blockers autonomously and preserve fail-closed behavior until
the replacement controls are evidenced. Do not count synthetic data, mocks, a
provider's marketing claim, or a dashboard screenshot as external qualification.
When progress requires an account owner, partner authority, live credential, or
funding decision, record the specific owner, action, and proof required; continue
independent repo work and keep the goal active. Never invent access, customer
consent, adjudication, external deletion, or measured business value.

## Execution sequence

1. **M4 repository field kit — repository-owned slice complete.** Read-only
   support/billing adapters, provenance and safe import, tenant/operator
   provisioning, alert delivery, and operational rehearsal artifacts are in the
   repository with synthetic verification. Account-owner provider scope,
   completeness/freshness rehearsal, hosted alert delivery, and external deletion
   evidence remain open. Keep source APIs read-only and hosted data-purpose gates
   closed until owner controls are proven.
2. **Data lifecycle and revocation — active phase.** Continue tenant-scoped
   retention and withdrawal fanout over journal runs/jobs/checkpoints, evidence
   stores, trajectory receipts/splits, TITO/provider caches, audit exports, and
   derived artifacts. ADR-043 now preserves minimized VaultOps receipt digest,
   source family, version, and purge disposition through atomic retention/consent
   cleanup and exact verification. ADR-044 enforces permanent ID no-reuse against
   Closed-Loop and Fast-Loop artifact tombstones; ADR-045 records that Closed-Loop
   summary lineage is process-local and keeps independent shared TITO rows out of
   cycle retention absent an explicit durable link. ADR-048 binds new VaultOps
   telemetry to the exact study, isolates it at the API, and cascades it on study
   deletion; legacy tenant counters remain unbound pending an owner retention
   decision. Continue closing remaining repository-owned lifecycle paths, add
   dry-run/apply evidence, and retain restore-time quarantine so erased/withdrawn
   data is not silently reintroduced. Document and rehearse external-copy
   boundaries.
3. **Purpose gates and governed loop.** Replace broad hosted `503` holds only with
   exact route-level source/purpose checks, audit, revocation fanout, and a
   positive/negative route matrix. Close M3's remaining lineage, evidence,
   accounting, held-out, stop/promotion, and OpenAPI acceptance gates. Keep
   evaluation/training disabled unless separate purpose grants, support, and
   measured held-out benefit pass.
4. **Qualified adapters and hosted operation.** Qualify exact-token inference only
   for a workflow that needs TITO; qualify sandbox isolation only for hostile-code
   execution. Provision the maintained cloud target with restricted PostgreSQL
   roles, TLS, health/readiness, logs/alerts, backups, restore, incident response,
   owner-run retention, and documented SLOs. Keep live writes disabled during the
   read-only study.
5. **M5 first externally verified delegation.** With the account owner, recruit one
   qualified partner; obtain written, purpose-limited authority for a minimized
   consecutive cohort; name support and independent finance owners; compare the
   existing workflow, deterministic baseline, and VaultOps on frozen held-out
   cases; report unresolved/omitted cases, reviewer labor, reversals, error
   families, and cost per independently verified resolution; exercise withdrawal,
   deletion, restore, and stop controls; write a continue/stop decision. The result
   may be negative or inconclusive and still satisfy the experiment.
6. **Expand only on evidence.** Use the partner result to decide whether to proceed
   with partners two and three and which other verticals merit hosted operation.
   The first segment must demonstrate reusable authorization/evidence/recovery and
   lower second-workflow implementation cost; otherwise revise the thesis instead
   of widening scope.

## Current gate register

| Gate | State | What clears it |
|---|---|---|
| Shared tenant persistence, migrations, PostgreSQL 17 RLS and CI restore rehearsal | GitHub Actions run #89 passes the restore fixture, tenant offboarding, ADR-038 current-worklist evidence binding, and all other CI jobs. Hosted restore remains unqualified | Hosted account-owner rehearsal with service URL/revision, backup/restore results, restricted-role checks, and named operational owner |
| M3 trajectory evidence index | Repo-only receipts exist; ADR-031 adds manifest-bound receipt expiry and hash-tombstone purge. ADR-032 adds tenant-approved ForgeProof deadlines and retention tombstones. ADR-049 binds linked ForgeProof proofs to exact evaluation/retention grants, rechecks authority, purges v2 bundles to withdrawal tombstones, and gates linked bundle reads on both grants. ADR-070 adds a no-store query-preparation endpoint and binds CiteDesk query grants to the exact question, normalized corpus, and hop limit; the route checks an active tenant-scoped evaluation grant on every request, with only the fixed synthetic demo question exempt. ADR-071 releases supplied-document policy-resolution and grounding under exact operation grants. ADR-072 binds persisted CiteDesk evidence grants to source-family identity, claims, temporal cutoff, and retention deadline; ADR-073 quarantines unbound v1 ciphertext before restore access and blocks on malformed v2 bindings. ADR-074 binds declared Closed-Loop cycles to source families and purges withdrawn-family cycles to tombstones; unbound legacy cycles remain owner-review candidates. ADR-105/106 require active family registrations and recomputed persisted trajectory/split digests; ADR-107 binds persisted CiteDesk evidence to the exact active family member and adds restore quarantine. ADR-109 extends the registry for a VaultOps cohort record plus exact support and billing source members. ADR-108/110 make the route matrix check live response-code coverage, all no-store responses, and 403 declarations for exact-purpose/preparation routes; staging and production currently match 95/95 operations with zero findings. Persisted-evidence hosted routes remain held; other CiteDesk route releases remain limited to exact query, policy, and grounding operations and their non-persistent preparation paths. Other operation families remain held until separately bound and verified. CiteDesk query-use auditing writes minimized per-grant receipts; retention, tombstone purge, restore quarantine, and tenant offboarding have repository controls. Account-owner-approved retention values and external-copy deletion evidence remain outstanding. ADR-051 applies request-time binding to supplied score and ablation data using canonical request digests. ADR-052 binds custom TITO contextual train/holdout cases and the seed to exact active evaluation grants; only the fixed synthetic demo bypasses that grant. ADR-053 gates TITO completions on exact inference, provider-processing, and retention grants before dispatch. ADR-054 purges bound local turn/provider payloads on withdrawal and owner-run expiry sweep. ADR-055 binds new `/turns` and `/ingest` writes to exact canonical request digests and the same three purposes; legacy unbound payloads remain review-only. ADR-056 checks those grants again before local run reads and excludes inactive or unbound runs. ADR-050 binds owner claims to verifier-resolved records across all four products and gates integrity receipts on exact identity match; ADR-057 makes concurrent identical owner retries idempotent; ADR-058 serializes receipt insertion with family withdrawal; ADR-059 purges CiteDesk encrypted evidence on family withdrawal and blocks later writes under that family ID; ADR-060 purges ForgeProof bundles to family-withdrawal tombstones and blocks new bundle writes; ADR-061 purges VaultOps studies and adjudication receipts and blocks re-enrollment/reissue under a withdrawn family; ADR-062 purges digest/version-matched ScottyStudio runs to immutable family-withdrawal tombstones and prevents run-ID reuse. ADR-063 purges derived integrity receipts to digest tombstones on family withdrawal. ADR-064 scrubs linked trajectory manifests and whole frozen splits to no-reuse tombstones and blocks writes under withdrawn families. Legacy, partial, and malformed payloads appear in a minimized owner `lineage_review` inventory and fail closed for governed/read access; inventory does not infer grants or source validity. Manifest-only helpers keep eligibility disabled and verified denominator at zero. External authority/provenance, hosted release of persisted CiteDesk evidence, deletion through backups/exports, grouped held-out evaluation, and calibrated reporting remain open; ADR-069/102/103/108/110 audit hosted route coverage | Continue repository-owned restore/deletion reconciliation for held persistence and remaining route families; independently verify external provenance and deletion across backups/exports; keep grouped held-out evaluation and calibrated reporting closed until evidence exists |
| M4 read-only partner import | CSV normalization and Zendesk/Stripe GET-only adapters pass synthetic tests, full local checks, and GitHub Actions run #49. No provider account or customer data has been accessed. | Account-owner read-only scope verification, explicit query-use retention approval, and completeness/freshness/cohort rehearsal |
| Data retention and revocation | Application-side purge/revocation, restore quarantine, current-worklist-bound provider evidence intake/review (ADR-038), owner custody attestation (ADR-039), study-scoped telemetry cleanup (ADR-048), and an explicit legacy-counter purge horizon pass synthetic CI through run #47529105724. These software records do not establish provider deletion, offsite custody controls, or external-copy deletion. | Hosted owner rehearsal and independent evidence for each provider, backup, log, and export copy; complete remaining store/route fanout and compare-and-delete checks |
| SLO alerting and incident operations | Tenant metrics and configurable thresholds now have a signed webhook outbox with retry and tenant RLS; named on-call and hosted exercises remain open | Delivery/retry tests, approved receiver, named on-call owner, tested alert/stop/escalation, restore and deletion exercises against the deployed revision |
| Exact-token inference qualification | Mock contract coverage exists; no live provider evidence | Account owner and operator provision a pinned provider/model; observe exact token IDs/logprobs, retries, no-resample behavior, latency, cost, and retention |
| Hostile-code sandbox qualification | Adapter/config and synthetic checks exist; no live threat qualification | Dedicated least-privilege environment; hostile-code, egress, credential, resource, timeout, cleanup, identity and artifact tests with security signoff |
| M5 partner study | No partner-authorized cohort or outcome evidence is recorded | Named partner owner and finance adjudicator, signed purpose/retention terms, authorized consecutive records, frozen protocol, held-out report and deletion evidence |

**Hosted route matrix (ADRs-069, -071, -072, -073, -074, -102, -103, -108,
-110):** the fail-closed
staging/production classifier enumerates every registered route under sensitive
product/data namespaces. Held routes require tenant auth, return `503` with
`Cache-Control: no-store`, and have positive and negative matrix coverage.
Hosted exceptions include the checked-in synthetic CiteDesk corpus GET,
query/policy/grounding execution under exact evaluation grants, their
non-persistent preparation paths, and selected write-safe stop/revoke controls.
Trajectory revocation, RL job interruption, both RL/VaultOps kill switches,
tenant session endpoints, and the SLO/alert snapshot are explicitly `no-store`
in middleware and the OpenAPI contract.
Persisted CiteDesk evidence routes remain held; local exact operation grants do
not establish source authority, customer-approved retention, or external deletion.
This matrix proves gate coverage and software enforcement only; it does not
qualify a hosted account or partner study.

These gates are not reasons to stop the goal. They divide engineering work from
evidence only an account owner, provider, partner, adjudicator, or buyer can supply.
The [production roadmap](PRODUCTION-NORTH-STAR-AND-EXECUTION-ROADMAP.md),
[external dependency plan](EXTERNAL-DEPENDENCIES-AND-ACQUISITION-PLAN.md), and
[retention inventory](DATA-RETENTION-AND-REVOCATION-INVENTORY.md) remain the
operating records; update them as work closes each gate.

## Active milestone and next work

**Completed repo slice:** provider-native, read-only Zendesk + Stripe adapters emit
the existing `ShadowInput` and digest manifest without retaining narrative or raw
provider identifiers. They use GET-only requests, bounded pagination and response
size, strict host validation, tenant-scoped HMAC pseudonyms, record limits,
sanitized errors, and exclusive mode-0600 output outside the repository. Synthetic
provider-contract coverage passes; the full backend/invariant suite, dry-run smoke,
frontend build, and all 40 Playwright cases passed in this workspace. These are
repository checks only. Account-owner scope verification, export
completeness/freshness, and cohort semantics remain open.

**Additional lifecycle slice:** the owner purge now supports per-tenant TITO turn
retention. It scrubs token/output payloads to tombstones, hides them from turn reads,
preserves completion request identities against provider resampling, and returns 410
for an expired identical request. Dry-run/apply, malformed timestamp review, and
tenant isolation have synthetic tests. This does not erase derived journal jobs or
provider copies and is not restore-time quarantine.

**Additional revocation slice:** withdrawal of a training grant or trajectory
revocation now appends immutable invalidation records and compare-and-swap replaces
matching application journal job payloads with digest-only tombstones. Job manifests,
rollouts, holdouts, evaluation details, and inline checkpoints are scrubbed. The
external checkpoint is marked unverified for deletion, and an on-read fallback
handles later grant expiry or source mutation. The release-state gap is addressed
by ADR-034 below; remote provider artifacts, backups, and other derived stores
remain open.

**Restore purge/reconciliation slice:** the disposable PostgreSQL restore rehearsal
removes runtime `CONNECT` before restore, omits source ACLs, reconciles restored
training jobs against exact grants/expiries/withdrawals, trajectory revocations,
invalidation events, release state, and legacy checkpoint bindings, then scrubs
ineligible job payloads and dependent release artifacts to tombstones before
granting runtime access. It verifies
the sanitized restore against the source while excluding only those intentionally
purged job rows. ADR-027 adds an owner-operated, tenant-scoped dry-run/apply command
for isolated restored targets. Apply terminates existing sessions, verifies schema
and runtime-role controls, scrubs eligible training rows, and leaves runtime access
revoked for a separate controlled release. This covers training jobs and their
invalidation rows only; remote checkpoints, other stores, backups, logs, and
exports remain open lifecycle work.

**M4 repository kit status:** synthetic CI run #89 covers PostgreSQL restore
purge, product artifact purge, provider evidence RLS/current-worklist binding,
tenant offboarding, and the five workflow jobs. The ordered [M4 owner operations
rehearsal](../runbooks/M4-OWNER-OPERATIONS-REHEARSAL.md) joins provisioning,
read-only source boundaries, alert fire/recovery/retry, incident stop, withdrawal,
restore quarantine, retention, and offboarding. ADR-038 records digest-only
provider evidence with a distinct reviewer; ADR-039 records owner-attested,
archive-bound custody. This completes the repository-owned M4 field kit, not the
hosted rehearsal. Runner commit `ca8099d` provides one clean-checkout synthetic
run; its receipt, produced after the isolation and consent-read fix in `a03ccef`,
records 101 passing tests across five stages, one Alembic head, and
the pilot dry-run result. The protected mode-0600 receipt is
`/workspace/M4-synthetic-rehearsal-a03ccef.json` with digest
`9641d9d9c4d019e92256a37d69612ce0976d6affc82eeeab8b67206bdecbe893`. Account-owner
scopes, approved alert receiver, named on-call, hosted restore, provider cleanup,
and external-copy deletion remain open and are marked `not_run` in that receipt.

**Next repo-owned platform work:** the restore verifier now applies configured
product-artifact retention to restored Closed-Loop and Fast-Loop rows, deletes
expired artifacts to tombstones, and verifies those deletes before source/restore
fingerprint parity. Tenant-approved horizons remain owner inputs, and Fast-Loop
continues to use the synthetic benchmark with its hosted routes held. Continue
the M3 exact-purpose route matrix, remaining restore reconciliation, and
revocation fanout for other derived artifacts. ADR-059
through ADR-062 cover registered-family withdrawal across the four persisted
product evidence records. ADR-063 extends that fanout to the derived trajectory
integrity index: withdrawal deletes matching receipts through a guarded database
path and leaves immutable digest tombstones. ADR-064 now also scrubs linked
trajectory manifests and entire frozen splits to no-reuse tombstones, blocks
new writes under withdrawn families, and reports malformed lineage for review. ADR-065 performs this fanout before manifest scrubbing to invalidate source-bound training jobs and dependent release state, while leaving external checkpoint deletion explicitly unverified.
The source-family registry slice has authenticated
named-owner registration, read, and withdrawal operations that persist
owner claims through the append-only tenant store; responses are `no-store`.
ADR-057 makes concurrent identical registration/withdrawal retries converge on
the committed immutable record while preserving conflicting-intent errors.
ADR-058 serializes integrity-receipt persistence with family withdrawal so a
withdrawal committed first rejects a stale verifier report.
The trajectory verifier now compares those claims against its server-verified
four-product record identities and reports an exact match as
`verified_records_match`. That result establishes persisted member identity
only; it does not prove external authority or enable eligibility. Immutable
integrity receipts now bind this resolution, and current-state receipt reads
recheck it so family withdrawal makes the receipt no longer current. Grouped
split reads also mark withdrawn families invalid and reject new splits that
include them. The PostgreSQL restore rehearsal checks active split structure
and withdrawn-family membership while runtime access remains blocked, and
reports affected split counts plus a digest of IDs. Continue the full route
matrix for exact source digest, purpose, active grant, and withdrawal behavior.
New VaultOps shadow review events now bind the exact digests of both source
exports. Evaluation/retention grant withdrawal replaces matching decision
payloads with digest-only tombstones and keeps the hosted legacy shadow routes
held. Unbound legacy events remain owner-review candidates. This closes a local
revocation fanout gap, not the broader hosted route matrix.

**M3 TITO restore quarantine (ADR-083):** the owner-operated PostgreSQL restore
purge now revalidates TITO turn bindings against the exact inference,
provider-processing, and retention grants. Expired or withdrawn turns are
scrubbed with no-resample identities retained, and linked successful provider
response payloads are cleared atomically. Unbound or inconsistent lineage,
pending completions, and orphan provider responses require owner review and keep
restored runtime access closed. This closes local restore reconciliation only;
provider, backup, log, and export deletion evidence remains open.

Recent request-time checks now cover CiteDesk supplied-document evaluation,
scoring/ablation payloads, TITO contextual evaluation cases, and TITO provider
completion dispatch. TITO completion, turn capture, and upstream ingestion now
require exact inference, provider-processing, and retention grants bound to a
canonical request digest; `/v1/tito/turns/prepare` and
`/v1/tito/ingest/prepare` return that digest without persistence. ADR-054 purges
bound turn/provider payloads on grant withdrawal and in the owner expiry sweep,
preserving no-resample tombstones. Legacy unbound capture/ingest records remain
in owner review and do not receive inferred grants. ADR-056 rechecks all three
active exact grants on local run reads, denies detail reads for a withdrawn,
expired, or unbound turn, and excludes unavailable runs from lists without
revealing run IDs.
ADR-074 adds an optional source-family binding to Closed-Loop cycles, rejects
unregistered or withdrawn families before execution when supplied, and purges
matching cycles to product-artifact tombstones during family withdrawal and
restore quarantine. Legacy unbound or inconsistent cycles remain owner-review
candidates; the hosted Closed-Loop routes remain held.

**M3 grouped-split lineage increment (ADR-080):** new `grouped-split.v2`
artifacts bind the canonical digest of every included trajectory manifest.
Split reads re-fetch all tenant-scoped manifests in one bounded query and
revalidate their retention deadlines, family-side assignment, and recomputed
split digest. Expired, missing, malformed, changed, revoked, or withdrawn
members prevent return of the split payload. Legacy v1 splits without manifest
digests return only a `lineage_review_required` status and minimized digest.
Evaluation/training eligibility remains false and hosted split routes remain
held. Restore quarantine revalidates the same v2 bindings before release and
still schedules a withdrawn-family split for purge when its member lineage is
stale; stale non-withdrawn splits block release for owner review. No tests or
external source evidence were used to qualify the workflow.

**M3 supervised-run response privacy (ADR-081):** generic agent run creation,
reads, supervision actions, and event streams now receive `Cache-Control:
no-store`; the same applies to proxy execution, scoring, and ablation. This
prevents local and development caches from retaining tenant task/evidence
payloads. Hosted routes remain held, and the generic run persistence lifecycle
still needs revocation tombstoning and retention reconciliation.

**M3 generic run authorization (ADR-082):** source-linked run creation now
requires the exact registered product-family member, active evaluation and
retention grants, an owner-configured retention deadline, and atomic minimized
purpose-use receipts over the canonical request digest. Every generic run load
rechecks the request digest, family member, grants, and deadline. Unlinked local
synthetic runs remain available; hosted run/proxy routes remain held. Grant
withdrawal and expiry now purge run payloads to digest tombstones through the
source/grant withdrawal routes and owner-run retention job; database guards
require inactive authority and prevent tombstoned ID reuse. The PostgreSQL
restore rehearsal now purges and revalidates purpose-bound runs before runtime
access release. External deletion evidence remains an external gate.
Training-source reads also recheck the source run's purpose binding, so a
training grant cannot preserve access after run authority is withdrawn.
External provider copies, backups, logs, and exports remain separate deletion
gates. Keep hosted data routes fail-closed until the software matrix passes and
external authority is independently verified.

**VaultOps provider-recovery increment:** a bounded Stripe refund adapter is now
available for staging/production configuration. Dispatch sends the durable
idempotency key both as Stripe's request key and in refund metadata; readback
scans only the exact charge with bounded pagination and reports absence as
authoritative only when the scan is complete. The current adapter is USD-only
because VaultOps stores refund amounts as cents. Every found response is checked
against charge, amount, currency, merchant, and idempotency identity. The adapter
is not configured in the current workspace and deliberately reports
`hosted_write_qualified=false`; no external request or refund was made. Hosted
write/recovery remains held at 503 until the account owner and operator verify
restricted scopes, idempotency/readback behavior, timeout recovery, and kill
control against a designated account, then review evidence for the deployed
revision. This does not satisfy partner authorization or M5.

**VaultOps reporting correction:** the shadow scorecard's one-vs-rest MCC and
accuracy are now named `routing_metrics`, not `calibration`. The UI explicitly
states that probability calibration is not measured because the current router
emits no confidence score. Held-out outcome adjudication and calibrated
probability reporting remain open M3 gates; this prevents the current binary
classifier metric from being presented as calibration evidence.

**Additional M3 route-gate slice (ADR-040):** VaultOps write-intent reads,
execution, reconciliation, chaos simulation, and reset now fail closed in
staging and production until operations bind to exact source-purpose grants.
The authenticated tenant kill switch remains available for stopping dispatch.
OpenAPI and the checked-in contract document the hosted 503 behavior. This is a
repo-owned safety hold, not authorization for live refunds; exact grant binding,
partner authority, and hosted controls remain open.

**Additional M3 evidence-lineage slice (ADR-041):** after a CiteDesk purpose
grant is withdrawn, encrypted evidence is purged and any trajectory that
references it now reports that product evidence as `revoked` when immutable
metadata still matches the receipt digest, source family, source digest, and
inactive exact grant. The verifier does not restore payload data, and the
trajectory remains ineligible. External copies remain outside repository proof.

**Additional M3 retention-lineage slice (ADR-042):** new ForgeProof retention
tombstones retain the immutable source-family binding alongside the proof digest.
The trajectory verifier reports a matching tombstone as expired, rejects digest
or family mismatch, and leaves legacy tombstones without source family
unavailable. No proof payload is restored and evaluation/training remain closed.

**Additional M3 lifecycle slice (ADR-043):** VaultOps receipt purge now preserves
minimal digest, source-family, version, and purge-disposition tombstones. Consent
and retention cleanup compare-and-delete the exact study revision and receipt
payloads in one transaction; exact tombstones report revoked or expired, and
generic deletion tombstones remain unavailable. Receipt identities cannot be
reissued. External copies remain outside repository proof.

**Additional M3 retention slice (ADR-044):** database insertion guards now prevent
Closed-Loop cycle IDs and Fast-Loop patch IDs from being reused after their tenant
retention tombstones are written. The Fast-Loop application check remains for a
clear error, and standalone SQLite stores install the same database guard.

**Additional M3 lineage boundary (ADR-045):** Closed-Loop persists only summary
TITO metrics and lineage inside its cycle record; its `TitoGateway` is
process-local. The separate shared TITO SQL store has no explicit cycle link, so
retention no longer treats coincident cycle/run IDs as proof of derivation. A
synthetic test verifies cycle purge leaves independent TITO rows intact. Durable
cross-store linkage, provider deletion, backups, and external copies remain open.

**Additional M3 retention recovery slice (ADR-046):** trajectory retention now
uses preserved manifest IDs to rediscover dependent splits after a prior run
committed a manifest tombstone but stopped before scrubbing the split. The
dry-run/apply test reproduces that partial state and verifies retry cleanup.
Cross-store atomicity and external-copy deletion remain open.

**Additional M3 TITO retention slice (ADR-047):** expiring a durable TITO turn
now scrubs its linked successful provider response by the completion intent's
exact upstream request ID in the same transaction. Dry-run remains read-only
and reports the number of linked provider calls selected; apply reports both
selected and scrubbed counts. Provider-side, backup, and log deletion remain
unverified.

**Additional lifecycle slice (ADR-034):** training grant withdrawal, source mutation,
grant expiry, and trajectory revocation now trigger cleanup of dependent VaultOps
routing artifacts along with the training job. Candidate/incumbent release
evaluations become digest tombstones; matching active stack references are removed
with a logical revision update; history targets/reasons are redacted; and operators
receive HTTP 410 for purged evaluation reads. Synthetic withdrawal/release tests and
OpenAPI checks pass. External checkpoint deletion and backup/provider copies remain
unverified; proceed next on those repository-owned lifecycle boundaries.

**Restore fanout slice (ADR-035):** owner dry runs now count release evaluations
and active routing references dependent on quarantined jobs. Apply scrubs those
records in the same restore transaction, includes the changed journal keys in the
controlled restore fingerprint exclusions, and verifies no purged job remains
active or readable before the restore can be considered sanitized. Run #80 passes
the PostgreSQL restore fixture for this increment. Provider checkpoint deletion
and account-owner restore evidence remain open.

**Provider worklist slice (ADR-036):** immutable tenant invalidations now produce
a minimized worklist grouped by checkpoint ID. The owner export writes a new
mode-0600 file outside the repository, omits source identifiers, and prints only
counts plus a digest. It leaves provider identity to the account owner and keeps
external deletion marked `not_verified`. ADR-038 adds a digest-only provider
evidence intake and tenant-scoped immutable review events. A distinct operator
must review the owner submission; acceptance means `evidence_reviewed` only and
does not change external deletion from `not_verified`. Account-owner provider
access and actual provider evidence remain required.

**Restore evidence slice (ADR-037):** the backup verifier can create an optional
mode-0600 manifest outside the repository after a successful scratch restore and
cleanup. It binds the archive SHA-256/size to schema, sanitized tenant fingerprint
digests, forced-RLS/runtime checks, and quarantine counts. It omits row data and
credentials and keeps provider deletion and external backup custody unverified.

**Provider evidence intake slice (ADR-038):** owner attestations bind a checkpoint
digest, worklist digest, and external evidence digest without storing receipt
contents or locators. A distinct same-tenant operator can accept or reject the
submission in a second immutable event. Review acceptance leaves provider deletion
`not_verified`; only actual provider evidence under account-owner authority can
close that gate.

**Recovery custody slice (ADR-039):** an owner CLI rechecks the archive against
its protected restore manifest, then writes a mode-0600 custody attestation
outside the repository with archive/manifest digests, a hashed storage locator,
owner, retention deadline, and explicit owner control declarations. This is an
owner attestation only: remote controls and external-copy deletion remain
unverified until independently evidenced.

**Additional telemetry lifecycle slice (ADR-048):** new VaultOps study counters
are bound to the exact study key and removed with study purge. Historical tenant
totals remain unbound; their migration adoption timestamp supports dry-run/apply
deletion only after an owner supplies a per-tenant retention horizon. Legacy
rows with missing or malformed timestamps remain for review. Commit `f1e8e52`
passes all five CI jobs, including PostgreSQL RLS for the renamed legacy table.

**Additional TITO hosted hold:** the staging and production gate now covers the entire TITO
namespace, including `/turns/prepare`, `/turns`, `/ingest/prepare`, and `/ingest`, as well as completions, run reads,
and contextual evaluation. The dynamic OpenAPI route matrix proves all routes
stay at 503 in staging/production, even if the separate trusted-proxy check
changes. The same matrix now fails if any registered API operation lacks an
explicit held or enumerated unheld classification, closing the audit gap where a
new sensitive endpoint outside known prefixes could otherwise be missed. This
keeps hosted capture closed until exact-purpose enforcement and provider
qualification are established.

**Additional lifecycle slice (ADR-033):** Closed-Loop cycles and Fast-Loop patches
now carry explicit tenant deadlines when `PRODUCT_ARTIFACT_RETENTION_DAYS` is
configured, disappear from reads after expiry, and can be purged by the owner
retention command to immutable digest tombstones. Database deletion guards require
the elapsed deadline and matching tombstone; tombstones have forced PostgreSQL RLS.
Legacy rows are eligible only when the owner supplies a tenant horizon and the
original creation timestamp is valid. Local backend checks pass (`358 passed,
1 skipped`); GitHub Actions run #77 passes PostgreSQL purge/RLS, tenant offboarding,
backend invariants, container build, and browser E2E. This is synthetic evidence.
Tenant-approved hosted policies, backup/external-copy cleanup, and a hosted restore
exercise remain open. Continue with provider deletion receipt intake/review and
owner adoption, retention, and custody checks for generated recovery manifests.

**M3 VaultOps review-event revocation slice (commit `5ba2f13`):** new shadow
decision events bind to the exact source references used for the decision. When
an evaluation or retention grant is withdrawn, matching event payloads are
compare-and-swap replaced with digest-only tombstones; audit history exposes
those tombstones, age-based purge skips them, and current review reports do not
resurrect a purged decision. Unbound historical events are counted for review
and never inferred to have a grant. The public response strips internal source
bindings, and the legacy hosted shadow routes remain held at 503. Focused shadow
decision, purpose grant, and hosted route checks passed (19 tests); the integrated
clean-checkout M4 synthetic rehearsal at this commit passed all five stages,
including 106 tests across its four pytest stages and pilot dry-run smoke. Its
mode-0600 receipt is `/workspace/M4-synthetic-rehearsal-5ba2f13.json`, with
evidence digest
`aa2d0c000fe6b99dbfc9de3e95c0b689c3954759ea7123d697680b097237a117`.
Hosted PostgreSQL restore, account-approved source authority/coverage, alert
receiver/on-call, and partner study remain `not_run`. Continue the M3 exact-purpose
route matrix and repository-owned restore/deletion reconciliation; do not treat
synthetic rehearsal as hosted or partner evidence.

**M3 consent-response privacy slice (ADR-066):** all `/v1/consents/grants`
responses now carry `Cache-Control: no-store`, including grant creation and
listing, which previously exposed source-bound ledger details to HTTP caching.
The OpenAPI contract declares the success headers and remains aligned with the
generated schema. Purpose-consent integration coverage passes (8 tests); this is
a repo-local privacy control and does not close external authority, hosted
rehearsal, or deletion gates.

**M3 provider-evidence response privacy slice (ADR-067):** provider deletion
evidence report, lookup, and distinct-review routes now return `Cache-Control:
no-store`; success response headers are declared in the checked-in OpenAPI
contract. Integration assertions cover the runtime headers and contract. Owner
attestation and second-operator review still do not establish provider-side
deletion, which remains `not_verified` until account-owner evidence is available.

**M3 restore deletion reconciliation slice (ADR-068):** restore-time
source-family quarantine now reports digest-bound candidate counts for CiteDesk
evidence, ForgeProof bundles, and VaultOps studies/adjudication receipts. CiteDesk ciphertext is scrubbed only when the
stored source family, evidence ID, and receipt digest still match the candidate;
ForgeProof deletion is bound to tenant, bundle ID, proof digest, and source
family, then verified against its immutable family-withdrawal tombstone. VaultOps
study deletion uses a revision compare-and-delete, while receipts become
immutable digest/source-family/version tombstones. The recovery manifest records
counts and minimized candidate-ID digests; user record
IDs are omitted from its report. Other product stores, backups, and external
copies remain separate reconciliation work.
The integrated clean-checkout M4 synthetic rehearsal at commit `0c66c19`
passed all five stages, including the restore/withdrawal group (53 passed tests)
and four other test/smoke stages. Its mode-0600 receipt is
`/workspace/M4-synthetic-rehearsal-0c66c19.json`, evidence digest
`c3cc6d3232cd89550467bd1fb6c6a364ced96817ad5205f6c7f5478b42b17369`.
Hosted PostgreSQL restore, source authority/coverage, alert receiver/on-call, and
partner study remain `not_run`; this receipt records only repository-synthetic
evidence.
After extending the restore sweep to ForgeProof and adding fingerprint exclusions
for both transformed stores, the clean-checkout M4 rehearsal at commit `6e19806`
passed all five stages; its restore/withdrawal stage passed 54 tests. The
mode-0600 receipt is `/workspace/M4-synthetic-rehearsal-6e19806.json`, evidence
digest `2226cde88713505eca84a49fe4339b360ad1c0894431aa6d7a53865fbaaa3a7e`.
Hosted PostgreSQL restore, source authority/coverage, alert receiver/on-call, and
partner study remain `not_run`.

At commit `34e4b7d`, ADR-068's restore quarantine covers CiteDesk, ForgeProof,
and VaultOps study/receipt rows. Live withdrawal now leaves only a versioned,
source-family-linked trajectory tombstone so an authenticated tenant can still
receive a minimized revoked integrity report after the original manifest and
integrity receipt are purged. The VaultOps study integration suite passed (16
tests), restore verification passed (17 tests), and the end-to-end M4 synthetic
rehearsal passed all five stages, including 54 withdrawal/restore tests. Its
mode-0600 receipt is `/workspace/M4-synthetic-rehearsal-34e4b7d.json`, evidence
digest `10a2386b33db1f02ed178e0779ad0eee3438fa86c338aa868bf5adefbf0e6b52`.
Hosted PostgreSQL restore, source authority/coverage, alert receiver/on-call,
and partner study remain `not_run`.

The subsequent ADR-069 route-matrix slice extracts the hosted purpose classifier
and checks the actual FastAPI route inventory for sensitive namespaces. The
consent, tenant-auth, and CiteDesk integration suites pass (28 tests), including
an HTTP request against each registered method/path, `503`/`no-store`
assertions for held operations, three safety-control exceptions, and the
checked-in synthetic CiteDesk corpus read. This confirms route coverage only:
staging/production grants are not enabled. The only released product-data
endpoint is the tenant-authenticated, no-store synthetic corpus GET; supplied
inputs and all operational routes remain held. Hosted PostgreSQL, source
authority, on-call/receiver, and partner-study gates remain `not_run`.

The clean-checkout M4 synthetic rehearsal at commit `e8f06cb` passed all five
stages after adding the ADR-069 route matrix; its consent/withdrawal/retention/
restore stage passed 55 tests. The mode-0600 receipt is
`/workspace/M4-synthetic-rehearsal-e8f06cb.json`, evidence digest
`f57b4554aa0a54c3f166501e01fb7a30f310620895c900c2e495d5b653321d5b`. Hosted
PostgreSQL restore, source authority/coverage, alert receiver/on-call, and partner
study remain `not_run`.
After adding write-race tombstoning and withdrawal-aware reads, the five-stage
M4 rehearsal passed again on `72de88a`; its mode-0600 receipt is
`/workspace/M4-synthetic-rehearsal-72de88a.json`, digest
`98745c4705d054d56638284585381612b784b78e8a78c4aa51fd7266340c64c0`. Those four
external gates remain `not_run`.

At commit `38b99c7`, ADR-069 releases exactly one hosted product-data read:
`GET /v1/citedesk/pilot/corpus`, which returns the checked-in synthetic corpus
under tenant authentication with `Cache-Control: no-store`. OpenAPI no longer
claims that this exact operation returns the purpose-hold 503. All other
CiteDesk operations, including any custom questions, claims, or documents,
remain held; the operation matrix and staging/production tenant-scope tests
pass. The consent/OpenAPI/route/CiteDesk focused checks passed (20 tests). The
clean-checkout M4 synthetic rehearsal also passed all five stages, with 55
withdrawal/restore tests. Its mode-0600 receipt is
`/workspace/M4-synthetic-rehearsal-38b99c7.json`, evidence digest
`e64b4d54c5f64f1d918feb2eeb58269faa9eb4ec68ad410d81cde8c539cf37d7`. Hosted
PostgreSQL restore, source authority/coverage, alert receiver/on-call, and
partner study remain `not_run`.

ADR-070 at commit `979a2dc` makes hosted CiteDesk query execution exact-grant
controlled. `/query/prepare` returns a non-persistent digest of the question,
normalized corpus, and hop bound; `/query` rechecks active tenant-scoped
evaluation purpose and exact digest on every call. The fixed checked-in demo
query remains the only ungranted case; changed prompts/hop limits, wrong purpose
or source, tenant mismatch, and withdrawn grants fail closed. OpenAPI and
staging/production route-matrix coverage were updated. A 108-test focused
integration batch passed; the final OpenAPI alignment and no-store checks also
passed. The end-to-end M4 synthetic rehearsal passed all five stages, with 59
consent/withdrawal/retention/restore tests. Its mode-0600 receipt is
`/workspace/M4-synthetic-rehearsal-979a2dc.json`, evidence digest
`0d52ab241ae1e88b0569f70c89d761dac1a1f46257404a344a5f54379b7c603f`. Hosted
PostgreSQL restore, source authority/coverage, alert receiver/on-call, and
partner study remain `not_run`. The query route now writes a minimized,
immutable per-use receipt in the same transaction as its exact active-grant
check. It retains tenant, grant ID, operation, snapshot digest, and timestamp,
excluding prompts, corpus text, and query results. Withdrawal or expiry blocks
future uses while preserving prior authorization evidence. The governed
retention period for these audit records remains an open decision before live
customer use.

At `4fcdde6`, exact-grant CiteDesk query authorization gained a tenant-scoped,
append-only receipt written atomically with the active-grant check. The receipt
contains only tenant, grant ID, operation, snapshot digest, and authorization
time. The focused CiteDesk and consent suites passed (17 tests). The complete
M4 synthetic rehearsal passed with receipt
`/workspace/M4-synthetic-rehearsal-4fcdde6.json` (mode 0600, evidence digest
`937dcfe35d19df1ae68be21854364560e9eff077a50bce8381b6496ae47c8fae`). Hosted
PostgreSQL restore, source authority/coverage, alert receiver/on-call, and
partner study remain `not_run`. A tenant-governed disposal period and purge
path for use receipts remain a repository-owned requirement before live use.

The follow-on retention slice adds per-tenant `PURPOSE_CONSENT_USE_RETENTION_DAYS`
configuration (1–36,500 days), denies new query authorization when a tenant
has no policy, and records each receipt's immutable deadline. The owner-run
`scripts.purge_purpose_consent_uses` command defaults to dry-run and only deletes
expired receipts; database triggers record digest-only immutable tombstones.
The retention inventory and M4 rehearsal now document the required account-owner
decision and external-copy reconciliation. Focused query, consent, and withdrawal
checks passed (13 tests); the complete M4 rehearsal remains to be rerun after
this change. Hosted PostgreSQL restore, source authority/coverage, alert
receiver/on-call, and partner study remain `not_run`.

At `3173354`, the per-use receipt retention lifecycle passed focused integration
checks (13 tests) and the full five-stage M4 synthetic rehearsal. The protected
receipt is `/workspace/M4-synthetic-rehearsal-3173354.json` (mode 0600, evidence
digest `9b585c9cab0dee847c3732402c35232a6303e35853e281e4addd8d4164078c6d`).
It confirms only repository-owned synthetic controls. Hosted PostgreSQL restore,
source authority/coverage, alert receiver/on-call, and partner study remain
`not_run`. Account owners still need to approve each tenant's retention days
and external-copy deletion procedures before any partner query access.

The following restore/offboarding slice closes the receipt lifecycle across
platform operations. Tenant offboarding now disables the exact expiry/tombstone
guards inside its already owner-confirmed full-erasure transaction and verifies
the new trigger names; immutable audit tombstones receive update/delete guards.
PostgreSQL backup restore quarantine now purges expired receipt rows from the
restored copy before fingerprint verification, leaves digest tombstones, blocks
release on missing/malformed deadlines, and records only counts and ID digests
in the protected recovery manifest. SQLite lifecycle tests, restore-helper unit
tests, and the offboarding inventory checks pass. PostgreSQL execution tests
are present but cannot run in this workspace because no `TEST_POSTGRES_ADMIN_URL`
is configured. The full five-stage M4 synthetic rehearsal passed at `fd97ca9`; its mode-0600 receipt is `/workspace/M4-synthetic-rehearsal-fd97ca9.json` with evidence digest `1d52b73fdd28fbcc9993f1dddf189f36031bdb0dec431a164f14ed9ecc947fdd`.

**M3 exact-purpose route increment (ADR-071):** CiteDesk policy resolution and
grounding verification now have operation-specific preparation digests. Policy
grants bind topic, timestamp, optional case identity, and normalized documents;
grounding grants bind the full claim set and normalized documents. Execution
checks the active tenant grant and appends its minimized use receipt atomically.
Authenticated calls cannot fall back to the default corpus without a grant.
The two prepare/execute route pairs are released from the hosted hold under
those checks; all other CiteDesk route states remain unchanged. The OpenAPI
contract and staging/production route matrix match the release. Focused
CiteDesk, tenant-auth, purpose, and contract checks pass (26 tests). This is
synthetic software evidence only; source authority, customer authorization,
external-copy deletion, held-out outcomes, and M5 partner review remain open.

The five-stage M4 synthetic rehearsal passed on commit `df61fea`; its protected
mode-0600 receipt is `/workspace/M4-synthetic-rehearsal-df61fea.json`, with
evidence digest
`0a66cd6feda25149f2af106d862bedb1881f4e77ceecbff668d135b071bf7f31`. All five
repo-only stages passed. Hosted PostgreSQL restore, source authority/coverage,
alert receiver/on-call, and partner study remain `not_run` and retain their
account-owner or partner actions in the receipt.


**M3 persisted-evidence increment (ADR-072):** CiteDesk evidence grants now bind
the full persisted operation, including source-family ID, claims, temporal cutoff,
and retention deadline. The source-document digest remains separately available
for source-family lineage. Both purpose grants produce minimized use receipts;
reads and the four-product verifier recheck the bound digest. Evidence schema v2
was added through migration `c91e8a4b2d73`; unbound v1 ciphertext fails closed
and is purged to an explicit tombstone. Focused CiteDesk, trajectory, VaultOps,
and OpenAPI checks pass (119 tests). Persistence rechecks grants after insert
and tombstones before returning if withdrawal races the write. Reads also check
source-family withdrawal before serving ciphertext. The hosted persistence routes
remain held. Account-owner-approved source scope and retention, external deletion,
and partner-study evidence remain unprovided and are not credited as complete.
The five-stage M4 synthetic rehearsal passed on `926cd9a`; its mode-0600
receipt is `/workspace/M4-synthetic-rehearsal-926cd9a.json`, with digest
`d2373a01c1091f8bedc6d693cfebd330bb7b424e011449d1708acaf0a6064b59`. Hosted
PostgreSQL restore, source authority/coverage, alert receiver/on-call, and partner
study remain `not_run`.


**M3 restore-boundary increment (ADR-073):** PostgreSQL restore quarantine now
finds legacy CiteDesk ciphertext with no operation digest and tombstones it as
`legacy_snapshot_unbound` before runtime access. Candidate IDs are represented
only by counts and hashes. Malformed non-null digests and schema/version
conflicts enter the owner review inventory and block restore release. The restore
quarantine suite passes (19 tests); no live PostgreSQL restore was run. External
source authority, backups/logs/exports deletion, account retention approval,
alert receiver/on-call, and partner-study evidence remain open.
The five-stage M4 rehearsal passed on `046f79f`; its mode-0600 receipt is
`/workspace/M4-synthetic-rehearsal-046f79f.json`, evidence digest
`3e898474bd5f858c660639deca42b33f47fc71ada45e730d80797a394672037b`. Hosted
PostgreSQL restore, source authority/coverage, alert receiver/on-call, and partner
study remain `not_run`.

**M3 lineage and retention increment (ADR-074 / commit `0ec2d9a` / commit
`15bbd03`):** Closed-Loop cycles now bind to declared source families; family
withdrawal purges matching cycles to immutable product-artifact tombstones, and
restore quarantine blocks unresolved legacy lineage. The owner retention report
now validates both row/payload bindings and the tenant registry/withdrawal
state. Restore quarantine also checks cycle references against the restored
tenant registry and blocks release on missing, malformed, mismatched, or
unregistered lineage, with cycle-ID digests in its report. Missing, malformed,
mismatched, unregistered, or withdrawal-stale families in the retention sweep
appear with minimized identifiers and digests and propagate as `review_required`.
The M4 runbook and retention inventory specify authoritative owner review and
keep hosted Closed-Loop held while review is open. Syntax compilation and
`git diff --check` passed; tests were not run in this increment. This closes a
repository-owned visibility gap only. Next, continue the M3 exact-purpose route
and lineage matrix plus remaining restore/deletion reconciliation; hosted
authority, external-copy deletion, qualified providers, and the M5 partner
study remain unverified.

**M3 finance-receipt grant-race increment (ADR-076):** finance outcome receipt
issuance now checks that grant bindings exactly cover the sealed study's
source digests, then locks and revalidates each evaluation and retention grant
inside the receipt transaction. This serializes issuance against the existing
grant-withdrawal row lock and rejects expired or withdrawn grants before the
immutable receipt is written. The hosted route matrix classifies both new
finance endpoints under the existing VaultOps study hold. Static compilation,
Alembic-head, and whitespace checks pass; tests were not run. This closes a
repository-owned authorization race only; migration/restore lifecycle review,
hosted authority, external-copy deletion, and independent partner outcomes
remain open.

**M3 VaultOps restore-retention increment (ADR-061):** the backup-restore
quarantine now deletes studies with expired retention or no active exact
evaluation/retention grants. It separately tombstones routing and finance
receipts whose own bound grant expired or was withdrawn, even if another active
grant keeps the study valid. Malformed lineage and retention deadlines enter the minimized
review inventory and propagate `review_required` to the restore result. Python
compilation, Alembic-head, and whitespace checks pass; tests were not run for
this increment. This is a local restore guard only; it does not prove hosted
PostgreSQL, external-copy deletion, or partner authority.

**M3 VaultOps grant-withdrawal fanout:** withdrawing or expiring an evaluation
or retention grant now tombstones routing and finance receipts that bind that
exact grant, even when a replacement grant keeps the study active. Study report
reads recheck the receipt's exact grant IDs and omit receipts whose grants
expired or were withdrawn. Malformed receipt bindings are purged conservatively
and surface as `202` with a minimized review count and digest of opaque
candidate keys. Python compilation, OpenAPI response-header parity, Alembic-head,
and whitespace checks pass; tests were not run for this increment.

**M3 tenant-response privacy increment:** trajectory revocation, RL job
interruption, the RL/VaultOps write kill switches, tenant session endpoints,
and the tenant SLO/alert snapshot now receive `Cache-Control: no-store` on all
runtime responses, including handled errors. Successful responses declare the
header in the OpenAPI contract. Static Python compilation, YAML parsing, and
`git diff --check` pass; tests were not run. This is response privacy for
existing operations, not a route-gate release or hosted readiness evidence.

TITO responses now receive the same runtime no-store enforcement for all route
statuses; the router documents the header for successful responses and common
errors. This closes response-cache behavior only and does not release hosted
TITO.

**M3 CiteDesk registry-binding increment:** persisted evidence writes now fail
closed unless the exact tenant source-family ID is registered and not
withdrawn. Reads recheck registration and withdrawal before returning
ciphertext. PostgreSQL restore quarantine tombstones evidence bound to an
unregistered family before runtime access, and reports the affected IDs only
as digests. Static Python compilation and `git diff --check` pass; tests were
not run. Persisted CiteDesk hosted routes remain held; external source authority,
account retention approval, and copy deletion remain open.

**M3 ForgeProof lineage increment:** linked ForgeProof runs now require an
registered, active source family before sandbox execution and recheck family
registration plus exact, unexpired purpose grants before persistence. Bundle
reads omit unregistered or withdrawn families. Retention review surfaces
malformed and unresolved family bindings, and restore quarantine reconciles
linked bundles against both family registry and exact grant state, tombstoning
withdrawn links while blocking release for unresolved lineage. The M4 runbook
and retention inventory document these operator review fields. Static Python
compilation and `git diff --check` pass; tests were not run. Hosted execution
and restore evidence remain unverified; external authority, provider deletion,
and the M5 partner study remain open.

**M3 TITO exact-grant persistence increment (ADR-075):** durable TITO capture and provider
completion now check the three exact, unexpired purpose grants before creating
their durable completion intent and recheck them before persistence, locking
their rows at both points; grant withdrawal uses the same lock. A late
completion whose grants are inactive cannot persist the turn, clears its local
provider response, and marks the request identity as non-replayable. The
completion intent now stores the exact grant set, preventing retries from
reusing a prior result under a different grant set. Grant withdrawal reports
pending completion counts and hashed candidate keys for in-flight reconciliation;
it returns `202` until pending cleanup clears on a repeated withdrawal check.
Withdrawal and retention scrubs also clear grant bindings from expired request
records while preserving no-replay identities. Settled contract-invalid
provider responses are cleared and tombstoned; transport failures remain
pending for explicit ambiguity reconciliation. Ambiguous calls remain attached
to the pending intent and visible on each retry. A named operator can abandon
the call; a distinct reviewer records an evidence digest and disposition before
the next withdrawal retry clears local pending state. The resulting record
explicitly leaves `external_deletion_verified` false: it is an auditable local
review, not evidence of provider-side deletion. Withdrawal retry now scrubs
settled successful provider responses, leaves dispatching calls pending, and
returns a separate review count for ambiguous or abandoned provider outcomes.
Settled contract-invalid results are tombstoned and scrubbed, while transport
errors remain pending. The TITO router now advertises `no-store` for successful
and common error responses, with runtime middleware covering all route
responses. An owner-only mode-0600 export now maps pending run/turn/request IDs
to local provider-call states without exposing them in the API response.
Static Python compilation and `git diff --check` pass; tests were not run.

**M3 purpose-withdrawal fanout recovery (ADR-084):** persisted grant withdrawal
now attempts each applicable local cleanup component independently, so a failure
in one product store does not prevent cleanup in the remaining stores. HTTP 202
names failed or review-required components through
`X-Cleanup-Needs-Review-Components`; per-product lineage counts and digests stay
available. Repeating the idempotent withdrawal retries the fanout. This improves
local recovery and observability, not scheduled retries or provider/offsite
deletion evidence.

**M3 Fast-Loop route privacy:** all `/v1/flywheel/fast-loop` responses now
receive `Cache-Control: no-store`, including handled errors, alongside the
existing hosted purpose hold. The OpenAPI contract declares the header for
success, proposal errors, tenant authentication/scope errors, validation
errors, and hosted-hold responses. Static contract inspection confirms every
documented Fast-Loop response declares the header. This closes a local caching
gap; hosted Fast-Loop records remain disabled because its fixed synthetic
benchmark provides no customer-source lineage to authorize.

**M3 tenant-data cache contract alignment:** the runtime and generated OpenAPI
now share one no-store classifier for the source-family, consent, provider
deletion, trajectory/split, run/RL, VaultOps, TITO, and four-product data routes.
The checked-in contract declares the reusable no-store header on all 405
responses across those routes, including validation, authorization, and hosted
hold outcomes. Static compilation, YAML parsing, header coverage, and
`git diff --check` pass; tests were not run. This documents cache behavior only
and does not change hosted purpose gates or evidence eligibility.

**M5 cohort-report accounting:** VaultOps study statistics now expose the exact
paired scoring denominator, unscored enrolled cases, score coverage, untimed
review exceptions, and exception-time coverage. Finance coverage names the
service count `enrolled_cases`; the legacy `eligible_cases` field remains as a
deprecated alias with an explicit warning that it is not the upstream source
denominator. The report template now requires the source-system eligible and
consecutive-sampling counts separately. This improves accounting clarity but
does not establish source completeness or reviewer-time evidence. Static Python
compilation, OpenAPI YAML parsing, and `git diff --check` pass; tests were not
run.

**M3 product-artifact SQLite lifecycle parity:** standalone SQLite initialization
now installs migrated delete guards for Closed-Loop cycles and Fast-Loop patches,
plus immutable product-artifact tombstone guards. Direct deletion requires an
elapsed, well-formed retention deadline and an existing tombstone; the artifact
ID reuse guards remain active. The Fast-Loop optimizer uses only the frozen
repository benchmark, so no customer source grant is inferred from it and hosted
routes remain held.

**M3 restore retention reconciliation:** PostgreSQL backup verification now
applies the approved per-tenant product-artifact retention map to restored
Closed-Loop and Fast-Loop rows before releasing scratch access. Expired rows are
deleted to tombstones, tombstone counts must match deletions, and newly
quarantined IDs are excluded from source/restore fingerprint parity. Missing
tenant policy is reported for owner action; malformed policy, invalid lineage,
or an incomplete purge keeps verification closed. Static compilation and
`git diff --check` pass; tests were not run.

**M3 Closed-Loop recovery link:** each persisted authorization intent now stores
the exact VaultOps idempotency key before the provider call. The key links an
ambiguous cycle to its durable VaultOps ledger intent after a process restart;
it does not establish provider outcome or permit replay. SQLite initialization,
the shared SQLAlchemy schema, and migration `e271c4a8b913` include the column.
Static compilation, Alembic head resolution, and `git diff --check` pass; tests
were not run. A named-operator, tenant-scoped no-store inventory now joins each
review-required execution intent to its VaultOps ledger row without returning
the opaque idempotency key; provider outcomes remain `unverified`, and replay
is always denied. Append-only outcome attestations now retain only an outcome
code, evidence digest, bounded reason code, and named actor. A distinct
operator must accept or reject the attestation; either decision leaves the
execution intent `review_required`, preserves the no-replay guard, and reports
external outcome as unverified. Outcome events now have immutable digest
tombstones, exact grant/family revocation cleanup, and per-tenant approved
retention through the owner purge command; family and grant withdrawal
fan-out immediately purges bound events. Restore quarantine also purges
revoked/expired evidence and holds access on unverifiable lineage. The
PostgreSQL runtime schema guard tracks the current Alembic head. Account-owner
retention horizons remain unconfigured, and provider readback remains
unattested. Hosted product routes remain held.

**M3 Closed-Loop withdrawal reconciliation:** source-family or exact-purpose
grant withdrawal now transitions affected `dispatching` intents to durable
`review_required`, and marks completed execution intents `grant_revoked` as
their cycle artifacts are purged. The withdrawal responses include minimized
counts and digests for ambiguous provider outcomes; grant withdrawal returns
`202` when those outcomes need review. Source-family cleanup stays
`review_required` until an operator reconciles the intent. This blocks replay
after withdrawal without discarding evidence needed to resolve whether a
provider action completed. Python compilation and whitespace checks pass;
tests were not run.

**M3 Closed-Loop grant-expiry retention:** the existing product-artifact sweep
now validates each cycle's exact source-family member snapshots and grant
bindings, then immediately purges cycles whose bound evaluation or retention
grant is withdrawn or expired. It writes immutable artifact tombstones and
marks the completed execution intent `grant_revoked`, even when the normal
artifact retention deadline has not arrived. Malformed or unverifiable lineage
stays in the minimized review inventory. This reuses the owner-configured
retention sweep; it does not change any tenant's retention period or hosted
gate. Python compilation and import smoke checks plus `git diff --check` pass;
tests were not run.

**M3 Closed-Loop response privacy:** the shared API middleware now applies
`Cache-Control: no-store` to Closed-Loop success responses and handled errors,
including the hosted `503` hold. The OpenAPI route declarations and checked-in
contract expose the header for `200`, `401`, `403`, `422`, and `503`, and the
request contract now includes the exact source-binding input used by the grant
gate. This closes a caching/contract visibility gap; it does not release the
hosted routes. YAML parsing, Python compilation, and `git diff --check` pass;
tests were not run.
Provider operations already in flight still need settlement and local-cache
reconciliation, so this change does not claim hosted revocation readiness or
provider-side deletion.

**M3 source-family withdrawal recovery increment:** the withdrawal route now
continues independent product cleanup after a component failure and returns
`withdrawal_cleanup_status` with a minimized failed-component list. Retrying the
same request reruns idempotent cleanup; the runbook requires linked reads to
remain unavailable until the withdrawal is complete and lineage review is
clear. Static Python compilation and `git diff --check` pass; tests were not
run. This improves repository-owned recovery visibility, not hosted authority,
external-copy deletion, or partner-study evidence.

**M5 outcome and economics handoff (ADRs-076/077):** VaultOps now has a
separate named finance-adjudicator route and immutable receipt family. The
store participates in exact-purpose grants, retention and withdrawal tombstones,
restore quarantine, and tenant offboarding; hosted study routes remain held.
`scripts.verify_vaultops_economics_handoff` checks the API export digest,
complete case/receipt coverage, and a one-to-one match between each protected
ledger row, finance receipt digest, and outcome before calculating economics.
This proves local consistency only. Source authority, export authenticity,
adjudicator independence, consecutive sampling, and operator cost evidence
remain external or owner-attested gates. Python compilation, CLI help, and
`git diff --check` pass; tests were not run for this increment.

**M3 VaultOps study response privacy (ADR-078):** the shared middleware now
applies `Cache-Control: no-store` to all study routes, including handled errors
and finance-adjudication operations. The generated API and checked-in OpenAPI
contract declare the header across success, validation, authorization,
retention, conflict, and hosted-hold responses. Static compilation, response
header parity, and whitespace checks pass; tests were not run. This closes a
local response-caching gap only; hosted study handling remains held.

**M5 finance adjudication operations:** the VaultOps pilot runbook now records
the distinct adjudicator setup and sequence: seal before independent review,
fetch the enrolled snapshot without workflow predictions, submit one
digest-bound outcome for every case, export after maturity, then reconcile
receipts with the protected economics ledger. These are implementation
instructions only; no account, partner, or outcome evidence has been supplied.

**M3 Closed-Loop authorization gate (ADR-079):** repository implementation now
binds the exact support and billing snapshots to registered VaultOps family
members (ADR-109 extends the family with one cohort record and two source
members), requires evaluation and retention grants for both, commits a
deterministic intent before provider dispatch, and rechecks authority before
cycle persistence and reads. Grant/family withdrawal, expiry retention, and
PostgreSQL restore quarantine purge or quarantine affected cycles and intents
with digest-only tombstones and review state. Hosted routes remain held pending
external owner authority, operational restore/recovery evidence, and the M5
partner study; this implementation does not release them.

**M3 Closed-Loop exact-purpose increment (commit `5b76421`):** requests tied to
a registered source family now require two exact source snapshots and active
evaluation plus retention grants for each snapshot. A deterministic request
digest and tenant-scoped execution intent are committed before the VaultOps
provider action; retries cannot silently replay an ambiguous dispatch. Cycle
reads recheck grant status, and grant withdrawal purges matching cycles to
immutable ID-reuse tombstones while quarantining matching in-flight intents for
review. Authenticated hosted run/read routes return `503` until the full
lifecycle gate is cleared. Python compilation, migration-head resolution, and
`git diff --check` pass; tests were not run. At that increment, restore,
withdrawal, and grant-expiry reconciliation remained open; subsequent M3
increments below record the repository-side work. The hosted route remains
held, and no partner evidence is implied.

**M3 Closed-Loop restore quarantine:** PostgreSQL backup verification now checks
each persisted cycle against the exact two VaultOps source-family members and
the four evaluation/retention grant bindings. Cycles with known withdrawn or
expired grants are purged to artifact tombstones; malformed lineage blocks
restore release for owner review. Restored `dispatching` intents are changed to
`grant_revoked` when their bound authority is inactive, or `review_required`
when provider outcome remains ambiguous. An unresolved dispatch keeps runtime
access closed until reconciled. The quarantine validator's previously
unreachable grant/read block was also brought into the function's live scope.
Static Python compilation and `git diff --check` pass; tests were not run.

**M3 hosted VaultOps study family gate (ADR-085):** staging and production
enrollment now requires `cohort_ref` to resolve to a registered source family
before the study is persisted, and rejects withdrawn families. Synthetic local
enrollment remains available. This prevents hosted studies from entering a
receipt lifecycle with a missing family record; it does not verify completeness,
consecutive sampling, or external authority.

**M5 source denominator accounting (ADR-086):** a separately configured partner
source-coverage owner can now record the source query/evidence-manifest digests,
time window and cutoff, consecutive method, eligible case count, and omission
reason counts before sealing. The API enforces that omission totals reconcile
eligible minus enrolled cases, and seals only after the owner attestation exists
with a distinct coordinator. Results and exports preserve that minimized
attestation. Stored records are accepted only when the submission digest
recomputes from the submitted fields and the attestation digest recomputes from
the complete record. This is repository-side accounting, not independently
verified source completeness or partner authority; hosted study routes remain
held.

**M5 full-denominator economics handoff (ADR-087):** the economics verifier now
validates both source-coverage digests and count arithmetic, requires one cost
ledger row per source-eligible case, and separately joins finance receipts and
outcomes for every enrolled case. Attested omissions must remain `not_verified`
and contribute costs without implying finance adjudication. The study and ledger
limits now align at 128 source-eligible cases. Omitted row identities, external
authority, adjudicator independence, and submitted costs remain unverified; the
hosted gate stays closed.

**M3 VaultOps recovery telemetry retention (ADR-088):** the owner-run purge now
supports an explicit tenant horizon for recovery-attempt metadata, selecting
only old records attached to terminal intents with expired leases and
consistent outcomes. Pending, orphaned, or malformed records remain for review. Refund
intent payloads, idempotency state, and charge-cap counters are preserved;
their retention still needs accounting/legal and provider-readback policy.
Hosted write qualification and external-copy deletion remain unverified.

**M3 ForgeProof withdrawal serialization (commit `82107c8`):** the final
exact-grant recheck now locks each PostgreSQL grant row through proof-bundle
persistence, sharing the update lock used by grant withdrawal. This removes the
window where withdrawal cleanup could finish before a late bundle insert. ADR-049
records the ordering. Python compilation and `git diff --check` passed; tests
were not run. The hosted ForgeProof route remains held, and external authority,
provider qualification, backup/export deletion, and partner evidence remain open.

**M3 ForgeProof source-family membership (working increment):** direct linked
verification now requires the exact source reference and digest to match a
registered `forgeproof` family member before sandbox execution and at
persistence. Family-only linked requests are rejected, closing a path that
could attach a grant for one source to an unrelated registered family. Static
compilation and whitespace checks pass; tests were not run. The hosted ForgeProof
route remains held, and external authority and deletion evidence remain open.

**M3 ForgeProof family-member reconciliation (working increment):** the owner
retention report now checks the exact `forgeproof` family member against each
bundle's source reference and digest. PostgreSQL restore quarantine applies the
same check and places mismatches in owner review, blocking restore release.
Synthetic fixtures now supply explicit member registrations for linked records.
Static Python compilation and `git diff --check` pass; tests were not run.
External authority, scheduled purge, offsite deletion, hosted qualification, and
the M5 study remain open.

**M3 ForgeProof read-path lineage (working increment):** bundle listing now
filters out linked records whose exact source reference/digest is not a
registered `forgeproof` family member. The four-product evidence verifier
reports the same mismatch before counting bundle integrity. Static compilation
and `git diff --check` pass; tests were not run. Hosted ForgeProof remains held;
provider qualification, external deletion, and partner evidence remain open.

**M3 CiteDesk preparation bounds (working increment):** grounding preparation
and execution now cap the canonical claim snapshot at 2 MB before digesting;
the same check runs on both sides of grant creation. This bounds oversized
claim payload work on the narrowly released, authenticated preparation path.
Static compilation and `git diff --check` pass; tests were not run. Hosted data
authority and partner evidence remain unverified.

**M3 case-exposure retention (working increment):** tenant-local VaultOps
no-resample reservations now record an adoption/creation timestamp. The owner
purge accepts an explicit per-tenant horizon and compare-deletes only expired
reservations, allowing reuse only after that approved period; unconfigured
policy and malformed timestamps remain unresolved. A migration timestamps
legacy reservations at adoption time, and the retention inventory, M4 runbook,
and external-dependency plan now include this store. Static compilation and
offline migration SQL generation, CLI help, Python compilation, and
`git diff --check` pass; repository tests were not run.

**M4 tenant offboarding append-only registry fix (working increment):**
PostgreSQL tenant offboarding now includes the source-family registration,
member, and withdrawal append-only triggers in its narrowly scoped, owner-
confirmed disable/delete/re-enable transaction. This removes a failure when a
tenant with registered source families is erased. The trigger cross-check also
found the purpose-bound `run_journal` deletion guard, which requires individual
artifact tombstones and inactive authority; offboarding now disables it only
inside the same whole-tenant transaction. This does not permit partial run
purges. The M4 runbook and data retention inventory describe the erasure
boundary. Python compilation and whitespace checks passed; tests were not run.

**M3 CiteDesk route-matrix reconciliation (working increment):** reviewed the
registered CiteDesk operations against ADR-069 and the hosted gate coverage.
Query, policy resolution, and grounding are classified as exact-grant routes;
their digest-preparation pairs are the only preparation exceptions, and
persisted evidence remains held. Updated the execution roadmap to reflect
ADRs-070/071 rather than its stale query-only summary. Static checks and tests
were not run for this documentation-only reconciliation.

**M4 offboarding guard inventory (working increment):** the PostgreSQL
offboarding command now inventories installed `BEFORE DELETE` triggers on
tenant tables before apply and aborts if any are absent from its explicit
owner-erasure guard list or not enabled in normal origin mode. This converts
the recent missing-trigger finding into a fail-closed check for future schema
additions without changing a pre-existing disabled-trigger state. Python
compilation and whitespace checks passed; database execution tests were not
run.

**M3 CiteDesk retention CLI (working increment):** the combined owner retention
command now supports dry-run/apply cleanup of expired CiteDesk evidence and
evidence with inactive exact grants. Reports contain counts and candidate/deleted
ID digests rather than artifact identifiers; absence of the artifact key is an
explicit unconfigured/review state. The API purge path keeps its existing
apply-by-request behavior. Python compilation and whitespace checks passed;
tests were not run.

**M3 CiteDesk restore quarantine (working increment):** restored evidence is
now scrubbed to its existing tombstone form when its retention deadline has
expired or either stored exact purpose grant is missing, mismatched, withdrawn,
or expired. Malformed retention or grant deadlines enter the minimized review
inventory and block access release. The quarantine report includes counts by
purge reason without exposing evidence IDs. Python compilation and whitespace
checks passed; restore database execution was not run.

**M3 restore report consistency follow-up:** after expanding CiteDesk restore
candidate bindings for exact compare-and-scrub, corrected the legacy-unbound
candidate summary to read the explicit purge-reason field rather than the tuple's
last field. This keeps the legacy count/digest aligned with the aggregate
candidate report. Python compilation and whitespace checks passed; tests were
not run.

**M3 restore candidate exclusivity follow-up:** CiteDesk restore now ends
processing after classifying legacy-unbound evidence for purge or malformed
bindings for review. This prevents duplicate purge candidates and ensures
review-only rows cannot also be scrubbed under a weaker classification. Python
compilation and whitespace checks passed; tests were not run.

**M3 restore report exposure follow-up:** surfaced CiteDesk purge-reason counts
and legacy-unbound candidate counts/digests in the top-level restore report,
matching the M4 operator runbook's review instructions. Python compilation and
whitespace checks passed; restore execution was not run.

**M3 VaultOps release-evaluation retention (ADR-090):** the owner retention
sweep now accepts an explicit per-tenant horizon and dry-runs/applies cleanup of
expired terminal release evaluations. Active releases and pending operations
remain untouched and require review; purged evaluations retain compact
no-reuse tombstones, while history and invalidation references are redacted.
The OpenAPI contract documents the `410` retention-expiry behavior. This does
not expire the routing event chronology itself or change hosted route gates.
Python compilation, CLI help, and whitespace checks passed; tests and a live
database rehearsal were not run.

**M3 CiteDesk source-family binding (ADR-092):** custom hosted query, policy,
and grounding operations now require an active tenant-registered family whose
CiteDesk member matches the source reference and normalized document digest.
The registration digest is part of the exact operation-grant snapshot, and
execution rechecks current family status. Fixed synthetic corpus workflows
retain their fixture path. This is an owner attestation, not proof of external
source authority. Python compilation and `git diff --check` passed; tests and
hosted database exercises were not run.

**M4 CiteDesk source-family bootstrap:** added
`scripts.digest_citedesk_source` for a protected local source file outside the
repository. It emits only the normalized source digest and document count so an
owner can register the exact CiteDesk family member before creating an
operation grant. The M4 owner runbook now records the registration and
prepare/grant/execute sequence. Python compilation, CLI help, and whitespace
checks passed; tests and hosted database exercises were not run.

**M3 TITO source-family withdrawal (ADR-093):** family-linked completions,
turn captures, and upstream ingests now bind the registration digest into their
exact request and grant identities. Durable writes recheck the active family;
withdrawal tombstones turns and cached provider responses, blocks late response
caching, and reports unresolved provider calls for operator review. Hosted TITO
routes remain held. Python compilation and whitespace checks passed; tests and
provider/database exercises were not run.

**M3 TITO restore quarantine (ADR-094):** PostgreSQL restore verification now
accepts ADR-093 family-bound TITO lineage only when the stored registration
digest and exact source-reference/content-digest membership match the restored
family registry. It tombstones verified withdrawn-family turns, completion
requests, and provider responses; mixed or malformed bindings and unresolved
provider calls still block release for owner review. The report exposes a
withdrawn-family candidate count. Python compilation and whitespace checks
passed; tests and a live restore rehearsal were not run.

**M3 TITO withdrawal reconciliation (ADR-095):** the protected worklist now
exports ambiguous, dispatching, and abandoned-but-unreviewed provider calls even
when source-family withdrawal has already tombstoned the completion request.
Operators can select by purpose grant or source family; the worklist retains
only selector digests, opaque request IDs, and local provider state and continues
to mark external outcomes unverified. Python compilation, CLI help, and
whitespace checks passed; tests and live provider reconciliation were not run.

**M4 TITO restore evidence (ADR-096):** the protected PostgreSQL recovery
manifest now retains the TITO quarantine status, checked/candidate/purged counts,
withdrawn-family count, provider-response scrub count, lineage-review count, and
candidate/purged identifier digests. Raw TITO identifiers remain excluded, and
external deletion remains unverified. Python compilation and whitespace checks
passed; tests and a live restore rehearsal were not run.

**M4 recovery-custody manifest validation (ADR-097):** new owner custody
attestations require a v2 recovery manifest with consistent archive metadata,
forced-RLS evidence, and a review-free TITO quarantine summary. The attestation
binds the summary digest and reports only owner-attested custody; external
deletion remains unverified. Existing manifest fixtures were updated for the
v2 structure. Python compilation and whitespace checks passed; tests were not
run.

**M4 TITO provider-deletion evidence (ADR-098):** the append-only provider
deletion ledger now accepts a current source-family TITO worklist, verifies the
request digest is present with exact family lineage, and records minimized
target/worklist/evidence digests under the existing distinct-reviewer flow. The
v3 withdrawn-family worklist retains settled and locally reviewed calls for
later provider evidence intake.
Provider deletion remains `not_verified` until actual external evidence is
independently reviewed. Python compilation, migration graph inspection, CLI
help, and whitespace checks passed; tests and live provider evidence review
were not run.

**M3 VaultOps routing-history retention (ADR-091):** added a separate,
tenant-specific owner horizon for aged routing events. Apply deletes only
expired event rows and retains SHA-256 request-ID tombstones to prevent reuse;
active routing state is unchanged. Malformed event metadata blocks that
tenant's history purge for review. This makes old chronology unavailable and
still needs account-owner horizon approval plus a controlled database
rehearsal. Hosted routes remain gated; no external deletion evidence is implied.
Python compilation, CLI help, and whitespace checks passed; tests and a live
database rehearsal were not run.

**M3 purpose-use family lineage (ADR-099, working increment):** CiteDesk
query, policy, and grounding receipts carry the source-family identity after
exact member checks; persisted-evidence receipts carry the family ID bound into
the grant digest after active-registration checks. Attribution lasts for the
configured receipt-retention period. Family withdrawal reports a count and
digest of attributed receipts, plus a count of legacy CiteDesk receipts whose
family cannot be reconstructed. No source payload or receipt IDs are returned.
Existing receipts stay immutable; old familyless rows remain unattributed, and
expiration tombstones remain digest-only. Migration graph, static compilation,
and whitespace checks passed; tests were not run.

**M4 fresh offline schema generation (ADR-100):** Alembic can now emit a
reviewable fresh SQLite schema script without introspecting its mock
connection. The fresh baseline creates tenant-scoped Closed-Loop and
ForgeProof keys directly; legacy online migrations retain reflection to repair
existing databases. `alembic upgrade head --sql`, static compilation, migration
head inspection, and whitespace checks passed. This is not PostgreSQL RLS
evidence or an offline upgrade script for an existing database; tests were not
run.

**M4 PostgreSQL offline DDL rendering (ADR-101):** Alembic now accepts
`-x offline_dialect=postgresql` to render fresh PostgreSQL DDL without opening
a connection. The generated script contains the RLS statements for review;
live migration, restricted-role checks, and restore verification remain
separate evidence gates. Static checks and both offline dialect renderings
passed; tests were not run.

**M3 hosted route default (ADR-102):** staging and production now hold API
operations by default. Only the synthetic CiteDesk fixture, its three exact-
purpose operations and prepare pairs, explicit tenant/control routes, and the
single-record revoke/interrupt controls bypass the hold. A route added outside
the reviewed surface cannot inherit hosted access. Python compilation and
whitespace checks passed; tests were not run.

**M3 hosted route contract matrix (ADR-103):** added a JSON audit that compares
every live API operation with the checked-in contract and verifies held 503,
no-store, and exact-purpose/prepare response declarations for staging and
production. It found six stale run/job path aliases in the contract; removing
them restored parity at 95/95 operations. The M4 synthetic rehearsal now
captures audit exit status and output digests for both environments. Both
matrix audits, static compilation, and whitespace checks passed; the rehearsal
test suite was not run.

**M3 response-code contract coverage (ADR-108):** the route audit previously
reported 95/95 operation parity while missing 81 live response declarations
across 18 operations. Added those live response codes to the contract and
extended the audit to reject future undocumented live responses. Staging and
production matrix audits again report 95/95 operations with no findings. This
checks contract coverage only; hosted runtime behavior and external evidence
remain unverified.

**M3 route privacy-response coverage (ADR-110):** every response code on a
no-store route must declare `Cache-Control` in both live and checked-in OpenAPI;
the exact-purpose and preparation routes must also declare their 403 response.
The staging and production audits pass these stricter checks without changing
route classifications or releasing held operations.

**M4 migration rendering in rehearsal (ADR-104):** the protected synthetic
rehearsal now renders fresh SQLite and PostgreSQL Alembic DDL with a
credential-stripped environment and records only command/output digests. This
binds migration-chain rendering to the rehearsal's commit and schema head
without claiming DDL execution or live RLS evidence. Both offline renderers and
static compilation passed; the full rehearsal was not run.

**M4 Closed-Loop source-pair operator procedure:** updated the owner rehearsal
for ADR-109's six-member VaultOps family shape. It now specifies the cohort
member, exact support/billing source members, separate evaluation and retention
grants, verifier matching, and the external evidence still required. Hosted
Closed-Loop routes remain held; no partner or provider evidence is claimed.

**M3 family-use/withdrawal serialization (ADR-111):** family-bound purpose-use
receipts now lock the tenant family registration, verify the exact product
member digest separately from the operation snapshot digest, and repeat
unwithdrawn/unexpired grant, family, and member checks in the conditional
receipt insert. Single and bundled
use receipts now fail closed on concurrent grant/family withdrawal; bundled
evaluation/retention receipts insert all-or-nothing. Persisted CiteDesk
evidence now writes both purpose receipts through that atomic bundle and checks
the normalized document digest as the family member identity. This closes
application-store races on PostgreSQL and SQLite; hosted gates and external
evidence requirements do not change. Python compilation and `git diff --check`
passed; tests were not run.

**M3 proposal-denominator transparency:** trajectory cost reports now expose
the submitted proposal count and aggregate exclusion reasons as per-case counts,
while retaining zero verified resolutions and undefined cost per verified
resolution whenever server verification is unavailable. This makes missing
consent, stale lineage, and the unavailable verification context visible in
cohort accounting without promoting submitted claims into evidence. No hosted
release or external gate changes.

**M4 external gate handoff:** the synthetic rehearsal receipt now enumerates
the exact owner actions for hosted PostgreSQL deployment/recovery, deployed
route and stop evidence, source authority/coverage, alert/on-call, deletion
across external copies, conditional TITO and ForgeProof qualifications, and the
partner study. Every gate remains `not_run`; provider capabilities are marked
conditional on their workflow, and the synthetic receipt makes no readiness
claim. The receipt schema is v2 and gives each gate explicit owner and required
evidence fields so external handoffs do not depend on interpreting prose.

**TITO training boundary:** the current RL endpoint consumes journal source
records under separate exact training grants and does not read the standalone
TITO capture table. Direct TITO-capture training therefore remains an open
repository feature; if enabled, it needs a per-turn `(tenant, run, index,
payload digest)` binding, active training grant, checkpoint propagation,
whole-job/release invalidation on linked-turn withdrawal or expiry, and
review-only treatment for legacy unlinked captures. Run-ID equality alone is
insufficient.

**M3 cross-product identity aggregation:** the server verifier now emits one
explicit match only when all four product record digests/versions match and the
registered source-family membership resolves to those exact records. Integrity
receipt creation and revalidation use this same aggregate; independent outcomes,
external provenance, evaluation eligibility, and training eligibility remain
unverified/false.

**M4 external gate handoff procedure:** the owner runbook now explains that the
receipt v2 gates are an immutable action checklist, not a status ledger. Owners
record actual evidence and review in a separate protected operations packet;
the synthetic receipt continues to report `not_run` and
`hosted_field_readiness: not_assessed` until deployed evidence supports a
separate readiness decision.

**M5 partner-acquisition readiness:** added a private-use discovery tracker
template for the ten-introduction / three-qualified-business funnel, with
qualification gates and the required handoff to the intake and study templates.
It contains no candidate identities and does not represent outreach, partner
interest, or authorization; those remain account-owner actions.
