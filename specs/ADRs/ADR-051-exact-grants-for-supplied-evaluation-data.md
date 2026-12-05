# ADR-051: Exact evaluation grants for supplied scoring data

- **Status:** Accepted
- **Date:** 2026-12-05
- **Related:** ADR-019, ADR-023, ADR-050

## Context

`/v1/evals/score` and `/v1/skills/ablate` accept caller-provided labels,
predictions, family names, and candidate outputs. Hosted requests are already
held at 503, but local route behavior did not bind those inputs to the
tenant-scoped purpose ledger. A tenant authentication token alone does not
establish authorization to evaluate a particular data snapshot.

## Decision

When either route receives supplied evaluation data, it requires an active
tenant-scoped `evaluation` grant whose source reference matches the request and
whose source digest matches the canonical request payload after schema defaults
are applied. The digest excludes only `source_ref` and
`evaluation_grant_id`; the canonical JSON uses sorted keys, compact separators,
and UTF-8 with Unicode characters unescaped, then SHA-256. For ablation, the
digest includes the candidate predictions and skill slug. Responses include the
source reference, digest, and evaluation purpose and set `Cache-Control: no-store`.
Missing, expired, withdrawn, wrong-purpose, cross-tenant, or
mismatched grants fail closed.

The no-body `/v1/skills/ablate` path continues to use the repository's fixed
synthetic fixture in local development. Staging and production continue to
return 503 for both operations. Grant records remain operator attestations;
they do not establish partner authority or legal consent.

## Consequences

- Supplied evaluation labels and predictions can no longer be scored locally
  without an exact, active evaluation binding.
- Grant creation requires the caller to hash the canonical normalized request
  payload, excluding the two binding fields. Model defaults are included.
- These checks do not enable hosted evaluation, learning, or promotion, and do
  not independently validate the external agreement reference.

## Verification

Integration coverage verifies missing-grant rejection, exact digest acceptance,
payload mutation rejection, withdrawal rejection, response no-store behavior,
and the local synthetic fixture path. Existing hosted route matrix tests retain
the 503 expectation. No partner or customer data is used.
