# ADR-248: Expose purpose-grant capability to the governance UI

- Status: Accepted
- Date: 2026-12-07

## Context

The governance UI showed purpose-grant and source-family controls to every
authenticated tenant operator. The backend correctly rejected callers that
were not listed in `AGENT_PURPOSE_GRANTORS`, but the UI learned this only after
an attempted operation failed.

## Decision

Add `can_manage_governance` to the no-store `GET /v1/session` response. It is
true only for a named, non-blind operator present in the current tenant's
configured purpose-grantor list. The response schema is part of the checked-in
OpenAPI contract.

Render governance controls only when the capability is explicitly `true`. A
signed-in user without the role receives an explanatory status and a link back
to the workspace. Missing capability data fails closed in the UI.

The session field is presentation state, not an authorization token. Every
purpose-grant and source-family route continues to enforce its existing
`purpose_grantor` dependency, so stale or forged client state cannot authorize
an operation. Blind reviewers are always reported as unable to manage
governance.

## Consequences

Authorized operators reach the controls directly; other signed-in operators
receive a clear explanation before attempting an operation. Integration and
browser tests cover configured and unconfigured operators, including the
no-store response and absence of protected API calls. This improves local UI
authorization clarity without changing hosted purpose gates or establishing
external owner authority.
