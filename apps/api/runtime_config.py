"""Validated deployment configuration for tenant and pilot boundaries."""

import json
import math
import os
from dataclasses import dataclass
from urllib.parse import urlsplit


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
    if environment in {"staging", "production"} and not explicit_access and not raw:
        raise ValueError(f"AGENT_TENANT_KEYS is required in {environment}")
    allow_demo = (
        environment in {"development", "test"} and not raw and not explicit_access
    )
    return RuntimeConfig(environment, retention, page_size, allow_demo)


def validate_tenant_keys(tokens, environment: str) -> None:
    """Fail closed when a hosted environment has weak or reused credentials."""
    if environment not in {"staging", "production"}:
        return
    if not isinstance(tokens, dict) or not tokens:
        raise ValueError(f"AGENT_TENANT_KEYS must define tenants in {environment}")

    credentials = []
    for tenant_id, grant in tokens.items():
        if not isinstance(tenant_id, str) or not tenant_id.strip():
            raise ValueError("AGENT_TENANT_KEYS contains an invalid tenant identifier")
        if isinstance(grant, str):
            entries = [(None, grant)]
        elif isinstance(grant, dict) and grant:
            entries = list(grant.items())
        else:
            raise ValueError(
                "Each AGENT_TENANT_KEYS tenant must map to a token or named operators"
            )
        for operator, token in entries:
            if operator is not None and (
                not isinstance(operator, str) or not operator.strip()
            ):
                raise ValueError("AGENT_TENANT_KEYS contains an invalid operator name")
            if not isinstance(token, str) or len(token) < 24:
                raise ValueError(
                    "AGENT_TENANT_KEYS credentials must be at least 24 characters"
                )
            credentials.append(token)
    if len(credentials) != len(set(credentials)):
        raise ValueError("AGENT_TENANT_KEYS credentials must be unique")


def validate_forgeproof_retention_days(policy, tenant_ids) -> None:
    """Validate optional explicit per-tenant ForgeProof artifact retention."""
    if not isinstance(policy, dict):
        raise ValueError("FORGEPROOF_RETENTION_DAYS must map tenant IDs to day counts")
    if set(policy) - set(tenant_ids):
        raise ValueError("FORGEPROOF_RETENTION_DAYS contains an unknown tenant")
    for tenant, days in policy.items():
        if not isinstance(tenant, str) or not tenant.strip():
            raise ValueError("FORGEPROOF_RETENTION_DAYS contains an invalid tenant")
        if type(days) is not int or not 1 <= days <= 36500:
            raise ValueError(
                "FORGEPROOF_RETENTION_DAYS values must be integer days from 1 to 36500"
            )


def validate_product_artifact_retention_days(policy, tenant_ids) -> None:
    """Validate optional per-tenant Closed-Loop/Fast-Loop retention."""
    if not isinstance(policy, dict):
        raise ValueError("PRODUCT_ARTIFACT_RETENTION_DAYS must map tenant IDs to day counts")
    if set(policy) - set(tenant_ids):
        raise ValueError("PRODUCT_ARTIFACT_RETENTION_DAYS contains an unknown tenant")
    for tenant, days in policy.items():
        if not isinstance(tenant, str) or not tenant.strip():
            raise ValueError("PRODUCT_ARTIFACT_RETENTION_DAYS contains an invalid tenant")
        if type(days) is not int or not 1 <= days <= 36500:
            raise ValueError(
                "PRODUCT_ARTIFACT_RETENTION_DAYS values must be integer days from 1 to 36500"
            )


def validate_purpose_consent_use_retention_days(policy, tenant_ids) -> None:
    """Validate explicit per-tenant authorization receipt retention."""
    if not isinstance(policy, dict):
        raise ValueError("PURPOSE_CONSENT_USE_RETENTION_DAYS must map tenant IDs to day counts")
    if set(policy) - set(tenant_ids):
        raise ValueError("PURPOSE_CONSENT_USE_RETENTION_DAYS contains an unknown tenant")
    for tenant, days in policy.items():
        if not isinstance(tenant, str) or not tenant.strip():
            raise ValueError("PURPOSE_CONSENT_USE_RETENTION_DAYS contains an invalid tenant")
        if type(days) is not int or not 1 <= days <= 36500:
            raise ValueError(
                "PURPOSE_CONSENT_USE_RETENTION_DAYS values must be integer days from 1 to 36500"
            )


