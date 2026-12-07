# ADR-121: Bound model-ingestion request bodies before parsing

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-053, ADR-055, ADR-115, ADR-116, ADR-120

## Context

Pydantic field and canonical-payload limits apply after ASGI has received and
FastAPI has parsed the request body. They do not prevent large request bodies
from being buffered before validation. This matters for token captures, provider
completions, upstream ingest, and training requests that may include a bounded
VaultOps snapshot.

## Decision

Use ASGI receive-counting middleware to cap raw request bytes before model
parsing. The main API caps six TITO capture/completion paths, `/v1/rl/jobs`, and
CiteDesk query, policy, verification, and persisted-evidence snapshot paths at
16 MiB. The standalone vLLM shim caps `/v1/completions` at 2 MiB. The middleware
checks `Content-Length` early and independently counts received chunks, so
missing or understated lengths cannot bypass the limit. Oversized requests
receive `413` with `Cache-Control: no-store`.

CI audits the middleware path inventory, configured byte limits, live and
checked-in 413 contracts, and no-store headers. Self-hosted reverse proxies
must apply a limit at or below the application boundary; managed platform edge
buffering remains a separate owner-verification item.

## Consequences

- Oversized model-ingestion, evaluation-snapshot, and persisted-evidence bodies
  stop before JSON parsing, provider dispatch, or application persistence.
- A request below the byte cap still must satisfy exact-purpose grants, model
  constraints, and retention rules.
- This does not establish limits or buffering behavior at an external platform
  edge.
