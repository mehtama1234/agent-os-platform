"""Merge a generated tenant credential bundle into an offline role-map payload.

This prepares a protected JSON payload for manual upload to a secret manager. It
does not provision a hosted account, establish partner authority, or enable any
hosted data route.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import stat
import sys
from typing import Any

from scripts.provision_tenant import IDENTIFIER, REPOSITORY_ROOT, write_secret_file


TENANT_KEY = "AGENT_TENANT_KEYS"
ROLE_KEYS = (
    "VAULTOPS_RELEASE_OPERATORS",
    "VAULTOPS_COHORT_SOURCE_OWNERS",
    "VAULTOPS_STUDY_REVIEWERS",
    "VAULTOPS_FINANCE_ADJUDICATORS",
    "AGENT_PURPOSE_GRANTORS",
)
ALL_KEYS = (TENANT_KEY, *ROLE_KEYS)


def _read_protected_json(path: Path) -> dict[str, Any]:
    original = path.expanduser()
    if original.is_symlink():
        raise ValueError("Secret input must not be a symbolic link")
    resolved = original.resolve(strict=True)
    if resolved == REPOSITORY_ROOT or REPOSITORY_ROOT in resolved.parents:
        raise ValueError("Secret input must be outside the repository")
    info = resolved.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077:
        raise ValueError("Secret input must be a regular file with mode 0600 or stricter")
    with resolved.open("r", encoding="utf-8") as source:
        value = json.load(source)
    if not isinstance(value, dict):
        raise ValueError("Secret input must contain a JSON object")
    return value


def _role_map(config: dict[str, Any], name: str) -> dict[str, list[str]]:
    value = config.get(name, {})
    if not isinstance(value, dict) or any(
        not isinstance(tenant, str)
        or not tenant.strip()
        or not isinstance(names, list)
        or any(not isinstance(operator, str) or not operator.strip() for operator in names)
        or len(names) != len(set(names))
        for tenant, names in value.items()
    ):
        raise ValueError(f"{name} must map tenant IDs to unique operator-name lists")
    return {tenant: list(names) for tenant, names in value.items()}


def _credential_map(config: dict[str, Any]) -> dict[str, Any]:
    value = config.get(TENANT_KEY, {})
    if not isinstance(value, dict) or any(
        not isinstance(tenant, str)
        or not tenant.strip()
        or not (
            isinstance(credentials, str) and len(credentials) >= 24
            or isinstance(credentials, dict)
            and credentials
            and all(
                isinstance(operator, str)
                and operator.strip()
                and isinstance(token, str)
                and len(token) >= 24
                for operator, token in credentials.items()
            )
        )
        for tenant, credentials in value.items()
    ):
        raise ValueError("AGENT_TENANT_KEYS must map tenants to credentials or named credentials")
    return dict(value)


def _all_tokens(credentials: dict[str, Any]) -> list[str]:
    return [
        token
        for grant in credentials.values()
        for token in (grant.values() if isinstance(grant, dict) else [grant])
    ]


def merge_tenant_config(
    existing: dict[str, Any],
    bundle: dict[str, Any],
    *,
    reviewers: list[str] | None = None,
    finance_adjudicators: list[str] | None = None,
) -> dict[str, Any]:
    """Validate and merge one generated bundle without emitting any token text."""
    tenant_id = bundle.get("tenant_id")
    new_credentials = bundle.get("tenant_keys")
    release_operators = bundle.get("release_operators")
    source_owners = bundle.get("cohort_source_owners", [])
    if (
        not isinstance(tenant_id, str)
        or not IDENTIFIER.fullmatch(tenant_id)
        or not isinstance(new_credentials, dict)
        or not new_credentials
        or not all(
            isinstance(name, str)
            and name.strip()
            and isinstance(token, str)
            and len(token) >= 24
            for name, token in new_credentials.items()
        )
        or not isinstance(release_operators, list)
        or not release_operators
        or any(not isinstance(name, str) or not name.strip() for name in release_operators)
        or len(release_operators) != len(set(release_operators))
        or not set(release_operators).issubset(new_credentials)
        or not isinstance(source_owners, list)
        or any(not isinstance(name, str) or not name.strip() for name in source_owners)
        or len(source_owners) != len(set(source_owners))
        or not set(source_owners).issubset(new_credentials)
    ):
        raise ValueError("Generated tenant credential bundle is malformed")

    credentials = _credential_map(existing)
    if tenant_id in credentials:
        raise ValueError("Tenant already exists in the secret configuration")
    existing_tokens = _all_tokens(credentials)
    new_tokens = list(new_credentials.values())
    if len(existing_tokens + new_tokens) != len(set(existing_tokens + new_tokens)):
        raise ValueError("Tenant credentials must be unique across tenants and operators")
    credentials[tenant_id] = dict(new_credentials)

    output = {TENANT_KEY: credentials}
    maps = {name: _role_map(existing, name) for name in ROLE_KEYS}
    new_reviewers = reviewers or []
    new_finance = finance_adjudicators or []
    for role_names, role_label in (
        (new_reviewers, "reviewers"),
        (new_finance, "finance adjudicators"),
    ):
        if (
            any(not isinstance(name, str) or not name.strip() for name in role_names)
            or len(role_names) != len(set(role_names))
            or not set(role_names).issubset(new_credentials)
        ):
            raise ValueError(f"New {role_label} must be unique named tenant operators")
    if set(new_reviewers) & set(new_finance):
        raise ValueError("Finance adjudicators must be separate from routing reviewers")
    if set(source_owners) & (set(new_reviewers) | set(new_finance)):
        raise ValueError("Source-coverage owners must be separate from reviewers and adjudicators")

    additions = {
        "VAULTOPS_RELEASE_OPERATORS": release_operators,
        "VAULTOPS_COHORT_SOURCE_OWNERS": source_owners,
        "VAULTOPS_STUDY_REVIEWERS": new_reviewers,
        "VAULTOPS_FINANCE_ADJUDICATORS": new_finance,
    }
    for name, new_names in additions.items():
        if new_names:
            maps[name][tenant_id] = list(new_names)
        output[name] = maps[name]

    grantors = maps["AGENT_PURPOSE_GRANTORS"]
    for owner, names in grantors.items():
        if owner not in credentials or not set(names).issubset(
            credentials[owner] if isinstance(credentials[owner], dict) else {}
        ):
            raise ValueError("AGENT_PURPOSE_GRANTORS must name existing credentialed operators")
    for name in ROLE_KEYS[:-1]:
        for owner, names in output[name].items():
            if owner not in credentials or not isinstance(credentials[owner], dict) or not set(
                names
            ).issubset(credentials[owner]):
                raise ValueError(f"{name} must name credentialed operators for existing tenants")
    tenants = set(credentials)
    if any(set(output[name]) - tenants for name in ROLE_KEYS):
        raise ValueError("Role maps may only reference provisioned tenants")
    for owner in tenants:
        reviewers_for_tenant = set(output["VAULTOPS_STUDY_REVIEWERS"].get(owner, []))
        finance_for_tenant = set(
            output["VAULTOPS_FINANCE_ADJUDICATORS"].get(owner, [])
        )
        sources_for_tenant = set(
            output["VAULTOPS_COHORT_SOURCE_OWNERS"].get(owner, [])
        )
        if reviewers_for_tenant & finance_for_tenant:
            raise ValueError("Finance adjudicators must be separate from routing reviewers")
        if sources_for_tenant & (reviewers_for_tenant | finance_for_tenant):
            raise ValueError("Source-coverage owners must be separate from reviewers and adjudicators")
    # Purpose-grantor mapping for the new tenant is deliberately omitted until
    # partner authority has been documented and the owner updates the secret.
    output["AGENT_PURPOSE_GRANTORS"] = grantors
    return output


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tenant-credentials", type=Path, required=True)
    parser.add_argument("--existing-config", type=Path)
    parser.add_argument("--reviewer", action="append", default=[])
    parser.add_argument("--finance-adjudicator", action="append", default=[])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        bundle = _read_protected_json(args.tenant_credentials)
        existing = _read_protected_json(args.existing_config) if args.existing_config else {}
        unexpected = set(existing) - set(ALL_KEYS)
        if unexpected:
            raise ValueError("Existing config contains unsupported keys")
        payload = merge_tenant_config(
            existing,
            bundle,
            reviewers=args.reviewer,
            finance_adjudicators=args.finance_adjudicator,
        )
        path = write_secret_file(args.output, payload)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"Tenant config preparation failed: {exc}", file=sys.stderr)
        return 2
    print(
        f"Prepared protected tenant role-map payload at {path}; "
        "upload it through the approved secret-manager process."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