def validate_purpose_withdrawal_cleanup_retention_days(policy, tenant_ids) -> None:
    """Validate explicit per-tenant cleanup-ledger audit horizons."""
    if not isinstance(policy, dict):
        raise ValueError("PURPOSE_WITHDRAWAL_CLEANUP_RETENTION_DAYS must map tenant IDs to day counts")
    if set(policy) - set(tenant_ids):
        raise ValueError("PURPOSE_WITHDRAWAL_CLEANUP_RETENTION_DAYS contains an unknown tenant")
    for tenant, days in policy.items():
        if not isinstance(tenant, str) or not tenant.strip():
            raise ValueError("PURPOSE_WITHDRAWAL_CLEANUP_RETENTION_DAYS contains an invalid tenant")
        if type(days) is not int or not 1 <= days <= 36500:
            raise ValueError("PURPOSE_WITHDRAWAL_CLEANUP_RETENTION_DAYS values must be integer days from 1 to 36500")


def validate_slo_thresholds(thresholds, tenant_ids):
    """Validate optional tenant-specific alert thresholds from deployment config."""
    if not isinstance(thresholds, dict):
        raise ValueError("PILOT_SLO_THRESHOLDS must map tenant IDs to threshold objects")
    if set(thresholds) - set(tenant_ids):
        raise ValueError("PILOT_SLO_THRESHOLDS contains an unknown tenant")
    allowed = {
        "max_server_error_rate": (0, 1, True),
        "max_mean_duration_ms": (0, 86_400_000, False),
        "max_metric_age_minutes": (0, 1440, False),
        "max_import_age_seconds": (0, 31_536_000, False),
        "max_review_queue_depth": (0, 10_000_000, True),
        "max_oldest_review_age_seconds": (0, 31_536_000, False),
    }
    for tenant, values in thresholds.items():
        if not isinstance(values, dict) or not values or set(values) - set(allowed):
            raise ValueError(f"PILOT_SLO_THRESHOLDS for {tenant} has invalid keys")
        for name, value in values.items():
            low, high, allow_zero = allowed[name]
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or not (low <= value if allow_zero else low < value)
                or value > high
            ):
                raise ValueError(f"PILOT_SLO_THRESHOLDS.{name} has an invalid value")


def validate_slo_alert_webhooks(webhooks, tenant_ids, threshold_tenants=None):
    """Validate tenant-owned HTTPS destinations and signing keys."""
    if not isinstance(webhooks, dict):
        raise ValueError("PILOT_SLO_ALERT_WEBHOOKS must map tenant IDs to destinations")
    if set(webhooks) - set(tenant_ids):
        raise ValueError("PILOT_SLO_ALERT_WEBHOOKS contains an unknown tenant")
    if threshold_tenants is not None and set(webhooks) - set(threshold_tenants):
        raise ValueError("PILOT_SLO_ALERT_WEBHOOKS requires configured SLO thresholds")
    for tenant, config in webhooks.items():
        if not isinstance(config, dict) or set(config) != {"url", "secret"}:
            raise ValueError(f"PILOT_SLO_ALERT_WEBHOOKS for {tenant} has invalid fields")
        if (
            not isinstance(config["secret"], str)
            or len(config["secret"]) < 32
            or len(config["secret"]) > 512
        ):
            raise ValueError("PILOT_SLO_ALERT_WEBHOOKS secrets must be 32-512 characters")
        if not isinstance(config["url"], str):
            raise ValueError("PILOT_SLO_ALERT_WEBHOOKS URLs must use HTTPS")
        parsed = urlsplit(config["url"])
        if (
            parsed.scheme != "https"
            or len(config["url"]) > 2048
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("PILOT_SLO_ALERT_WEBHOOKS URLs must be clean HTTPS URLs")


def validate_reviewer_config(
    tokens,
    reviewers,
    *,
    role_name="independent reviewer",
    setting_name="VAULTOPS_STUDY_REVIEWERS",
):
    if not isinstance(reviewers, dict):
        raise ValueError(f"{setting_name} must map tenants to named {role_name}s")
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
                f"Each {role_name} needs a distinct named tenant credential"
            )


def parse_json_mapping(raw, name):
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"{name} must be valid JSON") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be a JSON object")
    return value
