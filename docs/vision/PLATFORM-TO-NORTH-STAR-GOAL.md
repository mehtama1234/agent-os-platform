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
   stores, trajectory receipts/splits, exact-token and provider caches, audit exports, and
   derived artifacts. ADR-043 now preserves minimized VaultOps receipt digest,
   source family, version, and purge disposition through atomic retention/consent
   cleanup and exact verification. ADR-044 enforces permanent ID no-reuse against
   Closed-Loop and Fast-Loop artifact tombstones; ADR-045 records that Closed-Loop
   summary lineage is process-local and keeps independent shared exact-token rows out of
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
   for a workflow that needs exact-token capture; qualify sandbox isolation only for hostile-code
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
| M3 governed exact-token SFT boundary | ADR-116 now binds standalone captures to verified-only VaultOps masked SFT, durable exact-purpose use receipts, typed checkpoint lineage, request-time receipt deadlines, owner retention/withdrawal fanout, and restore quarantine. Owner retention preserves jobs when finance/reviewer maps are unavailable and reports review-required. The PostgreSQL offboarding allowlist includes the real VaultOps receipt tombstone guard. Hosted exact-token and RL remains fail-closed; this is repository-only evidence. | If hosted exact-token is needed, obtain owner-approved provider/model qualification, retention and deletion evidence, and a hosted restore/withdrawal rehearsal. These are separate from the M5 read-only VaultOps study gate. |
| M3 trajectory evidence index | Repo-only receipts exist; ADR-031 adds manifest-bound receipt expiry and hash-tombstone purge. ADR-032 adds tenant-approved ForgeProof deadlines and retention tombstones. ADR-049 binds linked ForgeProof proofs to exact evaluation/retention grants, rechecks authority, purges v2 bundles to withdrawal tombstones, and gates linked bundle reads on both grants. ADR-070 adds a no-store query-preparation endpoint and binds CiteDesk query grants to the exact question, normalized corpus, and hop limit; the route checks an active tenant-scoped evaluation grant on every request, with only the fixed synthetic demo question exempt. ADR-071 releases supplied-document policy-resolution and grounding under exact operation grants. ADR-072 binds persisted CiteDesk evidence grants to source-family identity, claims, temporal cutoff, and retention deadline; ADR-073 quarantines unbound v1 ciphertext before restore access and blocks on malformed v2 bindings. ADR-074 binds declared Closed-Loop cycles to source families and purges withdrawn-family cycles to tombstones; unbound legacy cycles remain owner-review candidates. ADR-105/106 require active family registrations and recomputed persisted trajectory/split digests; ADR-107 binds persisted CiteDesk evidence to the exact active family member and adds restore quarantine. ADR-109 extends the registry for a VaultOps cohort record plus exact support and billing source members. ADR-108/110 make the route matrix check live response-code coverage, all no-store responses, and 403 declarations for exact-purpose/preparation routes; ADR-112/113 add evidence preparation and tenant cleanup controls. The latest local route audit matches all 99 live/OpenAPI operations in staging and production with zero findings (67 held); this is not hosted deployment evidence. Persisted-evidence create/read routes remain held; ADR-112 releases evidence digest preparation, while ADR-113 releases tenant-authenticated local purge and retention cleanup; ADR-114 keeps those deletion paths available without the encryption key while reads and writes fail closed. Other CiteDesk route releases remain limited to exact query, policy, and grounding operations and their non-persistent preparation paths. Other operation families remain held until separately bound and verified. CiteDesk query-use auditing writes minimized per-grant receipts; the shared ledger reports malformed grant expiries as inactive `invalid` state (ADR-117), and Closed-Loop cycle reads fail closed on missing or malformed grant expiry. Retention, tombstone purge, restore quarantine, and tenant offboarding have repository controls. Account-owner-approved retention values and external-copy deletion evidence remain outstanding. ADR-051 applies request-time binding to supplied score and ablation data using canonical request digests. ADR-052 binds custom exact-token contextual train/holdout cases and the seed to exact active evaluation grants; only the fixed synthetic demo bypasses that grant. ADR-053 gates exact-token completions on exact inference, provider-processing, and retention grants before dispatch. ADR-054 purges bound local turn/provider payloads on withdrawal and owner-run expiry sweep. ADR-055 binds new `/turns` and `/ingest` writes to exact canonical request digests and the same three purposes; legacy unbound payloads remain review-only. ADR-056 checks those grants again before local run reads and excludes inactive or unbound runs. ADR-050 binds owner claims to verifier-resolved records across all four products and gates integrity receipts on exact identity match; ADR-057 makes concurrent identical owner retries idempotent; ADR-058 serializes receipt insertion with family withdrawal; ADR-059 purges CiteDesk encrypted evidence on family withdrawal and blocks later writes under that family ID; ADR-060 purges ForgeProof bundles to family-withdrawal tombstones and blocks new bundle writes; ADR-061 purges VaultOps studies and adjudication receipts and blocks re-enrollment/reissue under a withdrawn family; ADR-062 purges digest/version-matched ScottyStudio runs to immutable family-withdrawal tombstones and prevents run-ID reuse. ADR-063 purges derived integrity receipts to digest tombstones on family withdrawal. ADR-064 scrubs linked trajectory manifests and whole frozen splits to no-reuse tombstones and blocks writes under withdrawn families. Legacy, partial, and malformed payloads appear in a minimized owner `lineage_review` inventory and fail closed for governed/read access; inventory does not infer grants or source validity. Manifest-only helpers keep eligibility disabled and verified denominator at zero. External authority/provenance, hosted release of persisted CiteDesk evidence, deletion through backups/exports, grouped held-out evaluation, and calibrated reporting remain open; ADR-069/102/103/108/110/112/113/115 audit and enforce hosted route coverage in CI | Continue repository-owned restore/deletion reconciliation for held persistence and remaining route families; independently verify external provenance and deletion across backups/exports; keep grouped held-out evaluation and calibrated reporting closed until evidence exists |
| M4 read-only partner import | CSV normalization and Zendesk/Stripe GET-only adapters pass synthetic tests, full local checks, and GitHub Actions run #49. No provider account or customer data has been accessed. | Account-owner read-only scope verification, explicit query-use retention approval, and completeness/freshness/cohort rehearsal |
| M3 exact-purpose ledger and source-family integrity | ADR-184 audits live exact-purpose handler authorization; ADR-185/186 validate single and bundle use receipts; ADR-195/196 make malformed source-family registration and record-resolution inputs fail closed; ADR-197/198 validate withdrawal and grant intent at the ledger persistence boundary; ADR-200/201 bind new grant digests to the composite tenant/grant identity while retaining explicit legacy compatibility; ADR-202 hardens SQLite purpose-use expiry; ADR-203 makes both database triggers require a non-null parseable run-retention deadline when expiry is the cleanup basis. ADR-204 adds static CI checks for these SQLite/PostgreSQL deadline guard clauses; ADR-207 makes SQLite/PostgreSQL receipt inserts reject malformed identity/digest/time bounds, bind authorization to the grant active interval and operation-allowed purpose from a canonical registry shared by the application and restore verifier and pinned against the migration by static CI, which scans receipt writers, and reject future authorization times; family-bound inserts require an active operation-appropriate member: CiteDesk/VaultOps enrollment match the grant reference, supervised-run write receipts match it to one of four product families, and exact-token manifest receipts require a VaultOps member because their grant targets the manifest; PostgreSQL insert/withdrawal serialization is enforced. The application still enforces the exact member digest because receipts intentionally omit it. ADR-208 makes restore quarantine audit every surviving receipt for grant/time/withdrawal and family-source lineage; invalid rows remain review-required and block apply before purge, with an optional protected mode-0600 review file for tenant/use IDs and reason codes. ADR-209 binds Fast-Loop patches to the canonical digest of the fixed repository-owned synthetic benchmark; new requests reject unmodeled fields, and legacy/stale benchmark rows are marked review-required and cannot be pruned. Static route and retention audits pass; hosted migrations and external authority evidence remain outstanding. | Continue repository-owned retention/revocation reconciliation and exact-purpose coverage. Expand Fast-Loop to partner/customer cases only after an exact governed-source grant contract is defined; until then it is synthetic-benchmark-only and held in hosted environments. |
| M4 signed field-evidence workflow | ADR-190/191/192/193 add protected template, public-key trust-store builder, encrypted-key signatures, artifact-digest verification, canonical gate checks, and CI/M4 rehearsal contract audit. ADR-194 independently validates trust-store roles; ADR-199 requires distinct identities for each passing gate actor role. ADR-205 replaces the dirty-worktree blocker with a commit/tracked-diff/untracked-source snapshot digest that the runner rechecks before writing protected synthetic receipt v5; the verifier can optionally match it against the current checkout. ADR-206 adds create-only mode-0600 minimized verifier reports outside the repository. No owner keys or external evidence packet exists; this is tooling only. | Account owner verifies signer identities and trust-store distribution out of band; operators collect the required deployed, provider, alert, deletion, and restore artifacts; distinct field reviewer signs the complete packet |
| Data retention and revocation | Application-side purge/revocation, restore quarantine, current-worklist-bound provider evidence intake/review (ADR-038), owner custody attestation (ADR-039), study-scoped telemetry cleanup (ADR-048), and an explicit legacy-counter purge horizon pass synthetic CI through run #47529105724. These software records do not establish provider deletion, offsite custody controls, or external-copy deletion. | Hosted owner rehearsal and independent evidence for each provider, backup, log, and export copy; complete remaining store/route fanout and compare-and-delete checks |
| SLO alerting and incident operations | Tenant metrics and configurable thresholds now have a signed webhook outbox with retry and tenant RLS; named on-call and hosted exercises remain open | Delivery/retry tests, approved receiver, named on-call owner, tested alert/stop/escalation, restore and deletion exercises against the deployed revision |
| Exact-token inference qualification | Mock contract coverage exists; no live provider evidence | Account owner and operator provision a pinned provider/model; observe exact token IDs and word-choice probabilities, retries, no-resample behavior, latency, cost, and retention |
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
Persisted CiteDesk evidence create/read routes remain held. Tenant-authenticated
local deletion and retention-purge controls are available with no-store,
digest-only responses; they do not establish source authority,
customer-approved retention, or deletion from backups, logs, provider systems,
or exports. This matrix proves gate coverage and software enforcement only; it
does not qualify a hosted account or partner study.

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

**M5 acquisition groundwork:** added a public-source referral-channel research
note with Zendesk and Stripe implementation channels, Support Driven, a
qualification checklist, and a permission-preserving funnel. This is desk
research only: no outreach, candidate qualification, partner authority, or
customer consent is claimed. Next, continue repository-owned exact-purpose and
restore/deletion work while the account owner decides whether to contact a
channel.

**Additional lifecycle slice:** the owner purge now supports per-tenant exact-token turn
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

**Next repo-owned platform work:** the exact-token local verified-only SFT path now
spans admission, dispatch/checkpoint revalidation, owner retention, withdrawal,
and restore quarantine; hosted exact-token and RL remains held. The hosted route matrix
now covers every registered exception, including synthetic, exact-purpose,
preparation, control, and dynamic revocation/interrupt routes, and both hosted
profiles pass with zero findings. Recovery custody is v6 and binds exact-token capture,
training-job, product-retention, and purpose-bound-run review evidence. Continue
the cross-store retention/restore audit and verify each product fanout against
its owner and restore paths before any hosted gate changes. The restore verifier applies configured product-artifact
retention to restored Closed-Loop and Fast-Loop rows, deletes expired artifacts
to tombstones, and verifies those deletes before source/restore fingerprint
parity. Tenant-approved horizons remain owner inputs, and Fast-Loop continues
to use the synthetic benchmark with its hosted routes held. ADR-059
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

**M3 exact-token restore quarantine (ADR-083):** the owner-operated PostgreSQL restore
purge now revalidates exact-token turn bindings against the exact inference,
provider-processing, and retention grants. Expired or withdrawn turns are
scrubbed with no-resample identities retained, and linked successful provider
response payloads are cleared atomically. Unbound or inconsistent lineage,
pending completions, and orphan provider responses require owner review and keep
restored runtime access closed. This closes local restore reconciliation only;
provider, backup, log, and export deletion evidence remains open.

Recent request-time checks now cover CiteDesk supplied-document evaluation,
scoring/ablation payloads, exact-token contextual evaluation cases, and exact-token provider
completion dispatch. Exact-token completion, turn capture, and upstream ingestion now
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
Exact-token metrics and lineage inside its cycle record; its `TitoGateway` is
process-local. The separate shared exact-token SQL store has no explicit cycle link, so
retention no longer treats coincident cycle/run IDs as proof of derivation. A
synthetic test verifies cycle purge leaves independent exact-token rows intact. Durable
cross-store linkage, provider deletion, backups, and external copies remain open.

**Additional M3 retention recovery slice (ADR-046):** trajectory retention now
uses preserved manifest IDs to rediscover dependent splits after a prior run
committed a manifest tombstone but stopped before scrubbing the split. The
dry-run/apply test reproduces that partial state and verifies retry cleanup.
Cross-store atomicity and external-copy deletion remain open.

**Additional M3 exact-token retention slice (ADR-047):** expiring a durable exact-token turn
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

**Additional exact-token hosted hold:** the staging and production gate now covers the entire exact-token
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

Exact-token responses now receive the same runtime no-store enforcement for all route
statuses; the router documents the header for successful responses and common
errors. This closes response-cache behavior only and does not release hosted
exact-token capture.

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

**M3 exact-token exact-grant persistence increment (ADR-075):** durable exact-token capture and provider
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
errors remain pending. The exact-token router now advertises `no-store` for successful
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
deletion, trajectory/split, run/RL, VaultOps, exact-token capture, and four-product data routes.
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

**M3 Closed-Loop malformed grant expiry handling (2026-12-06):** cycle read
revalidation now treats a malformed or missing persisted expiry as unavailable
authorization instead of dereferencing a missing timestamp. This keeps corrupt
grant lineage fail-closed without converting a governed read into an internal
server error. Static compilation and `git diff --check` passed; tests were not
run.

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

**M3 exact-token source-family withdrawal (ADR-093):** family-linked completions,
turn captures, and upstream ingests now bind the registration digest into their
exact request and grant identities. Durable writes recheck the active family;
withdrawal tombstones turns and cached provider responses, blocks late response
caching, and reports unresolved provider calls for operator review. Hosted exact-token
routes remain held. Python compilation and whitespace checks passed; tests and
provider/database exercises were not run.

**M3 exact-token restore quarantine (ADR-094):** PostgreSQL restore verification now
accepts ADR-093 family-bound exact-token lineage only when the stored registration
digest and exact source-reference/content-digest membership match the restored
family registry. It tombstones verified withdrawn-family turns, completion
requests, and provider responses; mixed or malformed bindings and unresolved
provider calls still block release for owner review. The report exposes a
withdrawn-family candidate count. Python compilation and whitespace checks
passed; tests and a live restore rehearsal were not run.

**M3 exact-token withdrawal reconciliation (ADR-095):** the protected worklist now
exports ambiguous, dispatching, and abandoned-but-unreviewed provider calls even
when source-family withdrawal has already tombstoned the completion request.
Operators can select by purpose grant or source family; the worklist retains
only selector digests, opaque request IDs, and local provider state and continues
to mark external outcomes unverified. Python compilation, CLI help, and
whitespace checks passed; tests and live provider reconciliation were not run.

**M4 exact-token restore evidence (ADR-096):** the protected PostgreSQL recovery
manifest now retains the exact-token quarantine status, checked/candidate/purged counts,
withdrawn-family count, provider-response scrub count, lineage-review count, and
candidate/purged identifier digests. Raw exact-token identifiers remain excluded, and
external deletion remains unverified. Python compilation and whitespace checks
passed; tests and a live restore rehearsal were not run.

**M4 recovery-custody manifest validation (ADR-097):** new owner custody
attestations require a v2 recovery manifest with consistent archive metadata,
forced-RLS evidence, and a review-free exact-token quarantine summary. The attestation
binds the summary digest and reports only owner-attested custody; external
deletion remains unverified. Existing manifest fixtures were updated for the
v2 structure. Python compilation and whitespace checks passed; tests were not
run.

**M4 exact-token provider-deletion evidence (ADR-098):** the append-only provider
deletion ledger now accepts a current source-family exact-token worklist, verifies the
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

