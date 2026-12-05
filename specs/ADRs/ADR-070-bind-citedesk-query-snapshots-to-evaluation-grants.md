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
snapshot digest before evaluating. That check and an append-only per-use receipt
are committed atomically. Each receipt retains only tenant, grant ID, operation,
snapshot digest, and authorization time; it never stores the prompt, corpus, or
query result. Changing the question, corpus, or hop bound invalidates the grant.
Withdrawal or expiry blocks the next request. The only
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
- Per-use receipts are tenant-isolated and immutable, with a deadline derived
  from explicit per-tenant `PURPOSE_CONSENT_USE_RETENTION_DAYS` configuration.
  Missing policy fails query authorization closed. The owner purge command is
  dry-run by default, deletes only expired rows, and writes an immutable digest
  tombstone. Restore quarantine applies the same expiry check before access is
  released and blocks on missing or malformed deadlines. Tenant offboarding
  removes receipt rows and tombstones only inside its separately authorized
  full-tenant erasure transaction. Grant withdrawal does not erase receipts
  early.
- This does not establish partner authority, hosted service qualification,
  customer-data readiness, or external deletion.
- Receipts prove authorization dispatch only, not successful query completion,
  correctness, source authority, or external provider behavior.
- Database purge does not delete external backups, logs, exports, or copies; the
  owner must reconcile those stores under the same retention decision.
