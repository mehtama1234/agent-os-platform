# ADR-053: Exact purpose grants for TITO completions

- **Status:** Accepted
- **Date:** 2026-12-05
- **Related:** ADR-017, ADR-019, ADR-047, ADR-054

## Context

The TITO completion endpoint sends prompt tokens and sampling parameters to a
qualified inference provider and durably captures its token-exact response.
The global staging/production 503 gate prevents hosted use, but local requests
had no request-time purpose authorization. Tenant authentication by itself does
not authorize inference, provider processing, or durable retention of an exact
provider request and response.

## Decision

`POST /v1/tito/completions/prepare` returns a SHA-256 digest of the exact
provider identity (provider, model, tokenizer revision, and sampling
checkpoint), prompt token IDs, sampling parameters, and policy version. It
returns only the source reference, digest, provider identity, and required
purposes; it sends no prompt to the provider. Canonical JSON uses sorted keys,
compact separators, and rejects non-finite values.

Before reading stored turns or dispatching a completion, `/v1/tito/completions`
requires active tenant-scoped grants for `inference`, `provider_processing`, and
`retention`. Each grant must match the exact source reference and digest
returned by the prepare operation. Successful results and idempotent retries
return the source binding and purpose-grant bindings and use `Cache-Control: no-store`.
A changed prompt or provider identity requires new grants. The whole
TITO namespace, including grant preparation, remains held at 503 in staging and
production.

## Consequences

- Provider calls and durable capture cannot start without all three exact
  grants.
- The grant ledger's source hash binds the token request and target provider,
  not the external agreement's legal validity.
- ADR-054 adds local purge of exact grant-bound turn/provider payloads on
  withdrawal and through the owner expiry sweep. Unbound capture/ingest rows and
  external provider copies, backups, logs, and exports remain outside that
  purge; hosted access stays disabled.

## Verification

Integration tests verify that the prepare route does not call the provider,
returns the exact digest and purpose set, rejects changed payloads before the
provider call, permits only matching active grants, records grant bindings on
the durable result, and rejects retries after withdrawal. OpenAPI parity and
the hosted route matrix include the prepare route and retain its 503 hold. Tests
use a synthetic provider adapter only.