**M3 route-contract CI enforcement (ADR-115):** backend CI now runs the hosted
route audit independently for staging and production, so a contract finding
fails the pull-request workflow. These checks use the live application/OpenAPI
generated from the repository plus checked-in policy; they do not test a
deployed service or clear hosted evidence gates. The audit also requires the
CiteDesk delete and retention-purge controls to declare a no-store `401` response
for missing tenant credentials.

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
across external copies, conditional exact-token and ForgeProof qualifications, and the
partner study. Every gate remains `not_run`; provider capabilities are marked
conditional on their workflow, and the synthetic receipt makes no readiness
claim. The receipt schema is v2 and gives each gate explicit owner and required
evidence fields so external handoffs do not depend on interpreting prose.

**Exact-token training boundary (ADR-116):** the current RL endpoint consumes journal
source records under separate exact training grants and does not read the
standalone exact-token capture table. Direct exact-token-capture training therefore remains
an open repository feature. A strict canonical model and tenant-scoped store
now bind exact `(tenant, run, turn, payload digest)` references,
three capture-grant IDs, verifier-backed outcome reference, exact optional
family registration/member identity, and separate training/retention grants.
The persistence slice includes PostgreSQL RLS, SQLite parity, permanent
digest-bound identities, and atomic digest-only purge tombstones. A
runtime schema guard now requires the current Alembic head after the training
invalidation lineage migration, so a migrated deployment is not rejected for
being newer than the former manifest-only revision. CI now checks that this
guard matches the single Alembic head. A
point-in-time preparation validator resolves exact stored-turn digests, capture
grants, distinct training and retention grants, and the registered outcome
family member. A tenant-authenticated registration endpoint resolves current
VaultOps finance outcome receipts and exact active grants without accepting an
asserted label. Manifest insertion now repeats capture, grant, and family
checks under identity-row locks in the write transaction, preventing a
concurrent withdrawal from missing a late registration. Other product outcome
resolvers, atomic training-use receipts,
RL job ingestion, transaction-bound dispatch/checkpoint rechecks, and
downstream lineage remain open. Grant or family withdrawal purges manifests to
tombstones, and owner retention dry-run/apply purges expired manifests and
those with inactive grants. No exact-token-derived training checkpoints exist yet to
invalidate; hosted registration remains held. Journal-backed checkpoint
lineage now explicitly tags its source kind, with backward-compatible handling
for earlier journal-only records. Exact-token manifests still need distinct job
identity, reward/grouping rules, and complete revocation fanout before they can
be admitted; the current job revalidator rejects any non-journal source kind.
The immutable training-invalidation ledger now retains source kind, source
identity, optional retention-grant identity, and a digest of the full source
binding after a job payload is scrubbed; older rows migrate as `journal_run`.
Typed invalidation insertion and lookup now use the same canonical source key;
retries verify the stored binding digest and reject conflicting evidence.
Withdrawal or expiry of any source, outcome, or grant must invalidate the whole
derived job and release state; legacy unlinked captures remain review-only.
Run-ID equality alone is insufficient, and hosted exact-token and RL routes stay held.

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

**M3 CiteDesk evidence preparation (ADR-112):** the authenticated, no-store
`/evidence/prepare` endpoint now has the same hosted preparation-only status as
the other CiteDesk grant-preparation routes. It checks the active registered
source-family member and computes authorization and source digests without
storing an evidence record or use receipt. Persisted
evidence create/read routes remain held for external authority, retention, and
deletion qualification. The route contract now documents the family gate. The
staging and production route audits each match all 96 live/OpenAPI operations
with zero findings; runtime schema guard matches Alembic head `d4e8b1c6a920`.
No tests were run.

**M3 CiteDesk tenant cleanup controls (ADR-113):** staging/production now expose
tenant-authenticated, no-store single-record purge and expiry/inactive-grant
cleanup. They return tombstone status or minimized cleanup counts and expose no
evidence payload. Evidence create/read remain held; provider, backup, log, and
export deletion are still unverified. The staging/production hosted-route audit
matched all 95 live/OpenAPI operations with zero findings; no tests were run.

**M3 keyless CiteDesk cleanup (ADR-114):** the evidence store can initialize
for purge and tombstone operations without `CITEDESK_ARTIFACT_KEY`; encrypted
reads and writes return 503 until a valid key is configured. The owner retention
command reports `encryption_available` alongside local purge results, so
lost/missing encryption capability does not prevent local deletion. Backup and
external copies remain outside this control.
The route audit after this change again matched all 95 live/OpenAPI operations
in staging and production with zero findings. No tests were run.

**M3 exact query-demo scope and route-matrix integrity:** the no-grant CiteDesk
demo now matches only the checked-in default question and corpus, the default
hop limit, and no source-family binding; all other request scopes require the
exact evaluation grant. The hosted route audit also rejects stale or overlapping
explicit classifications. Staging and production still report 95/95 operations
and zero findings; compilation and `git diff --check` passed, with tests not run.

**M5 handoff status accuracy:** the economics handoff now labels coverage as
complete only against the operator-attested source-eligible denominator and
reports when it locally recomputes the built-in review-all baseline. It does not
authenticate the deployed export, source query, cohort selection, adjudicator,
or outcomes; those external evidence gates remain open.
The economics report and handoff now carry the machine-readable
`external_m5_acceptance: not_established` marker independently of local
denominator and receipt-join success. Their output formats are versioned as
v3 and v2 respectively so consumers can identify the stronger acceptance
signal.

**M3 exact-token source validation:** the training-source manifest now binds the
`tito-turn.v1` capture schema. Preparation rejects a stored row whose embedded
run/turn identity differs from its database key or whose tokens, sampling
log-probabilities, masks, or lineage fail the shared `TITOTurn` contract. This
strengthens point-in-time source validation. Family-bound manifests now bind a
case-level verifier receipt separately from its registered parent family
member, so per-case outcomes can resolve to a sealed cohort without inventing
one source-family member per receipt. A tenant-authenticated registration endpoint now resolves current VaultOps
finance outcome receipts and exact active grants without accepting an asserted
label. Other product outcome resolvers, atomic training-use receipts, RL job
ingestion, transaction-bound dispatch/checkpoint rechecks, and downstream
lineage remain open; standalone captures remain unavailable to governed
training, and hosted registration stays held.

**M3 route-matrix continuation (2026-12-06):** reran the repository-generated
hosted route audit for staging and production after adding exact-token source
registration. Both environments matched all 96 live operations to OpenAPI with
zero findings; the new route remains held in both hosted environments. This
verifies route metadata and contract coverage in the checked-out revision only,
not a deployed service, hosted identity, or external readiness. Python
compilation and `git diff --check` passed; tests were not run.

**M3 retention-report escalation (2026-12-06):** the owner retention command
now raises its overall status to `review_required` when either exact-token training
manifest expiry or inactive-grant cleanup reports malformed manifests that
need review. These per-scope reports already identified review cases, but the
top-level status omitted them, which could let an operator mistake the sweep
for complete. Manifest deletion remains distinct from per-turn capture deletion
and its separate capture-grant and retention checks. Static syntax and
whitespace checks passed; tests were not run.

**M3 exact-token restore-lineage quarantine (2026-12-06):** PostgreSQL restore now
revalidates each persisted training-source manifest against exact restored turn
payloads, capture/training/retention grants, source-family registration/member,
and its VaultOps finance receipt. Expired/inactive dependencies are purged to
digest-only tombstones; malformed or mismatched lineage blocks restore. The
protected recovery manifest and custody record are upgraded to v3 and require a
clean/purged training-manifest report with consistent counts and digests.
Python compilation and `git diff --check` passed; tests and live PostgreSQL
restore were not run. Other outcome verifier adapters, RL job/use-receipt
lineage, external deletion, and hosted training remain open.

**M3 exact-token durable-use admission primitive (2026-12-06):** added
`TitoTrainingSourceStore.admit_job`, which rechecks registered manifest,
capture-turn, exact-purpose grant, and source-family bindings under row locks;
requires an outcome verifier callback against the same transaction; writes
purpose-use receipt rows for the exact grants; and inserts the initial `training`
or `sampling` job document atomically. The job stores a stable binding digest,
per-source snapshot digests, and receipt IDs for later checkpoint lineage. The
RL route does not call the primitive yet, so no exact-token training can enter through
it. Syntax compilation/import and `git diff --check` passed; tests were not run.

**M3 exact-token request intent gate (2026-12-06):** `/v1/rl/jobs` now has an explicit
`tito_training_manifest_ids` request field with exact manifest-ID validation.
Until VaultOps outcome mapping and dispatch/checkpoint lineage are integrated,
the endpoint returns 503 before writing either a job or purpose-use receipt.
This prevents a client from sending exact-token intent that Pydantic would otherwise
silently ignore while the handler trained only its journal sources. The OpenAPI
contract and ADR-116 now state this held behavior. Hosted training remains
fail-closed; static compilation and contract whitespace checks pass, and tests
were not run.

**M3 VaultOps exact-token SFT contract (2026-12-06):** implemented a pure
outcome-to-example mapper and source-run episode builder. Only the independent
`verified` finance outcome maps to a positive masked-SFT sample; unresolved,
reversed, and not-verified outcomes are omitted rather than mislabeled as
negative examples. Captured turns must retain exact digest, row identity,
purpose-grant, family binding, order, and trainable action-mask checks; each
`run_id` is stitched as its own episode. This does not define a group-ranked reward or
cross-run sibling group. The RL endpoint still rejects manifest input until the
mapper is connected to transactional admission, active-source rechecks, and
typed checkpoint lineage. Syntax/import checks and OpenAPI parsing pass; tests
were not run.

**M3 exact-token local governed-SFT integration (2026-12-06):** `/v1/rl/jobs` now
accepts registered exact-token manifest IDs only for local verified-only masked SFT,
with no mixed journal sources, fresh rollouts, or group-ranked training interpretation. It
resolves the current independently adjudicated VaultOps finance receipt and
exact turn payloads, constructs source-run-local episodes, then creates the
initial job and exact purpose-use receipts in one transaction. Training checks
the active tenant control and revalidates source grants, outcome, family,
manifest turns, and receipt IDs before dispatch and again before checkpoint
publication. Checkpoint lineage carries the typed manifest, exact turn and
grant identities, finance receipt, family registration, and purpose-use
snapshot/receipt IDs. A caller-supplied exact-token request ID binds identical retries
to the existing job, and a concurrent duplicate admission does not start a
second trainer. Hosted exact-token and RL routes remain fail-closed. This is
repository-owned local software evidence only: it does not establish provider
qualification, account-owner approval, external deletion, or an M5 study.
The interrupt route now accepts admitted exact-token jobs and its journal revision
prevents stale training completion from overwriting the stop. Receipt identifier
and snapshot digests are format-checked before database lookup. Static
compilation and contract checks passed; tests and live database work were not
run. Purpose-grant withdrawal now scrubs affected jobs for exact-token training,
retention, and capture grants and revalidates all jobs to catch a now-missing
VaultOps outcome receipt; source-family withdrawal directly matches the exact-token
family binding. This is local application payload cleanup only; external
checkpoint deletion remains unverified.

**M4 exact-token-derived-job restore quarantine (2026-12-06):** PostgreSQL restore
purge now processes expired purpose-use receipts and exact-token source manifests
before checking dependent RL jobs. It marks jobs ineligible when the registered
manifest is stale/missing, the VaultOps outcome is no longer `verified`, any
exact use receipt is absent/expired/mismatched, a source family is withdrawn,
or checkpoint lineage differs from the job's typed source binding. Apply
scrubs the local job/checkpoint and dependent release artifacts before runtime
access can be restored; unresolved lineage keeps the restored database closed.
Python compilation and whitespace checks passed; tests and live PostgreSQL
restore were not run.

**M3 owner-retention fanout for exact-token-derived jobs (2026-12-06):** the owner
retention dry-run/apply now scans tenant-local training jobs and revalidates
Exact-token manifest identity, source-family binding, verified VaultOps outcome,
active purpose grants, and exact unexpired purpose-use receipts. When a source
is demonstrably stale or purged, apply records typed invalidations and scrubs
the local job/checkpoint and dependent release artifacts to tombstones. If the
owner finance/reviewer maps are missing, outcome validity is indeterminate, so
the command reports `review_required` and preserves the job rather than making
a destructive decision. Dependent releases are scrubbed before the job
tombstone is committed, and unmarked older revoked-job tombstones are retried
so a partial earlier purge cannot strand release state. The retention
inventory now names these boundaries.
Python compilation, OpenAPI parsing, and `git diff --check` passed; tests and a
live database purge were not run.

**M3 exact-token request-time use-receipt expiry (2026-12-06):** the shared training
job revalidator now checks each durable purpose-use receipt's own retention
deadline before dispatch and checkpoint publication. Missing, malformed,
naive-timezone, or expired receipt deadlines fail closed even when the source
manifest remains valid, since the configured receipt horizon can be shorter
than source retention. ADR-116 now records this control. Python compilation,
OpenAPI parsing, and `git diff --check` passed; tests were not run.

**M3 cross-path receipt-deadline consistency (2026-12-06):** audited exact-token
purpose-use receipt expiry handling across job revalidation, owner retention,
and PostgreSQL restore quarantine. Restore and retention already rejected
expired/malformed receipt deadlines; the request-time revalidator had only
checked receipt identity and digest. It now rejects expired or malformed
receipts before dispatch and checkpoint publication, bringing all three paths
into agreement. `alembic heads` confirms one migration head (`b17f8c2d4a90`);
Python compilation, OpenAPI parsing, and `git diff --check` passed. Tests were
not run.

**M3 receipt-purge dependency hold (2026-12-06, ADR-155):** the direct expired
purpose-use receipt purge and PostgreSQL restore quarantine now inspect
same-tenant retained journal jobs before deletion. A receipt referenced by a
Exact-token training source, or malformed exact-token lineage that prevents ruling out a
dependency, holds the candidate set for owner review. Reports include counts
and digests of affected job identities, not raw IDs. Resolve these holds through
the coordinated training-job/release retention sweep before retrying. Static
compilation and diff checks passed; no tests or live database purge were run.
The coordinated owner retention sweep now runs receipt purge after job/release
cleanup. PostgreSQL restore quarantine likewise validates source lineage and
scrubs ineligible jobs while receipts remain available, then purges receipts
before runtime release; unresolved dependencies keep the target closed. The
protected recovery manifest retains digest-only dependency, malformed-lineage,
changed-candidate, and tombstone-review summaries. Repository-wide reference
search found exact-token training manifests are the only durable consumer of purpose-
use receipt IDs; query authorization consumes receipts synchronously.

**M4 restore retry for interrupted exact-token release cleanup (2026-12-06):**
PostgreSQL restore quarantine now detects older revoked-job tombstones without a
dependent-release cleanup marker, reports their count in dry-run and recovery
manifests, scrubs any remaining release evaluations/stack references during
apply, then compare-and-swaps a completion marker onto the tombstone. Fresh
restore purges record the same marker after release cleanup. The M4 owner
rehearsal and ADR-116 now describe the check; restore remains quarantined until
apply completes. Python compilation and `git diff --check` passed; tests and a
live PostgreSQL restore were not run.

**M4 tenant-offboarding trigger inventory (2026-12-06):** the trigger audit
found the PostgreSQL `vaultops_adjudication_receipts_tombstone_before_delete`
guard was not classified, which would prevent the offline tenant-erasure
transaction from completing. The guard is now disabled only inside the
owner-confirmed transaction and restored before commit. I initially misread the
Exact-token tombstone migration: its delete guard is SQLite-only, so it was removed
from the PostgreSQL allowlist before any offboarding was run. The M4 runbook
now names the actual VaultOps guard. Python compilation and `git diff --check`
passed; tests and a live offboarding were not run.

**M4 exact-token training retention operator steps (2026-12-06):** the owner
rehearsal now directs operators to record governed exact-token manifest/inactive-grant
and derived-job counts/digests, reconcile `review_required` against the
protected finance-adjudicator and blind-reviewer maps, and rerun dry-run before
apply after restoring owner-approved mappings. It explicitly says not to invent
role maps and keeps external checkpoint deletion unverified. This makes the
new exact-token cleanup path actionable in the M4 field procedure without treating
missing verification as authority to purge. Documentation review and
`git diff --check` passed; tests were not run.

**M3/M4 gate-register refresh (2026-12-06):** added a current gate row for
repository-owned verified-only exact-token SFT, including its admission/use-receipt,
request-time expiry, owner retention/withdrawal, and restore controls. It keeps
hosted exact-token and RL closed and separates conditional provider qualification from the
read-only VaultOps M5 study. The “next repo-owned platform work” summary now
reflects that integrated local exact-token state and points to remaining route/store
fanout and restore reconciliation. Markdown review and `git diff --check`
passed; tests were not run.

