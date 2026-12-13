# Agent OS Platform — Unified Multi-Product Agentic Monorepo

One single home for **first-principles AI Agents research** (`knowledge/`), **Multi-Product Company Platform Vision & System Design** (`docs/vision/`), **executable contracts & red-green acceptance tests** (`specs/`), and the **4-Plane Agent OS + 4 Vertical Products** (`packages/`, `apps/`).

## Repository Map

### Run the local fixture platform

Use Python 3.12, Node 22.12+ and pnpm. Install dependencies and the browser once. Tests use local fixtures, SQLite and deterministic byte-token inference. Install the pinned Chromium headless shell with `pnpm --dir apps/web exec playwright install chromium --only-shell`.

```sh
uv sync --extra test
pnpm install
uv run uvicorn apps.api.main:app --host 127.0.0.1 --port 8000
# Second terminal
pnpm --dir apps/web dev
```

Open the local URL printed by Vite for the public platform landing page. Choose a product to read its landing page, then use **Open workspace** to reach `/workspace`, sign in with the configured tenant credential, and launch a fixture. VaultOps requires a block or an amount within the hard cap. Refreshing a workspace reopens its event journal. The [operating model](docs/vision/CROSS-PRODUCT-OPERATING-MODEL.md) describes the production design and cost assumptions.

The React console uses the Signal Desk UI design tokens and primary action
component from the pinned source snapshot in `apps/web/src/signal-desk-ui/`.
Its API client calls `/v1` on the same origin: Vite proxies that path to the
local FastAPI server, and the Docker image serves the built console beside the
API for production use. The public home is `/`; product pages are
`/products/forgeproof`, `/products/vaultops`, `/products/citedesk`, and
`/products/scottystudio`. `/workspace` hosts the authenticated console. The
same-origin static server falls back to the app entry point for these browser
routes while keeping unknown `/v1` requests as API 404 responses.

```sh
uv run pytest specs/acceptance/test_invariants.py
uv run pytest tests/
pnpm --dir apps/web build
pnpm --dir apps/web test:e2e
```

### VaultOps shadow pilot

Open **VaultOps → Shadow pilot**. Choose **Try sample exports**, or import redacted support and billing JSON snapshots and choose **Reconcile exports**. Expand a case under **Needs decision** for the source evidence and what to check. **Matched** shows closed support tickets whose promise agrees with successful provider refunds as of the snapshots. Customer receipt requires separate evidence.

Download the [ticket example](apps/web/public/shadow/tickets.json) and [billing example](apps/web/public/shadow/billing.json) as import templates. Each names its authenticated tenant, source and timezone-aware export time. Supply one latest row per merchant and source ID, timestamps with offsets and positive integer amounts in the currency’s minor unit. Use null for unavailable ticket charge, amount or claim references, and `unclear` for ambiguous promises. Include all related tickets and refunds in the merchant cohort, including failures and pending entries. Partial exports can hide related records.

The authenticated `POST /v1/vaultops/shadow/reconcile` accepts `{"tickets": <ticket export>, "billing": <billing export>}`. It compares records in memory and reads the tenant’s recorded reviews. The separate refund simulator runs the original golden fixture.

Expand a case and enter an operator name, decision and reason. **Keep in queue for follow-up** places it under **Needs decision**. **Mark review complete** moves it to **Reviewed** for the evidence shown. A new decision appends a revision, including when an operator reopens a review. Reimporting the same evidence restores its review state. Changed evidence requires a fresh assessment.

**View audit trail** works without reimporting files. Each tenant’s database keeps the server timestamp, self-reported operator name, decision, rationale, source references, snapshot times, flags and evidence fingerprint. Tenant credentials authenticate access; the name field is an operator attribution supplied by the reviewer. Full exports remain transient. `POST /v1/vaultops/shadow/cases/{case_id}/decisions` verifies the snapshots, evidence hash and expected revision before appending. `GET /v1/vaultops/shadow/audit` supports optional `case_id` and `before` filters. Recording a review has no support or billing connector side effects.

**Pilot scorecard** compares VaultOps’ original routing with the operator’s answer to **How should VaultOps have routed this case?** on each case in the current import. Operators can assess matched cases too, so a missed exception can enter the follow-up queue. Choose **Agreed**, **Wrong**, or **Needs assessment** to inspect the case, findings, and recorded rationale. Agreement and binary routing MCC use one latest assessment per case on identical evidence. The coverage count includes every imported case. Missing, uncertain, stale, and older decisions without a routing assessment stay visible for assessment. Closing a review and confirming a flag are independent decisions.

