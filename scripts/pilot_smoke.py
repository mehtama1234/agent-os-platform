#!/usr/bin/env python3
"""Live-mode pilot pre-flight validator and smoke harness (ADR-013).

Verifies Agent OS production configuration guardrails without leaking secrets,
runs an isolated production-profile dry-run smoke suite (API + ADR-011 closed
loop), or probes a live HTTPS deployment.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import secrets
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import httpx
from httpx import ASGITransport

from apps.api.main import create_app
from apps.api.runtime_config import parse_json_mapping, validate_reviewer_config
from packages.plane3_flywheel.closed_loop import ClosedLoopOrchestrator

MIN_TOKEN_LENGTH = 24
HOSTED_PROVIDERS = frozenset({"openai", "deepseek", "anthropic"})
LIVE_DB_SCHEMES = frozenset({"postgresql+asyncpg", "postgresql"})
DRY_RUN_DB_SCHEMES = LIVE_DB_SCHEMES | frozenset({"sqlite+aiosqlite", "sqlite"})


def _extract_scheme(url: str) -> str:
    if "://" not in url:
        return ""
    return url.split("://", 1)[0].strip().lower()


def _safe_host(url: str) -> str:
    parsed = urlsplit(url)
    return parsed.hostname or ""


def validate_live_env(
    env: Mapping[str, str],
    *,
    mode: str = "live",
) -> dict[str, Any]:
    """Validate production pilot environment variables without echoing secrets."""
    if mode not in {"live", "dry-run"}:
        raise ValueError("mode must be 'live' or 'dry-run'")

    errors: list[str] = []
    warnings: list[str] = []
    checks: dict[str, Any] = {}

    # 1. AGENT_ENV
    environment = env.get("AGENT_ENV", "").strip().lower()
    env_ok = environment == "production"
    if not env_ok:
        errors.append("AGENT_ENV must be set to 'production'")
    checks["environment"] = {"ok": env_ok, "value": environment or None}

    # 2. AGENT_TENANT_KEYS
    raw_keys = env.get("AGENT_TENANT_KEYS", "").strip()
    tokens: dict[str, Any] = {}
    all_tokens: list[str] = []
    token_count = 0
    tenant_count = 0
    weak_count = 0
    duplicate_count = 0
    keys_ok = True

    if not raw_keys:
        keys_ok = False
        errors.append("AGENT_TENANT_KEYS is required and must be non-empty JSON")
    else:
        try:
            tokens = parse_json_mapping(raw_keys, "AGENT_TENANT_KEYS")
        except ValueError as exc:
            keys_ok = False
            errors.append(str(exc))
        else:
            if not tokens:
                keys_ok = False
                errors.append("AGENT_TENANT_KEYS must define at least one tenant")
            tenant_count = len(tokens)
            for tenant_id, grant in tokens.items():
                if not isinstance(tenant_id, str) or not tenant_id.strip():
                    keys_ok = False
                    errors.append("AGENT_TENANT_KEYS contains an empty tenant key")
                    continue
                if isinstance(grant, str):
                    entries = [(None, grant)]
                elif isinstance(grant, dict) and grant:
                    entries = list(grant.items())
                else:
                    keys_ok = False
                    errors.append(
                        f"Tenant '{tenant_id}' must map to a token string or non-empty operator object"
                    )
                    continue

                for operator, token in entries:
                    if operator is not None and (
                        not isinstance(operator, str) or not operator.strip()
                    ):
                        keys_ok = False
                        errors.append(
                            f"Tenant '{tenant_id}' contains an invalid operator name"
                        )
                        continue
                    if not isinstance(token, str) or not token.strip():
                        keys_ok = False
                        errors.append(
                            f"Tenant '{tenant_id}' has an empty credential"
                        )
                        continue
                    token_count += 1
                    all_tokens.append(token)
                    if len(token) < MIN_TOKEN_LENGTH:
                        weak_count += 1
                        keys_ok = False

            if weak_count:
                errors.append(
                    f"AGENT_TENANT_KEYS has {weak_count} credential(s) shorter than {MIN_TOKEN_LENGTH} characters"
                )
            counts = Counter(all_tokens)
            duplicate_count = sum(c - 1 for c in counts.values() if c > 1)
            if duplicate_count:
                keys_ok = False
                errors.append(
                    f"AGENT_TENANT_KEYS contains {duplicate_count} duplicate credential(s) across tenants/operators"
                )

    checks["tenant_keys"] = {
        "ok": keys_ok,
        "tenant_count": tenant_count,
        "credential_count": token_count,
        "min_length": MIN_TOKEN_LENGTH,
        "weak_count": weak_count,
        "duplicate_count": duplicate_count,
    }

    # 3. VAULTOPS_STUDY_REVIEWERS
    raw_reviewers = env.get("VAULTOPS_STUDY_REVIEWERS", "").strip()
    reviewers_ok = True
    reviewer_count = 0
    reviewers: dict[str, Any] = {}
    if raw_reviewers:
        try:
            reviewers = parse_json_mapping(raw_reviewers, "VAULTOPS_STUDY_REVIEWERS")
        except ValueError as exc:
            reviewers_ok = False
            errors.append(str(exc))
        else:
            for owner, names in reviewers.items():
                if not isinstance(names, list):
                    reviewers_ok = False
                    errors.append(
                        f"VAULTOPS_STUDY_REVIEWERS['{owner}'] must be a list of reviewer names"
                    )
                    continue
                if len(names) != len(set(names)):
                    reviewers_ok = False
                    errors.append(
                        f"VAULTOPS_STUDY_REVIEWERS['{owner}'] contains duplicate reviewer names"
                    )
                reviewer_count += len(names)

            if reviewers_ok and tokens:
                try:
                    validate_reviewer_config(tokens, reviewers)
                except ValueError as exc:
                    reviewers_ok = False
                    errors.append(str(exc))
                else:
                    # Explicitly verify reviewer credentials are disjoint from coordinator tokens
                    for owner, names in reviewers.items():
                        grant = tokens.get(owner, {})
                        if isinstance(grant, dict):
                            rev_set = set(names)
                            rev_tokens = {grant[n] for n in rev_set if n in grant}
                            coord_tokens = {
                                v for k, v in grant.items() if k not in rev_set
                            }
                            if rev_tokens.intersection(coord_tokens):
                                reviewers_ok = False
                                errors.append(
                                    f"Reviewer credentials for tenant '{owner}' must be disjoint from coordinator tokens"
                                )
            elif reviewers_ok and not tokens:
                reviewers_ok = False
                errors.append(
                    "VAULTOPS_STUDY_REVIEWERS requires valid AGENT_TENANT_KEYS"
                )
    else:
        warnings.append(
            "VAULTOPS_STUDY_REVIEWERS is not set; blind reviewer adjudication is unconfigured"
        )

    checks["study_reviewers"] = {
        "ok": reviewers_ok,
        "configured_tenants": len(reviewers),
        "reviewer_count": reviewer_count,
    }

    raw_coverage_owners = env.get("VAULTOPS_COHORT_SOURCE_OWNERS", "").strip()
    coverage_owners_ok = True
    coverage_owner_count = 0
    coverage_owners: dict[str, Any] = {}
    if raw_coverage_owners:
        try:
            coverage_owners = parse_json_mapping(
                raw_coverage_owners, "VAULTOPS_COHORT_SOURCE_OWNERS"
            )
        except ValueError as exc:
            coverage_owners_ok = False
            errors.append(str(exc))
        else:
            for owner, names in coverage_owners.items():
                if (
                    not isinstance(names, list)
                    or any(not isinstance(name, str) for name in names)
                    or len(names) != len(set(names))
                ):
                    coverage_owners_ok = False
                    errors.append(
                        f"VAULTOPS_COHORT_SOURCE_OWNERS['{owner}'] must be a list of unique operator names"
                    )
                    continue
                coverage_owner_count += len(names)
            if coverage_owners_ok and tokens:
                try:
                    validate_reviewer_config(
                        tokens,
                        coverage_owners,
                        role_name="source coverage owner",
                        setting_name="VAULTOPS_COHORT_SOURCE_OWNERS",
                    )
                except ValueError as exc:
                    coverage_owners_ok = False
                    errors.append(str(exc))
            elif coverage_owners_ok and not tokens:
                coverage_owners_ok = False
                errors.append(
                    "VAULTOPS_COHORT_SOURCE_OWNERS requires valid AGENT_TENANT_KEYS"
                )
            for owner, names in coverage_owners.items():
                if set(names) & set(reviewers.get(owner, [])):
                    coverage_owners_ok = False
                    errors.append(
                        f"Source coverage owner credentials for tenant '{owner}' must be separate from routing reviewers"
                    )
    elif mode == "live":
        coverage_owners_ok = False
        errors.append(
            "VAULTOPS_COHORT_SOURCE_OWNERS is required for hosted M5 study sealing"
        )
    else:
        warnings.append(
            "VAULTOPS_COHORT_SOURCE_OWNERS is not set; source denominator attestation is unavailable"
        )

    checks["cohort_source_owners"] = {
        "ok": coverage_owners_ok,
        "configured_tenants": len(coverage_owners),
        "owner_count": coverage_owner_count,
    }

    # 4. VAULTOPS_STUDY_RETENTION_DAYS & VAULTOPS_AUDIT_PAGE_SIZE
    retention_raw = env.get("VAULTOPS_STUDY_RETENTION_DAYS", "90").strip()
    page_size_raw = env.get("VAULTOPS_AUDIT_PAGE_SIZE", "100").strip()
    retention_ok = True
    page_size_ok = True
    retention_val: int | None = None
    page_size_val: int | None = None

    try:
        retention_val = int(retention_raw)
        if not 1 <= retention_val <= 3650:
            retention_ok = False
            errors.append("VAULTOPS_STUDY_RETENTION_DAYS must be between 1 and 3650")
    except ValueError:
        retention_ok = False
        errors.append("VAULTOPS_STUDY_RETENTION_DAYS must be an integer")

    try:
        page_size_val = int(page_size_raw)
        if not 10 <= page_size_val <= 1000:
            page_size_ok = False
            errors.append("VAULTOPS_AUDIT_PAGE_SIZE must be between 10 and 1000")
    except ValueError:
        page_size_ok = False
        errors.append("VAULTOPS_AUDIT_PAGE_SIZE must be an integer")

    checks["retention_and_audit"] = {
        "ok": retention_ok and page_size_ok,
        "study_retention_days": retention_val,
        "audit_page_size": page_size_val,
    }

    # 5. DATABASE_URL
    db_url = env.get("DATABASE_URL", "").strip()
    db_scheme = _extract_scheme(db_url)
    db_ok = True
    if mode == "live":
        if db_scheme not in LIVE_DB_SCHEMES:
            db_ok = False
            errors.append(
                "DATABASE_URL in live mode must use postgresql+asyncpg:// or postgresql://"
            )
    else:
        if not db_url:
            warnings.append("DATABASE_URL not set; dry-run uses an isolated temporary SQLite database")
        elif db_scheme in {"sqlite+aiosqlite", "sqlite"}:
            warnings.append("DATABASE_URL uses SQLite (allowed in dry-run; PostgreSQL required in live mode)")
        elif db_scheme not in DRY_RUN_DB_SCHEMES:
            db_ok = False
            errors.append("DATABASE_URL scheme is unsupported")

    checks["database"] = {
        "ok": db_ok,
        "configured": bool(db_url),
        "scheme": db_scheme or None,
    }

    # 6. AGENT_POLICY & hosted provider settings
    provider = env.get("AGENT_POLICY", "mock").strip().lower()
    policy_ok = True
    provider_meta: dict[str, Any] = {"provider": provider}

    if provider == "mock":
        if mode == "live":
            policy_ok = False
            errors.append(
                "AGENT_POLICY='mock' is not allowed in live mode; use openai, deepseek, or anthropic"
            )
        else:
            warnings.append("AGENT_POLICY='mock' active in dry-run mode")
    elif provider in HOSTED_PROVIDERS:
        prefix = provider.upper()
        tito_url = env.get(f"{prefix}_TITO_URL", "").strip()
        model_id = env.get(f"{prefix}_MODEL", "").strip()
        api_key = env.get(f"{prefix}_API_KEY", "").strip()

        https_ok = tito_url.startswith("https://") and bool(_safe_host(tito_url))
        if not https_ok:
            policy_ok = False
            errors.append(f"{prefix}_TITO_URL must be a valid https:// URL")
        if not model_id:
            policy_ok = False
            errors.append(f"{prefix}_MODEL must be set")
        if not api_key:
            policy_ok = False
            errors.append(f"{prefix}_API_KEY must be set")

        provider_meta.update(
            {
                "tito_url_https": https_ok,
                "tito_host": _safe_host(tito_url) if https_ok else None,
                "model_set": bool(model_id),
                "model_id": model_id or None,
                "api_key_present": bool(api_key),
            }
        )
    else:
        policy_ok = False
        errors.append(
            "AGENT_POLICY must be one of openai, deepseek, anthropic (or mock in dry-run)"
        )

    provider_meta["ok"] = policy_ok
    checks["policy"] = provider_meta

    # 7. Optional Modal sandbox configuration (credentials are never reported)
    modal_id_set = bool(env.get("MODAL_TOKEN_ID", "").strip())
    modal_secret_set = bool(env.get("MODAL_TOKEN_SECRET", "").strip())
    modal_environment_set = bool(env.get("MODAL_ENVIRONMENT", "").strip())
    modal_app_set = bool(env.get("MODAL_APP", "").strip())
    modal_image_ref = env.get("MODAL_IMAGE_REF", "").strip()
    modal_image_pinned = bool(
        re.fullmatch(r"[^\s@]+@sha256:[a-f0-9]{64}", modal_image_ref)
    )
    sandbox_backend = env.get("AGENT_SANDBOX", "fixture").strip().lower()
    modal_backend_requested = sandbox_backend == "modal"
    modal_values = (
        modal_id_set,
        modal_secret_set,
        modal_environment_set,
        modal_app_set,
        bool(modal_image_ref),
    )
    modal_ok = True
    if sandbox_backend not in {"fixture", "modal"}:
        modal_status = "invalid_backend"
        modal_ok = False
        errors.append("AGENT_SANDBOX must be fixture or modal")
    elif not any(modal_values) and not modal_backend_requested:
        modal_status = "not_configured"
        warnings.append(
            "Modal sandbox is optional and not configured; ForgeProof hosted execution remains disabled"
        )
    elif all(modal_values) and modal_image_pinned and modal_backend_requested:
        modal_status = "configured_unqualified"
        warnings.append(
            "Modal settings are present, but hosted sandbox qualification is still required"
        )
    else:
        modal_status = "partial_or_invalid"
        modal_ok = False
        errors.append(
            "Modal requires AGENT_SANDBOX=modal, MODAL_TOKEN_ID, MODAL_TOKEN_SECRET, MODAL_ENVIRONMENT, MODAL_APP, and a SHA-256-pinned MODAL_IMAGE_REF"
        )

    checks["modal_sandbox"] = {
        "ok": modal_ok,
        "status": modal_status,
        "token_id_present": modal_id_set,
        "token_secret_present": modal_secret_set,
        "environment_set": modal_environment_set,
        "app_set": modal_app_set,
        "image_ref_pinned": modal_image_pinned,
        "backend_requested": modal_backend_requested,
        "hosted_qualification_required": modal_status == "configured_unqualified",
    }

    return {
        "ok": len(errors) == 0,
        "mode": mode,
        "errors": errors,
        "warnings": warnings,
        "checks": checks,
    }


async def _run_dry_run_smoke_async() -> dict[str, Any]:
    tenant_id = "pilot-tenant"
    coord_token = f"coord_{secrets.token_urlsafe(24)}"
    rev_token = f"rev_{secrets.token_urlsafe(24)}"
    source_owner_token = f"source_{secrets.token_urlsafe(24)}"
    access = {
        tenant_id: {
            "pilot-coordinator": coord_token,
            "independent-reviewer": rev_token,
            "partner-source-owner": source_owner_token,
        }
    }
    reviewers = {tenant_id: ["independent-reviewer"]}
    source_coverage_owners = {tenant_id: ["partner-source-owner"]}

    managed_vars = (
        "AGENT_ENV",
        "AGENT_POLICY",
        "AGENT_TENANT_KEYS",
        "VAULTOPS_STUDY_REVIEWERS",
        "VAULTOPS_COHORT_SOURCE_OWNERS",
        "VAULTOPS_STUDY_RETENTION_DAYS",
        "VAULTOPS_AUDIT_PAGE_SIZE",
        "DATABASE_URL",
    )
    saved_env = {k: os.environ.get(k) for k in managed_vars}

    errors: list[str] = []
    checks: dict[str, Any] = {}

    try:
        with tempfile.TemporaryDirectory(prefix="agent-os-pilot-smoke-") as tmp_dir:
            tmp_path = Path(tmp_dir)
            db_url = f"sqlite+aiosqlite:///{(tmp_path / 'pilot_smoke.sqlite3').as_posix()}"

            os.environ["AGENT_ENV"] = "production"
            os.environ["AGENT_POLICY"] = "mock"
            os.environ["AGENT_TENANT_KEYS"] = json.dumps(access)
            os.environ["VAULTOPS_STUDY_REVIEWERS"] = json.dumps(reviewers)
            os.environ["VAULTOPS_COHORT_SOURCE_OWNERS"] = json.dumps(
                source_coverage_owners
            )
            os.environ["VAULTOPS_STUDY_RETENTION_DAYS"] = "90"
            os.environ["VAULTOPS_AUDIT_PAGE_SIZE"] = "100"
            os.environ["DATABASE_URL"] = db_url

            env_report = validate_live_env(dict(os.environ), mode="dry-run")
            checks["env_validation"] = env_report
            if not env_report["ok"]:
                errors.extend(env_report["errors"])

            app = create_app(url=db_url, access=access)
            async with app.router.lifespan_context(app):
                transport = ASGITransport(app=app)
                async with httpx.AsyncClient(
                    transport=transport,
                    base_url="http://pilot-smoke.local",
                ) as client:
                    # 1. GET /healthz
                    r_health = await client.get("/healthz")
                    health_body = r_health.json()
                    health_ok = (
                        r_health.status_code == 200
                        and health_body.get("status") == "ok"
                        and health_body.get("environment") == "production"
                        and set(health_body.keys()) == {"status", "environment"}
                    )
                    checks["healthz"] = {
                        "ok": health_ok,
                        "status_code": r_health.status_code,
                        "environment": health_body.get("environment"),
                        "tenant_data_leaked": set(health_body.keys())
                        != {"status", "environment"},
                    }
                    if not health_ok:
                        errors.append("GET /healthz failed production liveness contract")

                    # 2. Unauthenticated GET /v1/session -> 401
                    r_unauth = await client.get("/v1/session")
                    unauth_ok = r_unauth.status_code == 401
                    checks["unauthenticated_session"] = {
                        "ok": unauth_ok,
                        "status_code": r_unauth.status_code,
                    }
                    if not unauth_ok:
                        errors.append(
                            f"Unauthenticated GET /v1/session expected 401, got {r_unauth.status_code}"
                        )

                    # 3. Authenticated coordinator GET /v1/session -> 200
                    r_coord = await client.get(
                        "/v1/session",
                        headers={"Authorization": f"Bearer {coord_token}"},
                    )
                    coord_body = r_coord.json() if r_coord.status_code == 200 else {}
                    coord_ok = (
                        r_coord.status_code == 200
                        and coord_body.get("tenant_id") == tenant_id
                        and coord_body.get("study_role") == "coordinator"
                    )
                    checks["coordinator_session"] = {
                        "ok": coord_ok,
                        "status_code": r_coord.status_code,
                        "tenant_id": coord_body.get("tenant_id"),
                        "study_role": coord_body.get("study_role"),
                    }
                    if not coord_ok:
                        errors.append(
                            "Authenticated coordinator GET /v1/session failed verification"
                        )

                    # 4. Authenticated blind reviewer GET /v1/session -> 200 with study_role == "reviewer"
                    r_rev = await client.get(
                        "/v1/session",
                        headers={"Authorization": f"Bearer {rev_token}"},
                    )
                    rev_body = r_rev.json() if r_rev.status_code == 200 else {}
                    rev_ok = (
                        r_rev.status_code == 200
                        and rev_body.get("tenant_id") == tenant_id
                        and rev_body.get("study_role") == "reviewer"
                    )
                    checks["reviewer_session"] = {
                        "ok": rev_ok,
                        "status_code": r_rev.status_code,
                        "tenant_id": rev_body.get("tenant_id"),
                        "study_role": rev_body.get("study_role"),
                    }
                    if not rev_ok:
                        errors.append(
                            "Authenticated blind reviewer GET /v1/session failed verification"
                        )

            # 5. ADR-011 Closed-Loop Smoke Cycle
            loop_db = tmp_path / "closed_loop.sqlite3"
            orch = ClosedLoopOrchestrator(db_path=loop_db)

            may_res = orch.run_closed_loop_case(
                tenant_id=tenant_id,
                merchant_id="m_smoke",
                charge_id="ch_smoke_may",
                claim_id="cl_smoke_may",
                ticket_id="t_smoke_may",
                amount_cents=6000,
                as_of="2026-05-15T12:00:00Z",
            )
            aug_res = orch.run_closed_loop_case(
                tenant_id=tenant_id,
                merchant_id="m_smoke",
                charge_id="ch_smoke_aug",
                claim_id="cl_smoke_aug",
                ticket_id="t_smoke_aug",
                amount_cents=6000,
                as_of="2026-08-15T12:00:00Z",
                fault_mode="timeout_after_commit",
                simulate_duplicate_ticket=True,
            )

            reloaded = ClosedLoopOrchestrator(db_path=loop_db)
            tenant_cycles = len(reloaded.list_tenant_cycles(tenant_id))
            other_cycles = len(reloaded.list_tenant_cycles("other-tenant"))

            may_ok = (
                may_res["citedesk_policy"]["doc_id"] == "refund_policy_v1"
                and len(may_res["citedesk_policy"]["sha256"]) == 64
                and may_res["citedesk_policy"]["cap_cents"] == 5000
                and may_res["vaultops_execution"]["final_status"] == "blocked_cap_exceeded"
                and may_res["vaultops_execution"]["total_refunded_cents"] == 0
            )
            aug_ok = (
                aug_res["citedesk_policy"]["doc_id"] == "refund_policy_v2"
                and len(aug_res["citedesk_policy"]["sha256"]) == 64
                and aug_res["citedesk_policy"]["cap_cents"] == 7500
                and aug_res["vaultops_execution"]["final_status"] == "confirmed"
                and aug_res["vaultops_execution"]["total_refunded_cents"] == 6000
                and aug_res["scottystudio_flywheel"]["extends_prev_turn"] is True
                and aug_res["scottystudio_flywheel"]["kv_cache_hit_ratio"] > 0.5
                and aug_res["scottystudio_flywheel"]["contextual_learner"][
                    "candidate_minus_baseline_nll"
                ]
                < -0.1
                and aug_res["scottystudio_flywheel"]["contextual_learner"][
                    "holdout_mcc"
                ]
                > 0.7
            )
            isolation_ok = tenant_cycles == 2 and other_cycles == 0
            closed_loop_ok = may_ok and aug_ok and isolation_ok

            checks["closed_loop"] = {
                "ok": closed_loop_ok,
                "may_2026": {
                    "ok": may_ok,
                    "policy_doc_id": may_res["citedesk_policy"]["doc_id"],
                    "policy_sha256_len": len(may_res["citedesk_policy"]["sha256"]),
                    "cap_cents": may_res["citedesk_policy"]["cap_cents"],
                    "final_status": may_res["vaultops_execution"]["final_status"],
                    "total_refunded_cents": may_res["vaultops_execution"][
                        "total_refunded_cents"
                    ],
                },
                "aug_2026": {
                    "ok": aug_ok,
                    "policy_doc_id": aug_res["citedesk_policy"]["doc_id"],
                    "policy_sha256_len": len(aug_res["citedesk_policy"]["sha256"]),
                    "cap_cents": aug_res["citedesk_policy"]["cap_cents"],
                    "final_status": aug_res["vaultops_execution"]["final_status"],
                    "total_refunded_cents": aug_res["vaultops_execution"][
                        "total_refunded_cents"
                    ],
                    "extends_prev_turn": aug_res["scottystudio_flywheel"][
                        "extends_prev_turn"
                    ],
                    "kv_cache_hit_ratio": aug_res["scottystudio_flywheel"][
                        "kv_cache_hit_ratio"
                    ],
                    "candidate_minus_baseline_nll": aug_res["scottystudio_flywheel"][
                        "contextual_learner"
                    ]["candidate_minus_baseline_nll"],
                    "holdout_mcc": aug_res["scottystudio_flywheel"][
                        "contextual_learner"
                    ]["holdout_mcc"],
                },
                "persistence_isolation": {
                    "ok": isolation_ok,
                    "pilot_tenant_cycles": tenant_cycles,
                    "other_tenant_cycles": other_cycles,
                },
            }
            if not closed_loop_ok:
                errors.append("ADR-011 closed-loop smoke cycle failed verification")
    finally:
        for k, v in saved_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    return {
        "ok": len(errors) == 0,
        "mode": "dry-run",
        "errors": errors,
        "checks": checks,
    }


def run_dry_run_smoke() -> dict[str, Any]:
    """Run the isolated production-profile dry-run smoke suite synchronously."""
    return asyncio.run(_run_dry_run_smoke_async())


async def _run_live_smoke_async(
    base_url: str,
    *,
    env: Mapping[str, str],
    bearer_token: str | None = None,
    timeout: float = 15.0,
    transport: httpx.AsyncBaseTransport | None = None,
) -> dict[str, Any]:
    errors: list[str] = []
    checks: dict[str, Any] = {}

    env_report = validate_live_env(env, mode="live")
    checks["env_validation"] = env_report
    if not env_report["ok"]:
        errors.extend(env_report["errors"])

    normalized_url = base_url.strip().rstrip("/")
    url_ok = normalized_url.startswith("https://") and bool(_safe_host(normalized_url))
    checks["base_url"] = {
        "ok": url_ok,
        "https": normalized_url.startswith("https://"),
        "host": _safe_host(normalized_url) if url_ok else None,
    }
    if not url_ok:
        errors.append("Live mode --base-url must be a valid https:// URL")
        return {
            "ok": False,
            "mode": "live",
            "errors": errors,
            "checks": checks,
        }

    token = (bearer_token or env.get("PILOT_SMOKE_TOKEN", "")).strip() or None

    async with httpx.AsyncClient(
        base_url=normalized_url, timeout=timeout, transport=transport
    ) as client:
        # 1. GET /healthz
        try:
            r_health = await client.get("/healthz")
            health_body = r_health.json() if r_health.status_code == 200 else {}
            health_ok = (
                r_health.status_code == 200
                and health_body.get("status") == "ok"
                and health_body.get("environment") == "production"
                and set(health_body.keys()) == {"status", "environment"}
            )
            checks["healthz"] = {
                "ok": health_ok,
                "status_code": r_health.status_code,
                "environment": health_body.get("environment"),
            }
            if not health_ok:
                errors.append("Live GET /healthz failed production liveness check")
        except httpx.HTTPError as exc:
            checks["healthz"] = {"ok": False, "error": type(exc).__name__}
            errors.append(f"Live GET /healthz request failed: {type(exc).__name__}")

        # 2. GET /readyz verifies the production database dependency is available.
        try:
            r_ready = await client.get("/readyz")
            ready_body = r_ready.json() if r_ready.status_code == 200 else {}
            ready_ok = (
                r_ready.status_code == 200
                and ready_body.get("status") == "ready"
                and ready_body.get("environment") == "production"
                and set(ready_body.keys()) == {"status", "environment"}
            )
            checks["readyz"] = {
                "ok": ready_ok,
                "status_code": r_ready.status_code,
                "environment": ready_body.get("environment"),
            }
            if not ready_ok:
                errors.append("Live GET /readyz failed production readiness check")
        except httpx.HTTPError as exc:
            checks["readyz"] = {"ok": False, "error": type(exc).__name__}
            errors.append(f"Live GET /readyz request failed: {type(exc).__name__}")

        # 3. Unauthenticated GET /v1/session -> 401
        try:
            r_unauth = await client.get("/v1/session")
            unauth_ok = r_unauth.status_code == 401
            checks["unauthenticated_session"] = {
                "ok": unauth_ok,
                "status_code": r_unauth.status_code,
            }
            if not unauth_ok:
                errors.append(
                    f"Live unauthenticated GET /v1/session expected 401, got {r_unauth.status_code}"
                )
        except httpx.HTTPError as exc:
            checks["unauthenticated_session"] = {
                "ok": False,
                "error": type(exc).__name__,
            }
            errors.append(
                f"Live unauthenticated GET /v1/session failed: {type(exc).__name__}"
            )

        # 4. Optional authenticated GET /v1/session
        if token is not None:
            try:
                r_auth = await client.get(
                    "/v1/session",
                    headers={"Authorization": f"Bearer {token}"},
                )
                auth_body = r_auth.json() if r_auth.status_code == 200 else {}
                auth_ok = r_auth.status_code == 200 and bool(auth_body.get("tenant_id"))
                checks["authenticated_session"] = {
                    "ok": auth_ok,
                    "status_code": r_auth.status_code,
                    "tenant_id": auth_body.get("tenant_id"),
                    "study_role": auth_body.get("study_role"),
                }
                if not auth_ok:
                    errors.append(
                        f"Live authenticated GET /v1/session failed (status {r_auth.status_code})"
                    )
            except httpx.HTTPError as exc:
                checks["authenticated_session"] = {
                    "ok": False,
                    "error": type(exc).__name__,
                }
                errors.append(
                    f"Live authenticated GET /v1/session failed: {type(exc).__name__}"
                )
        else:
            checks["authenticated_session"] = {
                "ok": True,
                "skipped": True,
                "reason": "No --bearer-token or PILOT_SMOKE_TOKEN provided",
            }

    return {
        "ok": len(errors) == 0,
        "mode": "live",
        "errors": errors,
        "checks": checks,
    }


def run_live_smoke(
    base_url: str,
    *,
    env: Mapping[str, str] | None = None,
    bearer_token: str | None = None,
    timeout: float = 15.0,
) -> dict[str, Any]:
    """Run live-mode pre-flight and endpoint probes synchronously."""
    return asyncio.run(
        _run_live_smoke_async(
            base_url,
            env=os.environ if env is None else env,
            bearer_token=bearer_token,
            timeout=timeout,
        )
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Agent OS Live-Mode Pilot Pre-Flight & Smoke Harness (ADR-013)"
    )
    parser.add_argument(
        "--mode",
        choices=("dry-run", "live"),
        default="dry-run",
        help="Execution mode: isolated production dry-run or live HTTPS probe",
    )
    parser.add_argument(
        "--base-url",
        default="",
        help="Target HTTPS base URL (required when --mode live)",
    )
    parser.add_argument(
        "--bearer-token",
        default=None,
        help="Optional bearer token for authenticated /v1/session probe in live mode (defaults to PILOT_SMOKE_TOKEN)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=15.0,
        help="HTTP request timeout in seconds for live probes",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.mode == "dry-run":
        report = run_dry_run_smoke()
    else:
        if not args.base_url:
            parser.error("--base-url is required when --mode live")
        report = run_live_smoke(
            args.base_url,
            env=os.environ,
            bearer_token=args.bearer_token,
            timeout=args.timeout,
        )

    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