**M3/M4 all-source revoked-job release cleanup (2026-12-06):** the shared
`scrub_revoked_training_job` revocation path now removes dependent release state
before committing a job tombstone and records when that cleanup succeeded. If
release cleanup fails, the active job remains discoverable for another pass;
family-withdrawal retries also revisit already-purged jobs. Owner retention and
PostgreSQL restore quarantine now reconcile older unmarked tombstones across
all revocation reasons, report separate retry counts, and compare-and-swap a
cleanup marker. A follow-up audit found routing-state validation, retry
exhaustion, and legacy-marker gaps: live cleanup now fails on malformed release
records, purge tombstones, or routing state and three exhausted revision
retries; restore quarantine rejects malformed release records, purge tombstones,
or routing state; the restored-lifecycle verifier now validates purge
tombstones before it counts a dependent evaluation as scrubbed. Owner retention
and restore retry legacy tombstones lacking
`release_cleanup_version: 1`, even when they have an older timestamp marker.
Live cleanup now scrubs routing state before tombstoning release evaluations,
keeping identifiers available for recovery after an interruption. The M4
runbook and ADR-116 record the fail-closed rule. Python compilation and
`git diff --check` passed; tests and live revoke/restore operations were not run.

**M3 training-job tombstone integrity (2026-12-06):** introduced one shared
digest-only tombstone validator for tenant/job identity, revoked status,
checkpoint erasure, source-binding digests, bounded retention metadata, and
external-deletion state. Revocation reads, owner retention, and restore
quarantine no longer accept a malformed truthy `payload_purged` flag as proof
that the job payload was erased. Malformed job records fail closed and remain
for owner review; concurrent purge retries only accept a version-1 tombstone
after the same tenant/key-bound validation succeeds. Static compilation and
contract checks passed; tests and live database operations were not run.

**M3/M4 PostgreSQL tombstone parity (2026-12-06):** added a forward migration
that makes `tito_training_source_tombstones` reject updates and deletes in
PostgreSQL and prevents training-source manifest deletion until a matching
digest-only tombstone exists in the same transaction. SQLite enforces the same
tombstone-before-delete rule. Added the PostgreSQL triggers to tenant
offboarding's explicit delete-guard allowlist so owner-approved full erasure
can still proceed transactionally and restore the triggers before commit.
ADR-116, the retention inventory, and M4 runbook now describe the invariant.
Static compilation, contract parsing, and the single Alembic head check passed;
the runtime schema guard now tracks `d4e8b1c6a920`. No tests or live database
operations were run.

**M4 restore guard verification (2026-12-06):** moved the PostgreSQL tenant
`BEFORE DELETE` guard inventory to a shared module used by both offboarding and
backup/restore verification. Restore verification now fails closed when any
inventoried guard is absent, disabled, or not a `BEFORE DELETE` trigger. The
protected recovery manifest now records the checked guard count and inventory
digest for both source and restored databases; recovery and custody artifact
formats advanced to v4 so older manifests cannot claim this evidence. ADR-029
and the M4 runbook describe the recovery check. Custody registration rejects old/malformed
manifests without the current inventory evidence. Static compilation and
`git diff --check` passed; no tests or live PostgreSQL restore were run.

**M3 withdrawal cleanup review signal (2026-12-06):** grant, family, and
trajectory training-job cleanup now treats malformed source manifests and
unattributable legacy grant lineage as unresolved instead of silently skipping
them. A stale source entry without a usable run identity also remains
review-required. Valid jobs continue through cleanup; callers surface a
review-required component, and trajectory revocation returns HTTP 202 with a
no-store response when cleanup needs owner review. The live and contract
OpenAPI specs declare that response. Static compilation, hosted route-matrix
audit, and `git diff --check` passed; tests were not run.

**M3 VaultOps withdrawal completion reporting (2026-12-06):** the grant
withdrawal handler now treats VaultOps study-grant lookup errors and
compare-and-delete races as unresolved cleanup, returning 202 and naming the
VaultOps component. A new `X-VaultOps-Study-Purge-Needs-Review` count separates
these cases from receipt-lineage review. Static compilation, hosted route-matrix
audit, and `git diff --check` passed; tests were not run.

**M3/M4 hosted route contract re-audit (2026-12-06):** reran the registered
route matrix against both staging and production policies after the route,
consent, and exact-token updates. All 96 live operations match the OpenAPI contract
and have a fail-closed or explicitly authorized classification; both reports
have zero findings. Production currently reports 67 held operations, with
exact-purpose, preparation-only, explicit control, revocation, interrupt, and
synthetic classifications kept separate. This is repository contract evidence
only; it does not establish a live deployment or release any held route.

**M3 purpose-grant ledger corruption handling (ADR-117, 2026-12-06):** grant
reads now classify missing, malformed, or timezone-naive expiry values as
`invalid`, while preserving `withdrawn` precedence. Invalid grants remain
inactive across consumers, avoiding unhandled exceptions during list/get or
exact-purpose checks. Governed training-source revalidation returns
`grant_invalid`, and CiteDesk cleanup identifies an invalid purpose grant in its
lineage reason. The M4 rehearsal now has an owner procedure to preserve invalid
grant identity, obtain fresh authority before reissue, and complete cleanup.
Exact-token retention reports dependent payloads for owner review instead of silently
omitting an invalid grant; `purge_vaultops_retention` propagates that component
to the per-tenant and aggregate `review_required` result. The M4 runbook and
retention inventory describe owner reconciliation. Restore-time training-job
quarantine now distinguishes invalid grant lineage from expiry, scrubs the
local payload, and preserves a `review_required` result with a minimized ID
digest. Runtime access remains closed. The OpenAPI status enum and ADR were
updated. Static compilation and `git diff --check` passed; tests were not run.

**M3/M4 post-corruption route and schema re-audit (2026-12-06):** after the
invalid-grant changes, the staging and production route audits each matched all
96 live operations to the contract with zero findings. The runtime schema guard
matches Alembic head `d4e8b1c6a920`. Production continues to hold 67 operations;
this is repository contract/schema evidence only, not evidence of a live
deployment, owner authority, or partner study. Tests were not run.

**M3 exact-token retention malformed-manifest review (2026-12-06):** the owner sweep
now flags a job whose persisted source manifest is malformed, including a
non-object entry, instead of silently treating it as non-exact-token and skipping
revalidation. It also compares the durable `tito_training_use` marker with the
source-kind entries, so changing or removing a single exact-token source-kind marker
cannot silently bypass cleanup review. Mismatches remain intact for owner
lineage review; valid jobs continue through independent cleanup. The M4
runbook records this disposition. Python compilation and `git diff --check`
passed; tests were not run.

**M4 exact-token restore-use marker parity (2026-12-06):** restore quarantine now
requires the exact-token source-kind entries, durable `tito_training_use` record, and
binding digest to agree. Missing or mismatched markers produce a minimized
review-candidate digest; local payloads are quarantined and the result remains
`review_required` with runtime access closed. The M4 runbook records the owner
reconciliation step. Static compilation and `git diff --check` passed; tests
and live restore operations were not run.

**M3 exact-token owner/restore binding parity follow-up (2026-12-06):** the owner
retention sweep now checks the admission-binding digest itself against the
durable use marker as well as matching marker contents to source-kind entries.
Owner retention and restore quarantine therefore surface a digest/marker
mismatch as review work instead of inferring an ordinary inactive grant.
Python compilation and `git diff --check` passed; tests were not run.

**M3 live withdrawal lineage validation (2026-12-06):** the immediate
grant/family/trajectory revocation sweep now treats unsupported source kinds,
missing run/source/grant identities, and malformed legacy source-ID lists as
unresolved owner-review work. It still continues across independently
well-formed jobs and preserves the existing `202` review signal. The M4 owner
runbook records these cases. Python compilation and `git diff --check` passed;
tests were not run.

**M3 RL job read lineage gate (2026-12-06):** published-job responses now fail
closed with the existing no-store `503` when the source manifest contains
malformed entries or the exact-token-use marker, admission digest, and source-kind
entries disagree. The check also runs before a checkpoint exists, so malformed
training jobs are not returned as ordinary in-progress records. The M4 runbook
records the owner-review behavior. Python compilation, route-contract audit,
and `git diff --check` passed; tests were not run.

**M4 shared exact-token marker validator (2026-12-06):** restore quarantine now uses
the same exact-token job-binding validator as RL reads and owner retention, including
the required marker field set and source-kind cross-check. This removes
validator drift between runtime release and restore quarantine. Python
compilation, staging/production route audits (96/96, zero findings), and
`git diff --check` passed; live restore and tests were not run.

**M4 restore manifest review classification (2026-12-06):** malformed source
manifests are now reported separately from exact-token marker mismatches in restore
quarantine, with distinct candidate counts and minimized identity digests.
Both categories scrub local job payloads but preserve `review_required` and
closed runtime access until owner reconciliation. The M4 runbook explains the
separate report fields. Python compilation and `git diff --check` passed; tests
and live restore operations were not run.

**M3 withdrawal exact-token marker parity (2026-12-06):** immediate grant/family/
trajectory revocation and inactive-source fanout now call the shared exact-token job
binding validator before classifying affected jobs. Mismatched marker lineage
remains owner-review work even when it no longer matches the withdrawn grant or
family fields; well-formed jobs continue through cleanup. The M4 runbook
records the signal. Python compilation and `git diff --check` passed; tests and
live withdrawal operations were not run.

**M3/M4 immutable exact-token admission registry (ADR-118, 2026-12-06):** admission
now atomically stores hash-only job/use/source digests and a source count in a
tenant-scoped append-only table alongside the purpose-use receipts and initial
job row. RL reads, withdrawal, owner retention, and restore quarantine compare
the mutable job payload to this durable identity; missing, orphaned, or changed
records fail closed into owner review. The delete guard is included in restore
verification and the explicit tenant-offboarding transaction. Existing jobs
without this record are not trusted by inferred backfill and remain for owner
review. Python compilation, offline Alembic SQL rendering, runtime schema-head
check, staging/production route audits (96/96, zero findings), and
`git diff --check` passed. Tests, live database migration, offboarding, and
restore were not run.

**M3 orphaned exact-token admission reconciliation (2026-12-06):** restore quarantine
and the owner retention sweep now compare every immutable job-binding row with
the tenant's job keys. An orphaned digest is counted as owner-review work and
kept intact; restore remains `review_required`, and retention includes the
identity in its review digest. Valid job tombstones remain accounted for by
their job key. Python compilation, schema-head check, and `git diff --check`
passed; tests and live restore/retention rehearsals were not run.

**M4 recovery custody binds job-lineage review (2026-12-06):** protected
recovery manifests now carry separate counts and minimized ID digests for
invalid grant lineage, exact-token admission mismatch, orphan admission records, and
malformed job source manifests. Custody creation rejects any nonzero review
count and binds the summary digest into the owner attestation. The recovery
manifest and custody formats advance to v5 so prior manifests are regenerated
before use. Python compilation and `git diff --check` passed; tests and live
restore/custody rehearsals were not run.

The v5 custody validator also checks quarantine status/count consistency: a
`clean` exact-token section must have zero candidates, while `purged` must represent
at least one fully purged candidate. Empty training-job review categories must
bind the canonical empty-ID digest. Python compilation, schema-head check, and
`git diff --check` passed; tests were not run.

The v5 custody gate also rejects nonzero product-artifact missing-policy or
invalid-deadline counts recorded by restore. Those artifacts remain for owner
reconciliation until retention is explicit and valid; per-category minimized
ID digests are copied into the manifest and custody receipt. The retention
purger also no longer requires a valid creation time before deleting an
artifact whose exact purpose grant is already inactive. Python compilation and
`git diff --check` passed; tests and live restore were not run.

V5 custody also requires exact-token candidate and purge identity digests to match when
the full candidate set was purged, and to equal the canonical empty-set digest
for zero counts. This ties recorded counts to the same resolved identities.
Python compilation, schema-head check, and `git diff --check` passed; tests were
not run.

The combined exact-token quarantine status is checked against both the turn and
training-source subreports, so source-manifest purges remain valid even when
the turn candidate set is empty. Python compilation and `git diff --check`
passed; tests were not run.

**M3 exact no-store contract audit (2026-12-06):** the hosted route matrix now
resolves OpenAPI Cache-Control references and requires a schema value fixed to
`no-store`; presence or an example alone no longer passes. Generated OpenAPI
uses the canonical shared header on every no-store response, and the contract
spec fixes the corresponding values. Staging and production audits each cover
96 live and contract operations with zero findings. This is source/contract
evidence, not deployed-header evidence; CI continues to run both audits.

The same route matrix now requires every tenant-authenticated hosted control
to document its `401` response in live OpenAPI and the contract; generated
responses carry the canonical no-store header. The contract gap was 15
operations and has been filled. Staging and production matrices remain at
96/96 with zero findings. This is source-level evidence only.

The route audit also requires declared no-store `401` responses for the two
dynamic tenant controls: trajectory revocation and RL job interruption. Their
middleware exceptions already use tenant-authenticated handlers; the live
OpenAPI and checked-in contract now state that behavior explicitly. Staging
and production remain 96/96 with zero findings.

The authenticated-route audit now covers every hosted gate exception, not just
the control allowlist and dynamic controls. Synthetic CiteDesk corpus access,
exact-purpose operations, and preparation endpoints all depend on tenant
authentication and now declare no-store `401` responses in generated and
checked-in OpenAPI. The route audit enforces this rule across all exception
classes. Staging and production each cover 96 live/contract operations with
zero findings; compilation and `git diff --check` passed. No runtime tests or
deployed authorization checks were run.

**M4 purpose-run recovery custody (ADR-119, 2026-12-06):** malformed generic
run JSON and invalid exact-purpose bindings now produce an owner-review count
and digest-only run identity report. Restore manifests carry both values, and
custody requires the count to be zero with the canonical empty-set digest
before attestation; its manifest and custody formats advance to v6. This
closes a gap where restore blocked unresolved run lineage but custody did not
validate that evidence. Python compilation, Alembic schema-head validation,
both hosted route audits (96/96, zero findings), and `git diff --check` pass.
No recovery, restore, or retention operation was executed.

**M3 CiteDesk retention report minimization (2026-12-06):** CiteDesk evidence
retention methods now return only counts and canonical digests of candidate
and purged identities; raw evidence IDs no longer leave the store layer. The
owner CLI no longer needs a post-hoc field removal. The unit assertion was
updated, but tests and live purge were not run.

**M3 owner retention review minimization (2026-12-06):** Closed-Loop product
artifact and ForgeProof retention reports no longer include per-record review
candidate objects. They retain candidate identity digests and bounded reason
counts, so operator output can show why reconciliation is needed without
printing cycle or bundle IDs, proof digests, or timestamps. The existing
ForgeProof retention assertion was updated. Python compilation and
`git diff --check` passed; tests and a live purge were not run.

**M3 source-family withdrawal coordinator audit (2026-12-06):** verified the
coordinator persists family withdrawal before cleanup, then retries the full
tenant-scoped fanout across CiteDesk, exact-token capture/training, generic purpose-
bound runs, ForgeProof, trajectory manifests/splits and integrity receipts,
training jobs/releases, VaultOps studies/receipts, ScottyStudio runs, and
Closed-Loop cycles/outcome evidence. Component failures and unresolved
lineage keep the response at `review_required`; the runbook directs operators
to retry the same idempotent withdrawal and retain its minimized counts/digests.
The retryable flag now matches the aggregate incomplete status, including
lineage-review paths. Purpose-use summary lookup failures are now contained so
they cannot prevent the remaining cleanup fanout; they are recorded as a
failed component and leave the aggregate status at `review_required`. This
verifies repository control flow only, not provider or backup deletion.

The withdrawal registry now returns its committed registration, member, and
withdrawal snapshot from the transaction that writes the immutable withdrawal,
avoiding a follow-up read that could fail after commit and prevent fanout from
starting. The concurrent-insert recovery path still verifies the committed
withdrawal before returning. Python compilation and `git diff --check` passed;
tests and live withdrawal were not run.

