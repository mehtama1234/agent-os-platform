# ADR-116: Bind standalone TITO captures to governed training

- **Status:** Accepted; local VaultOps verified-only SFT ingestion, transactional job admission, dispatch revalidation, and typed checkpoint lineage implemented; external qualifications and hosted release remain held
- **Date:** 2026-12-06
- **Related:** ADR-052, ADR-053, ADR-054, ADR-055, ADR-056, ADR-098

## Context

Standalone `tito_turns` rows are captured under exact inference,
provider-processing, and retention grants. RL training currently consumes
tenant-journal run records under a separate exact training grant and does not
read the standalone turn table. Run-ID equality cannot prove that a particular
turn was used by a verifier-checked outcome, and the turn capture alone does
not establish a reward or label. Directly admitting these rows to training
would bypass both outcome provenance and the existing checkpoint lineage
contract.

## Decision

Keep standalone TITO captures unavailable to governed training until a durable
training-source manifest binds all of the following:

1. The exact tenant, TITO run ID, turn index, canonical payload digest, and
   capture schema/version.
2. The exact verifier-backed outcome source reference, digest, verifier
   identity/version, and verified outcome used to derive the training signal.
3. Separate active `training` and `retention` purpose grants over the canonical
   combined source snapshot. Existing inference, provider-processing, and
   capture-retention grants do not imply permission to retain a derived training
   artifact.
4. The exact source-family registration digest and product member identity,
   record digest/version, and source ref/digest, when family-bound; a matching
   family identifier alone is not source authority.
5. The exact TITO source and outcome bindings propagated into the training job,
   checkpoint, holdout/evaluation receipt, and any promoted release record.

The verifier-backed outcome receipt and its registered family parent are
distinct records. The manifest binds the receipt's own identity/digest/verifier
and separately binds the exact parent family member (product, record identity,
digest/version, and optional source identity). The outcome and parent must
belong to the same product. This allows a per-case outcome receipt to resolve
to its sealed cohort member without requiring every case receipt to be a
separate source-family registration.

At job creation, dispatch, checkpoint publication, evaluation, and prediction,
recheck both the training grant and the current TITO/outcome bindings. Withdrawal
or expiry of the training, inference, provider-processing, or retention grant;
source-family withdrawal; turn purge; outcome mutation/revocation; or digest
mismatch invalidates the complete derived job, checkpoint, holdout result, and
release state. Persist digest-only invalidations and preserve no-replay
tombstones. Restore quarantine must apply the same checks before runtime
access. Legacy captures without this complete binding remain review-only and
must not be inferred from a matching tenant or run ID.

## Implementation sequence

1. Define the immutable Pydantic contract and canonical authorization digest
   that bind exact turns to verifier-backed outcomes, exact optional family
   registration identity, and separate training and retention grant IDs. The
   model is implemented in
   `packages/plane3_flywheel/tito_training.py`; it includes exact capture-grant
   IDs, the `tito-turn.v1` schema binding, and a point-in-time preparation
   validator. That validator checks payload run/turn identity against the row
   key and validates the stored tokens, log probabilities, masks, and lineage
   against the shared `TITOTurn` contract before accepting a source reference.
   Family-bound outcomes name their parent family member separately from the
   receipt that carries the verified outcome.
2. Persist the manifest in `TitoTrainingSourceStore` with PostgreSQL RLS and
   SQLite parity. A permanent, immutable identity row binds the manifest ID to
   its authorization digest; payload purge atomically writes a digest-only
   tombstone and removes the readable manifest. Both databases require the
   matching tombstone before manifest deletion, and PostgreSQL blocks updates
   and deletes of those tombstones. The owner-approved database offboarding
   transaction explicitly disables and restores these guards before tenant-wide
   erasure. Purpose-grant withdrawal and
   source-family withdrawal now invoke that purge. Owner retention dry-run/apply
   also purges expired manifests and manifests with inactive capture, training,
   or retention grants. The store does not authorize training use.
3. The store-level `register` method requires point-in-time validation
   dependencies and refuses unresolved manifests. The tenant-authenticated
   `/v1/rl/tito-training-sources` endpoint now wires registration to the current
   VaultOps finance-outcome receipt from its immutable store; it does not accept
   an operator-asserted label and remains hosted-held. Other product outcome
   resolvers remain open. `validate_for_preparation` resolves stored turn
   digests, capture-grant bindings, separate training and retention grants, and
   the exact registered parent family member independently from the outcome
   receipt. Registration repeats grant, capture, and family checks under row
   locks in the manifest insertion transaction, so withdrawal cleanup cannot
   miss a late manifest. `TitoTrainingSourceStore.admit_job` now locks and
   revalidates stored manifests, exact turns, grants, and family bindings,
   invokes a same-transaction outcome verifier, inserts one use receipt per
   exact grant, and creates the initial RL job row in the same database
   transaction. It binds receipt IDs and source digests to a stable job-intent
   digest for idempotent retries. The RL route now calls this primitive for
   local verified-only SFT. It rechecks the manifest, grants, current outcome,
   and exact use receipts before dispatch and checkpoint publication. Hosted
   staging and production retain their fail-closed gate. TITO requests require
   a caller-provided stable request ID; an identical retry returns the existing
   job and a duplicate admission detected in the store does not start a second
   trainer.
4. The first VaultOps outcome mapping is deliberately limited to masked SFT:
   `verified` produces a positive supervised example with weight 1.0;
   `unresolved`, `reversed`, and `not_verified` are excluded, never converted
   into negative examples. Turns are stitched in manifest order within each
   `run_id`; episodes from different runs are not combined into a GRPO sibling
   group. GRPO remains unsupported until comparative reward semantics and
   grouping are defined. This mapping and episode builder is wired to local SFT
   ingestion; it is not a GRPO reward definition.
