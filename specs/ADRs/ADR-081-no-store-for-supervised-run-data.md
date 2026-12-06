# ADR-081: Prevent caching of supervised run data

## Status

Accepted

## Context

The generic run journal contains tenant task text, supervision events, proof
payloads, and proposed rules. Hosted requests are held by the purpose gate, but
local and development run responses could still be cached. The stream response
used `Cache-Control: no-cache`, which permits storage subject to revalidation.

## Decision

- Apply `Cache-Control: no-store` to all `/v1/runs` operations, including event
  streams and handled errors.
- Apply the same response policy to proxy execution, evaluation scoring, and
  skill ablation because those operations can expose tenant payloads or results.
- Declare the successful run response headers in the generated API schema.
- Keep all hosted run, proxy, evaluation, and ablation operations held. This
  change does not add purpose grants or qualify the generic run lifecycle.

## Consequences

- Browsers and intermediaries must not retain supervised run content from local
  or development responses.
- The hosted hold remains fail-closed and continues to return `no-store`.
- Purpose-bound run persistence, retention, and revocation remain separate M3
  work; no hosted authorization is implied.