**M3 exact-token capture size limits (2026-12-06):** constrained standalone persisted
token sequences to 131,072 elements each, matching the provider completion
prompt bound, and limited upstream-ingest payloads to 10,500,000 bytes of
canonical compact UTF-8 JSON. The six exact-token capture/completion JSON endpoints
also have a 16 MiB ASGI streamed-body cap before model parsing, as does the
large RL job ingestion route which accepts bounded VaultOps snapshots and
source selections; all return a no-store 413 response. The standalone vLLM shim
enforces its 2 MiB body limit while receiving bytes and declares the same
no-store behavior. CiteDesk query, policy, verification, and persisted-evidence
routes that accept source snapshots share the API's pre-parse cap. The M4
runbook directs operators to verify these caps and separately record
reverse-proxy/platform edge body handling. Capture preparation and persistence share aligned
output/log-probability/mask validation and reject nonfinite or positive log
probabilities before issuing purpose digests. Token IDs, masks, turn indexes,
and policy versions require strict integer inputs, preventing coercion before
digesting. OpenAPI records the array limits, payload byte limit, nonnegative
token/index ranges, and binary loss-mask bounds. Static checks only; tests and
live provider ingestion were not run.

**M3 exact-purpose request contract guard (ADR-120, 2026-12-06):** added a CI
audit that compares generated live exact-token capture, upstream-ingest, and completion
request schemas against the checked-in OpenAPI components. It ignores generated
titles and normalizes equivalent nullable representations, while checking array
bounds, strict token ranges, aligned data constraints, and canonical payload
limit. Explicit field descriptions state that probability and optional mask
arrays must align with output tokens; model validation enforces the relation.
The first full comparison exposed and corrected a missing optional
`source_family_id` in the published completion request schema. This is
source-level API consistency evidence, not a hosted deployment or external
provider check.

**M3/M4 pre-parse body limits (ADR-121, 2026-12-06):** ASGI receive-counting
limits now cover all six exact-token capture/completion endpoints, `/v1/rl/jobs`, and
the standalone shim completion endpoint. Added a CI guard that checks route
coverage, configured byte limits, 413 declarations, and no-store headers in live
and checked-in contracts. The M4 runbook requires local chunked-body rehearsal
and independent documentation of self-hosted/managed-edge buffering limits;
no transport rehearsal or hosted platform qualification is claimed.

**M3 CiteDesk evidence digest parity (ADR-122, 2026-12-06):** preparation and
encrypted persistence now use one claim normalizer for object shape, claim
count, per-claim text bytes, citation count, and canonical aggregate bytes. This
closes the gap where preparation could issue a digest for claims rejected by
storage. Non-finite JSON values are rejected by canonical serialization, both
prepare/write claim constraints are documented, and CI compares both request
schemas with live OpenAPI.

**M3 VaultOps enrollment authorization lineage (ADR-123, 2026-12-06):** hosted
study enrollment now records an atomic exact-purpose use receipt for evaluation
and retention grants for each immutable export. Receipts bind the VaultOps
source family, operation, source export, and full study snapshot digest; grant
withdrawal races fail closed at the ledger boundary. Reads still recheck current
consent and invalidate/purge withdrawn studies. This is repository-owned
lineage evidence only. Partner authority and M4/M5 evidence remain outstanding.

**M3 VaultOps consent-filtered pagination (ADR-124, 2026-12-06):** study-list
continuation now advances from the last database row scanned before applying
consent visibility filters. A page containing only withdrawn or otherwise
unavailable studies no longer strands clients without a cursor. Visible results
still pass current consent and retention checks.

**M3 VaultOps study contract parity (ADR-125, 2026-12-06):** live enrollment
and result schemas now document the frozen deterministic baseline fields, and a
CI audit compares Protocol, StudyPlan, and StudyStats against checked-in
OpenAPI, including constraints, descriptions, and required fields. This is
contract consistency evidence; it does not establish partner authority or M5
study outcomes.

**M3/M5 VaultOps inconclusive-export integrity (ADR-126, 2026-12-06):** the
handoff verifier now validates the frozen baseline rule digest and recomputes
every enrolled case's decision/reference even when no cases qualify for the
three-track score. It also rejects routing values outside the API wire-model
domains before scoring. A zero or incomplete denominator remains inconclusive;
it cannot bypass integrity checks. This does not authenticate partner evidence.

**M5 handoff type-strictness (ADR-127, 2026-12-06):** finance outcome coverage
now requires the exact count fields and strict integer values, rejecting
boolean/float substitutions. Finance outcome labels must be strings in the
supported domain, and the export must contain an overall summary object. This
turns malformed JSON into a controlled validation failure; it adds no external
authentication.

**M3 VaultOps source-coverage snapshot lineage (ADR-128, 2026-12-06):** source
coverage submissions and attestations now include the study snapshot digest in
their signed digest. The API checks the binding on owner retries, sealing,
results, and export; the handoff verifier requires it to match the exported
snapshot. Schema CI covers both source-coverage models. Legacy unbound
attestations fail closed and need owner re-attestation. This prevents
cross-study replay but does not verify the partner query or source authority.

**M5 VaultOps role separation (ADR-129, 2026-12-06):** a source-coverage
attester can no longer submit routing judgments or finance outcomes for that
cohort. The API refuses a coverage attestation if its owner already reviewed
cases, and hosted finance adjudication rechecks the snapshot-bound attestation.
This separates configured identities in software; it does not prove distinct
people, organizational independence, or blinding.

**M5 VaultOps attester-history separation (ADR-130, 2026-12-06):** role checks
now include every recorded source-coverage attester after re-attestation. Prior
owners remain ineligible to seal, submit routing judgments, or adjudicate finance
outcomes; malformed attester history fails closed for owner review.

**M5 exported role-separation evidence (ADR-131, 2026-12-06):** sealed study
results now include all source-coverage attester identity strings in the
canonical export digest. The sealer is required to differ from routing reviewers;
the handoff verifier checks finance receipt adjudicators against coordinator,
sealer, all current/prior coverage owners, and routing reviewers, and verifies
receipt source-family and evidence digests. The report counts distinct
adjudicator IDs and states that ID separation does not prove different people,
organizations, or blinding.

**M5 bounded role identities (ADR-132, 2026-12-06):** enrollment, sealing,
routing-review, and finance-adjudicator IDs now use the same canonical,
non-empty 160-character limit in API schemas and the handoff verifier. CI
compares review-entry and finance-receipt schemas as part of the VaultOps
contract audit.

**M3 VaultOps receipt currentness (ADR-133, 2026-12-06):** routing and finance
receipt list reads and direct routing-receipt lookups now recheck sealed study revision, snapshot, case evidence,
retention, exact grant source sets, and exact VaultOps source-family member
registration in addition to receipt digests and withdrawal state. Finance receipt storage also enforces configured role separation
and the current source-coverage binding; finance outcome reads recheck their
digest fields and adjudicator separation against the full study role history.
Receipt lists omit explicitly revoked/expired grants but surface malformed or
missing grant lineage as a conflict instead of silently dropping the outcome.
Routing receipts now match the latest
stored judgment digest and reviewer identity, with separation from enrollment,
sealing, and current/prior coverage attesters. Stale or malformed receipts fail
with an owner-review conflict. External outcome evidence remains independently
unverified.

VaultOps receipt cleanup also verifies stored receipt digests before classifying
inactive-grant candidates. Digest-corrupt receipts with active grants are
reported for review without early erasure; corrupt receipts whose grants are
already inactive are tombstoned conservatively and remain in the review digest.
Receipt reads also require timezone-aware timestamps for stored routing
judgments and finance outcomes, avoiding response-model errors on malformed
legacy rows.

**M5 handoff assurance labels (ADR-134, 2026-12-06):** the local economics
handoff and sealed API exports now emit structured assurance states for source
authority, sampling, finance outcomes, costs/reviewer time, and independent
review, plus `external_m5_acceptance: not_established`. The handoff requires
these labels inside the export digest. Digest reconciliation cannot silently
become partner or evidence qualification.

**M3 VaultOps purge resilience (ADR-135, 2026-12-06):** authorized study,
retention, and grant cleanup now extract tombstone family/version metadata only
from well-formed receipt mappings with bounded UTF-8, NUL-free family IDs and
supported receipt versions. Corrupt receipt
JSON no longer aborts cleanup; digest-only tombstones preserve a stored digest
only when it matches the payload, otherwise derive one from payload data, with
empty lineage metadata.
Receipt reads convert malformed Unicode payloads to integrity conflicts, and
inactive-grant cleanup reports malformed rows
for owner review. Withdrawal accounting now counts every receipt actually
removed with a matching study, even when corrupt receipt metadata could not be
used for family matching.

**M3 VaultOps issuance invariants (ADR-136, 2026-12-06):** routing and finance
receipt writers now validate exact integer study revisions, digest fields, and
timezone-aware adjudication timestamps before persistence. Routing issuance
guards malformed study protocol/case structures and matches the read path's
latest-judgment and seal timestamp checks, preventing receipts that succeed on
write but fail on retrieval.

**M3 routing uncertainty contract (ADR-137, 2026-12-06):** the API now
documents precision/recall as observed operator-judgment agreement with
two-sided 95% Wilson intervals and metric-specific denominators. Bounds and
strict positive denominator types are enforced; the report explicitly excludes
probability calibration, paired significance, and independent finance claims.

**M4 rehearsal completeness (ADR-138, 2026-12-06):** a protected synthetic
rehearsal can no longer pass with an empty or incomplete stage list. The runner
requires the exact reviewed nine-stage sequence before writing a receipt;
the receipt now includes that expected sequence in its evidence digest.
External gates remain `not_run` and hosted readiness remains unassessed.

**M4 toolchain-bound rehearsal evidence (ADR-139, 2026-12-06):** protected
synthetic receipts now bind Python implementation/version, project and lockfile
digests, plus a digest of installed package names/versions. The runner checks
that fingerprint before and after all stages and fails closed on drift. This
improves reproducibility metadata but is not a software supply-chain
attestation or hosted readiness. Static compilation and whitespace checks
passed; tests and the full rehearsal were not run. The current worktree is
dirty, which the rehearsal intentionally rejects; a clean reviewed worktree is
required before producing the protected receipt.

**M3 exact-token retention coverage (ADR-140, 2026-12-06):** source preparation and
transactional manifest registration now require every capture-retention grant
to cover the exact manifest retention deadline, matching the existing
job-admission check. This prevents persisting a source manifest whose derived
retention claim outlives authorization for a captured turn. Hosted exact-token and RL
routes remain held. Static compilation and `git diff --check` passed; tests
were not run.

**M3 exact-token registration-time authorization (ADR-141, 2026-12-06):** the final
locked grant-expiry check now uses current UTC time captured inside the
registration transaction. Caller-supplied `created_at` remains record
metadata and cannot backdate the authorization decision. Hosted exact-token and RL routes
remain held; compilation and static contract checks passed, with no tests run.

**M3 typed training revocation (ADR-142, 2026-12-06):** revoked journal
trajectory IDs are now matched only against `journal_run` sources in training
jobs. Exact-token manifest IDs retain their separate matching path through exact
grants and source-family identity, preventing equal opaque IDs across
namespaces from invalidating unrelated jobs. Hosted training remains held.

**M3 checkpoint-lineage read integrity (ADR-143, 2026-12-06):** published-job
reads now validate the job document, embedded job ID, checkpoint, and lineage
container types before dereferencing them. Malformed job/checkpoint identity
returns a controlled owner-review response; malformed lineage cannot match and
enters the existing scrub path. Compilation and static route audits passed;
tests were not run.

**M3 dependency-first exact-token retention (ADR-144, 2026-12-06):** the owner sweep
now revalidates and tombstones dependent jobs and local release artifacts
before purging exact-token turns or manifests. It includes expired manifest and
configured turn-retention horizons in the pre-purge job pass. If lineage or
review cleanup needs owner attention, apply mode holds related source deletion
and reports the dependency. External-copy deletion remains unverified.

**M3 dependency-first live withdrawal (ADR-145, 2026-12-06):** purpose-grant
withdrawal now runs both dependent-job cleanup passes immediately after the
grant is withdrawn and before the remaining source-store cleanup. Source-family
withdrawal scrubs jobs before purpose-bound runs and family payloads. If the
trajectory-to-family inventory fails, dependency resolution is incomplete and
the exact-token purge is held too. Incomplete job cleanup keeps exact-token manifests and
captured turns available for retry while withdrawn authority remains unusable.
Static compilation and staging/production route audits passed; tests were not
run.


**M4 rehearsal import-path isolation (ADR-146, 2026-12-06):** rehearsal
subprocesses no longer inherit ambient `PYTHONPATH`, which could redirect
imports without changing the installed-distribution fingerprint. The runbook
now records this boundary. Static compilation and diff checks passed; no tests
were run.

**M3 exact-token purge row integrity (ADR-147, 2026-12-06):** retention, inactive-
grant, grant-withdrawal, and family-withdrawal scans now compare each persisted
manifest against its indexed tenant and immutable manifest IDs, authorization
digest, grant IDs, and retention deadline. Malformed or inconsistent rows remain intact and
count as review-required instead of being deleted as ordinary candidates.
Static compilation and diff checks passed; tests were not run.

**M3 exact-token manifest read integrity (ADR-148, 2026-12-06):** manifest reads now
validate the full persisted row against its tenant, JSON identity, indexed
digest, grant IDs, and deadline. Missing manifests remain distinct from present but
inconsistent rows. Training admission returns a controlled conflict, source
invalidation records an integrity-review reason, and owner cleanup retains
corrupt-row dependencies for review. Static compilation and diff checks passed;
tests were not run.

**M3/M4 restored exact-token row binding (ADR-149, 2026-12-06):** PostgreSQL
restore inspection and restore-time quarantine now compare manifest JSON with
the indexed tenant, manifest ID, authorization digest, training and retention
grant IDs, and retention deadline. Any mismatch enters the restore review set
and prevents release rather than being treated as an ordinary purge candidate.
Static compilation and diff checks passed; tests and live PostgreSQL restore
were not run.

**M3 exact-token preparation expiry parity (ADR-150, 2026-12-06):** preparation now
uses one UTC instant to check that the manifest and every capture, training,
and retention grant remain unexpired. Retention grants must also cover the
manifest deadline. Atomic job-admission checks remain the transaction-bound
final gate. Static compilation and diff checks passed; tests were not run.

**M3 exact-token retention grant binding (ADR-151, 2026-12-06):** inactive-grant
manifest cleanup now validates distinct training/retention grant identities,
exact purpose/source/digest bindings, and retention coverage. A grant binding
mismatch is review-required and preserves the manifest, even if another grant
is inactive; an expired or insufficient retention grant remains purge-eligible
when indexed bindings are consistent. Static compilation and
diff checks passed; tests were not run.

**M3 exact-token capture-grant retention lineage (ADR-152, 2026-12-06):** owner
manifest cleanup now compares every live capture turn's exact grant-purpose,
source, digest, and family bindings with its ledger grants before classifying
inactive-grant cleanup. Inconsistent payloads are preserved for review, missing
turn rows are review-required, and already-tombstoned turns remain an expected
retention state. Registration/preparation reject malformed binding value types
before set comparisons. Static compilation and diff checks passed; tests were
not run.

**M3/M4 exact-token purge dependency order (ADR-153, 2026-12-06):** live grant and
family withdrawal now hold captured-turn deletion when manifest cleanup finds
unresolved lineage. The owner sweep reconciles and purges eligible manifests
while live capture payloads remain available, then purges turns; apply-mode
manifest review holds capture deletion, and job-review continues to hold all
Exact-token source and turn deletion. Static compilation and diff checks passed; tests
were not run.

**M4 exact-token purge evidence (ADR-154, 2026-12-06):** expired, inactive-grant,
grant-withdrawal, and family-withdrawal manifest purges now return tenant-bound
candidate, purged, and review ID digests. Apply deletes match the exact
manifest authorization digest and fail the transaction on a changed row. The
grant withdrawal API and source-family result expose digest-only evidence; the
OpenAPI contract is updated. Static compilation and diff checks passed; tests
were not run.

**M3 purpose-use purge lineage and contract re-audit (ADR-155, 2026-12-06):**
expired purpose-use receipts are held while retained exact-token jobs cite them;
restore and coordinated owner retention scrub dependent jobs before receipt
purge. Candidate drift, malformed lineage, and tombstone checks remain visible
as digest-only evidence in reports and recovery manifests. The exact-token request
schema audit matches live models, and staging plus production route audits each
match all 96 OpenAPI operations with zero findings. These are repository static
checks; tests, hosted operations, and external evidence remain unverified.

**M3 next outcome-adapter contract (ADR-157, 2026-12-06):** the exact-token manifest
source-family member schema names four products, but only VaultOps currently
has an admissible outcome resolver and SFT reward mapping. ADR-157 makes
complete transaction-bound registration, admission, dispatch/checkpoint,
owner-retention, and restore verification a requirement for adding another
product adapter. ForgeProof is the next candidate because its proof record has
a deterministic local verifier; its hosted routes and external sandbox
qualification remain held. The exact-token request schema now advertises only the
VaultOps product and `vaultops-finance-outcome.v1` for outcome references, and
the OpenAPI audit checks both the full manifest and nested outcome model.
ForgeProof training remains unavailable; hosted gates did not change.

