# External Dependencies: Where to Get Them

Decision memo — 4 December 2026

This note turns the M2/M4 external blockers into specific acquisition paths. It distinguishes software candidates from evidence: a vendor's documented feature is a reason to qualify it, not proof that this deployment passes our gates.

## Recommended first stack

| Need | First path | Where it comes from | What we must still do |
|---|---|---|---|
| HTTPS API and PostgreSQL | Render Blueprint already in `render.yaml` | Create a Render account, create a Blueprint from `mehtama1234/agent-os-platform`, provision its declared PostgreSQL and web service | Put generated tenant/runtime secrets in the Render service environment, deploy the reviewed branch, run HTTPS smoke, and perform a hosted backup/restore rehearsal |
| Exact-token inference | vLLM native TITO endpoint on a dedicated GPU deployment | Deploy vLLM on RunPod using the [vLLM RunPod guide](https://docs.vllm.ai/en/stable/deployment/frameworks/runpod/) | Deploy the new repo shim with a pinned model/tokenizer; verify observed IDs/logprobs and retry semantics against a live endpoint; record latency and cost |
| Untrusted code execution | Existing Modal sandbox adapter as a qualification candidate | Create a Modal workspace and deploy the sandbox app; Modal documents gVisor isolation and outbound policies | Configure deny-by-default egress, resource/time bounds, image identity, tenant/run IDs and artifact receipts; execute hostile-code, credential, timeout and cleanup qualification before enabling production |
| First partner evidence | Warm introductions to subscription-business support and finance operators; use Support Driven and implementation partners | [Support Driven](https://www.supportdriven.com/), [Zendesk partner directory](https://www.zendesk.com/marketplace/partners/), and [Stripe partner ecosystem](https://stripe.com/partners) are concrete discovery channels | Recruit three qualified businesses; get named support + finance owners and written permission for minimized, redacted paired support/billing exports; run consecutive read-only studies with independent adjudication |

## Why vLLM + RunPod is the first inference path

The current `HttpTitoProxy` expects `/v1/capabilities` and `/v1/completions` with exact prompt IDs, exact generated IDs, aligned sampling logprobs, request identity and retry claims. The official vLLM TITO endpoint is a closer fit than a generic OpenAI-compatible chat endpoint: it accepts prompt token IDs and returns generated token IDs, per-token logprobs, finish reason, usage, request identity, and prompt token IDs. vLLM also documents deployment on RunPod. Sources: [vLLM TITO API](https://docs.vllm.ai/en/stable/serving/online_serving/token_in_token_out/) and [vLLM on RunPod](https://docs.vllm.ai/en/stable/deployment/frameworks/runpod/).

The repo now contains `apps/api/vllm_tito_shim.py`, a compatibility service for the native route. vLLM's documentation describes request IDs but does not establish durable duplicate suppression. The shim therefore persists request ID + input hash + exact response in shared PostgreSQL, replays only a stored successful result, and never reruns a pending or ambiguous request. Its cache is tenant-RLS protected and clears generated output after the configured retention period while preserving a no-resample tombstone. Contract tests pass; this is adapter software evidence only. A live qualification run must inspect real responses, test timeout/retry behavior, and freeze the model/tokenizer revision before deployment credentials are populated. For a managed alternative, Thinking Machines' Tinker SDK documents `SampledSequence.tokens` and `logprobs`; it would need its own adapter and documented idempotency qualification rather than pretending to be OpenAI-compatible ([Tinker API types](https://github.com/thinking-machines-lab/tinker/blob/main/docs/api/types.md)).

## Where each credential/configuration comes from

1. **Render:** create a Blueprint from this repository and enter only generated values in the Render dashboard's environment page. The repository's deployment guide lists `APP_DATABASE_PASSWORD`, `DATABASE_URL`, `AGENT_TENANT_KEYS`, reviewer/release-operator mappings and optional SLO thresholds. Keep `TITO_UPSTREAM_URL` and `TITO_UPSTREAM_API_KEY` unset until live inference qualification. Render's docs explain that Blueprint `sync: false` values are supplied during setup or from the dashboard; do not commit secrets ([Render environment variables](https://render.com/docs/configure-environment-variables)).
2. **RunPod/vLLM:** create an account and GPU endpoint/pod, pin the vLLM image and model, and place its API credential in the host-side secret manager. Set `TITO_UPSTREAM_URL` to the deployed shim and `TITO_UPSTREAM_API_KEY` to the shim secret; set the shim's `TITO_VLLM_UPSTREAM_URL`, required production `TITO_VLLM_API_KEY`, model identity, tokenizer revision, sampling checkpoint, and retention map. The model credential stays in the shim, not the API's TITO client or sandbox.
3. **Modal:** create a workspace and scoped deployment credential for the host-side sandbox adapter. Modal sandboxes default to no inbound access and block reserved/private destinations, but public outbound is allowed unless constrained. Use an explicit deny-all outbound policy (or `block_network=True`) for ForgeProof's no-network tests; qualify actual resource limits and destruction. See [Modal sandbox networking](https://modal.com/docs/guide/sandbox-networking) and [outbound policies](https://modal.com/docs/guide/outbound-policies).
4. **Design partners:** start with a narrow segment: subscription software businesses where support handles billing promises and finance owns the billing source of truth. Ask support operations leaders and finance/revenue-operations owners for a 30-minute workflow walk-through, then request only a small, redacted, consecutive paired export under an agreed data-use/retention plan. Support Driven is a customer-support community; Zendesk and Stripe partner directories provide implementation partners who already work with the target systems. These channels create introductions; they do not substitute for partner consent or signed study terms.

## Acquisition sequence and stop conditions

1. **Now:** create the Render Blueprint and provision staging with generated secrets. Keep live writes disabled. The current Codex Cloud runtime has no deployment source binding, secrets, or service URL; its port-3000 preview is unrelated and cannot host this pilot.
2. **In parallel:** deploy the implemented vLLM shim and a pinned model on RunPod only after a cost ceiling and model license are recorded. Qualification must demonstrate exact token preservation and real retry behavior before setting production provider variables.
3. **In parallel:** qualify Modal with the adversarial sandbox matrix in ADR-017. If any boundary (egress, credentials, cleanup, artifact integrity) cannot be demonstrated, keep ForgeProof production-disabled and select a stronger isolation provider.
4. **Partner discovery:** target ten qualified introductions to secure three studies. For each, record the named support owner, finance adjudicator, eligible-case volume, data authority, current control, willingness to share minimized exports, and budget owner. Do not upload customer material to this repository or use it for cross-tenant learning without separate consent.
5. **Advance only on evidence:** a running URL is not deployment readiness; API docs are not provider qualification; vendor sandbox claims are not threat-model evidence; conversations are not partner studies. The M2/M4 gates in the roadmap remain the acceptance criteria.

## Current facts from this session

- `render.yaml` already declares the Render web service and PostgreSQL database. This is enough to create the stack, not enough to deploy it without an account and secret values.
- The managed Codex Cloud environment is running but has no source configuration, runtime variables, secrets, or hosted pilot endpoint. Its generic port-3000 preview is not the deployment target.
- The repository has a Modal adapter and fail-closed production guards, but no hostile-code qualification record.
- The TITO proxy has mock contract coverage, but no live inference endpoint or adapter qualification record.
- The native vLLM adapter shim and durable response cache now have contract tests and a Render service definition; live GPU service, database-backed PostgreSQL qualification, retention configuration, and provider evidence remain open.
- No partner contacts, data grants, paired exports, adjudicated cohorts, or commercial outcomes are recorded in the repository. They must come from real operator introductions and partner authorization.

## Latest local validation

After adding the shim, the local SQLite-backed suite passed 201 tests with the PostgreSQL-only test skipped; the full suite against disposable PostgreSQL 17 passed 202 tests, including the new RLS/idempotency integration. The isolated adapter/store suite passed; dry-run smoke passed; Playwright passed all 40 cases; the frontend build, Render YAML parse, Compose config, non-root Docker build, and `git diff --check` passed. No live vLLM deployment qualification has occurred. The shim now includes an authenticated operator inspect/abandon path with an audit trail and no-resample tombstones; hosted provider/retention rehearsal remains open.

See [the production roadmap](PRODUCTION-NORTH-STAR-AND-EXECUTION-ROADMAP.md), [ADR-017](../../specs/ADRs/ADR-017-inference-and-sandbox-adapters.md), and the [deployment runbook](../deployment/SELF-HOSTED-COMPOSE-AND-RENDER.md).
