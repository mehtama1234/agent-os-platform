"""Emit a contract-checked hosted API route-classification matrix."""

from __future__ import annotations

import argparse
import ast
import json
import os
from pathlib import Path
import sys
import tempfile
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
METHODS = {"get", "post", "put", "patch", "delete"}
ENVIRONMENT_KEYS = (
    "AGENT_ENV",
    "DATABASE_URL",
    "AGENT_TENANT_KEYS",
    "FORGEPROOF_RETENTION_DAYS",
    "PRODUCT_ARTIFACT_RETENTION_DAYS",
    "PURPOSE_CONSENT_USE_RETENTION_DAYS",
    "CITEDESK_ARTIFACT_KEY",
    "PILOT_SLO_THRESHOLDS",
    "PILOT_SLO_ALERT_WEBHOOKS",
    "VAULTOPS_STUDY_RETENTION_DAYS",
    "VAULTOPS_AUDIT_PAGE_SIZE",
    "VAULTOPS_STRIPE_RESTRICTED_KEY",
    "VAULTOPS_STUDY_REVIEWERS",
    "VAULTOPS_FINANCE_ADJUDICATORS",
    "VAULTOPS_COHORT_SOURCE_OWNERS",
    "VAULTOPS_RELEASE_OPERATORS",
    "AGENT_PURPOSE_GRANTORS",
    "TITO_UPSTREAM_URL",
    "TITO_UPSTREAM_API_KEY",
)


def _load_api_surface():
    """Import the route registry with isolated development configuration."""
    previous = {key: os.environ.get(key) for key in ENVIRONMENT_KEYS}
    try:
        with tempfile.TemporaryDirectory(prefix="agentos-route-matrix-") as temp_dir:
            os.environ.update(
                {
                    "AGENT_ENV": "development",
                    "DATABASE_URL": f"sqlite+aiosqlite:///{temp_dir}/routes.sqlite3",
                    "AGENT_TENANT_KEYS": "{}",
                    "FORGEPROOF_RETENTION_DAYS": "{}",
                    "PRODUCT_ARTIFACT_RETENTION_DAYS": "{}",
                    "PURPOSE_CONSENT_USE_RETENTION_DAYS": "{}",
                    "PILOT_SLO_THRESHOLDS": "{}",
                    "PILOT_SLO_ALERT_WEBHOOKS": "{}",
                    "VAULTOPS_STUDY_RETENTION_DAYS": "90",
                    "VAULTOPS_AUDIT_PAGE_SIZE": "100",
                    "VAULTOPS_STUDY_REVIEWERS": "{}",
                    "VAULTOPS_FINANCE_ADJUDICATORS": "{}",
                    "VAULTOPS_COHORT_SOURCE_OWNERS": "{}",
                    "VAULTOPS_RELEASE_OPERATORS": "{}",
                    "AGENT_PURPOSE_GRANTORS": "{}",
                }
            )
            for key in (
                "CITEDESK_ARTIFACT_KEY",
                "VAULTOPS_STRIPE_RESTRICTED_KEY",
                "TITO_UPSTREAM_URL",
                "TITO_UPSTREAM_API_KEY",
            ):
                os.environ.pop(key, None)
            from apps.api.main import (
                HOSTED_ROUTE_CONTROL_ALLOWLIST,
                HOSTED_ROUTE_EXACT_PURPOSE_CONTROLS,
                HOSTED_ROUTE_PREPARATION_ONLY,
                HOSTED_SYNTHETIC_ROUTES,
                app,
                hosted_purpose_consent_required,
                route_requires_no_store,
            )

            # The route metadata is materialized by OpenAPI and does not need
            # the temporary database after the application has been created.
            return (
                app.openapi(),
                hosted_purpose_consent_required,
                route_requires_no_store,
                {
                    "synthetic_fixture": HOSTED_SYNTHETIC_ROUTES,
                    "exact_purpose": HOSTED_ROUTE_EXACT_PURPOSE_CONTROLS,
                    "prepare_only": HOSTED_ROUTE_PREPARATION_ONLY,
                    "explicit_control": HOSTED_ROUTE_CONTROL_ALLOWLIST,
                },
            )
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def _dynamic_control(method: str, path: str) -> str | None:
    if method == "POST":
        if path.startswith("/v1/trajectories/") and path.endswith("/revoke"):
            middle = path[len("/v1/trajectories/") : -len("/revoke")]
            if middle and "/" not in middle:
                return "revocation_control"
        if path.startswith("/v1/rl/jobs/") and path.endswith("/interrupt"):
            middle = path[len("/v1/rl/jobs/") : -len("/interrupt")]
            if middle and "/" not in middle:
                return "interrupt_control"
    return None


