"""Validated deployment configuration for tenant and pilot boundaries."""

import json
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class RuntimeConfig:
    environment: str
    study_retention_days: int
    audit_page_size: int
    allow_demo_auth: bool


def load_runtime_config(*, explicit_access: bool = False) -> RuntimeConfig:
    environment = os.getenv("AGENT_ENV", "development").strip().lower()
    if environment not in {"development", "test", "staging", "production"}:
        raise ValueError("AGENT_ENV must be development, test, staging or production")
    try:
        retention = int(os.getenv("VAULTOPS_STUDY_RETENTION_DAYS", "90"))
        page_size = int(os.getenv("VAULTOPS_AUDIT_PAGE_SIZE", "100"))
    except ValueError as exc:
        raise ValueError(
            "Pilot retention and audit page size must be integers"
        ) from exc
    if not 1 <= retention <= 3650:
        raise ValueError("VAULTOPS_STUDY_RETENTION_DAYS must be between 1 and 3650")
    if not 10 <= page_size <= 1000:
        raise ValueError("VAULTOPS_AUDIT_PAGE_SIZE must be between 10 and 1000")
    raw = os.getenv("AGENT_TENANT_KEYS", "")
    if environment == "production" and not explicit_access and not raw:
        raise ValueError("AGENT_TENANT_KEYS is required in production")
    allow_demo = (
        environment in {"development", "test"} and not raw and not explicit_access
    )
    return RuntimeConfig(environment, retention, page_size, allow_demo)


def validate_reviewer_config(tokens, reviewers):
    if not isinstance(reviewers, dict):
        raise ValueError("VAULTOPS_STUDY_REVIEWERS must map tenants to named reviewers")
    all_credentials = [
        key
        for grant in tokens.values()
        for key in (grant.values() if isinstance(grant, dict) else [grant])
    ]
    for owner, names in reviewers.items():
        grant = tokens.get(owner)
        if (
            not isinstance(names, list)
            or not isinstance(grant, dict)
            or any(
                not isinstance(name, str)
                or not grant.get(name)
                or all_credentials.count(grant[name]) != 1
                for name in names
            )
        ):
            raise ValueError(
                "Each independent reviewer needs a distinct named tenant credential"
            )


def parse_json_mapping(raw, name):
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"{name} must be valid JSON") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be a JSON object")
    return value