**M3 exact exact-token lineage request contract (ADR-157, 2026-12-06):** Exact-token manifest
requests now require a source-family ID, its registration digest, and the exact
VaultOps family member because the only supported outcome resolver already
requires all three. The live and checked-in OpenAPI schemas match for both the
outcome reference and full manifest. Request validation therefore rejects
familyless or memberless manifests before persistence; no hosted gate changed.
The VaultOps receipt reference must also have canonical study/case IDs, its
source reference must encode that same pair, and all three receipt digests must
match before the manifest can be persisted.

**M4 rehearsal contract coverage (ADR-156, 2026-12-06):** the protected
synthetic rehearsal now records the tenant-retention inventory audit and full
Exact-token request/OpenAPI contract audit as required digest-bound stages. This binds
the documentation coverage and currently supported outcome schema to the same
commit/toolchain evidence as the route matrices. The rehearsal itself was not
run; hosted readiness and external gates remain unverified.

**M3 retention inventory quality (ADR-158, 2026-12-06):** the retention
inventory audit now requires each tenant-store row to describe persistent
data, retention/revocation behavior, and owner action, in addition to naming
all 52 tenant tables and 30 immutable-guarded stores. The audit and static
compilation pass. This checks documentation completeness only; it does not
prove behavior, owner execution, or external-copy deletion.

**M3 CiteDesk restore compare-and-scrub (ADR-159, 2026-12-06):** restore
quarantine now carries each candidate's `source_ref` and `source_sha256` into
its conditional ciphertext scrub. A source identity change after inspection
causes the operation to fail closed instead of scrubbing a row under stale
lineage. Static compilation and diff checks pass; no tests or hosted restore
were run.

**M3 ForgeProof restore compare-and-delete (ADR-160, 2026-12-06):** restore
quarantine now carries the inspected ForgeProof `payload_json` into its
conditional deletion, alongside the bundle and proof identities. Concurrent
lineage changes cause restore quarantine to fail closed. Static compilation and
diff checks pass; no tests or hosted restore were run.

**M3 ScottyStudio restore fanout (ADR-161, 2026-12-06):** restore quarantine
now reconciles withdrawn-family run-journal records against their registered
product identity, canonical digest, and revision. Exact matches are tombstoned
and deleted transactionally; missing or contradictory tombstones and mismatched
rows are review-required and block apply. Candidate and review counts are
digest-bound in the quarantine report. Source/restore fingerprints exclude only
the exact transformed run IDs, and the recovery manifest records this
exclusion. Static compilation and diff checks pass; no tests or hosted restore
were run.

**M4 ScottyStudio recovery custody (ADR-162, 2026-12-06):** PostgreSQL recovery
manifests and custody attestations are now v7. The custody registrar requires
the ScottyStudio fingerprint exclusion, validates candidate/purge/review
counts and identity digests, and validates the aggregate source-family
quarantine status including Closed-Loop review gates. It binds both evidence
summaries into the attestation. A fresh v7 restore rehearsal is required before
owner custody can be recorded; no live restore or external evidence is claimed.

**M4 restore custody count parity (ADR-162, 2026-12-06):** the v7 custody
registrar now requires candidate and purge counts to match across every
registered product restore-quarantine path and hashes all pairs into the
attestation. The manifest builder now requires each source count instead of
silently filling missing adapter evidence with zero. The recovery-manifest
custody fixture was aligned with the required zero-count evidence. Static
Python compilation and `git diff --check` pass; tests and a fresh v7 restore
rehearsal were not run.

**M4 v7 operator runbook alignment (2026-12-06):** the restore procedure still
instructed owners to register v6 manifests after the verifier/custody gate had
advanced to v7. Updated both runbook references and made the candidate/purge
parity check explicit before custody registration. A repository search found
no remaining active runbook references to v6; the remaining v6 mentions are
historical ADR and goal-log records. No restore rehearsal or external evidence
was produced.

**M4 canonical synthetic stage inventory (ADR-163, 2026-12-06):** the receipt
builder no longer treats a caller-supplied partial stage sequence as the
expected inventory. Pass status is bound to the complete canonical ordered
stage list; any caller override must exactly match it. The existing receipt
fixture now covers all declared stages. Static compilation and `git diff --check`
pass; tests or rehearsal were not run.

**M4 receipt input snapshot (ADR-164, 2026-12-06):** the receipt builder now
copies Alembic heads and deep-copies nested stage results and external-gate
definitions before hashing. Mutating source objects after report creation
cannot silently alter the evidence covered by the digest. Static compilation
and `git diff --check` pass; no tests or rehearsal were run.

**M4 synthetic receipt verifier (ADR-165, 2026-12-06):** added a read-only
consumer for protected rehearsal receipts. It recomputes the evidence digest
and checks the canonical stage and external-gate inventories, stage status and
exit codes, timestamps, toolchain shape, and hosted-readiness boundary. The
v3 schema rejects unknown as well as missing top-level and stage fields; the
runbook now requires verification before archiving. Static compilation and
`git diff --check` pass; no tests or rehearsal were run.

**M3 purpose-grant intent revalidation (ADR-166, 2026-12-06):** grant reads now
recompute the stored immutable intent digest, so altered purpose/source/expiry
fields or malformed text encoding become `invalid` and fail authorization.
Withdrawal of an invalid grant still runs cleanup across all purpose families
by grant ID, returns `202`, and
marks integrity review required. Restore quarantine and owner-retention direct
SQL readers now use the same shared digest validator and hold mismatches for
lineage review. Closed-Loop publication, exact-token capture and training admission,
VaultOps receipt issuance, and ForgeProof persistence now apply the validator
inside their transactional authorization checks. The M4 runbook explains owner
reconciliation. Static compilation and `git diff --check` pass; no tests or live
cleanup were run.

**M3 ForgeProof outcome derivation primitive (ADR-167, 2026-12-06):** added a
fail-closed verifier for persisted ForgeProof bundles. It requires the current
curated task/test digest and canonical clean-fix diff, rechecks the proof digest
against the row identity, and reruns current locked tests against trusted
repository fixtures without executing persisted candidate content. This is a
verifier primitive only: the manifest contract and training eligibility remain
VaultOps-only until every ADR-157 lifecycle hook and restore path is complete.
Added a transaction-bound resolver that also checks current bundle/tombstone
state, source-family registration/member identity, and both exact grants with
intent-hash and deadline validation. Callers must bind the expected family ID,
registration digest, and complete member reference. Its lock order is family →
member → grants → bundle, with the bundle re-read after authority locks to match
withdrawal/purge writers and avoid lock inversion. Grant expiry and artifact
retention are checked once more after lock acquisition so verifier time or lock
wait cannot make expired lineage appear current. This resolver remains an
unwired primitive, so ForgeProof training eligibility stays closed. Static
compilation and `git diff --check` pass; tests were not run.

**M3 ForgeProof read-time lineage guard (ADR-168, 2026-12-06):**
`list_bundles()` now rejects inconsistent row/payload identity, changed current
test digests, mismatched proof hashes, expired retention, inactive source-family
membership, and withdrawn/expired/corrupt exact grants before returning linked
bundles. The owner inventory remains the review path for hidden corrupt rows;
the read guard does not claim fresh execution of arbitrary stored code. Static
compilation and `git diff --check` pass; tests were not run.

**M4 ForgeProof restore integrity parity (ADR-169, 2026-12-06):** active
family-linked ForgeProof rows now pass the same persisted row/payload and
canonical proof integrity check used by the runtime reader. Inconsistent rows
become digest-only lineage-review candidates and keep restore custody unresolved;
family-withdrawn rows remain eligible for exact compare-and-delete purge. Static
compilation and `git diff --check` pass; tests and restore rehearsal were not
run.

**M3 VaultOps retention-purpose coverage (ADR-177, 2026-12-06):** hosted study
enrollment now requires an active exact-source retention grant for each source
to cover the study's declared deadline. Receipt issuance binds and rechecks a
qualifying grant with locks, and receipt currentness rejects short retention
grants as unresolved lineage.
Hosted study reads and owner purge detect undercovered existing studies as
consent-invalid; malformed deadlines remain owner review items. Evaluation
grants remain point-of-use authority. Static compilation and
`git diff --check` pass; tests and a hosted enrollment rehearsal were not run.

**M3 VaultOps study-read linearization (ADR-178, 2026-12-06):** hosted study
reads now validate the registered source family, exact support/billing members,
purpose grants, retention coverage, and unchanged study revision in one
transaction with a documented lock order. Concurrent changes fail closed for
retry; withdrawal and invalid authority trigger compare-and-delete before
`410`. The paginated list skips individual `409` review/change holds and keeps
advancing by its scanned cursor. Malformed deadlines remain owner review. Static
compilation and `git diff --check` pass; concurrency tests were not run.

**M3 persisted purpose-grant identity (ADR-179, 2026-12-06):** the shared
purpose-grant intent validator now rejects malformed stored grant IDs whenever
the row includes its identity. Full ledger reads report malformed IDs as
`invalid`, and complete-row SQL readers cannot authorize them. Static
compilation and `git diff --check` pass; tests were not run.

**M3 ForgeProof owner-retention integrity review (2026-12-06):** the ForgeProof
owner purge now applies the same row/payload identity, current task/test, and
proof-digest consistency check to linked records. A mismatch is reported as
`proof_row_integrity_mismatch` in bounded lineage-review counts; the M4 runbook
defines the owner reconciliation action. Static compilation and `git diff --check`
pass; tests and purge rehearsal were not run.

**M3 ForgeProof read authorization linearization (2026-12-06):** final list
authorization now rechecks family membership, exact grants, and the bundle row
in a single transaction. PostgreSQL shared locks use the same family → grants
→ bundle ordering as withdrawal and purge writers, preventing a stale read from
crossing an acknowledged withdrawal. SQLite uses the same checks without row
locks. Static compilation and `git diff --check` pass; tests were not run.

**M3 exact-token admission-time authorization (ADR-171, 2026-12-06):** each manifest
admission now locks all exact purpose grants in sorted ID order before taking
the final UTC authorization timestamp. It rechecks grant expiry and the
manifest's retention deadline against that timestamp, then records every
purpose-use receipt with it, so verifier or lock-wait time cannot make expired
lineage appear current. Static compilation and `git diff --check` pass; tests
were not run.

**M3 multi-manifest admission lock order (ADR-172, 2026-12-06):** Exact-token job
admission canonicalizes manifest acquisition by source-family ID and manifest
ID before hashing or locking; each manifest's training turn order stays intact.
Equivalent multi-source admissions therefore take family/manifest locks in
the same order. Static compilation and `git diff --check` pass; tests were not
run.

**M3 transactional exact-token registration outcome (ADR-173, 2026-12-06):** source
registration now requires a transaction-bound verifier and rechecks the
VaultOps receipt, sealed study, and their exact grants on the persistence
connection after family and capture validation. It locks the study before the
receipt, then checks outcome-grant expiry and study retention after all outcome
grants are locked. The check is
fail-closed if no transactional verifier is supplied; downstream ADR-157
lifecycle hooks remain open. Static compilation and `git diff --check` pass;
tests were not run.

**M3 exact-token source-validation snapshot (ADR-174, 2026-12-06):** invalidation and
idempotent-read checks now validate capture turns, source-family registration
and member, plus the VaultOps outcome on one connection. PostgreSQL locks the
family and source rows while the outcome resolver locks the study, receipt, and
outcome grants. It then locks exact training/capture grants in sorted order and
repeats outcome resolution before final expiry checks. This remains a
point-in-time gate rather than an atomic wrapper for external provider calls.
Static compilation and `git diff --check` pass; tests were not run.

**M3 exact-token registration-time authorization (ADR-141 refinement, 2026-12-06):**
manifest persistence now takes its final UTC timestamp after locking the exact
grants and reading withdrawal state, then checks both grant expiry and manifest
retention. Backdated `created_at` and lock wait cannot extend eligibility.
Static compilation and `git diff --check` pass; tests were not run.

**M4 exact-token outcome-grant restore reconciliation (ADR-175, 2026-12-06):**
PostgreSQL restore quarantine now checks the VaultOps outcome receipt's exact
grant bindings, grant intent/expiry/withdrawal, receipt/study retention parity,
and study retention deadline before preserving a dependent exact-token manifest.
Expired outcome authority purges the manifest and marks related jobs ineligible;
malformed lineage requires owner review. Static compilation and `git diff --check`
pass; restore rehearsal and tests were not run.

**M3/M4 complete VaultOps outcome purposes (ADR-176, 2026-12-06):** the shared
receipt parser now requires both evaluation and retention grants for every
receipt source snapshot, rejects duplicate purpose/source groups, and validates
grant ID shape. Outcome reads, exact-token preparation, and PostgreSQL restore
quarantine therefore agree on complete-purpose lineage; incomplete receipts
fail closed for owner review. Trajectory evidence verification uses the same
parser, so it cannot treat an incomplete receipt as a valid outcome. Training
admission and restore quarantine also compare the exact receipt source set with
the sealed study's two source snapshots. Static compilation and
`git diff --check` pass; tests and restore rehearsal were not run.

**M4 recovery custody status integrity (ADR-180, 2026-12-06):** owner custody
registration now requires source-family restore purge totals to be well-formed
and consistent with the aggregate `clean`/`purged` status. Contradictory or
missing totals block custody evidence creation. This checks report consistency
only; owner attestation, external-copy deletion, and real restore rehearsal
remain separate evidence gates. Static compilation and `git diff --check`
pass; tests and restore rehearsal were not run.

**M4 retention inventory reconciliation (ADR-181, 2026-12-06):** the CI audit
now rejects both unlisted tenant tables and inventory identifiers that no
longer match a registered table. This prevents stale retention entries from
masquerading as current coverage after a store rename/removal. The current
inventory's identifiers were checked against the registered table set and
matched in both directions. Static compilation and `git diff --check` pass;
tests were not run.

**M4 synthetic receipt provenance boundary (ADR-182, 2026-12-06):** the
verifier now reports integrity verification, and the runbook explicitly states
that the self-contained digest is not a signature or creator authentication.
External readiness still requires protected owner records and independent
evidence review. Static compilation and `git diff --check` pass; tests were not
run.

**M5 source-denominator identity binding (ADR-183, 2026-12-06):** source
coverage attestations now bind the full ordered eligible case identity list and
each omitted identity to a predeclared reason. API sealing and the economics
handoff require the enrolled cases to be the eligible prefix and the omitted
identities to partition the remainder; minimized handoff output reports
identity digests and counts. The first identity-bound attestation is immutable
for the study and must precede routing judgments, so neither a revised
denominator nor a late cohort freeze can inherit observed labels. Valid legacy
count-only attestations can be upgraded once before review, while malformed
legacy records remain held. Provider completeness, eligibility truth, and
ordering still need owner evidence and independent review. Compilation and
VaultOps OpenAPI schema audit passed; tests were not run.

**M3 exact-purpose route authorization audit (ADR-184, 2026-12-06):** the
hosted route audit now parses CiteDesk route declarations and rejects an
exact-purpose allowlist entry unless its handler visibly calls the exact
authorization helper. Staging and production matrices each report zero
findings; Python compilation and `git diff --check` pass. This structural
source check complements runtime authorization; tests were not run.

**M3 single-grant use receipt validation (ADR-185, 2026-12-06):** the consent
ledger now validates purpose, grant ID, source identity, operation, and
lowercase SHA-256 bindings before opening a write transaction. Malformed
receipt inputs fail closed. Static compilation and `git diff --check` pass;
tests were not run.

**M3 malformed grant-bundle handling (ADR-186, 2026-12-06):** bundle grant
validation now checks product and purpose types before set membership, requires
a boolean recording mode, and bounds source references. Malformed values return
a denial rather than raising during validation. Static compilation and
`git diff --check` pass; tests were not run.

**M4 receipt scope inventory binding (ADR-187, 2026-12-06):** synthetic
rehearsal stage scopes now come from a canonical name-to-scope map shared by
the runner and receipt verifier. The verifier rejects altered stage scopes and
the runner checks that map order matches the canonical stage sequence. Static
compilation and `git diff --check` pass; tests and the full synthetic rehearsal
were not run.

**M4 recovery custody chronology (ADR-188, 2026-12-06):** custody receipt
creation timestamps now require a valid timezone and cannot be future-dated;
retention deadlines require a defined UTC offset and remain future-facing.
Whitespace-only owner IDs are rejected. Compilation and `git diff --check`
pass; tests and live recovery rehearsal were not run.

