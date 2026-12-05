# ADR-017: Capability-Gated Inference and Sandbox Adapters

- **Status:** Proposed
- **Date:** 2026-12-03
- **Related:** ADR-009, ADR-013, ADR-014, packages/core/policy.py

## Context

Hosted inference and remote code execution are needed beyond local fixtures. “OpenAI-compatible” does not guarantee exact sampled token IDs, aligned log probabilities, tokenizer revision, or sequence-extension semantics. Retokenizing returned text fabricates training provenance. Local Docker is not automatically a hardened multi-tenant boundary.

## Decision

Define versioned adapter contracts and negotiate capabilities before a run. A TITO response records provider/model identity, tokenizer identity, exact prompt and output IDs, aligned sampling log probabilities, finish reason, usage, and request ID when supported. The proxy caps prompt length at 131,072 tokens and streams provider JSON with a 1 MiB response limit. Validate alignment and cardinality. Retries preserve request identity and distinguish repeated provider work from a new sample.

The first HTTP adapter contract is deliberately narrow: `GET /v1/capabilities` returns provider, model, sampling checkpoint, tokenizer revision, and boolean support for exact prompt IDs, exact sampled IDs, aligned logprobs, request IDs, and idempotent retries. `POST /v1/completions` accepts prompt token IDs and sampling parameters with an `X-Request-ID` and matching `Idempotency-Key`; the response must echo that ID and tokenizer revision and include exactly one completion choice, usage counts matching the exact prompt/output ID arrays, finish reason, and aligned sampling logprobs. The API negotiates at startup from `TITO_UPSTREAM_URL` and optional `TITO_UPSTREAM_API_KEY`. Staging and production require HTTPS. Capability claims are provider assertions until verified with a live qualification suite; mock contract tests alone do not qualify a provider.

The native vLLM endpoint does not itself establish durable idempotency. `apps/api/vllm_tito_shim.py` is the adapter boundary: it writes a tenant-scoped request intent before dispatch, persists the normalized exact-token response before returning it, replays stored successes for identical inputs, and rejects any pending/ambiguous identity rather than dispatching it twice. It pins and verifies the model exposed by `/v1/models`, stores completion output under PostgreSQL RLS, requires `max_tokens` from 1 through 2,048, forces one completion and logprobs, and clears cached outputs under tenant-specific `TITO_PROVIDER_RETENTION_DAYS` while retaining a tombstone. A crash between dispatch and result persistence is unresolved and must never be auto-retried against the model server. Named operators authenticate through `TITO_SHIM_OPERATOR_KEYS` (`Authorization: Bearer` plus `X-Operator-ID`) to inspect minimized status metadata, abandon an ambiguous request, and record a distinct operator's review. Abandonment records operator, reason, and time and clears response payloads. A `dispatching` request can be abandoned only after 15 minutes; succeeded or fresh requests cannot be abandoned. A second named operator submits an evidence digest and a `provider_not_dispatched` or `provider_copy_deleted` disposition; this marks local reconciliation only and leaves `external_deletion_verified` false. It does not assert whether the provider executed the call, establish external deletion, or authorize a new sample. Tenant deletion must first revoke credentials and then erase these rows along with the rest of its retained data.

Providers without exact sampled IDs and required probabilities may serve ordinary inference but cannot enter a TITO-required path or training corpus. Record the limitation explicitly. Never reconstruct token IDs by retokenizing text. Provider settings stay behind adapters and credentials remain in the host-side proxy.

Sandbox adapters expose tenant/run identity, image digest, filesystem and egress policy, CPU/memory/time bounds, secret boundary, artifact collection, and destruction receipt. Local subprocess stays the offline verifier. Docker remains development-only unless its deployment profile is hardened and reviewed. The Modal candidate requires an explicit `MODAL_ENVIRONMENT`, a SHA-256-pinned `MODAL_IMAGE_REF`, and an App name; it tags each provider sandbox with hashed tenant/run identity, blocks all outbound networking, requests 0.25 CPU/256 MiB with hard limits of 1 CPU/1 GiB, and terminates the sandbox in a `finally` block with `wait=True`. ForgeProof proof evidence includes an execution receipt with sandbox ID, environment, pinned image reference, hashed tenant/run tags, output/program hashes, exit status, configured limits, timestamps, and termination confirmation. These settings and receipts implement auditable controls, not proof of the provider boundary. A remote provider such as Modal is enabled only after hostile-code, timeout, egress, credential, cleanup, artifact-integrity, and provider-receipt checks pass against a live workspace. Candidate processes never receive raw provider/customer credentials. Until that qualification exists, staging and production reject both ForgeProof verification endpoints and ForgeProof product runs with HTTP 503; setting `AGENT_SANDBOX=modal` alone is not evidence that the provider path is safe.

Provide local Compose for API and PostgreSQL. Render is the first maintained cloud target, using the same Dockerfile and Alembic migration script. Keep the migration role separate from the runtime role, restrict secrets to the release command, and require the API role to be non-superuser without `BYPASSRLS`. Pin base image tags and resource/health limits, make migration a controlled release step, separate readiness/liveness, and exclude secrets from source/build contexts. Deployment remains unqualified until live HTTPS smoke and restore evidence exist.

Live smoke verifies deployed HTTPS and authentication only. It does not prove TITO fidelity, sandbox isolation, workflow correctness, or commercial readiness.

## Consequences

- Provider support is a capability matrix, not a compatibility-name claim.
- Some inference providers are ineligible for learning until provenance is available.
- Exact hosted TITO may require a serving stack with token-ID extensions.
- Meaningful isolation increases sandbox cost and operational complexity.
- One maintained cloud target is preferable to several unverified manifests.

## Acceptance gates

1. Contract tests cover TITO-capable, text-only, malformed alignment, mismatched usage counts, invalid choice cardinality, timeout retry with the same idempotency key, oversized response rejection, and redacted client errors. Live qualification additionally verifies provider claims against observed requests and responses.
2. Exact IDs and log probabilities survive proxy ingestion without retokenization.
3. Chosen sandbox passes hostile-code, resource, egress, credential, cleanup, and artifact-integrity checks.
4. Compose and cloud use identical application and migration artifacts.
5. Live smoke passes on deployed HTTPS without exposing secrets.
