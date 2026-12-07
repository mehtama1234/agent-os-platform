"""Fail-closed WebMCP discovery manifest generator (ADR-251).

Generates a read-only, zero-tenant-data `/.well-known/mcp.json`-compatible
discovery manifest directly from the classified hosted route matrix.

Critical Invariant (Fail-Closed Hosted Gate Preservation):
    - NEVER advertises any `held: True` (or non-explicitly-`False`) operation as
      a callable tool.
    - Reports `held_operations_count` as a summary integer only; held route
      paths are excluded from `callable_tools`.
    - Declares `"hosted_gate_policy": "fail_closed_503"`,
      `"tenant_data_included": false`, and
      `"external_qualification": "not_established"`.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
import hashlib
import json
import re
from typing import Any

EXCLUDED_CLASSIFICATIONS: frozenset[str] = frozenset({"held", "unclassified"})
READ_ONLY_METHODS: frozenset[str] = frozenset({"GET", "HEAD", "OPTIONS"})


def _slugify_tool_name(method: str, path: str) -> str:
    normalized_path = re.sub(r"[^a-z0-9]+", "_", path.lower()).strip("_")
    return f"{method.lower()}_{normalized_path}" if normalized_path else method.lower()


def _infer_requires_auth(row: Mapping[str, Any]) -> bool:
    explicit = row.get("requires_auth")
    if isinstance(explicit, bool):
        return explicit

    live_codes = row.get("live_response_codes")
    contract_codes = row.get("contract_response_codes")
    observed_codes: set[str] = set()
    for code_list in (live_codes, contract_codes):
        if isinstance(code_list, Sequence) and not isinstance(code_list, (str, bytes)):
            for code in code_list:
                observed_codes.add(str(code))

    if observed_codes:
        return "401" in observed_codes

    # Fail closed if auth metadata is absent.
    return True


def _is_held_row(row: Mapping[str, Any]) -> bool:
    if row.get("held") is not False:
        return True
    classification = str(row.get("classification", "")).strip()
    if not classification or classification in EXCLUDED_CLASSIFICATIONS:
        return True
    return False


def build_webmcp_manifest(
    matrix_rows: Sequence[Mapping[str, Any]] | None = None,
    *,
    environment: str = "staging",
    service_name: str = "agent-os-platform",
) -> dict[str, Any]:
    """Build a fail-closed, zero-tenant-data WebMCP discovery manifest.

    If `matrix_rows` is omitted, loads the live classified route matrix via
    `scripts.audit_hosted_route_matrix.build_report(environment)`.
    """
    if matrix_rows is None:
        from scripts.audit_hosted_route_matrix import build_report

        report = build_report(environment)
        rows: Sequence[Mapping[str, Any]] = report["routes"]
    else:
        rows = matrix_rows

    held_count = 0
    callable_tools: list[dict[str, Any]] = []
    callable_classification_counts: dict[str, int] = {}

    for row in rows:
        if _is_held_row(row):
            held_count += 1
            continue

        method = str(row["method"]).upper()
        path = str(row["path"])
        classification = str(row["classification"])
        requires_auth = _infer_requires_auth(row)

        callable_classification_counts[classification] = (
            callable_classification_counts.get(classification, 0) + 1
        )
        callable_tools.append(
            {
                "name": _slugify_tool_name(method, path),
                "method": method,
                "path": path,
                "classification": classification,
                "requires_auth": requires_auth,
                "read_only": method in READ_ONLY_METHODS,
            }
        )

    callable_tools.sort(key=lambda item: (item["path"], item["method"]))

    manifest: dict[str, Any] = {
        "schema_version": "webmcp-discovery/v1",
        "well_known_path": "/.well-known/mcp.json",
        "service": service_name,
        "environment": environment,
        "read_only_discovery": True,
        "hosted_gate_policy": "fail_closed_503",
        "tenant_data_included": False,
        "external_qualification": "not_established",
        "total_operations_count": len(rows),
        "held_operations_count": held_count,
        "callable_tools_count": len(callable_tools),
        "callable_classification_counts": dict(
            sorted(callable_classification_counts.items())
        ),
        "callable_tools": callable_tools,
    }
    return manifest


def serialize_webmcp_manifest(manifest: Mapping[str, Any]) -> str:
    """Serialize manifest deterministically for `/.well-known/mcp.json`."""
    return json.dumps(manifest, indent=2, sort_keys=True) + "\n"


def manifest_sha256(manifest: Mapping[str, Any]) -> str:
    """Return deterministic SHA-256 digest of the canonical manifest JSON."""
    canonical = json.dumps(manifest, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
