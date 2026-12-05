# ADR-070: Bind CiteDesk query snapshots to evaluation grants

## Status

Accepted

## Context

CiteDesk `/query` can evaluate caller-supplied documents, while the previous
grant check covered only the document snapshot. The prompt and hop limit also
change the evaluated operation, and custom prompts over the default corpus were
not grant-bound. The broad hosted purpose hold kept this route unavailable even
when exact evaluation grants were active.

## Decision

Add `POST /v1/citedesk/pilot/query/prepare`, a tenant-authenticated, non-persistent
preparation route. It normalizes optional source documents and returns a
canonical digest over the exact question, normalized corpus, and hop bound. The
question is limited to 4,096 characters; a corpus is limited to 100 documents
and 10 MB. The response requires only an evaluation grant because query
processing is deterministic, local, and non-persistent.

The `/query` route checks that the supplied grant is active, tenant-scoped,
purpose `evaluation`, and bound to the exact source reference and prepared
snapshot digest before evaluating. Changing the question, corpus, or hop bound
invalidates the grant. Withdrawal or expiry blocks the next request. The only
no-grant query is the unchanged checked-in synthetic demo question against the
fixed synthetic corpus. Preparation and query responses carry
`Cache-Control: no-store`; all other CiteDesk operations remain held by the
hosted purpose gate.

## Consequences

- Staging and production may run the bounded query workflow only under its
  exact active evaluation grant, with no external provider dispatch or durable
  source retention.
- The query matrix covers missing, wrong-purpose, wrong-source, changed-prompt,
  and withdrawn grants, plus the fixed synthetic demo path.
- This does not establish partner authority, hosted service qualification,
  customer-data readiness, or external deletion.
- The route returns only request-derived authorization fields and records no
  per-grant query-use receipt; durable access auditing remains an open M3 task.