def _operations(schema: dict[str, Any]) -> set[tuple[str, str]]:
    return {
        (method, path)
        for path, item in schema.get("paths", {}).items()
        for method in item
        if method in METHODS
    }


def _header_declares_no_store(schema: dict[str, Any], header: object) -> bool:
    """Resolve a local OpenAPI header reference and require a fixed no-store value."""
    if not isinstance(header, dict):
        return False
    reference = header.get("$ref")
    if reference is not None:
        prefix = "#/components/headers/"
        if not isinstance(reference, str) or not reference.startswith(prefix):
            return False
        header = schema.get("components", {}).get("headers", {}).get(
            reference.removeprefix(prefix)
        )
        if not isinstance(header, dict):
            return False
    value_schema = header.get("schema")
    return isinstance(value_schema, dict) and value_schema.get("const") == "no-store"


def build_report(environment: str) -> dict[str, Any]:
    live, requires_hold, requires_no_store, explicit = _load_api_surface()
    contract = yaml.safe_load(
        (ROOT / "specs/contracts/openapi.yaml").read_bytes()
    )
    live_operations = _operations(live)
    contract_operations = _operations(contract)
    findings = []
    rows = []
    configured_classes: dict[tuple[str, str], list[str]] = {}
    for classification, operations in explicit.items():
        for method, path in operations:
            configured_classes.setdefault((method.upper(), path), []).append(
                classification
            )
            if (method.lower(), path) not in live_operations:
                findings.append(
                    f"{classification} classification has no live route: {method} {path}"
                )
            if (method.lower(), path) not in contract_operations:
                findings.append(
                    f"{classification} classification has no contract operation: {method} {path}"
                )
    for (method, path), classifications in sorted(configured_classes.items()):
        if len(classifications) > 1:
            findings.append(
                f"route has overlapping explicit classifications: {method} {path} "
                f"({', '.join(sorted(classifications))})"
            )
    citedesk_tree = ast.parse((ROOT / "apps/api/citedesk_pilot.py").read_text())
    handlers: dict[tuple[str, str], ast.FunctionDef | ast.AsyncFunctionDef] = {}
    for node in ast.walk(citedesk_tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for decorator in node.decorator_list:
            if not isinstance(decorator, ast.Call) or not isinstance(decorator.func, ast.Attribute):
                continue
            if decorator.func.attr.lower() not in METHODS or not decorator.args:
                continue
            route_suffix = decorator.args[0]
            if isinstance(route_suffix, ast.Constant) and isinstance(route_suffix.value, str):
                handlers[(decorator.func.attr.upper(), "/v1/citedesk/pilot" + route_suffix.value)] = node
    for method, path in sorted(explicit["exact_purpose"]):
        handler = handlers.get((method.upper(), path))
        calls = {
            node.func.id
            for node in ast.walk(handler)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
        } if handler is not None else set()
        if not calls.intersection({"authorize_query", "authorized_documents"}):
            findings.append(
                "exact-purpose route handler lacks a visible authorization call: "
                f"{method.upper()} {path}"
            )
    for method, path in sorted(live_operations | contract_operations):
        if (method, path) not in live_operations:
            findings.append(f"contract operation has no live route: {method.upper()} {path}")
            continue
        if (method, path) not in contract_operations:
            findings.append(f"live route missing from contract: {method.upper()} {path}")
            continue
        key = (method.upper(), path)
        route_class = next(
            (name for name, keys in explicit.items() if key in keys), None
        )
        if route_class is None:
            route_class = _dynamic_control(*key)
        held = requires_hold(environment, *key)
        if route_class is None and held:
            route_class = "held"
        elif route_class is None:
            findings.append(
                f"unclassified hosted exception: {method.upper()} {path}"
            )
            route_class = "unclassified"

        live_responses = live["paths"][path][method].get("responses", {})
        contract_responses = contract["paths"][path][method].get("responses", {})
        undocumented_live_responses = sorted(set(live_responses) - set(contract_responses))
        if undocumented_live_responses:
            findings.append(
                "live response code missing from contract: "
                f"{method.upper()} {path} ({', '.join(undocumented_live_responses)})"
            )
        if held and (
            "503" not in live_responses or "503" not in contract_responses
        ):
            findings.append(
                f"held route lacks 503 in live/contract OpenAPI: {method.upper()} {path}"
            )
        if held:
            for schema, response_map, label in (
                (live, live_responses, "live"),
                (contract, contract_responses, "contract"),
            ):
                response_503 = response_map.get("503", {}).get("headers", {}).get(
                    "Cache-Control"
                )
                if not _header_declares_no_store(schema, response_503):
                    findings.append(
                        f"{label} held route lacks fixed no-store 503 header: {method.upper()} {path}"
                    )
        if route_class in {"exact_purpose", "prepare_only"} and (
            "503" in live_responses or "503" in contract_responses
        ):
            findings.append(
                f"approved route is still declared held in live/contract OpenAPI: {method.upper()} {path}"
            )
        if route_class in {"exact_purpose", "prepare_only"} and (
            "403" not in live_responses or "403" not in contract_responses
        ):
            findings.append(
                f"exact-purpose route lacks a declared 403 response: {method.upper()} {path}"
            )
        tenant_authenticated_exception = any(
            key in routes for routes in explicit.values()
        ) or _dynamic_control(*key) is not None
        if tenant_authenticated_exception and (
            "401" not in live_responses or "401" not in contract_responses
        ):
            findings.append(
                f"tenant-authenticated exception lacks a declared 401 response: {method.upper()} {path}"
            )

        operations = live["paths"][path][method]
        contract_operation = contract["paths"][path][method]
        if requires_no_store(path, path):
            for schema, response_map, label in (
                (live, operations.get("responses", {}), "live"),
                (contract, contract_operation.get("responses", {}), "contract"),
            ):
                for status, response in response_map.items():
                    if not _header_declares_no_store(
                        schema, response.get("headers", {}).get("Cache-Control")
                    ):
                        findings.append(
                            f"{label} no-store route lacks fixed no-store cache-control: {method.upper()} {path} ({status})"
                        )

        rows.append(
            {
                "method": method.upper(),
                "path": path,
                "classification": route_class,
                "held": held,
                "live_response_codes": sorted(live_responses),
                "contract_response_codes": sorted(contract_responses),
            }
        )

    counts: dict[str, int] = {}
    for row in rows:
        counts[row["classification"]] = counts.get(row["classification"], 0) + 1
    return {
        "environment": environment,
        "live_operation_count": len(live_operations),
        "contract_operation_count": len(contract_operations),
        "classification_counts": dict(sorted(counts.items())),
        "findings": findings,
        "routes": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--environment",
        choices=("staging", "production"),
        default="staging",
        help="Hosted policy whose route matrix should be emitted.",
    )
    args = parser.parse_args()
    try:
        report = build_report(args.environment)
    except Exception as exc:
        print(f"route matrix audit failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return 1 if report["findings"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