**M4 provider-deletion evidence input integrity (ADR-189, 2026-12-06):** the
append-only evidence store now validates event/submission/operator IDs, bounded
provider/reason codes, target/outcome types, and exact boolean review decisions
before persistence. The reviewed status still remains `not_verified` for
external deletion. Static compilation and `git diff --check` pass; tests and
provider-side deletion evidence were not run.

**M4 signed field-evidence workflow (ADR-190, 2026-12-06):** operators can
create a fail-closed M4 packet, sign it with externally trusted Ed25519 owner,
operator, provider, custodian, and reviewer keys, then verify the canonical
gate inventory and artifact digests. Acceptance requires every mandatory gate
and an independent field reviewer; conditional gates need explicit signed
scope decisions. The verifier rejects repo-local packets, trust stores, or
evidence roots and checks evidence chronology against packet assembly. The
packet does not authenticate factual truth or satisfy M5.
Static compilation and CLI-help checks pass; no owner keys or field evidence
were supplied and tests were not run.

**M4 field-evidence contract integration (ADR-191, 2026-12-06):** a static
contract audit now checks gate/role/evidence inventory, cryptography
dependency, tool wiring, and runbook coverage. CI and the M4 synthetic
rehearsal run this audit; the protected receipt schema is now v4 to bind its
expanded stage inventory and scopes. The audit passes. Compilation and
`git diff --check` pass; tests and the rehearsal were not run.

**M4 verification report provenance (ADR-192, 2026-12-06):** field-packet
verification output now binds the complete signed packet, canonical unsigned
payload, and trust-store file with separate digests, and identifies verified
signers and gate statuses. The runbook directs operators to preserve that
minimized result with the protected packet. Static compilation and the M4
contract audit pass; tests and external packet verification were not run.

**M4 trusted-key assembly (ADR-193, 2026-12-06):** a protected trust-store
builder now imports only unique Ed25519 PEM public keys and canonical M4 roles,
never private keys. The runbook requires out-of-band identity and fingerprint
verification before role assignment. Static compilation and the M4 contract
audit pass; no owner keys were supplied and tests were not run.

**M4 verifier-side trust-store validation (ADR-194, 2026-12-06):** packet
verification independently enforces the canonical M4 role vocabulary and
trimmed signer IDs, including for externally supplied trust stores. This closes
a fail-closed validation gap when an operator bypasses the repository builder.
Static compilation and contract audit pass; no owner keys or evidence packet
were supplied and tests were not run.

**M3 source-family input validation (ADR-195, 2026-12-06):** raw registry
normalization now checks that product values are strings before set membership,
so malformed untyped caller data returns the intended validation error instead
of raising `TypeError`. Static compilation and `git diff --check` pass; tests
were not run.

**M3 source-family resolution integrity (ADR-196, 2026-12-06):** persisted
record resolution now checks product types before set comparison and validates
the cardinality, source-reference shape, and digest format of exact VaultOps
source bindings before constructing identity sets. Malformed checks resolve to
`unresolved`, never a crash or a match. Static compilation and
`git diff --check` pass; tests were not run.

**M3 withdrawal audit integrity (ADR-197, 2026-12-06):** the purpose-consent
ledger now validates tenant, actor, canonical grant ID, and reason at the
persistence boundary, and stores trimmed actor/reason values. This preserves
usable revocation evidence for internal callers as well as the API. The
withdrawal route maps malformed inputs to a structured 422. Static compilation,
route audit, and `git diff --check` pass; tests were not run.

**M3 grant-intent persistence validation (ADR-198, 2026-12-06):** grant
creation now enforces the exact request field set, supported purpose, bounded
nonblank actor and references, canonical tenant/grant IDs and source digest, and
timezone-aware expiry before intent hashing. Trimmed actor/reference values
are persisted consistently. Static compilation and `git diff --check` pass;
tests were not run.

**M4 gate-role separation of duties (ADR-199, 2026-12-06):** passing signed
field-evidence gates now require a distinct trusted signer identity for each
actor role. The runbook and static contract audit encode the same rule. This
prevents one key from filling account-owner/operator/provider/reviewer
positions inside a gate. Compilation, contract audit, and `git diff --check`
pass; no external packet was available and tests were not run.

**M3 grant identity binding (ADR-200, 2026-12-06):** new purpose-grant intent
digests include the immutable grant ID. Revalidation preserves legacy rows with
their historical field-only digest while requiring the ID for every new
ID-bound digest; compact authorization queries now select the ID. No table
migration or rewrite of immutable historical grants is required. Static
compilation and `git diff --check` pass; tests were not run.

**M3 tenant-and-grant identity binding (ADR-201, 2026-12-06):** new purpose
grant digests now bind both tenant and grant ID. Validation retains the
field-only and transitional ID-only digest formats for existing immutable
rows; compact readers and restore maps include tenant identity for new digests.
No schema migration or historical rewrite is needed. Static compilation and
`git diff --check` pass; tests were not run.

**M3 malformed retention deadline guard (ADR-202, 2026-12-06):** the SQLite
purpose-use delete trigger now rejects null, unparseable, and future deadlines.
Malformed values remain available for owner review instead of being treated as
expired by a direct delete. PostgreSQL's existing cast already rejects
malformed values. Static compilation, migration-head verification, and
`git diff --check` pass; tests were not run.

**M3 purpose-bound run deletion guard (ADR-203, 2026-12-06):** PostgreSQL
and SQLite now require a non-null, parseable run-retention deadline before
retention expiry can authorize deletion. Source-family withdrawal and inactive
grants still independently authorize cleanup after the immutable tombstone is
present. Static compilation, migration-head verification, and
`git diff --check` pass; tests were not run.
**M3 retention guard regression audit (ADR-204, 2026-12-06):** the existing
retention inventory audit now requires the malformed-deadline guard clauses in
SQLite/PostgreSQL purpose-use and purpose-bound-run migrations. The audit stays
static and does not claim migration application on hosted databases. Retention
inventory audit, compilation, and `git diff --check` pass; tests were not run.

**M4 dirty-worktree rehearsal unblock (ADR-205, 2026-12-06):** synthetic
rehearsal receipts now bind the commit, branch, Git status, tracked diff, and
untracked-source digests; the runner rechecks this state after all stages.
Receipt v5 omits source contents and paths and remains `repo_synthetic_only`,
with external gates `not_run`. The full rehearsal, which includes test stages,
was not run. Static compilation, M4 contract audit, and `git diff --check` pass.

The receipt verifier supports optional current-checkout matching with
`--check-current-source-state`.

**M4 protected verification report (ADR-206, 2026-12-06):** packet
verification can now create a minimized mode-0600 report at a new path outside
the repository, preserving the verified packet and trust-store digests with
gate status and signer identities. The runbook and static contract audit
require this protected preservation workflow. The static contract audit also
pins the outside-repository path check, existing-parent requirement, exclusive
creation, and mode-0600 writer. Static compilation, CLI help, M4 contract
audit, and `git diff --check` pass; tests and field verification were not run.
No external packet or owner keys are available.

**M3 purpose-use insert integrity (ADR-207, 2026-12-06):** SQLite and
PostgreSQL now reject malformed purpose-use IDs, snapshot digests, timestamp
bounds, missing/inactive grants, future or backdated authorization times, and withdrawn grants at the insert boundary.
They also bind each operation to its allowed grant purposes from a canonical registry shared by the application and restore verifier; static CI scans the API/Plane 3 call sites and pins it to the migration.
PostgreSQL locks the grant row and rechecks withdrawal to serialize concurrent
authorization and revocation. Family-bound inserts also require an active
registered operation-appropriate source member (CiteDesk/VaultOps enrollment match the grant source, supervised-run write receipts match one of four product families, and exact-token uses a VaultOps member while its grant targets the manifest), and PostgreSQL locks the registration against concurrent family withdrawal. The application
still checks the exact family-member digest. The static retention inventory
audit now pins these clauses. Migration-head verification, retention audit, static
compilation, and `git diff --check` pass; no database migration or tests were
run. Hosted gates and external authority evidence remain unchanged.

**M3 restore-time use-receipt lineage audit (ADR-208, 2026-12-06):** restore
quarantine now checks every surviving purpose-use receipt for ID/digest and
timestamp validity, grant-intent integrity, authorization within the grant's
active interval, grant/family withdrawal ordering, and operation-specific family/source
linkage for CiteDesk, VaultOps enrollment, supervised runs, and exact-token manifest receipts.
Invalid rows, including operation/purpose mismatches, remain review-required;
apply aborts before receipt purge. An optional mode-0600 outside-repository
review manifest carries only tenant/use IDs and reason codes; normal output
remains count/digest-only. Static compilation, runtime schema head verification,
retention inventory audit, and `git diff --check` pass. No restore or tests were
run; M5 field evidence remains open.

Follow-up: the standalone `scripts.purge_restored_training_jobs` entry point
now forwards the same optional protected review path and validates that it is
new and outside the repository. The runbook and static retention contract
audit cover this entry point, closing the case where a separate owner purge
could fail closed without leaving actionable review identifiers.

**M3 Fast-Loop source boundary (ADR-209, 2026-12-06):** Fast-Loop's current
inputs select a fixed repository-owned synthetic benchmark and never submit
partner/customer cases. Proposals now carry a canonical benchmark digest over
the cases, catalog, supported models, and scoring contract; promoted patch rows
persist that source ref and digest. Legacy rows without lineage and rows with
a stale digest are labeled review-required, and model-upgrade pruning refuses
to evaluate them against changed benchmark code. Request schemas reject extra
fields. A new migration adds nullable lineage columns so old rows remain
visible for review. The static retention audit pins this scope. Hosted Fast-
Loop remains held; a separate exact grant contract is required before
partner/customer cases can be evaluated. No tests or hosted migration were run.

**M3 compare-and-delete retention audit (ADR-210, 2026-12-06):** the static
retention inventory audit now pins purpose-use receipt deletion to tenant/use
identity, the reviewed snapshot digest, exact retention deadline, and database
cutoff; it also requires the race-report and tombstone-verification paths.
Product-artifact expiry must retain its row lock, full payload digest recheck,
transaction-bound tombstone, and delete confirmation. Fast-Loop's new benchmark
lineage fields participate in the artifact hash. The audit and `git diff --check`
pass. No tests or live purge-race rehearsal were run; provider and
external-copy deletion evidence remains open.

**M4 service telemetry retention contract (ADR-211, 2026-12-06):** the static
retention audit now requires API telemetry to use the registered route template
as its label, retain the 256-character bound, and wire the staging/production
30-day cleanup worker for both minute metrics and operational snapshots. The
retention inventory documents the same boundary. The audit and `git diff --check`
pass; no hosted worker evidence exists yet.

**M3 lineage cleanup compare-and-delete audit (ADR-212, 2026-12-07):** the
retention audit now also pins withdrawn-family receipt cleanup, digest/revision
checks and no-reuse tombstones for ScottyStudio journal records, atomic
VaultOps study-evidence deletion, exact-token manifest digest/tombstone cleanup,
VaultOps intent and recovery-attempt compare-and-delete, Closed-Loop outcome
event tombstones, ForgeProof digest/deadline matching, and exact creation-time
CAS for held-out case exposure expiry. This extends ADR-210's purpose-use and
product-artifact checks. The audit is already wired into backend CI and the M4
synthetic rehearsal. Retention audit, schema-head verification, and
`git diff --check` pass; no tests or concurrency rehearsal were run.

**M3 retention audit comment resistance (ADR-213, 2026-12-07):** Python source
checked by the inventory audit is now tokenized and comments are blanked before
contract fragments are examined. Embedded SQL strings and executable code stay
available to the static checks; malformed Python/token streams become findings.
Markdown operator documentation remains checked as prose. Compilation,
retention inventory audit, schema-head verification, and `git diff --check`
pass. No tests were run.

**M3 exact-token family purge guard (ADR-214, 2026-12-07):** direct exact-token source-family
cleanup now requires the immutable tenant/source-family withdrawal marker in
the same transaction before locking and scrubbing turns, completion requests,
or cached provider responses. The static retention audit pins this guard and
the data inventory documents it. Compilation, retention audit, and
`git diff --check` pass; tests and database rehearsal were not run. Provider
deletion remains unverified.

**M3/M4 hosted route gate canonicalization (ADR-215, 2026-12-07):** hosted
purpose middleware now maps concrete request URLs onto its reviewed route
templates before classifying them, and leaves tenant-free `/healthz` and
`/readyz` probes reachable. This fixed dry-run pilot smoke, which now passes;
the hosted route matrix reports all 96 live/contract operations with no
findings. Full pytest and Playwright runs expose additional failures still
under review; this is not hosted deployment evidence.

**M3 OpenAPI contract resynchronization (ADR-013, 2026-12-07):** regenerated
the checked-in operation and component schemas from the live FastAPI
application after parity tests found stale CiteDesk and consent-grant
responses. Preserved platform title, API description, server, and security
metadata. Focused CiteDesk/consent schema and 1:1 operation tests pass; route
matrix is 96/96 with no findings. Full-suite verification remains in progress.

**M3 source-family withdrawal lineage (ADR-216, 2026-12-07):** aligned the
withdrawal table and a forward migration with the coordinator's registration
digest binding. A temporary SQLite upgrade from the previous head backfilled
an existing withdrawal and rejected a missing digest. The production-style
PostgreSQL migration still needs rehearsal.

**M3 authorization verification continuation (2026-12-07):** corrected the
integration helper to register test source families through the TestClient's
active event-loop portal, and bound hosted CiteDesk preparation/operation
requests to their registered family IDs. The family-backed query and grant
withdrawal cases pass; a focused verify case passed on retry after one SQLite
receipt-guard failure. The full API integration module reports 118 passed and
4 failures still under investigation (legacy exact-grant fixture, trajectory
family binding, named-owner evidence persistence, and split read response
parity). Retention inventory, schema-head, production route-matrix, and diff
checks pass. No external evidence or deployment readiness is claimed.

**M3 receipt and split verification (ADR-217, 2026-12-07):** added a one-second
application/database clock-skew allowance to the database receipt guard while
preserving active grant interval, purpose, family, and retention checks. Fixed
the split response path to expose revocation state consistently and reject a
withdrawn holdout family before resolving its trajectories. Corrected the
integration fixtures to register all exercised family bindings and configure
receipt retention. All four previously failing targeted API cases and all 122
API integration tests pass. The broader suite reports 42 failed, 388 passed,
and 1 skipped; failures cluster in older source-family fixtures, retention and
restore checks, and VaultOps cases still under investigation. Retention audit,
schema-head verification, 96/96 production route matrix, dry-run pilot smoke,
PostgreSQL offline upgrade SQL generation, and diff checks pass. No provider,
partner, or real M5 field evidence is claimed.

**M3 ForgeProof read and retention integrity follow-up (2026-12-07):** aligned
the synthetic linked-bundle fixture's grant duration with its 30-day retention
window, so the read-path test now exercises a valid active authorization. The
owner-retention fixture now expects malformed legacy rows to remain unavailable
to product reads and expects all six identified inconsistent rows in review;
the purge still removes only the expired candidate and preserves tombstones.
Both focused ForgeProof checks pass. Training-job withdrawal cleanup still
uses a revision-consistent synthetic VaultOps release record with an explicit
empty incumbent. The previous fixture correctly triggered fail-closed cleanup
review because its embedded revision disagreed with the journal row and its
release lineage was incomplete. Training-purpose integration now passes 6/6,
including immediate checkpoint invalidation on withdrawal. No hosted or
external evidence is implied.

**M3 VaultOps routing CAS integrity (ADR-218, 2026-12-07):** fixed a revision
skew in release-state writes and prediction receipt locks. Successful updates
now keep the journal row revision equal to the embedded routing-state revision;
release cleanup no longer mistakes a valid state for malformed data, and
prediction checks the observed revision directly. Updated source-family and
release fixtures to provide registered owner lineage and complete routing
state. The VaultOps release module passes 8/8, training-purpose 6/6, pilot
smoke 13/13, and focused source-family withdrawal passes. Full-suite
verification now reports 24 failed, 406 passed, and 1 skipped (down from 32
failures before these fixes). Remaining failures group around VaultOps studies
and writes, backup/restore verification fixtures, and exact-token completion fixtures
that do not yet supply the new exact-purpose fields. External M5 evidence and
hosted qualification remain unclaimed.

