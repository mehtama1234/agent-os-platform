"""Unit tests for ADR-251 fail-closed WebMCP discovery manifest generator."""

from __future__ import annotations

import json

from packages.plane1_execution.webmcp_manifest import (
    build_webmcp_manifest,
    manifest_sha256,
    serialize_webmcp_manifest,
)
from scripts.audit_hosted_route_matrix import build_report


def test_live_route_matrix_manifest_excludes_all_held_routes() -> None:
    report = build_report("staging")
    assert report["findings"] == []

    manifest = build_webmcp_manifest(environment="staging")
    assert manifest["schema_version"] == "webmcp-discovery/v1"
    assert manifest["well_known_path"] == "/.well-known/mcp.json"
    assert manifest["read_only_discovery"] is True
    assert manifest["hosted_gate_policy"] == "fail_closed_503"
    assert manifest["tenant_data_included"] is False
    assert manifest["external_qualification"] == "not_established"

    # Live 101-operation matrix (after ADR-260): 69 held excluded, 32 non-held exposed.
    held_keys = {
        (row["method"], row["path"]) for row in report["routes"] if row["held"]
    }
    non_held_keys = {
        (row["method"], row["path"]) for row in report["routes"] if not row["held"]
    }
    assert manifest["total_operations_count"] == len(report["routes"]) == 101
    assert manifest["held_operations_count"] == len(held_keys) == 69
    assert manifest["callable_tools_count"] == len(non_held_keys) == 32
    assert len(manifest["callable_tools"]) == len(non_held_keys)

    advertised_keys = {
        (tool["method"], tool["path"]) for tool in manifest["callable_tools"]
    }
    assert advertised_keys == non_held_keys
    assert advertised_keys.isdisjoint(held_keys)

    for tool in manifest["callable_tools"]:
        assert set(tool.keys()) == {
            "name",
            "method",
            "path",
            "classification",
            "requires_auth",
            "read_only",
        }
        assert tool["classification"] not in {"held", "unclassified"}
        assert isinstance(tool["requires_auth"], bool)
        assert tool["requires_auth"] is True


def test_live_manifest_contains_zero_tenant_data_or_secrets_and_is_deterministic() -> None:
    manifest_a = build_webmcp_manifest(environment="staging")
    manifest_b = build_webmcp_manifest(environment="staging")

    assert manifest_a == manifest_b
    assert manifest_sha256(manifest_a) == manifest_sha256(manifest_b)

    serialized = serialize_webmcp_manifest(manifest_a)
    parsed = json.loads(serialized)
    assert parsed == manifest_a

    lowered = serialized.lower()
    for forbidden in (
        "tenant_id",
        "sk-",
        "bearer ",
        "ghp_",
        "akia",
        "private key",
        "api_key",
    ):
        assert forbidden not in lowered


def test_custom_matrix_rows_fail_closed_on_held_or_ambiguous_entries() -> None:
    rows = [
        {
            "method": "GET",
            "path": "/v1/public/status",
            "classification": "explicit_control",
            "held": False,
            "live_response_codes": ["200"],
            "contract_response_codes": ["200"],
        },
        {
            "method": "POST",
            "path": "/v1/control/action",
            "classification": "explicit_control",
            "held": False,
            "live_response_codes": ["200", "401"],
            "contract_response_codes": ["200", "401"],
        },
        {
            "method": "POST",
            "path": "/v1/control/no-codes",
            "classification": "explicit_control",
            "held": False,
        },
        {
            "method": "POST",
            "path": "/v1/held/route",
            "classification": "held",
            "held": True,
            "live_response_codes": ["503"],
        },
        {
            "method": "POST",
            "path": "/v1/missing-held-flag",
            "classification": "explicit_control",
        },
        {
            "method": "POST",
            "path": "/v1/unclassified-even-if-false",
            "classification": "unclassified",
            "held": False,
        },
    ]

    manifest = build_webmcp_manifest(matrix_rows=rows, environment="production")
    assert manifest["total_operations_count"] == 6
    assert manifest["held_operations_count"] == 3
    assert manifest["callable_tools_count"] == 3

    by_path = {tool["path"]: tool for tool in manifest["callable_tools"]}
    assert set(by_path.keys()) == {
        "/v1/public/status",
        "/v1/control/action",
        "/v1/control/no-codes",
    }
    assert by_path["/v1/public/status"]["requires_auth"] is False
    assert by_path["/v1/public/status"]["read_only"] is True
    assert by_path["/v1/control/action"]["requires_auth"] is True
    assert by_path["/v1/control/action"]["read_only"] is False
    # Missing response codes fail closed to requires_auth=True
    assert by_path["/v1/control/no-codes"]["requires_auth"] is True