5. Extend training jobs and checkpoint lineage to consume those manifests while
   preserving the existing journal-source path. New journal-backed checkpoint
   sources now carry the explicit `journal_run` source kind, and old checkpoint
   records retain their historical meaning when that field is absent. Do not
   alias a TITO manifest to a journal `run_id`: checkpoint sources need a typed
   source kind plus the manifest ID/authorization digest, exact turn payload digests and capture
   grants, training and retention grant IDs, outcome receipt digest, and family
   registration digest. Define algorithm-specific outcome-to-reward mapping
   and grouping before admitting samples; the verified-only VaultOps SFT rule
   above does not define GRPO reward semantics. Recheck the full binding before dispatch
   and checkpoint publication; a point-in-time source resolver is not an
   execution grant. The current RL flow trains recorded samples before its
   final job insert, while fresh sampling persists an initial `sampling` job
   before dispatch. TITO admission now writes the first durable job/use
   transition atomically and requires the recorded use receipt in checkpoint
   lineage. The interrupt route recognizes an unfinished admitted TITO job;
   its journal revision change prevents a stale training result from replacing
   the owner's stop decision.
   The current job revalidator handles `tito_manifest` as a separate source
   kind, validates the full manifest/use binding, and propagates the
   authorization, exact turns, grants, outcome receipt, family registration,
   and use receipt IDs into checkpoint lineage. Journal records keep their
   existing source path.
6. Extend turn/outcome revocation, retention purge, restore quarantine, and
   provider-deletion worklists to invalidate every dependent artifact before
   source payload deletion. Keep a digest-only job dependency index so a
   manifest purge cannot erase the identity needed to find and invalidate its
   checkpoint and release state. Training invalidation evidence now records a
   typed source kind, source identity, optional retention-grant ID, and a digest
   over the complete binding alongside the legacy journal source column. Prior
   rows migrate as `journal_run`; typed identities use the same namespaced key
   for insertion and retrieval, and idempotent retries reject a key already
   bound to different evidence. Purpose-grant withdrawal now directly matches
   TITO training, retention, and capture grants and also revalidates every
   affected job, so loss of a VaultOps outcome grant triggers local job and
   checkpoint scrubbing. Dispatch and checkpoint revalidation also verifies
   every purpose-use receipt's stored retention deadline; an expired or
   malformed receipt blocks the job even if its source manifest remains
   within retention. Source-family withdrawal matches the typed TITO
   family identity as well as product record IDs. The checkpoint deletion
   worklist contract is unchanged; external checkpoint deletion remains
   unverified. PostgreSQL restore quarantine runs purpose-use receipt and TITO
   manifest reconciliation before job evaluation, then removes jobs whose
   manifest, verified outcome, receipts, family state, or typed checkpoint
   lineage no longer matches. Restore also retries release cleanup for older
   revoked-job tombstones that lack the cleanup marker, so an interrupted
   earlier purge cannot leave routing references behind. Unresolved restore
   lineage keeps runtime access closed. Live revocation and restore quarantine
   reject malformed release records, digest-only purge tombstones, and routing
   state; live cleanup reports exhausted CAS retries as failure, and a versioned
   cleanup marker causes
   legacy tombstones to be reconciled under the fail-closed rules before restore
   access is released. Live cleanup gathers all dependent identifiers and
   scrubs routing state before tombstoning release evaluations, preserving the
   source references needed to retry an interrupted cleanup.
7. Keep hosted TITO and RL routes held until route-matrix coverage, external
   inference/provider qualification, retention approval, and deletion evidence
   independently justify release.

## Consequences

- Existing journal-backed training remains unchanged.
- Standalone TITO captures registered against a current VaultOps finance
  receipt can enter local verified-only masked SFT under exact grants and
  durable use receipts. Hosted TITO/RL remains held pending external evidence.
- A completed local integration would establish software lineage only; it would
  not establish provider capability, source authority, independent outcomes,
  or external deletion.

## Acceptance

- Exact `(tenant, run, turn, payload digest)` bindings cannot be confused by
  run-ID reuse, altered payloads, or cross-tenant rows.
- Training and retention each require a distinct active grant for the canonical
  combined source snapshot and a verifier-backed outcome reference.
- Every derived artifact carries the exact source set and is invalidated when
  any source, outcome, grant, or family binding becomes inactive or changes.
- Expiry, withdrawal, partial failure, and restore quarantine leave no readable
  stale payload, reusable identifier, or publishable checkpoint.
- Hosted route release, provider qualification, and M5 eligibility remain
  separate evidence gates.

## Capture size boundary

Persisted TITO token sequences are bounded at 131,072 items per sequence, in
line with the provider completion prompt limit. Upstream-ingest payloads are
canonicalized as sorted compact UTF-8 JSON and rejected above 10,500,000 bytes;
the API contract documents this model-level limit. These checks bound accepted
capture data after request parsing. A separate 16 MiB ASGI receive cap covers
the six TITO capture and completion JSON endpoints before model parsing, with a
no-store 413 contract response; deployment ingress limits remain an additional
control. The standalone vLLM shim applies its existing 2 MiB request cap while
receiving the body, before JSON parsing, and declares its no-store 413 response.
The same 16 MiB pre-parse cap protects `/v1/rl/jobs`, which can carry registered
TITO source selections and a bounded VaultOps evaluation snapshot.
Capture preparation and recording also share aligned output-token,
finite nonpositive log-probability, and loss-mask checks, so preparation cannot
issue grants for structurally invalid turn arrays. Token IDs and masks require
strict nonnegative/binary integer inputs; turn indexes and policy versions also
require strict integers, preventing coercion from booleans or floating-point
values before digesting.