**M3 VaultOps study integrity follow-up (2026-12-07):** removed a callable
name collision that broke independent study evidence and judgment handlers,
enforced study retention expiry in every runtime mode, and made study summary
aggregation tolerate omitted optional comparison fields. Receipt revalidation
now loads the sealed study and case before comparing the receipt payload. Four
focused study tests pass, including hosted enrollment with distinct exact-source
evaluation/retention grants and a retention grant that covers the full study
window. The full suite has not been rerun after this batch; two VaultOps study
fixtures still need current receipt lineage, while exact-token completion and
backup/restore fixture gaps remain. No external evidence is claimed.

**M3 exact-token completion and recovery-fixture update (2026-12-07):** changed
completion retry tests to call `/prepare`, create three persisted grants bound
to the exact request digest, and use a separately authorized changed request
for idempotency-conflict coverage. The recovery module passes 2/2. Recovery
custody fixtures now include the complete source-family quarantine counters
required by the current v7 manifest contract; custody unit tests pass 3/3. A
restore release fixture now carries a complete revision-consistent routing
state and explicit empty incumbent, and its tombstone test passes. Backup/restore
integration remains in progress; no real backup, provider, or partner evidence
is claimed.

**M3 source-family lifecycle ordering (ADR-219, 2026-12-07):** the remaining
VaultOps study integration case exposed a registration cycle: source-bound
operations need a durable family identity before their product artifacts exist.
Implemented the staged model: an owner-authorized anchor stores append-only,
exact source claims; product records are appended as a separately hashed
membership lineage; final verification still requires the complete product
family. Added the forward SQLite/PostgreSQL migration, the authorization route
and OpenAPI contract, withdrawal-to-final-membership binding, purpose-use
database guards, and host-offboarding/retention inventory coverage. CiteDesk
preparation may disclose the digest needed to authorize a source; its persisted
write and all product actions still require the matching active authorization.
The synthetic VaultOps-to-CiteDesk/ForgeProof study path now reaches final
lineage and withdrawal, with 21 focused integration checks passing. Schema-head,
retention inventory, M4 field-evidence contract, request-body, product-schema,
and production route-matrix audits pass; the route matrix contains 97/97
classified operations and keeps 67 hosted routes held. PostgreSQL upgrade and
restore reconciliation still need live-service rehearsal, and no partner or
owner evidence, production approval, or real M5 study is claimed.

**M3 PostgreSQL restore rehearsal (ADR-220, 2026-12-07):** ran the backup
verifier end to end against an isolated local PostgreSQL 17 database populated
with two synthetic tenants. The run covered migration head `d9b4a1c9e203`,
54 forced-RLS tenant tables per tenant, restore quarantine, application-role
isolation, and archive/manifest integrity; the scratch database was removed.
The live rehearsal found and fixed trigger timing checks, an obsolete
purpose-bound-run report contract, and scratch cleanup under remaining
connections. The resulting archive and manifest remain local synthetic
artifacts only. Managed-service backup/admin privileges, hosted owner evidence,
provider evidence, partner approval, and an independently reviewed real M5
study remain open gates.

**M3 retention-run evidence for external scheduling (ADR-221, 2026-12-07):**
the combined tenant purge command can now write a hash-bound, mode-0600 report
to a new path outside the repository. It reserves the destination before a
purge begins, prevents overwrite and repository paths, emits only mode and
digest to stdout, and preserves a bounded failure record if an apply run raises
after it starts. Added coverage for destination protection and partial-run
failure reporting. The owner runbook now describes the dry-run-to-approved-
apply handoff for an external scheduler. No schedule is configured, and no
hosted retention run or deletion evidence is claimed.

**M3 retention report verification (ADR-222, 2026-12-07):** added an
independent verifier for report permissions, the versioned mode/result contract,
timezone-aware capture time, and canonical digest. It emits only status, mode,
and digest; M4 synthetic coverage now runs both report creation and verification
checks. A valid report is integrity evidence only, not a signature, owner
approval, scheduled execution, or proof of deletion. Hosted scheduling and
external custody remain open.

**Active repository-owned M3 slice (ADR-223):** make partial purpose-grant and
source-family withdrawal cleanup durable and owner-readable. The new tenant-
scoped append-only ledger stores atomic start and finish events, so an attempt
without a terminal event reads as `interrupted`; event digests are rechecked on
read and mismatches stay review-required. Grant/family withdrawal responses
include the attempt identity/digest, and authenticated `no-store` history reads
are available. The owner retry CLI defaults to dry-run and can repeat only the
existing idempotent local withdrawal fanout in apply mode, writing exclusive
mode-0600 reports outside the repository. SQLite, OpenAPI, staging route matrix,
retention inventory, focused failure/retry checks, PostgreSQL RLS, restore
rehearsal, and a reviewable retention-report verifier are covered;
retention-horizon approval and complete M3 lifecycle coverage remain to do.
Access stays fail-closed while any attempt is unresolved. A complete local
attempt is not external-copy deletion or hosted field evidence.

**Continuation validation (2026-12-07):** the full repository suite now passes
with 455 passed and 1 skipped. The retention inventory covers 55 tenant tables
and 33 immutable-guarded stores; the runtime schema matches Alembic head
`a7c3e91b5d20`; the M4 field-evidence contract audit covers all five required
and two conditional gates. A fresh repo-synthetic M4 receipt was generated and
verified against the current source state (`/tmp/m4-synthetic-rehearsal-20261207-06.json`).
This remains synthetic local evidence only. Next work is PostgreSQL backup/
restore reconciliation and durable-ledger lifecycle/retention completion; owner,
provider, partner, hosted-schedule, and real independently reviewed M5 study
evidence remain outstanding.

**ADR-223 PostgreSQL tenant-isolation check (2026-12-07):** added a focused
live PostgreSQL integration case and ran it against a fresh PostgreSQL 17
database. The test verified forced RLS and the tenant policy, confirmed a
second tenant cannot read or forge another tenant's attempt, and confirmed
updates and deletes are rejected. The scratch database was removed. This closes
the migration/RLS test criterion; archive restore and cleanup-ledger
reconciliation now pass locally. Retention-horizon approval and full M3
lifecycle review remain open.

**ADR-224 cleanup-ledger restore verification (2026-12-07):** restored-target
quarantine now validates cleanup event digests and start/finish pairing for the
selected tenants. Interrupted, failed, orphaned, mismatched, and tampered
attempts are summarized by aggregate counts and an identity digest and force
`review_required`; restore never rewrites the immutable history or releases
runtime access. Focused restore and ledger unit tests pass, and the PostgreSQL
migration/RLS/backup/restore/offboarding integration passes against a fresh
PostgreSQL 17 database with scratch cleanup. This proves local synthetic
reconciliation only. External deletion evidence, audit-retention approval,
hosted owner/provider/partner evidence, and a real independently reviewed M5
study remain open.

**ADR-225 owner-read event pairing (2026-12-07):** the cleanup history reader
now checks event shape and requires a matching start for every finished event.
An orphan finish is surfaced as `integrity_invalid`, while an unmatched valid
start remains `interrupted`. A synthetic orphan-finish regression and the full
repository suite pass (**458 passed, 2 skipped**). The first full-suite attempt
ran out of filesystem space while creating pytest temp directories; generated
pytest scratch was removed and the rerun passed with an explicit fresh temp
directory. Owner audit-horizon approval remains open; no retention duration is
set by this change.

**ADR-226 database-enforced cleanup event pairing (2026-12-07):** a forward
Alembic migration adds matching-start guards in SQLite and PostgreSQL, requiring
the same tenant, attempt, target, schema revision, start time, and running
status before a finish can be inserted. Direct forged finishes now fail at the
database boundary; restore verification and live history checks still detect
legacy malformed rows. Runtime schema now matches head `b8c5d7a2e641`. Focused
SQLite migration/API tests and the PostgreSQL 17 migration/RLS/restore/
offboarding integration pass. Account-owner audit-horizon approval remains
open, so the ledger retains no configured purge duration.

**ADR-227 withdrawal-bound cleanup starts (2026-12-07):** the SQLite and
PostgreSQL event guards now reject a `started` event unless its grant or source
family has an immutable withdrawal record for the same tenant and target. The
existing withdrawal code persists both records atomically, and owner history
continues to recognize legacy interruptions and invalid restored events. Direct
unwithdrawn-start rejection, same-tenant PostgreSQL RLS isolation, valid
withdrawal flow, and migration tests pass. The full repository suite is run
with 460 passed and 2 skipped; focused SQLite and PostgreSQL checks also cover
both grant and source-family start guards. No audit-horizon value is inferred
or configured.

**Repository-wide goal continuation validation (2026-12-07):** the full
repository suite passes with 460 passed and 2 skipped. Runtime schema matches
Alembic head `b8c5d7a2e641`; the retention inventory covers 55 tenant tables
and 33 immutable-guarded stores. The staging and production hosted route
matrices each classify all 99 operations with no findings and keep 67 hosted
routes held. M4 signed-evidence and the exact-token, request-body, CiteDesk, and
VaultOps schema contract audits pass. These results verify repository
contracts only; they do not constitute owner retention approval, hosted
provider evidence, or a real M5 study.

**M4 current-state synthetic rehearsal (2026-12-07):** the repo-owned M4
synthetic runner passed and wrote `/tmp/m4-synthetic-rehearsal-20261207-09.json`
with mode 0600. The independent verifier accepted its evidence digest and
matched the current source snapshot (`dc4a15e4361acebd0ebe758d4fe688a9ebc6b51e65e596930254e7ccf28e0763`).
The earlier `-08` output path was already occupied, so the exclusive writer
refused it and the existing file was left untouched. This is local synthetic
readiness evidence only; it does not qualify hosted operations or supply
account-owner, provider, partner, or M5 study evidence.

**ADR-227 CI contract pin (2026-12-07):** the retention inventory audit now
checks the withdrawal cleanup migration's PostgreSQL function/trigger clauses,
SQLite insert trigger, same-tenant withdrawal binding, and matching-start
requirement. This keeps both dialects in the repository's normal inventory
gate; the audit passes with 55 tenant tables and 33 immutable-guarded stores.

**ADR-228 cleanup chronology integrity (2026-12-07):** live owner history and
restore reconciliation now reject malformed or timezone-naive cleanup
timestamps and completion times earlier than their paired start. These cases
remain integrity-invalid/review-required even when their event digest is
well-formed. This is local integrity enforcement only; the owner audit horizon
and external deletion evidence remain unresolved. The retention inventory CI
audit pins the shared validator and both call sites.
The M4 owner rehearsal now directs operators to keep restored ledgers
quarantined and resolve chronology findings in protected custody without
editing immutable events.

**ADR-229 cleanup component-list integrity (2026-12-07):** live history and
restore reconciliation now require component lists to be bounded, canonical,
unique, and disjoint. The retention CI audit pins the shared validator and
both readers, and checks the owner runbook's quarantine/review instructions;
malformed rows remain review-required without being rewritten.

**ADR-230 retry CLI response validation (2026-12-07):** the owner retry command
now rejects non-object attempt entries and statuses outside the explicit
cleanup status contract before writing a report or calculating its exit code.
The retention CI audit pins the response check, keeping malformed histories
fail-closed. Bounded response bodies also reject duplicate keys, non-finite
constants, and excessive nesting before status extraction.

**ADR-231 bounded cleanup CLI responses (2026-12-07):** owner retry HTTP
responses are now capped at 1 MiB and read with a one-byte overflow check
before JSON parsing. The retention CI audit pins the bound, and the M4 owner
rehearsal documents the limit.

**ADR-232 M4 evidence input integrity (2026-12-07):** packet and trust-store
JSON reads now enforce their 2 MiB cap before full materialization. The report
hashes the exact trust-store bytes parsed for signature verification; the M4
contract audit and owner rehearsal pin this behavior.

**ADR-233 bounded M4 supporting inputs (2026-12-07):** PEM public/private
keys are capped at 64 KiB, and synthetic receipt JSON at 8 MiB before parsing.
The M4 audit and owner runbook pin these bounds alongside ADR-232's packet and
trust-store JSON limits.

**ADR-234 bounded retention-report verification (2026-12-07):** the verifier
checks mode on the opened regular file and limits reads to 8 MiB before JSON
parsing. The retention inventory audit pins the code and the M4 owner runbook
records the procedure.

**ADR-235 reject ambiguous evidence JSON (2026-12-07):** retention, signed M4
packet, and synthetic receipt parsers now reject duplicate keys, non-finite
constants, and excessive nesting. Their contract audits and the owner runbook
pin these fail-closed parsing rules.

**ADR-236 bounded recovery custody manifests (2026-12-07):** custody
registration now caps restore-manifest reads at 16 MiB and applies duplicate-
key, non-finite-number, and nesting checks before issuing an attestation. The
retention CI audit and restore runbook pin this boundary.

**ADR-237 retention report status contract (2026-12-07):** retention report
verification now restricts top-level status to the writer's three outcome
states or its bounded failure record. A valid digest cannot legitimize an
unknown status; CI and the M4 runbook pin the allowlist.

**Continuation contract audit (2026-12-07):** runtime schema matches Alembic
head `b8c5d7a2e641`; retention inventory coverage, M4 signed-evidence gates,
Exact-token/OpenAPI, request-body limits, CiteDesk, and VaultOps schema audits all
pass. Staging and production route matrices each classify 99 live/contract
operations with no findings and keep 67 routes held. These are repository
contracts only; hosted qualification and external evidence remain open.

**ADR-238 external M5 boundary audit (2026-12-07):** backend CI now checks that
the economics calculator and local finance handoff retain
`external_m5_acceptance: not_established`, preserve unverified assurance labels,
and document the real partner evidence and independent review required to clear
the gate.

**ADR-239 protected M5 economics I/O (2026-12-07):** the local cost calculator
and finance handoff now require bounded strict-JSON mode-0600 inputs outside
the repository, create protected reports without overwriting, and print only
status plus digest. M5 CI statically pins both CLI contracts and their runbook
guidance. Real partner authorization and independent review remain outstanding.

**ADR-240 withdrawal retry history status (2026-12-07):** the owner retry CLI
now reports `complete` only when every attempt returned by the bounded history
endpoint is complete; any unresolved or integrity-invalid entry keeps its
summary at `review_required` with a nonzero exit. The runbook requires full
append-only restore reconciliation beyond the 20-entry owner-history window.

**ADR-241 bounded cleanup-history completeness (2026-12-07):** grant and
source-family history responses now report whether the 20-attempt page omits
older entries. The retry CLI requires that field and keeps a truncated page at
`review_required`; the retention audit pins the API, CLI, and runbook contract.
A complete external or restore audit still requires reviewing the full ledger.

**ADR-242 Signal Desk UI integration (2026-12-06):** the same-origin React
console now uses a pinned snapshot of Signal Desk design tokens, base styles,
and its primary button from upstream commit
`e9efdd910b43892e5b322fa6f2ff95ce92af3daa`. The console preserves the existing
`/v1` API path, Vite development proxy, and Docker production serving path;
frontend builds need no private-registry credential.

**ADR-243 local fixture boundary (2026-12-06):** authenticated E2E tenants now
use `AGENT_ENV=test`; the validated per-tenant ForgeProof retention policy is
passed into its verifier. Source-free Closed-Loop presets are permitted only in
development/test with mock policy and fixture sandbox; authenticated development
traffic outside that fixture remains held, and source-bound runs still require
exact evaluation and retention grants.

**ADR-244 complete cleanup-history pagination (2026-12-07):** owner history
routes now expose bounded cursor pages over an append-only snapshot, with the
cursor scoped to the tenant and target. The API returns a snapshot count and
rejects pagination when the ledger changes; the retry CLI walks every page,
enforces page/attempt bounds, checks target identity and uniqueness, and only
reports a complete history after the retrieved count matches the snapshot.
OpenAPI, the owner runbook, and static retention pins now describe this path.
This closes the local 20-entry operator visibility gap; it does not replace
restore reconciliation or external provider deletion evidence.

**ADR-245 retry-to-ledger reconciliation (2026-12-07):** apply mode in the
cleanup retry CLI now captures the immutable attempt ID and event digest from
the withdrawal response, then requires exactly one matching record in the
fully paginated ledger snapshot before it writes a report. A successful HTTP
status without durable matching history is an error. Reports include the
reconciled attempt ID, digest, and ledger status; this verifies local recording
only and does not attest to deletion outside the platform.

**ADR-246 owner-configured cleanup-history retention (2026-12-07):** the
cleanup ledger now accepts only explicit per-tenant audit horizons. New events
carry a deadline and opaque target-scope digest; legacy records with no
deadline remain immutable. The owner purge path removes only expired,
digest-verified completed pairs and retains immutable digest-only tombstones.
Paginated history reports and cursor-binds the purged count and identity digest.
No hosted default is set, and account-owner approval remains necessary before
configuring the policy. M4/M5 evidence gates remain closed pending real,
independently reviewed field evidence.