For authenticated individual attribution, set the tenant's value in `AGENT_TENANT_KEYS` to a mapping of operator names to distinct bearer credentials, for example `{"acme":{"Alex":"<alex-secret>","Sam":"<sam-secret>"}}`. VaultOps binds each decision to the name on the credential. The audit trail labels that attribution as authenticated. A shared tenant credential or demo session uses a self-reported name.

### VaultOps blinded comparison

The purpose-grant ledger is available at `/v1/consents/grants`; configure `AGENT_PURPOSE_GRANTORS` as a tenant-to-named-operator mapping to limit who may register or withdraw grants. Grants bind purpose to an opaque source reference and digest, agreement locator, grantor, and expiry. Staging and production fail closed with `503` across the VaultOps study, legacy shadow, and routing APIs; generic runs/proxy; trajectory/split stores; RL/TITO; Closed-Loop; Fast-Loop; CiteDesk; and ForgeProof pilot routes. Exact request-to-grant enforcement, retention, downstream revocation, and external deletion are incomplete. A ledger record does not itself establish legal consent or enable a partner pilot. See the [data retention and revocation inventory](docs/vision/DATA-RETENTION-AND-REVOCATION-INVENTORY.md) for stored-data scope and release evidence. For local fixture operation, configure distinct named operator credentials in `AGENT_TENANT_KEYS` and set `VAULTOPS_STUDY_REVIEWERS` to a tenant-to-reviewers mapping such as `{"merchant-a":["Sam"]}`. Each listed reviewer gets a dedicated adjudication workspace. Other named operators in that tenant can coordinate the study.

For a hosted M5 study, configure a distinct partner source-coverage owner in `VAULTOPS_COHORT_SOURCE_OWNERS`. That owner can attest the source query digest, evidence-manifest digest, consecutive method, source window, eligible denominator, and omission counts before sealing. The API checks arithmetic and records the attester; it does not verify the source system or independently prove denominator completeness.

1. In **VaultOps → Pilot comparison**, upload the two exports plus a protocol file containing the eligibility rule, cohort reference and recorded decisions from the existing workflow. The screen offers a synthetic protocol for the bundled sample exports. Click **Enroll cohort**.
2. Sign in as an independent reviewer. Select the study, reopen the original exports, and record a judgment and rationale for each case. The sources stay read-only.
3. As coordinator, refresh the counts, enter the reason for closing and select **Seal judgments and compare**. The report shows both workflows on the same adjudicated cases, unscored cases and available handling-time observations. Sealing is final.

See the [comparison protocol](specs/ADRs/ADR-007-blinded-pilot-comparison.md) for the evidence retained, reviewer restrictions and interpretation of results. The [design-partner quickstart](docs/partners/VAULTOPS-DESIGN-PARTNER-QUICKSTART.md) links qualification, consent, provisioning, read-only import, adjudication, cost reporting, and closeout in owner order; it currently describes a local/test workflow, not a hosted partner-ready service.

The company thesis and M0–M4 gates are in the [production north star and execution roadmap](docs/vision/PRODUCTION-NORTH-STAR-AND-EXECUTION-ROADMAP.md). The [VaultOps pilot runbook](docs/vision/VAULTOPS-PILOT-RUNBOOK.md) covers operating procedures; [Compose and Render deployment](docs/deployment/SELF-HOSTED-COMPOSE-AND-RENDER.md) describes the shared container, migration role, and readiness checks.

### Fresh product rollouts

In **ScottyStudio**, launch and verify a fixture, then select **Sample 8 groups of 64**. The job samples 512 one-token answers using the configured learner. The panel shows the behavior version, verified count and disposition of each group. A zero-variance group contributes no update. The job remains retrievable after a reload.

Before training, `GET /v1/runs/{id}` returns a `training_source_sha256` over the run fields used by the learner. A configured purpose grantor must create an active `training` grant with that exact digest and the run ID as `source_ref`; a grant for another digest or purpose does not authorize fitting. `POST /v1/rl/jobs` stores the grant and source lineage with the job. Expiry or withdrawal hides the derived checkpoint and prevents evaluation, release, and retraining. This is application-side invalidation; it does not delete a provider-side copy or hosted artifact, so hosted learning remains fail-closed. See [ADR-019](specs/ADRs/ADR-019-hosted-purpose-consent-gate.md).

