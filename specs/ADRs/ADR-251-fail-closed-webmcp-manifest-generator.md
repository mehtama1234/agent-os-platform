# ADR-251: Fail-closed WebMCP discovery manifest generator

- Status: Accepted
- Date: 2026-12-07

## Context

External agent clients and discovery tools increasingly expect a
`/.well-known/mcp.json`-compatible capability manifest. Generating such a
manifest naively from OpenAPI routes would advertise held hosted routes that
intentionally fail closed with `503` in staging and production, or risk
exposing tenant-specific configuration.

## Decision

Add a deterministic, read-only manifest generator in
`packages/plane1_execution/webmcp_manifest.py` (`build_webmcp_manifest`,
`serialize_webmcp_manifest`, and `manifest_sha256`) backed directly by the
classified hosted route matrix (`scripts/audit_hosted_route_matrix.py`) or an
explicitly supplied `matrix_rows` sequence.

The generator enforces fail-closed hosted gate preservation:
- Any operation where `held` is not explicitly `False`, or whose classification
  is `held` or `unclassified`, is excluded from `callable_tools`.
- Held routes are summarized only as an integer `held_operations_count` so held
  route paths are never advertised as callable tools.
- Each exposed non-held operation includes only its deterministic tool name,
  HTTP `method`, `path`, `classification`, `requires_auth` boolean, and
  `read_only` boolean.
- The manifest explicitly declares `"hosted_gate_policy": "fail_closed_503"`,
  `"tenant_data_included": false`, and
  `"external_qualification": "not_established"`.

## Consequences

Agent discovery consumers can inspect the exact non-held control and public
surface without weakening the fail-closed hosted route gate or leaking tenant
identifiers or secrets. Unit tests verify live parity against the 99-operation
route matrix (67 held excluded, 32 non-held exposed), fail-closed handling of
ambiguous rows, and absence of tenant data. This adds a local manifest
generator without changing `apps/api/main.py`, altering hosted `503` gates, or
establishing external qualification.