**ADR-247 public product landing pages (2026-12-07):** a Signal Desk–styled
platform home and four product pages now lead into the existing authenticated
`/workspace` console. The static server supports browser deep links while
retaining API 404 behavior under `/v1`. The pages describe implemented product
flows and do not imply hosted qualification or external M5 acceptance.

**ADR-248 governance UI role disclosure (2026-12-07):** the no-store session
response reports whether the named operator has the configured purpose-grantor
role, and the governance page hides controls unless that capability is
explicitly true. The backend still enforces the role on each operation. API,
OpenAPI, desktop/mobile, theme, and real-API lifecycle tests cover the change;
this does not establish external authority or field readiness.

**ADR-249 runtime contextual privacy and data-flow egress guard (2026-12-07):**
Plane 1 adds a deterministic Contextual Integrity and PII/secret/quasi-identifier
egress scanner (`packages/plane1_execution/privacy_guard.py`) that emits
minimized, digest-only audit findings without echoing raw secrets or PII. This
is a repository-only software control; it does not establish external privacy
compliance or release held routes.

**ADR-250 `Pass^k` consecutive-run reliability and 3-tier evaluation pyramid (2026-12-07):**
Plane 2 adds a verification module (`packages/plane2_verification/reliability.py`)
computing `pass@k`, `pass^k`, and 3-tier pyramid metrics (deterministic code
checks, calibrated balanced-grader-correlation judge, and human UX review) while preserving
`external_m5_acceptance: "not_established"`. This is repository-only evidence
and does not establish hosted or partner acceptance.

**ADR-251 fail-closed WebMCP discovery manifest generator (2026-12-07):**
Plane 1 adds a static manifest generator
(`packages/plane1_execution/webmcp_manifest.py`) built directly from the
classified 99-operation hosted route matrix so held (`503`) routes are never
advertised as callable and zero tenant data is emitted. No new hosted HTTP
route is exposed, and existing hosted route holds remain unchanged.

**ADR-252 runtime privacy guard enforcement in Plane 1 monitor and dispatch (2026-12-07):**
`packages/plane1_execution/runtime_monitor.py` and
`packages/plane1_execution/tool_dispatch.py` now support live
`ContextualPrivacyGuard` egress auditing and deterministic redaction on tool
read outputs (`inspect_tool_output_egress`, `sanitize_observation_for_prompt`,
and `dispatch_reads(..., privacy_policy=...)`), emitting digest-only findings
with zero raw secret or PII echo while preserving backwards compatibility for
existing callers. This is a repository-only control; hosted route holds and
external compliance gates remain unchanged.

**ADR-253 `Pass^k` and 3-tier evaluation pyramid promotion gate (2026-12-07):**
Plane 3 adds `packages/plane3_flywheel/promotion_gate.py`, which refuses
candidate promotion when consecutive-run `pass^k`, calibrated judge balanced correlation,
defect recall, or zero-regression thresholds fail, while unconditionally pinning
`evidence_class: "repository_local_only"`, `external_m5_acceptance: "not_established"`,
and `hosted_release_authorized: false`.

**ADR-254 multi-product exact-token verifier outcome adapters (2026-12-07):**
Plane 3 adds fail-closed ForgeProof and CiteDesk verifier-outcome adapters
(`packages/plane3_flywheel/product_outcome_adapters.py`) enforcing tenant match,
non-withdrawn source-family membership, digest validation, and verified-only
checks. Hosted exact-token and RL routes remain held (`503`), and external provider
qualification remains open.

**ADR-255 cloud staging IaC kit and M4 field-evidence collector (2026-12-07):**
Adds a least-privilege GCP Cloud Run v2 + Cloud SQL PostgreSQL 17 RLS + Secret
Manager Terraform kit (`infra/cloudrun-postgres17/`, defaulting to
`AGENT_ENV=staging`, non-root `10001:10001`, TLS-only, and separated migrator
vs. runtime DB roles) plus a fail-closed mode-0600 M4 artifact inventory CLI
(`scripts/collect_m4_evidence.py`) that always keeps `m4_field_gate_cleared: false`
until external owner artifacts and distinct-reviewer signatures exist.

**ADR-256 W3C OpenTelemetry span recorder and cryptographic decision-replay bundle (2026-12-07):**
Adds pure-stdlib W3C TraceContext/OTLP-JSON span recording
(`packages/core/otel_trace.py`) with fail-closed secret-attribute redaction and
a cryptographic 5-link executive decision-replay bundle
(`packages/plane4_surface/decision_replay.py`) binding source span, policy,
privacy audit, verifier proof, human approval, and trace ID while pinning
`evidence_class: "repository_local_only"` and `external_m5_acceptance: "not_established"`.

**ADR-257 vLLM/SGLang HTTPS exact-token proxy adapter and hardened lightweight isolated virtual machine sandbox runner (2026-12-07):**
Adds an HTTPS-only vLLM/SGLang exact-token capture response parser
(`packages/plane2_verification/vllm_tito_proxy.py`, rejecting string-only or
missing word-choice probability payloads) and a fail-closed container and isolated virtual machine builder
and red-team policy matrix (`packages/plane1_execution/microvm_sandbox.py`,
enforcing `--network=none`, `--read-only`, `--cap-drop=ALL`, non-root
`10001:10001`, zero host env passthrough). Both pin `live_*_qualification: false`
until owner-provisioned live qualification is completed.

**ADR-258 trace-guided GEPA best trade-off frontier prompt evolution engine (2026-12-07):**
Adds `packages/plane3_flywheel/gepa_evolver.py`, performing deterministic
reflective prompt mutation and multi-objective best trade-off frontier selection gated
directly by ADR-253 (`Pass^k`, calibrated balanced-correlation judge, defect recall, and
zero regressions) while pinning `external_m5_acceptance: "not_established"` and
`hosted_release_authorized: false`.

**ADR-259 executive decision-replay UI component (2026-12-07):**
Adds the read-only Signal Desk–styled `apps/web/src/DecisionReplay.tsx`
component displaying the 5-link cryptographic replay chain, OTel span latency
and saved prompt math breakdown, and an explicit repository/synthetic preview banner
without relaxing any hosted `503` route hold.

**ADR-260 full-stack vertical wiring for Decision Replay and GEPA `Pass^k` evolution (2026-12-07):**
Mounts `GET /v1/governance/decision-replay/{run_id}` (`apps/api/decision_replay.py`,
stitching live `AgentSpanRecorder`, `ContextualPrivacyGuard`, and
`build_decision_replay_bundle`) and `POST /v1/flywheel/fast-loop/evolve`
(`apps/api/fast_loop.py`, running `evolve_and_gate_candidate` under ADR-253
`Pass^k` + balanced-correlation gates), wires both into `DecisionReplay.tsx` and
`FastLoopStudio.tsx` in the ScottyStudio workspace, syncs OpenAPI, and adds
cross-viewport Playwright E2E (`apps/web/e2e/vertical_wiring.spec.ts`). Both
endpoints declare `Cache-Control: no-store` and remain fail-closed (`503`-held)
in staging and production (`101` classified operations, `69` held, `0` findings);
external M4/M5 gates remain open.

**ADR-261 production-grade Signal Desk Console v2 (2026-12-07):**
Upgrades the React 19 console with route-level `React.lazy` + `Suspense`
code-splitting, a persistent `TrustStatusBar` (tenant, role, live kill-switch
posture, `69/101 held · fail-closed`, and M4/M5 status), a keyboard-first `⌘K`
`CommandPalette`, per-panel `PanelBoundary` error isolation with native `503`
`HostedGateNotice` UX, and zero-dependency inline SVG `ReliabilityGauges`
(labeled `external_m5_acceptance: not_established`), verified across 4
viewport/theme Playwright E2E projects (`apps/web/e2e/console_v2.spec.ts`).
Hosted route holds (`503`) and external M4/M5 field gates remain unchanged.

**ADR-262 `signal-desk-ui` (`86c6dbc7`) component & operator board adoption (2026-12-07):**
Upgrades the pinned self-contained source snapshot in `apps/web/src/signal-desk-ui/`
from `e9efdd91` to `86c6dbc7` (42 zero-external-dep files covering tokens,
`Button`, `StatusTag`, `Cards`, `Dialog`, `IconButton`, `admin/ConsentLedgerTable`,
`agent/Approve`, and `apps/ConflictBoard`), upgrades `TrustStatusBar.tsx` to
native Signal Desk primitives, and mounts lazy-loaded `SignalDeskBoards.tsx`
(Consent Ledger, Scoped Approval Diff, and Side-by-Side Conflict Picker) in
ScottyStudio with 4-viewport Playwright E2E (`apps/web/e2e/signal_desk_boards.spec.ts`).
Hosted `503` route holds and external M4/M5 field gates remain unchanged.

**ADR-263 unified `/library` 5-course studio and time-travel decision replay (2026-12-07):**
Adds a build-time static knowledge indexer (`scripts/build_knowledge_index.py` →
`apps/web/src/generated/knowledge-index.json`, indexing 5 courses, 43 validated
MML briefs, and 16 deterministic Zero-GPU labs), mounts the lazy-loaded
Signal Desk `/library` route (`apps/web/src/KnowledgeLibrary.tsx` with 4-plane
filtering, 3-layer MML + revealable transfer rubrics, Zero-GPU labs, and
Durable Laws vs. Hacks matrix), upgrades `DecisionReplay.tsx` with a turn-by-turn
timeline scrubber and synthetic privacy redaction diff, and verifies both across
4 viewport/theme Playwright E2E projects (`apps/web/e2e/knowledge_library.spec.ts`).
No hosted API routes are modified; hosted `503` holds and external M4/M5 gates
remain unchanged.

**ADR-264 Signal-Desk Constellation OS — 3-Lens Frontier Atlas, Interactive Zero-GPU Playground, Active Mastery Studio & Visual Trace DAG (2026-12-07):**
Adds a deterministic constellation indexer (`scripts/build_constellation_index.py` →
`apps/web/src/generated/constellation-index.json`, indexing 93 Frontier Signal
Atlas 3-Lens trends across 20 themes and 28 courses / 461 briefs mapped across
the 6 Fundamental Limits), mounts three lazy-loaded Signal Desk studio modules
inside `/library` (`ConstellationAtlas.tsx` interactive SVG graph + 3-Lens board,
`ZeroGpuPlayground.tsx` 4 browser-native deterministic SVG simulators, and
`MasteryWorkbench.tsx` localStorage self-grading + Course × Limit mastery
heatmap), upgrades `DecisionReplay.tsx` with a clickable 5-node Visual Trace DAG
SVG, synthetic exact-token telemetry strip, and `/library` concept deep-links, and
verifies all four waves across 4 viewport/theme Playwright E2E projects
(`apps/web/e2e/constellation_studio.spec.ts`). No hosted API routes are
modified; hosted `503` holds and external M4/M5 gates remain unchanged.

**ADR-265 Mini-Frontier-Lab (`arXiv:2612.17333v1`) anti-rerun pivot guard, stage-gate contract & 5× rerun-trap simulator (2026-12-11):**
Adds `packages/plane3_flywheel/pivot_guard.py` (`AntiRerunPivotGuard` enforcing
forced fresh-context structural pivots after `patience_cap` stalled reruns and
`ChainOfEnvironmentsGate` enforcing SHA-256 checkpoint + structured notes +
per-capability floor gates to block silent-zero stage collapses), integrates an
optional backward-compatible `pivot_guard` hook into `gepa_evolver.py` with unit
tests (`tests/unit/test_pivot_guard.py`), adds Zero-GPU Simulator #5 (`5× Rerun
Trap vs. Forced-Pivot`) in `ZeroGpuPlayground.tsx` and Durable Law #9 in
`docs/vision/durable-laws-vs-hacks.md` / `KnowledgeLibrary.tsx`, and refreshes
`constellation-index.json` to 94 SHA-256-pinned Frontier trends (including
`recursive-self-improvement-mfl-pivot-gap`). No hosted API routes are modified;
hosted `503` holds and external M4/M5 gates remain unchanged.

**ADR-266 Single-Writer / Multi-Reader topology guard, Dual-Ledger orchestration & 95-trend Constellation Atlas (2026-12-11):**
Introduces Dual-Ledger orchestration (`TaskLedger` + `ProgressLedger` with
stall-triggered outer-loop replanning), `SingleWriterTopologyGuard` (serialized
write ownership, parallel read-only intelligence fan-out, and zero-shared-context
review isolation), and typed stateful `HandoffRoutine` contracts; adds Durable
Law #10 (`Single-Writer / Multi-Reader Context Topology`) grounded in Cognition,
Anthropic, Microsoft Research (*Magentic-One*), OpenAI (*Routines and Handoffs*),
and xAI (*Grok 4.20 In-Model Multi-Agent*) to `docs/vision/durable-laws-vs-hacks.md`
and `KnowledgeLibrary.tsx`; and refreshes `constellation-index.json` to 95
SHA-256-pinned Frontier trends (including
`multi-agent-single-writer-dual-ledger-and-in-model-swarms`). No hosted API
routes are modified; hosted `503` holds and external M4/M5 gates remain unchanged.

**ADR-272 Hexagonal zero-coupling boundary completion & Zero-GPU Simulator #6 (Single-Writer vs. Parallel Swarm) (2026-12-13):**
Completes strict hexagonal inward-only boundaries across `packages/` (zero
`packages/* -> apps.*` coupling) and adds Zero-GPU Simulator #6
(`sim-swarm-topology`: `Single-Writer vs. Parallel Swarm (ADR-266)`, limit
`information`) in `apps/web/src/ZeroGpuPlayground.tsx`, grounded in Cognition
(*Don't Build Multi-Agents* / *What's Actually Working*), Anthropic (*Multi-Agent
Research System*), and `ADR-266` (`SingleWriterTopologyGuard`), with live
sliders (`Parallel Agents`, `Shared-State Coupling`, `Read-Only Research Fan-Out
Bonus`), a zero-dependency SVG chart, updated `KnowledgeLibrary.tsx` tab count
(`Interactive Lab Playground (6)`), and Playwright E2E coverage in
`apps/web/e2e/constellation_studio.spec.ts`. No hosted API routes are modified;
hosted `503` holds and external M4/M5 gates remain unchanged.

**ADR-273 Interactive Swarm Governance Control Plane, Live Blueprint Telemetry & 4-Viewport E2E (2026-12-13):**
Adds lazy-loaded `apps/web/src/SwarmGovernancePanel.tsx` inside ScottyStudio
(`Swarm Governance Control Plane (ADR-265/266)`) providing a zero-external-dep
3-tab workbench (`Anti-Rerun Pivot Guard`, `Single-Writer Topology Guard`, and
`Dual-Ledger Orchestrator`) with an explicit ADR-238 `repository_local_only`
honesty strip mirroring `packages/plane3_flywheel/{pivot_guard,dual_ledger}.py`,
updates `apps/web/src/PlatformBlueprint.tsx` with modular API routers
(`apps/api/routers/*`), dedicated worker split (`scripts/run_worker.py`), live
`TenantConcurrencyBulkhead` middleware, and the `0`-violation hexagonal AST
modularity gate (`ADR-271/272`), and verifies all 3 governance tabs across all 4
viewport/theme Playwright projects (`apps/web/e2e/swarm_governance.spec.ts`). No
hosted API routes are modified; hosted `503` holds and external M4/M5 gates
remain unchanged.

**ADR-275 Unified Proof-Carrying Swarm Runtime & Verified Blueprint Proof Sheet (`DWG AOS-SWM-01`) (2026-12-13):**
Publishes deterministic SHA-256-sealed swarm benchmark proof bundles
(`apps/web/src/generated/swarm-benchmark-proof.json`, `repository_local_only`,
`external_m5_acceptance: not_established`) covering ADR-265/266 anti-rerun pivot
guards, single-writer/clean-reviewer topology isolation, and stage-gate floor
enforcement; upgrades `/platform` (`apps/web/src/PlatformBlueprint.tsx`) with
Section 4 (`DWG AOS-SWM-01`, `.guide-sheet` + `TitleBlock`) displaying the 3/3
verified scenario proof cards and 1-click links to ScottyStudio and the Zero-GPU
Swarm Simulator; and extends `apps/web/e2e/platform_blueprint.spec.ts` to verify
`DWG AOS-SWM-01` and all 3 scenarios at `1440px` and `390px` with zero horizontal
overflow. No hosted API routes are modified; hosted `503` holds and external
M4/M5 gates remain unchanged.