For fresh rollouts, submit explicit tenant-owned `source_run_ids` and `fresh_rollouts` containing a 32-character lowercase hex `request_id`, `groups` (1–16) and an optional nonnegative `seed`. Set `group_size_g` (2–64) to bound the sibling count. Each selected source receives at least one group. The job ID is the request ID. Read `GET /v1/rl/jobs/{id}` to inspect recorded samples. Reuse the same request after a lost response. To stop an unfinished job from publishing, use `POST /v1/rl/jobs/{id}/interrupt`. The run receipts and read-only pilot records remain available. [Rollout design and recovery](specs/ADRs/ADR-006-fresh-product-rollouts.md)

### Configuration boundaries

| Setting | Behavior |
|---|---|
| `AGENT_TENANT_KEYS` | JSON mapping from tenant identifiers to high-entropy bearer credentials. Empty configuration enables the single loopback demo workspace. Set credentials and terminate HTTPS before exposing the service. |
| `DATABASE_URL` | Async SQLAlchemy URL. Defaults to a local SQLite journal. PostgreSQL uses `postgresql+asyncpg://`. Run state, events, proofs and turns commit under a tenant and revision check. |
| `AGENT_POLICY` | `mock`, `openai`, `anthropic` or `deepseek`. Hosted inference requires `<PROVIDER>_MODEL`, `<PROVIDER>_API_KEY` and an HTTPS `<PROVIDER>_TITO_URL` configured with the appropriate chat protocol. The serving gateway must capture and return the exact `tito` arrays defined by TITOTurn alongside its native response. A text-only chat response cannot supply that evidence. |
| `AGENT_SANDBOX` | `fixture` uses an isolated Python interpreter in a fresh temporary directory for the shipped, allowlisted regression only. `modal` uses a network-blocked disposable container and requires `MODAL_APP` and operator-side Modal credentials. |
| `AGENT_TRAINER` | `offline` trains a small categorical byte-token model. `tinker` selects the LoRA learner using operator-side Tinker credentials. Install live dependencies with `uv sync --extra live --extra test`. |

Configure variables in the host environment, or pass an environment file through the process launcher. Live credentials belong only in host services. VaultOps uses a reversible ledger simulation. Extending the local runner to accept arbitrary Python would require an OS-level sandbox.

In development and test, send a tenant-authenticated `POST /v1/rl/jobs` with explicit `source_run_ids`, matching `tenant_id` and `base_model`, and the desired `algorithm`. Review the result at `GET /v1/rl/jobs/{job_id}`. Jobs report insufficient samples or zero reward variance without manufacturing a checkpoint. Source selection authorizes reuse within that tenant. The job records its candidate in the tenant journal. In staging and production, training and checkpoint scoring return `503`: the purpose-grant ledger exists, but the route does not yet bind source-run identities and digests to active training and evaluation grants or propagate withdrawal to derived jobs/checkpoints. If an old checkpoint remains active, routing predictions use deterministic rules without calling it. Do not send partner data to learning workflows before that enforcement gate exists. See [ADR-019](specs/ADRs/ADR-019-hosted-purpose-consent-gate.md) for the fail-closed decision and re-enable criteria.

To compare a candidate with its base, include `holdout_run_ids` in the same request. Choose verified runs from a different product because each current adapter has one golden fixture family. The job freezes the selected turn and proof digests before fitting. Its `holdout` report identifies both checkpoints and records negative log likelihood in nats per reference action token. Offline, the baseline is the byte learner’s initial uniform distribution. The report identifies those weights separately from the mock policy that captured the trace. A negative `candidate_minus_baseline_nll` means the candidate assigned higher average log probability to those reference tokens. This measures imitation on the selected traces. Deployment decisions also require independent behavioral outcomes and safety checks.

In the VaultOps **Pilot scorecard**, open **Compare a candidate checkpoint** to train on a verified run from another product and evaluate the saved weights on the current import. API callers can send the same exports under `vaultops_evaluation` in the training request. Before fitting, the server freezes current operator judgments and records exclusions for missing, uncertain or stale reviews. The configured sampler receives structural case facts. It compares the conditional probabilities of two permitted routing decisions and sends ties to review. The job retains both scores, token IDs and per-case decisions. Its report compares the candidate and the existing VaultOps rules against the same operator judgments, including missed exceptions, unnecessary flags and MCC. The offline byte learner ignores context, so it will route every case the same way. The scorecard makes that limitation visible. Evaluation has no effect on the queue or source systems.

