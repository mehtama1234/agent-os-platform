# ADR-084: Continue independent cleanup after purpose withdrawal

## Status

Accepted

## Context

Purpose-grant withdrawal is persisted before its dependent artifacts are
cleaned. The cleanup spans several independent stores: TITO, CiteDesk,
Closed-Loop, review events, ForgeProof, VaultOps, and training jobs. An exception
in one component could previously stop the request before later components
were attempted, leaving a partially applied revocation fanout with no consistent
response that named the failure.

## Decision

Run each cleanup component independently after the grant is withdrawn. Catch
component failures, continue the remaining fanout, return HTTP 202, and identify
the affected component names in `X-Cleanup-Needs-Review-Components`. Existing
per-product review counts and digests remain available. A cleanup result that
reports unresolved lineage also returns 202 and identifies that component.

Withdrawal remains idempotent. Repeating the same grant withdrawal request
replays each applicable cleanup against the already-withdrawn grant, allowing
transient failures to be retried. A successful HTTP response is not sufficient
evidence of cleanup; operators must check the component review indicators.

## Consequences

One failing store no longer prevents independent local stores from being
cleaned. The API exposes retryable component names without returning artifact
IDs or source payloads. This does not provide scheduled retries or prove
provider-side, backup, log, or export deletion; those remain separate operational
and external-evidence gates.