**Deployed routing** in the VaultOps pilot shows the active tenant checkpoint’s recommendations for an import, with the reconciliation rules as fallback. To grant release authority, configure named credentials in `AGENT_TENANT_KEYS` and set `VAULTOPS_RELEASE_OPERATORS` to a tenant-to-names map such as `{"acme":["Alex"]}`. A release operator can evaluate a saved job on a fresh reviewed import, inspect its scores, and explicitly promote it. Use the same evaluation ID after a sampler interruption. Rollback uses the active evaluation ID. Revoke a checkpoint by job ID or withdraw a training source by run ID. Each change requires a reason and the current state revision. The API operations live under `/v1/vaultops/routing`. [Release criteria and recovery](specs/ADRs/ADR-004-vaultops-routing-releases.md)

For training, the inference gateway must attach an explicit `policy_version` and a `lineage` object to each captured TITO turn. Supply the provider, immutable base checkpoint, tokenizer revision, and the checkpoint used for sampling. The deterministic mock records these values locally. Earlier captures remain available for supervision and evaluation. Set `TINKER_BASE_CHECKPOINT` and `TINKER_TOKENIZER_REVISION` to the intended learner deployment's pinned identities before selecting Tinker. The trainer checks the capture against both pins before allocating a client. A job's `source_manifest` records the run, capture identities, digests of the journaled turns and proof, and whether the episode contributed a nonzero masked update. GRPO also checks the sampling checkpoint against the job's checkpoint for that version at consumption.

Cross-product trajectory proposals use `POST /v1/trajectories`; inspect one with `GET /v1/trajectories/{trajectory_id}` and revoke it with `POST /v1/trajectories/{trajectory_id}/revoke`. `GET /v1/trajectories/{trajectory_id}/integrity` currently checks only a tenant-owned ScottyStudio run-journal record, matching its run identity, canonical document digest, and revision. Other product references report `unavailable`. A `matched` result confirms stored-record identity only; it does not establish semantic truth, consent, authority, independent adjudication, or evaluation/training eligibility, which remain false.

- **`AGENTS.md`** — Master Codex engineering standard and 6 Non-Negotiable Architectural Invariants.
- **`CODEX-PROMPT.md`** — Ready-to-paste master kickoff prompt for Codex (Stage A: Deepen Vision → Stage B: Build End-to-End).
- **`docs/vision/`** — [PLATFORM-NORTH-STAR.md](docs/vision/PLATFORM-NORTH-STAR.md), [PRODUCT-PORTFOLIO.md](docs/vision/PRODUCT-PORTFOLIO.md), [SYSTEM-DESIGN-BACKEND.md](docs/vision/SYSTEM-DESIGN-BACKEND.md), [SYSTEM-DESIGN-FRONTEND.md](docs/vision/SYSTEM-DESIGN-FRONTEND.md), [CODEX-HANDOFF-SPEC.md](docs/vision/CODEX-HANDOFF-SPEC.md), [durable-laws-vs-hacks.md](docs/vision/durable-laws-vs-hacks.md).
- **`specs/`** — `contracts/` (OpenAPI 3.1 + SSE, Proof-Bundle and VaultOps pilot economics ledger JSON Schemas), `fixtures/` (4 offline golden product fixtures), `acceptance/test_invariants.py` (red-green pytest harness), `ADRs/`, `goals/`, and `EXTENSION-GUIDE.md`.
- **`knowledge/`** — Curated, lightweight agentic course research (`cmu-11768/`, `stanford-cs146s/`, `stanford-cs329a/`, `stanford-cs329z/`, `google-advent-of-agents/`) — add future agentic courses here instead of creating new repos.

## The Four North-Star Products on One 4-Plane Substrate
1. **ForgeProof** — Verified Software Factory (*immutable test cages + minimal diffs + PR Proof Bundles*).
2. **VaultOps** — Safe Enterprise Operations / CUA (*API-first + hybrid DOM/visual fallback + zero-secret credential proxies*).
3. **CiteDesk** — Evidence-Pinned Deep Research Desk (*multi-hop retrieval + SHA-256 claim-to-span verification + PDR/RTV*).
4. **ScottyStudio** — Agentic Eval, Harness Opt & Async RL Flywheel (*TITO proxy SDK + macro-MCC + bounded-staleness Async GRPO*).
