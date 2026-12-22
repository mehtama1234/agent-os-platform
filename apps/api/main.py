import asyncio
import hashlib
import hmac
import json
import logging
import os
import re
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.security import APIKeyCookie, APIKeyHeader
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy import select

from packages.core import AgentRun, EvalRun, RLJob
from apps.api.spa_static import SPAStaticFiles
from packages.core.database import (
    Conflict,
    Journal,
    PilotDatabase,
    records,
    set_tenant_context,
    tito_turns,
)
from packages.core.policy import get_policy
from packages.core.schemas import (
    Approval,
    Clarification,
    ProxyCall,
    RunRequest,
    TITOTurn,
)
from packages.plane1_execution.skill_registry import fingerprint, tenant_catalog
from packages.plane1_execution.tool_dispatch import digest
from packages.plane2_verification.macro_mcc import score_macro_mcc
from packages.plane3_flywheel.async_grpo_trainer import AsyncGRPOTrainer
from packages.plane3_flywheel.product_rollouts import (
    fresh_producers,
    public_trace,
    recorded_producers,
)
from packages.plane3_flywheel.harness_optimizer import ablate, apply_trigger_gate
from packages.plane3_flywheel.heldout import evaluate, freeze_case
from packages.plane3_flywheel.lineage import episode_origin
from packages.plane3_flywheel.sequence_stitcher import stitch_trajectory
from packages.plane3_flywheel.trajectory_manifest import TrajectoryManifest
from packages.plane3_flywheel.evidence_verifier import TrajectoryEvidenceVerifier
from packages.plane3_flywheel.integrity_index import (
    IntegrityReceiptConflict,
    TrajectoryIntegrityIndex,
    manifest_digest,
    receipt_payload,
)
from packages.plane3_flywheel.vaultops_receipts import VaultOpsReceiptStore
from packages.plane3_flywheel.retention import (
    product_artifact_retention_deadline,
    purge_closed_loop_outcome_evidence,
    purge_purpose_bound_runs,
)
from packages.plane3_flywheel.training_consent import (
    TrainingInvalidationStore,
    ProviderDeletionEvidenceStore,
    training_source_digest,
)
from packages.plane3_flywheel.training_tombstones import (
    valid_training_job_tombstone,
)
from packages.plane3_flywheel.trajectory_store import TrajectoryStore
from packages.plane3_flywheel.split_registry import (
    FreezeSplitRequest,
    freeze_grouped_split,
)
from packages.plane3_flywheel.split_registry import GroupedSplit
from packages.plane3_flywheel.split_store import SplitStore
from packages.plane3_flywheel.tito_training import (
    TitoTrainingManifestIntegrityError,
    TitoTrainingSourceManifest,
    TitoTrainingSourceStore,
    build_tito_sft_episodes,
    resolve_vaultops_finance_outcome,
    valid_tito_training_job_binding,
)
from packages.plane3_flywheel.tinker_adapter import (
    IncompatibleTrainingTarget,
    learner_for,
)
from packages.products.base import ROOT
from packages.products.registry import PRODUCTS
from packages.products.vaultops.routing_eval import (
    compare_routing,
    freeze_routing_suite,
)
from packages.products.vaultops.shadow import ShadowInput
from packages.products.vaultops.stripe_write_provider import StripeRefundProvider
from .shadow_contract import (
    Decision,
    PilotError,
    ReviewEntry,
    ReviewHistory,
    ShadowReport,
)
from .shadow_reviews import ReviewStore, purge_review_events_for_grant
from .vaultops_studies import purge_expired_studies, study_routes
from .tito_retention import (
    purge_tito_turns_for_inactive_grants,
    purge_tito_turns_for_source_family,
)
from .tito_body_limit import (
    MODEL_INGESTION_BODY_LIMIT_PATHS,
    RequestBodyLimitMiddleware,
)
from .runtime_config import (
    load_runtime_config,
    parse_json_mapping,
    validate_reviewer_config,
    validate_tenant_keys,
    validate_forgeproof_retention_days,
    validate_product_artifact_retention_days,
    validate_purpose_consent_use_retention_days,
    validate_purpose_withdrawal_cleanup_retention_days,
    validate_slo_thresholds,
    validate_slo_alert_webhooks,
)

HOSTED_SYNTHETIC_ROUTES = frozenset(
    {("GET", "/v1/citedesk/pilot/corpus")}
)
HOSTED_ROUTE_EXACT_PURPOSE_CONTROLS = frozenset(
    {
        ("POST", "/v1/citedesk/pilot/query"),
        ("POST", "/v1/citedesk/pilot/policy/resolve"),
        ("POST", "/v1/citedesk/pilot/verify"),
    }
)
HOSTED_ROUTE_PREPARATION_ONLY = frozenset(
    {
        ("POST", "/v1/citedesk/pilot/query/prepare"),
        ("POST", "/v1/citedesk/pilot/policy/resolve/prepare"),
        ("POST", "/v1/citedesk/pilot/verify/prepare"),
        ("POST", "/v1/citedesk/pilot/evidence/prepare"),
    }
)
HOSTED_ROUTE_CONTROL_ALLOWLIST = frozenset(
    {
        ("GET", "/v1/session"),
        ("POST", "/v1/session"),
        ("GET", "/v1/platform/slo"),
        ("GET", "/v1/consents/grants"),
        ("POST", "/v1/consents/grants"),
        ("GET", "/v1/consents/grants/{grant_id}"),
        ("GET", "/v1/consents/grants/{grant_id}/cleanup-attempts"),
        ("POST", "/v1/consents/grants/{grant_id}/withdraw"),
        ("POST", "/v1/source-families/{source_family_id}"),
        ("POST", "/v1/source-families/{source_family_id}/authorization"),
        ("GET", "/v1/source-families/{source_family_id}"),
        ("GET", "/v1/source-families/{source_family_id}/cleanup-attempts"),
        ("POST", "/v1/source-families/{source_family_id}/withdraw"),
        ("POST", "/v1/operator/provider-deletion-evidence"),
        ("GET", "/v1/operator/provider-deletion-evidence/{submission_id}"),
        ("POST", "/v1/operator/provider-deletion-evidence/{submission_id}/review"),
        ("GET", "/v1/rl/kill-switch"),
        ("PUT", "/v1/rl/kill-switch"),
        ("GET", "/v1/vaultops/writes/kill-switch"),
        ("PUT", "/v1/vaultops/writes/kill-switch"),
        ("DELETE", "/v1/citedesk/pilot/evidence/{evidence_id}"),
        ("POST", "/v1/citedesk/pilot/evidence/retention/purge"),
    }
)
HOSTED_DYNAMIC_AUTH_CONTROLS = frozenset(
    {
        ("POST", "/v1/trajectories/{trajectory_id}/revoke"),
        ("POST", "/v1/rl/jobs/{key}/interrupt"),
    }
)
NO_STORE_ROUTE_TEMPLATES = frozenset(
    {
        "/v1/runs",
        "/v1/runs/{key}",
        "/v1/runs/{key}/clarify",
        "/v1/runs/{key}/approve",
        "/v1/runs/{key}/stream",
        "/v1/proxy/execute",
        "/v1/evals/score",
        "/v1/skills/ablate",
        "/v1/trajectories/{trajectory_id}/revoke",
        "/v1/rl/jobs/{key}/interrupt",
        "/v1/rl/kill-switch",
        "/v1/rl/tito-training-sources",
        "/v1/vaultops/writes/kill-switch",
        "/v1/session",
        "/v1/platform/slo",
    }
)
NO_STORE_ROUTE_PREFIXES = (
    "/v1/source-families",
    "/v1/consents/grants",
    "/v1/operator/provider-deletion-evidence",
    "/v1/trajectories",
    "/v1/trajectory-splits",
    "/v1/runs",
    "/v1/rl/jobs",
    "/v1/vaultops/studies",
    "/v1/vaultops/shadow",
    "/v1/vaultops/routing",
    "/v1/vaultops/writes",
    "/v1/tito",
    "/v1/platform/closed-loop",
    "/v1/flywheel/fast-loop",
    "/v1/forgeproof/pilot",
    "/v1/citedesk/pilot",
    "/v1/governance/decision-replay",
)
CACHE_CONTROL_NO_STORE_HEADER = {
    "Cache-Control": {
        "description": "Prevents caching tenant-scoped control or revocation state.",
        "schema": {"type": "string", "example": "no-store"},
    }
}


def route_requires_no_store(path: str, route_path: str | None = None) -> bool:
    """Classify tenant-scoped data and control routes for runtime and OpenAPI."""
    if route_path in NO_STORE_ROUTE_TEMPLATES:
        return True
    return any(path == prefix or path.startswith(prefix + "/") for prefix in NO_STORE_ROUTE_PREFIXES)


def hosted_purpose_consent_required(environment: str, method: str, path: str) -> bool:
    """Return whether a hosted route remains fail-closed pending purpose coverage.

    Keep this policy independent from the HTTP middleware so the registered
    route matrix can be audited as the API surface evolves.
    """
    # Deployment probes and non-tenant public studio endpoints expose no tenant
    # state and remain reachable without tenant credentials.
    method = method.upper()
    if (method, path) in {
        ("GET", "/healthz"),
        ("GET", "/readyz"),
        ("GET", "/api/v1/public/press-kit"),
        ("POST", "/api/v1/public/roi-estimate"),
    }:
        return False
    if environment not in {"staging", "production"}:
        return False
    # ASGI middleware sees the concrete URL before FastAPI has populated the
    # matched route. Canonicalize parameterized control routes so the runtime
    # gate agrees with the route-template policy and audited matrix.
    classified_routes = (
        HOSTED_SYNTHETIC_ROUTES
        | HOSTED_ROUTE_EXACT_PURPOSE_CONTROLS
        | HOSTED_ROUTE_PREPARATION_ONLY
        | HOSTED_ROUTE_CONTROL_ALLOWLIST
    )
    for route_method, template in classified_routes:
        if route_method != method or "{" not in template:
            continue
        pattern = re.sub(r"\\\{[^/]+\\\}", r"[^/]+", re.escape(template))
        if re.fullmatch(pattern, path):
            path = template
            break
    if (
        (method, path) in HOSTED_SYNTHETIC_ROUTES
        or (method, path) in HOSTED_ROUTE_EXACT_PURPOSE_CONTROLS
        or (method, path) in HOSTED_ROUTE_PREPARATION_ONLY
        or (method, path) in HOSTED_ROUTE_CONTROL_ALLOWLIST
    ):
        return False

    def under(prefix: str) -> bool:
        return path == prefix or path.startswith(prefix + "/")

    if under("/v1/vaultops/studies") or under("/v1/vaultops/shadow"):
        return True
    if under("/v1/vaultops/routing"):
        return True
    if under("/v1/vaultops/writes"):
        if (method, path) not in {
            ("GET", "/v1/vaultops/writes/kill-switch"),
            ("PUT", "/v1/vaultops/writes/kill-switch"),
        }:
            return True
    if under("/v1/trajectories"):
        prefix, suffix = "/v1/trajectories/", "/revoke"
        middle = (
            path[len(prefix) : -len(suffix)]
            if path.startswith(prefix) and path.endswith(suffix)
            else ""
        )
        is_revoke_control = method == "POST" and bool(middle) and "/" not in middle
        return not is_revoke_control
    if under("/v1/trajectory-splits"):
        return True
    if under("/v1/runs") or path == "/v1/proxy/execute":
        return True
    if under("/v1/rl/jobs"):
        prefix, suffix = "/v1/rl/jobs/", "/interrupt"
        middle = (
            path[len(prefix) : -len(suffix)]
            if path.startswith(prefix) and path.endswith(suffix)
            else ""
        )
        is_interrupt_control = method == "POST" and bool(middle) and "/" not in middle
        return not is_interrupt_control
    if any(
        under(prefix)
        for prefix in (
            "/v1/tito",
            "/v1/platform/closed-loop",
            "/v1/flywheel/fast-loop",
            "/v1/forgeproof/pilot",
            "/v1/citedesk/pilot",
            "/v1/governance/decision-replay",
        )
    ):
        return True
    # New API operations are held until they are explicitly classified above
    # or covered by an exact-purpose exception. A new route outside today's
    # prefixes must never become hosted-accessible by default.
    return True
from .telemetry import PilotTelemetry
from .service_telemetry import ServiceTelemetry, evaluate_slo
from .service_slo_alerts import ServiceSloAlertDispatcher
from .vaultops_controls import VaultOpsWriteControls
from .learning_controls import LearningControls
from .purpose_consent import (
    CleanupHistoryChanged,
    GrantConflict,
    InvalidGrant,
    PurposeConsentLedger,
    ConsentPurpose,
    PurposeGrantInput,
    PurposeGrantList,
    PurposeGrantRecord,
    PurposeGrantWithdrawal,
    WithdrawalCleanupAttemptHistory,
)
from .citedesk_evidence import CiteDeskEvidenceStore
from packages.plane3_flywheel.source_family_registry import (
    SourceFamilyConflict,
    SourceFamilyRegistry,
    SourceFamilyRegistrationInput,
    SourceFamilySourceAuthorizationInput,
    SourceFamilyWithdrawalInput,
)
from .release_cohorts import reserve
from .vaultops_releases import (
    KEY as RELEASE_STATE_KEY,
    release_routes,
    scrub_release_artifacts_for_job,
)
from .proxy import execute_preview
from .runs import advance, approve, emit
from . import (
    citedesk_pilot,
    closed_loop,
    decision_replay,
    fast_loop,
    forgeproof_pilot,
    tito_gateway,
    vaultops_writes,
)
from .tito_proxy import HttpTitoProxy

TERMINAL = {"succeeded", "failed", "blocked_by_monitor"}
logger = logging.getLogger(__name__)


class FreshRollouts(BaseModel):
    request_id: str = Field(pattern="^[a-f0-9]{32}$")
    groups: int = Field(ge=1, le=16)
    seed: int = Field(default=0, ge=0, le=2**31 - 17)


class TrainingRequest(RLJob):
    source_run_ids: list[str] = Field(default_factory=list, max_length=128)
    tito_training_manifest_ids: list[
        Annotated[str, Field(min_length=32, max_length=32, pattern="^[a-f0-9]{32}$")]
    ] = Field(default_factory=list, max_length=128)
    tito_training_request_id: str | None = Field(
        default=None, pattern="^[a-f0-9]{32}$"
    )
    holdout_run_ids: list[str] = Field(default_factory=list, max_length=128)
    vaultops_evaluation: ShadowInput | None = None
    fresh_rollouts: FreshRollouts | None = None


class TrainingResult(BaseModel):
    """Stable identity fields for the extensible training-job response."""

    model_config = ConfigDict(extra="allow")

    job_id: str
    tenant_id: str
    status: str


class SessionSkill(BaseModel):
    slug: str
    name: str
    description: str
    sha256: str


class SessionResponse(BaseModel):
    """Tenant session state and UI capabilities; writes are checked again per endpoint."""

    tenant_id: str
    model_id: str
    skills: list[SessionSkill] = Field(default_factory=list)
    operator: str | None = None
    study_role: Literal["reviewer", "coordinator"] | None = None
    can_manage_routing: bool = False
    can_manage_governance: bool = False


class TrajectoryRevocationRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=512)


class EvaluationRequest(EvalRun):
    source_ref: str | None = Field(
        default=None,
        min_length=1,
        max_length=256,
        description="Opaque source identifier bound by the evaluation grant",
    )
    evaluation_grant_id: str | None = Field(
        default=None,
        pattern=r"^[a-f0-9]{32}$",
        description="Active evaluation grant bound to the canonical request payload digest",
    )


class ProviderDeletionEvidenceInput(BaseModel):
    target_type: str = Field(
        default="training_checkpoint",
        pattern="^(training_checkpoint|tito_provider_call)$",
    )
    checkpoint_id_sha256: str | None = Field(default=None, pattern="^[0-9a-f]{64}$")
    target_id_sha256: str | None = Field(default=None, pattern="^[0-9a-f]{64}$")
    source_family_id: str | None = Field(default=None, min_length=1, max_length=256)
    worklist_sha256: str = Field(pattern="^[0-9a-f]{64}$")
    provider_code: str = Field(pattern="^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$")
    outcome: str = Field(pattern="^(deleted_reported|absence_reported|retained_by_policy|unable_to_delete)$")
    evidence_sha256: str = Field(pattern="^[0-9a-f]{64}$")
    reason_code: str = Field(default="owner_attestation", pattern="^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$")


class ProviderDeletionEvidenceReviewInput(BaseModel):
    accepted: bool
    reason_code: str = Field(pattern="^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$")


class Ablation(EvaluationRequest):
    candidate: list[list[str]]
    skill_slug: str = "scoped-review"


def authorize_evaluation_request(owner, body, response, purpose_consents):
    """Authorize caller-supplied scoring inputs against their canonical digest."""
    response.headers["Cache-Control"] = "no-store"
    if not body.source_ref or not body.evaluation_grant_id:
        raise HTTPException(
            403,
            "An exact evaluation grant is required for supplied evaluation data",
        )
    payload = body.model_dump(exclude={"source_ref", "evaluation_grant_id"})
    source_sha256 = digest(payload)
    grant = purpose_consents.get(owner, body.evaluation_grant_id)
    if (
        grant is None
        or grant["status"] != "active"
        or grant["purpose"] != "evaluation"
        or grant["source_ref"] != body.source_ref
        or grant["source_sha256"] != source_sha256
    ):
        raise HTTPException(
            403,
            "Evaluation grant does not authorize this exact evaluation payload",
        )
    return payload, {
        "source_ref": body.source_ref,
        "source_sha256": source_sha256,
        "purpose": "evaluation",
    }


def create_app(url=None, access=None):
    runtime = load_runtime_config(explicit_access=access is not None)
    database_url = url or os.getenv("DATABASE_URL", "sqlite+aiosqlite:///agent-os.sqlite3")
    journal = Journal(
        database_url
    )
    write_controls = VaultOpsWriteControls(database_url)
    learning_controls = LearningControls(database_url)
    training_invalidations = TrainingInvalidationStore(database_url)
    provider_deletion_evidence = ProviderDeletionEvidenceStore(database_url)

    async def training_source_invalidation_reason(owner, source):
        if source.get("source_kind") == "tito_manifest":
            manifest_id = source.get("manifest_id") or source.get("source_id")
            if not isinstance(manifest_id, str):
                return "manifest_identity_missing"

            def validate_tito_source():
                try:
                    manifest = tito_training_sources.get(
                        tenant_id=owner, manifest_id=manifest_id
                    )
                except TitoTrainingManifestIntegrityError:
                    return "manifest_integrity_review"
                if manifest is None:
                    return "manifest_missing"
                if (manifest.authorization_sha256 != source.get("source_sha256")
                        or manifest.authorization_sha256
                        != source.get("authorization_sha256")
                        or manifest.training_grant_id != source.get("training_grant_id")
                        or manifest.retention_grant_id != source.get("retention_grant_id")
                        or manifest.outcome.verifier_receipt_sha256
                        != source.get("outcome_receipt_sha256")
                        or manifest.source_family_id != source.get("source_family_id")
                        or manifest.source_family_registration_sha256
                        != source.get("source_family_registration_sha256")
                        or [item.model_dump(mode="json") for item in manifest.turns]
                        != source.get("turns")
                        or sorted({grant_id for item in manifest.turns
                                   for grant_id in item.capture_grant_ids})
                        != source.get("capture_grant_ids")):
                    return "manifest_changed"

                def verify_current_outcome(reference):
                    return reference == manifest.outcome

                def verify_current_outcome_in_transaction(connection, current_manifest):
                    if current_manifest != manifest:
                        return False
                    resolved = resolve_vaultops_finance_outcome(
                        connection,
                        current_manifest,
                        finance_adjudicators=finance_adjudicators,
                        blind_reviewers=blind_reviewers,
                    )
                    return bool(
                        resolved
                        and current_manifest.outcome == manifest.outcome
                        and resolved["outcome"] == "verified"
                    )

                if not tito_training_sources.validate_for_preparation(
                    manifest,
                    ledger=purpose_consents,
                    verify_outcome=verify_current_outcome,
                    verify_outcome_in_transaction=verify_current_outcome_in_transaction,
                ):
                    return "manifest_or_grant_inactive"
                from apps.api.purpose_consent import purpose_consent_uses

                use_ids = source.get("purpose_use_receipt_ids")
                use_snapshot = source.get("training_use_snapshot_sha256")
                expected_grants = {
                    manifest.training_grant_id,
                    manifest.retention_grant_id,
                    *(grant_id for item in manifest.turns
                      for grant_id in item.capture_grant_ids),
                }
                if (not isinstance(use_ids, list) or not use_ids
                        or any(not isinstance(use_id, str) or len(use_id) != 32
                               or any(char not in "0123456789abcdef" for char in use_id)
                               for use_id in use_ids)
                        or len(set(use_ids)) != len(use_ids)
                        or not isinstance(use_snapshot, str)
                        or len(use_snapshot) != 64
                        or any(char not in "0123456789abcdef" for char in use_snapshot)):
                    return "training_use_receipts_missing"
                with tito_training_sources.database.connect(owner) as connection:
                    rows = connection.execute(
                        select(
                            purpose_consent_uses.c.use_id,
                            purpose_consent_uses.c.grant_id,
                            purpose_consent_uses.c.operation,
                            purpose_consent_uses.c.snapshot_sha256,
                            purpose_consent_uses.c.retention_until,
                        ).where(
                            purpose_consent_uses.c.tenant_id == owner,
                            purpose_consent_uses.c.use_id.in_(use_ids),
                        )
                    ).fetchall()
                def use_receipt_expired(value):
                    try:
                        deadline = datetime.fromisoformat(value)
                    except (TypeError, ValueError):
                        return True
                    return (
                        deadline.tzinfo is None
                        or deadline.utcoffset() is None
                        or deadline.astimezone(timezone.utc) <= datetime.now(timezone.utc)
                    )

                if (len(rows) != len(use_ids)
                        or {row[0] for row in rows} != set(use_ids)
                        or {row[1] for row in rows} != expected_grants
                        or any(row[2] != "training.tito_manifest"
                               or row[3] != use_snapshot
                               or use_receipt_expired(row[4]) for row in rows)):
                    return "training_use_receipts_changed"
                return None

            return await asyncio.to_thread(validate_tito_source)
        if source.get("source_kind", "journal_run") != "journal_run":
            return "unsupported_source_kind"
        grant = purpose_consents.get(owner, source.get("training_grant_id", ""))
        if grant is None:
            return "grant_missing"
        if (
            grant["purpose"] != "training"
            or grant["source_ref"] != source.get("run_id")
            or grant["source_sha256"] != source.get("source_sha256")
        ):
            return "grant_mismatch"
        if grant["status"] == "withdrawn":
            return "grant_withdrawn"
        if grant["status"] == "expired":
            return "grant_expired"
        if grant["status"] != "active":
            return "grant_invalid"
        current = await journal.load(owner, source.get("run_id", ""))
        if current is None:
            return "source_missing"
        if not await run_purpose_binding_active(owner, current[1]):
            return "source_purpose_inactive"
        if training_source_digest(current[1]) != source.get("source_sha256"):
            return "source_changed"
        return None

    async def training_sources_active(owner, sources, job=None):
        for source in sources:
            reason = await training_source_invalidation_reason(owner, source)
            if reason:
                if job and source.get("training_grant_id") and source.get(
                    "source_sha256"
                ):
                    training_invalidations.record(owner, job, source, reason)
                return False
        return True

    tokens = (
        access
        if access is not None
        else parse_json_mapping(
            os.getenv("AGENT_TENANT_KEYS", "{}"), "AGENT_TENANT_KEYS"
        )
    )
    validate_tenant_keys(tokens, runtime.environment)
    forgeproof_retention_days = parse_json_mapping(
        os.getenv("FORGEPROOF_RETENTION_DAYS", "{}"),
        "FORGEPROOF_RETENTION_DAYS",
    )
    validate_forgeproof_retention_days(forgeproof_retention_days, tokens.keys())
    product_artifact_retention_days = parse_json_mapping(
        os.getenv("PRODUCT_ARTIFACT_RETENTION_DAYS", "{}"),
        "PRODUCT_ARTIFACT_RETENTION_DAYS",
    )
    validate_product_artifact_retention_days(product_artifact_retention_days, tokens.keys())
    purpose_use_retention_days = parse_json_mapping(
        os.getenv("PURPOSE_CONSENT_USE_RETENTION_DAYS", "{}"),
        "PURPOSE_CONSENT_USE_RETENTION_DAYS",
    )
    validate_purpose_consent_use_retention_days(purpose_use_retention_days, tokens.keys())
    cleanup_retention_days = parse_json_mapping(
        os.getenv("PURPOSE_WITHDRAWAL_CLEANUP_RETENTION_DAYS", "{}"),
        "PURPOSE_WITHDRAWAL_CLEANUP_RETENTION_DAYS",
    )
    validate_purpose_withdrawal_cleanup_retention_days(cleanup_retention_days, tokens.keys())
    purpose_consents = PurposeConsentLedger(database_url, purpose_use_retention_days, cleanup_retention_days)
    tito_training_sources = TitoTrainingSourceStore(PilotDatabase(database_url))
    citedesk_artifact_key = os.getenv("CITEDESK_ARTIFACT_KEY")
    citedesk_evidence_store = CiteDeskEvidenceStore(
        database_url, citedesk_artifact_key, purpose_consents
    )
    slo_thresholds = parse_json_mapping(
        os.getenv("PILOT_SLO_THRESHOLDS", "{}"), "PILOT_SLO_THRESHOLDS"
    )
    validate_slo_thresholds(slo_thresholds, tokens.keys())
    slo_alert_webhooks = parse_json_mapping(
        os.getenv("PILOT_SLO_ALERT_WEBHOOKS", "{}"),
        "PILOT_SLO_ALERT_WEBHOOKS",
    )
    validate_slo_alert_webhooks(
        slo_alert_webhooks, tokens.keys(), threshold_tenants=slo_thresholds
    )
    policy = get_policy()

    @asynccontextmanager
    async def lifespan(app):
        await journal.open()
        closed_loop.configure_database(database_url)
        fast_loop.configure_database(database_url)
        forgeproof_pilot.configure_database(
            database_url, forgeproof_retention_days or None
        )
        vaultops_provider = None
        stripe_write_key = os.getenv("VAULTOPS_STRIPE_RESTRICTED_KEY")
        if stripe_write_key:
            if runtime.environment not in {"staging", "production"}:
                raise RuntimeError(
                    "VAULTOPS_STRIPE_RESTRICTED_KEY is accepted only in staging or production"
                )
            vaultops_provider = StripeRefundProvider(stripe_write_key)
        vaultops_writes.reset_write_runtime(
            db_url=database_url, provider=vaultops_provider
        )
        tito_proxy = None
        tito_upstream = os.getenv("TITO_UPSTREAM_URL")
        if tito_upstream:
            if runtime.environment in {"staging", "production"} and not tito_upstream.startswith("https://"):
                raise RuntimeError("TITO_UPSTREAM_URL must use HTTPS in staging and production")
            tito_proxy = HttpTitoProxy(tito_upstream, os.getenv("TITO_UPSTREAM_API_KEY"))
            try:
                negotiated = await tito_proxy.negotiate()
                tito_gateway.reset_gateway(
                    provider=negotiated["provider"],
                    base_checkpoint=negotiated["model"],
                    sampling_checkpoint=negotiated["sampling_checkpoint"],
                    tokenizer_revision=negotiated["tokenizer_revision"],
                    capabilities=tito_proxy.capabilities,
                )
            except Exception:
                await tito_proxy.close()
                await journal.engine.dispose()
                raise
        app.state.tito_proxy = tito_proxy
        recovery_worker = None
        telemetry_retention_worker = None
        slo_alert_worker = None
        in_process_workers_enabled = os.getenv("AGENT_DISABLE_IN_PROCESS_WORKERS", "").strip().lower() not in {"1", "true", "yes"}
        if (
            in_process_workers_enabled
            and runtime.environment in {"staging", "production"}
            and tokens
            and vaultops_writes.live_recovery_provider_ready()
        ):
            recovery_worker = asyncio.create_task(
                vaultops_writes.run_outbox_worker(tokens.keys(), controls=write_controls)
            )
        if in_process_workers_enabled and runtime.environment in {"staging", "production"} and tokens:
            telemetry_retention_worker = asyncio.create_task(
                service_telemetry.run_retention_worker(list(tokens.keys()))
            )
        if in_process_workers_enabled and runtime.environment in {"staging", "production"} and (
            set(slo_thresholds) & set(slo_alert_webhooks)
        ):
            slo_alert_worker = asyncio.create_task(slo_alert_dispatcher.run_worker())
        try:
            yield
        finally:
            if tito_proxy is not None:
                await tito_proxy.close()
            if recovery_worker is not None:
                recovery_worker.cancel()
                await asyncio.gather(recovery_worker, return_exceptions=True)
            if telemetry_retention_worker is not None:
                telemetry_retention_worker.cancel()
                await asyncio.gather(
                    telemetry_retention_worker, return_exceptions=True
                )
            if slo_alert_worker is not None:
                slo_alert_worker.cancel()
                await asyncio.gather(slo_alert_worker, return_exceptions=True)
            await journal.engine.dispose()

    from apps.api.production_middleware import (
        RequestCorrelationAndSecurityMiddleware,
        TenantRateLimitMiddleware,
        parse_rate_limit_rpm,
    )
    from apps.api.routers import public_studio
    from apps.api.routers.health import build_health_router

    app = FastAPI(title="Agent OS", lifespan=lifespan)
    app.add_middleware(
        RequestBodyLimitMiddleware, paths=MODEL_INGESTION_BODY_LIMIT_PATHS
    )
    rate_limit_rpm = parse_rate_limit_rpm()
    if rate_limit_rpm > 0:
        app.add_middleware(TenantRateLimitMiddleware, rpm=rate_limit_rpm)
    app.add_middleware(
        RequestCorrelationAndSecurityMiddleware, environment=runtime.environment
    )
    app.include_router(
        build_health_router(journal=journal, environment=runtime.environment)
    )
    app.include_router(public_studio.router)
    app.state.journal = journal
    app.state.tito_proxy = None
    reviews = ReviewStore(journal.engine, runtime.audit_page_size)
    app.state.vaultops_reviews = reviews
    trajectories = TrajectoryStore(journal.engine)
    adjudication_receipts = VaultOpsReceiptStore(journal.engine)
    splits = SplitStore(journal.engine)
    app.state.trajectories = trajectories
    app.state.splits = splits

    tenant_header = APIKeyHeader(
        name="Authorization",
        scheme_name="TenantAuthorization",
        description="Supply Bearer followed by the tenant or operator credential.",
        auto_error=False,
    )
    tenant_cookie = APIKeyCookie(
        name="agent_session", scheme_name="TenantSession", auto_error=False
    )

    blind_reviewers = parse_json_mapping(
        os.getenv("VAULTOPS_STUDY_REVIEWERS", "{}"), "VAULTOPS_STUDY_REVIEWERS"
    )
    validate_reviewer_config(tokens, blind_reviewers)
    finance_adjudicators = parse_json_mapping(
        os.getenv("VAULTOPS_FINANCE_ADJUDICATORS", "{}"),
        "VAULTOPS_FINANCE_ADJUDICATORS",
    )
    validate_reviewer_config(tokens, finance_adjudicators)
    for owner, adjudicators in finance_adjudicators.items():
        if set(adjudicators) & set(blind_reviewers.get(owner, [])):
            raise ValueError(
                "Finance adjudicators must use separate identities from routing reviewers"
            )
    source_coverage_owners = parse_json_mapping(
        os.getenv("VAULTOPS_COHORT_SOURCE_OWNERS", "{}"),
        "VAULTOPS_COHORT_SOURCE_OWNERS",
    )
    validate_reviewer_config(
        tokens,
        source_coverage_owners,
        role_name="source coverage owner",
        setting_name="VAULTOPS_COHORT_SOURCE_OWNERS",
    )
    for owner, coverage_owners in source_coverage_owners.items():
        if set(coverage_owners) & (
            set(blind_reviewers.get(owner, []))
            | set(finance_adjudicators.get(owner, []))
        ):
            raise ValueError(
                "Source coverage owners must use separate identities from routing reviewers and finance adjudicators"
            )
    source_family_registry = SourceFamilyRegistry(journal.engine)
    evidence_verifier = TrajectoryEvidenceVerifier(
        journal.engine,
        adjudication_receipts,
        purpose_consents,
        blind_reviewers,
        citedesk_evidence_store,
        source_family_registry,
    )
    integrity_index = TrajectoryIntegrityIndex(journal.engine)
    purpose_grantors = parse_json_mapping(
        os.getenv("AGENT_PURPOSE_GRANTORS", "{}"), "AGENT_PURPOSE_GRANTORS"
    )
    if not isinstance(purpose_grantors, dict) or any(
        not isinstance(names, list)
        or not names
        or not all(isinstance(name, str) and name for name in names)
        for names in purpose_grantors.values()
    ):
        raise ValueError("AGENT_PURPOSE_GRANTORS must map tenants to non-empty operator-name lists")
    if set(purpose_grantors) - set(tokens):
        raise ValueError("AGENT_PURPOSE_GRANTORS contains an unknown tenant")
    for grantor_tenant, operators in purpose_grantors.items():
        tenant_credentials = tokens[grantor_tenant]
        named_credentials = (
            tenant_credentials if isinstance(tenant_credentials, dict) else {}
        )
        if not set(operators).issubset(named_credentials):
            raise ValueError(
                "AGENT_PURPOSE_GRANTORS must name operators with tenant credentials"
            )
    telemetry = PilotTelemetry(journal.engine)
    service_telemetry = ServiceTelemetry(journal.engine)
    slo_alert_dispatcher = ServiceSloAlertDispatcher(
        journal.engine, service_telemetry, slo_thresholds, slo_alert_webhooks
    )
    app.state.runtime = runtime
    app.state.telemetry = telemetry
    app.state.service_telemetry = service_telemetry
    app.state.service_slo_alerts = slo_alert_dispatcher
    app.state.vaultops_write_controls = write_controls
    app.state.learning_controls = learning_controls
    app.state.purpose_consents = purpose_consents
    app.state.tito_training_sources = tito_training_sources
    app.state.citedesk_evidence_store = citedesk_evidence_store
    app.state.trajectory_integrity_index = integrity_index
    app.state.source_family_registry = source_family_registry
    app.state.training_invalidations = training_invalidations
    app.state.provider_deletion_evidence = provider_deletion_evidence
    app.state.vaultops_adjudication_receipts = adjudication_receipts
    app.state.vaultops_finance_adjudicators = finance_adjudicators
    app.state.auth_enforced = bool(tokens)

    async def scrub_revoked_training_job(
        owner: str,
        job_id: str,
        *,
        grant_id: str | None = None,
        source_run_id: str | None = None,
        source_run_ids: set[str] | None = None,
        source_family_id: str | None = None,
        reason: str,
    ) -> dict | None:
        """Tombstone application-side job payloads derived from a revoked source."""
        key = "job-" + job_id
        for _ in range(3):
            loaded = await journal.load(owner, key)
            if loaded is None:
                return None
            revision, job = loaded
            if not isinstance(job, dict):
                raise RuntimeError("training job record is malformed during revocation")
            if "payload_purged" in job and type(job.get("payload_purged")) is not bool:
                raise RuntimeError("training job purge marker is malformed")
            if job.get("payload_purged"):
                if not valid_training_job_tombstone(
                    job, tenant_id=owner, job_id=job_id
                ):
                    raise RuntimeError("training job tombstone is malformed")
                await scrub_release_artifacts_for_job(journal, owner, job_id, reason)
                if (
                    type(job.get("release_cleanup_version")) is not int
                    or job.get("release_cleanup_version") != 1
                ):
                    reconciled = dict(job)
                    reconciled["release_artifacts_scrubbed_at"] = (
                        datetime.now(timezone.utc).isoformat()
                    )
                    reconciled["release_cleanup_version"] = 1
                    try:
                        await journal.save(owner, key, revision, reconciled)
                    except Conflict:
                        continue
                    return reconciled
                return job
            source_manifest = job.get("source_manifest", [])
            if not isinstance(source_manifest, list):
                raise RuntimeError("training job source manifest is malformed")
            if any(not isinstance(source, dict) for source in source_manifest):
                raise RuntimeError("training job source manifest contains malformed lineage")
            all_sources = source_manifest
            used_sources = [
                source
                for source in all_sources
                if source.get("used_for_update")
            ]
            matched = [
                source
                for source in all_sources
                if (grant_id and source.get("training_grant_id") == grant_id)
                or (grant_id and source.get("retention_grant_id") == grant_id)
                or (grant_id and isinstance(source.get("capture_grant_ids"), list)
                    and grant_id in source["capture_grant_ids"])
                or (source_family_id and source.get("source_family_id") == source_family_id)
                or (
                    source.get("source_kind", "journal_run") == "journal_run"
                    and source_run_id
                    and source.get("run_id") == source_run_id
                )
                or (
                    source.get("source_kind", "journal_run") == "journal_run"
                    and source_run_ids
                    and source.get("run_id") in source_run_ids
                )
            ]
            legacy_source_values = job.get("source_run_ids", [])
            legacy_source_match_ids = sorted(
                source_run_ids
                & {
                    value
                    for value in legacy_source_values
                    if isinstance(value, str)
                }
            ) if source_run_ids and isinstance(legacy_source_values, list) else []
            legacy_source_match = bool(
                source_run_id
                and isinstance(job.get("source_run_ids"), list)
                and source_run_id in job["source_run_ids"]
            ) or bool(legacy_source_match_ids)
            if not matched and not legacy_source_match:
                return None

            checkpoint = job.get("checkpoint") or {}
            checkpoint_ref = checkpoint.get("checkpoint_id") or checkpoint.get("path")
            event_job = {**job, "job_id": job.get("job_id", job_id)}
            binding_material = sorted(
                (
                    str(source.get("run_id", "")),
                    str(source.get("source_sha256", "")),
                    str(source.get("training_grant_id", "")),
                )
                for source in all_sources
            )
            if legacy_source_match:
                legacy_ids = legacy_source_match_ids or [source_run_id or ""]
                binding_material.extend((run_id, "legacy", "") for run_id in legacy_ids)
                binding_material.sort()
            for source in all_sources:
                if not all(
                    isinstance(source.get(field), str) and source.get(field)
                    for field in ("run_id", "source_sha256", "training_grant_id")
                ):
                    continue
                source_matches = source in matched
                training_invalidations.record(
                    owner,
                    event_job,
                    source,
                    reason if source_matches else "derived_checkpoint_purged",
                )

            tombstone = {
                "job_id": job_id,
                "tenant_id": owner,
                "status": "revoked",
                "availability": "revoked",
                "checkpoint": None,
                "payload_purged": True,
                "payload_purged_at": datetime.now(timezone.utc).isoformat(),
                "purge_reason_code": reason,
                "source_bindings_sha256": digest(binding_material),
                "checkpoint_sha256": digest(checkpoint_ref) if checkpoint_ref else None,
                "release_artifacts_scrubbed_at": None,
                "release_cleanup_version": None,
                "application_payload_erased": True,
                "external_checkpoint_deletion": "not_verified",
            }
            for nested_key in ("holdout", "vaultops_evaluation"):
                nested = job.get(nested_key)
                candidate_ref = (
                    nested.get("candidate_checkpoint")
                    if isinstance(nested, dict)
                    else None
                )
                if candidate_ref:
                    tombstone[nested_key] = {
                        "candidate_checkpoint": "sha256:" + digest(candidate_ref)
                    }
            try:
                # Clear dependent routes before hiding the job. If release
                # cleanup fails, the next revocation/restore pass can still
                # discover this job and retry instead of skipping its tombstone.
                await scrub_release_artifacts_for_job(journal, owner, job_id, reason)
                tombstone["release_artifacts_scrubbed_at"] = (
                    datetime.now(timezone.utc).isoformat()
                )
                tombstone["release_cleanup_version"] = 1
                await journal.save(owner, key, revision, tombstone)
                tombstone["invalidation_events"] = training_invalidations.list_for_job(
                    owner, job_id
                )
                return tombstone
            except Conflict:
                continue
        raise Conflict("training job changed during all revocation retries")

    async def scrub_training_jobs_for_revocation(
        owner: str,
        *,
        grant_id: str | None = None,
        source_run_id: str | None = None,
        source_run_ids: set[str] | None = None,
        source_family_id: str | None = None,
        reason: str,
    ) -> int:
        async with journal.engine.connect() as connection:
            await set_tenant_context(connection, owner)
            jobs = (
                await connection.execute(
                    select(records.c.id, records.c.document).where(
                        records.c.tenant == owner,
                        records.c.id.like("job-%"),
                    )
                )
            ).all()
        scrubbed = 0
        unresolved = 0
        for row in jobs:
            key = row.id
            job = row.document
            if not isinstance(job, dict):
                unresolved += 1
                continue
            source_manifest = job.get("source_manifest", [])
            if (
                not isinstance(source_manifest, list)
                or any(not isinstance(source, dict) for source in source_manifest)
            ):
                unresolved += 1
                continue
            if any(
                source.get("source_kind", "journal_run")
                not in ("journal_run", "tito_manifest")
                or any(
                    not isinstance(source.get(field), str) or not source.get(field)
                    for field in ("run_id", "source_sha256", "training_grant_id")
                )
                for source in source_manifest
            ):
                unresolved += 1
                continue
            if (
                any(source.get("source_kind") == "tito_manifest" for source in source_manifest)
                or "tito_training_binding_sha256" in job
                or "tito_training_use" in job
            ) and not valid_tito_training_job_binding(job):
                unresolved += 1
                continue
            if not await asyncio.to_thread(
                tito_training_sources.job_binding_matches,
                tenant_id=owner,
                job_id=job.get("job_id", key.removeprefix("job-")),
                job_document=job,
            ):
                unresolved += 1
                continue
            legacy_sources = job.get("source_run_ids", [])
            if (
                not isinstance(legacy_sources, list)
                or any(not isinstance(source_id, str) or not source_id
                       for source_id in legacy_sources)
            ):
                unresolved += 1
                continue
            if grant_id and legacy_sources and not source_manifest:
                unresolved += 1
                continue
            if await scrub_revoked_training_job(
                owner,
                key.removeprefix("job-"),
                grant_id=grant_id,
                source_run_id=source_run_id,
                source_run_ids=source_run_ids,
                source_family_id=source_family_id,
                reason=reason,
            ):
                scrubbed += 1
        if unresolved:
            raise RuntimeError(
                "training job source lineage requires owner review"
            )
        return scrubbed

    async def scrub_training_jobs_with_inactive_sources(owner: str, *, reason: str) -> int:
        """Proactively erase derived jobs whose full source authorization is stale."""
        async with journal.engine.connect() as connection:
            await set_tenant_context(connection, owner)
            jobs = (
                await connection.execute(
                    select(records.c.id, records.c.document).where(
                        records.c.tenant == owner,
                        records.c.id.like("job-%"),
                    )
                )
            ).all()
        scrubbed = 0
        unresolved = 0
        for row in jobs:
            key = row.id
            job = row.document
            if not isinstance(job, dict):
                unresolved += 1
                continue
            sources = job.get("source_manifest", [])
            if (
                not isinstance(sources, list)
                or any(not isinstance(source, dict) for source in sources)
            ):
                unresolved += 1
                continue
            if any(
                source.get("source_kind", "journal_run") not in ("journal_run", "tito_manifest")
                or any(
                    not isinstance(source.get(field), str) or not source.get(field)
                    for field in ("run_id", "source_sha256", "training_grant_id")
                )
                for source in sources
            ):
                unresolved += 1
                continue
            if (
                any(source.get("source_kind") == "tito_manifest" for source in sources)
                or "tito_training_binding_sha256" in job
                or "tito_training_use" in job
            ) and not valid_tito_training_job_binding(job):
                unresolved += 1
                continue
            if not await asyncio.to_thread(
                tito_training_sources.job_binding_matches,
                tenant_id=owner,
                job_id=job.get("job_id", key.removeprefix("job-")),
                job_document=job,
            ):
                unresolved += 1
                continue
            legacy_sources = job.get("source_run_ids", [])
            if (
                not isinstance(legacy_sources, list)
                or any(not isinstance(source_id, str) or not source_id
                       for source_id in legacy_sources)
            ):
                unresolved += 1
                continue
            if legacy_sources and not sources:
                unresolved += 1
                continue
            stale = None
            for source in sources:
                if await training_source_invalidation_reason(owner, source):
                    stale = source
                    break
            if stale is not None and not isinstance(stale.get("run_id"), str):
                unresolved += 1
                continue
            if stale is not None:
                result = await scrub_revoked_training_job(
                    owner,
                    job.get("job_id", key.removeprefix("job-")),
                    source_run_id=stale["run_id"],
                    reason=reason,
                )
                scrubbed += int(result is not None)
        if unresolved:
            raise RuntimeError("training job source lineage requires owner review")
        return scrubbed

    def hosted_purpose_consent_gate(request: Request) -> bool:
        """Fail closed until each hosted data purpose has a durable grant registry."""
        return hosted_purpose_consent_required(
            runtime.environment, request.method, request.url.path
        )

    hosted_purpose_response = {
        503: {
            "model": PilotError,
            "description": "Hosted data-purpose operation is disabled until purpose-specific consent is enforced",
        }
    }
    hosted_sensitive_purpose_response = {
        503: {
            **hosted_purpose_response[503],
            "headers": CACHE_CONTROL_NO_STORE_HEADER,
        }
    }

    def authenticated_identity(auth: str):
        if runtime.allow_demo_auth and not tokens and not auth:
            return "demo", None
        for name, grant in tokens.items():
            credentials = grant if isinstance(grant, dict) else {None: grant}
            for operator, key in credentials.items():
                if key and hmac.compare_digest(auth.encode(), key.encode()):
                    return name, operator
        return None

    def identify(
        request: Request,
        authorization=Depends(tenant_header),
        session_key=Depends(tenant_cookie),
    ):
        auth = (authorization or "").removeprefix("Bearer ") or session_key or ""
        identity = authenticated_identity(auth)
        if identity is None:
            raise HTTPException(401, "Tenant credential required")
        owner, operator = identity
        request.state.tenant_id = owner
        request.state.operator = operator
        request.state.blind_reviewer = operator in blind_reviewers.get(owner, [])
        return owner

    @app.middleware("http")
    async def collect_service_metrics(request: Request, call_next):
        started = time.perf_counter()
        status_code = 500
        try:
            if hosted_purpose_consent_gate(request):
                auth = (
                    (request.headers.get("authorization") or "").removeprefix("Bearer ")
                    or request.cookies.get("agent_session")
                    or ""
                )
                identity = authenticated_identity(auth)
                if identity is None:
                    status_code = 401
                    response = JSONResponse(
                        status_code=401,
                        content={"detail": "Tenant credential required"},
                    )
                    response.headers["Cache-Control"] = "no-store"
                    return response
                owner, operator = identity
                request.state.tenant_id = owner
                request.state.operator = operator
                request.state.blind_reviewer = operator in blind_reviewers.get(
                    owner, []
                )
                status_code = 503
                response = JSONResponse(
                    status_code=503,
                    content={
                        "detail": "This hosted data purpose is disabled until purpose-specific consent grants with scope and revocation are enforced."
                    },
                )
                response.headers["Cache-Control"] = "no-store"
                return response
            response = await call_next(request)
            status_code = response.status_code
            route_path = getattr(request.scope.get("route"), "path", None)
            if route_requires_no_store(request.url.path, route_path):
                response.headers["Cache-Control"] = "no-store"
            return response
        finally:
            tenant_id = getattr(request.state, "tenant_id", None)
            if tenant_id:
                route = getattr(request.scope.get("route"), "path", "/unmatched")
                elapsed_ms = max(0, int((time.perf_counter() - started) * 1000))
                try:
                    await service_telemetry.record(
                        tenant_id, route, status_code, elapsed_ms
                    )
                except Exception:
                    # Telemetry must never turn a successful pilot request into a failure.
                    logger.exception("Failed to persist tenant request telemetry")

    def tenant(request: Request, owner=Depends(identify)):
        if getattr(request.state, "blind_reviewer", False):
            raise HTTPException(
                403, "This credential is restricted to blind adjudication"
            )
        return owner

    def purpose_grantor(request: Request, owner=Depends(tenant)):
        actor = getattr(request.state, "operator", None)
        if actor not in purpose_grantors.get(owner, []):
            raise HTTPException(403, "Configured purpose-grant authority required")
        return owner, actor

    def named_tenant_operator(request: Request, owner=Depends(tenant)):
        actor = getattr(request.state, "operator", None)
        if not actor:
            raise HTTPException(403, "A named tenant operator credential is required")
        return owner, actor

    consent_authority_errors = {
        403: {
            "model": PilotError,
            "description": "Configured purpose-grant authority required",
        }
    }

    from apps.api.routers.operator_deletion import build_operator_deletion_router

    app.include_router(
        build_operator_deletion_router(
            named_tenant_operator=named_tenant_operator,
            provider_deletion_evidence=provider_deletion_evidence,
            evidence_input_model=ProviderDeletionEvidenceInput,
            evidence_review_input_model=ProviderDeletionEvidenceReviewInput,
        )
    )

    from apps.api.routers.consents import build_consents_router

    app.include_router(
        build_consents_router(
            adjudication_receipts=adjudication_receipts,
            citedesk_evidence_store=citedesk_evidence_store,
            consent_authority_errors=consent_authority_errors,
            journal=journal,
            purpose_consents=purpose_consents,
            purpose_grantor=purpose_grantor,
            scrub_training_jobs_for_revocation=scrub_training_jobs_for_revocation,
            scrub_training_jobs_with_inactive_sources=scrub_training_jobs_with_inactive_sources,
            tito_training_sources=tito_training_sources,
        )
    )

    from apps.api.routers.source_families import build_source_families_router

    app.include_router(
        build_source_families_router(
            adjudication_receipts=adjudication_receipts,
            citedesk_evidence_store=citedesk_evidence_store,
            integrity_index=integrity_index,
            journal=journal,
            purpose_consents=purpose_consents,
            purpose_grantor=purpose_grantor,
            scrub_training_jobs_for_revocation=scrub_training_jobs_for_revocation,
            source_family_registry=source_family_registry,
            splits=splits,
            tito_training_sources=tito_training_sources,
            trajectories=trajectories,
        )
    )

    from apps.api.routers.platform_slo import build_platform_slo_router

    app.include_router(
        build_platform_slo_router(
            tenant=tenant,
            service_telemetry=service_telemetry,
            evaluate_slo=evaluate_slo,
            slo_thresholds=slo_thresholds,
            slo_alert_dispatcher=slo_alert_dispatcher,
            cache_control_header=CACHE_CONTROL_NO_STORE_HEADER,
        )
    )

    async def load(owner, key, *, run=True):
        row = await journal.load(owner, key)
        if not row or (run and "run" not in row[1]):
            raise HTTPException(404, "Record unavailable")
        if run and not await run_purpose_binding_active(owner, row[1]):
            raise HTTPException(404, "Record unavailable")
        return row

    async def run_purpose_binding_active(owner, document):
        binding = document.get("purpose_binding") if isinstance(document, dict) else None
        if binding is None:
            return True
        if (
            not isinstance(binding, dict)
            or binding.get("schema_version") != "run-purpose-binding.v1"
            or binding.get("tenant_id") != owner
            or not isinstance(binding.get("source_family_id"), str)
            or not isinstance(binding.get("source_ref"), str)
            or not isinstance(binding.get("source_sha256"), str)
            or not isinstance(binding.get("snapshot_sha256"), str)
            or not isinstance(binding.get("retention_until"), str)
            or not isinstance(binding.get("grant_bindings"), list)
        ):
            return False
        is_digest = lambda value: (
            isinstance(value, str)
            and len(value) == 64
            and all(char in "0123456789abcdef" for char in value)
        )
        request = document.get("request")
        if (
            not is_digest(binding["source_sha256"])
            or not is_digest(binding["snapshot_sha256"])
            or not isinstance(request, dict)
            or digest(request) != binding["snapshot_sha256"]
            or request.get("source_family_id") != binding["source_family_id"]
            or request.get("source_ref") != binding["source_ref"]
            or request.get("source_sha256") != binding["source_sha256"]
        ):
            return False
        try:
            retention_until = datetime.fromisoformat(binding["retention_until"])
        except (TypeError, ValueError):
            return False
        if (
            retention_until.tzinfo is None
            or retention_until.utcoffset() is None
            or retention_until.astimezone(timezone.utc) <= datetime.now(timezone.utc)
        ):
            return False
        run = document.get("run")
        if not isinstance(run, dict) or run.get("tenant_id") != owner:
            return False
        if run.get("product") not in {"forgeproof", "vaultops", "citedesk", "scottystudio"}:
            return False
        grants = binding["grant_bindings"]
        if (
            len(grants) != 2
            or {entry.get("purpose") for entry in grants if isinstance(entry, dict)}
            != {"evaluation", "retention"}
            or any(
                not isinstance(entry, dict)
                or set(entry) != {"grant_id", "purpose", "source_ref", "source_sha256"}
                or entry.get("source_ref") != binding["source_ref"]
                or entry.get("source_sha256") != binding["source_sha256"]
                or not isinstance(entry.get("grant_id"), str)
                or len(entry["grant_id"]) != 32
                or any(char not in "0123456789abcdef" for char in entry["grant_id"])
                for entry in grants
            )
            or len({entry["grant_id"] for entry in grants if isinstance(entry, dict)}) != 2
        ):
            return False
        return purpose_consents.authorize_and_record_use_bundle(
            owner,
            grants,
            source_family_id=binding["source_family_id"],
            product=run["product"],
            operation="supervised_run_read",
            snapshot_sha256=binding["snapshot_sha256"],
            record_use=False,
        )

    from apps.api.routers.rl_kill_switch import build_rl_kill_switch_router
    from apps.api.routers.trajectories import build_trajectories_router

    app.include_router(
        build_trajectories_router(
            tenant=tenant,
            trajectories=trajectories,
            source_family_registry=source_family_registry,
            evidence_verifier=evidence_verifier,
            integrity_index=integrity_index,
            splits=splits,
            scrub_training_jobs_for_revocation=scrub_training_jobs_for_revocation,
            digest=digest,
            logger=logger,
            revocation_request_model=TrajectoryRevocationRequest,
            freeze_split_request_model=FreezeSplitRequest,
            hosted_purpose_response=hosted_purpose_response,
            cache_control_header=CACHE_CONTROL_NO_STORE_HEADER,
        )
    )

    managers = json.loads(os.getenv("VAULTOPS_RELEASE_OPERATORS", "{}"))
    if not isinstance(managers, dict) or any(
        not isinstance(names, list) or not all(isinstance(name, str) for name in names)
        for names in managers.values()
    ):
        raise ValueError(
            "VAULTOPS_RELEASE_OPERATORS must map tenants to lists of operator names"
        )

    app.include_router(
        build_rl_kill_switch_router(
            tenant=tenant,
            learning_controls=learning_controls,
            managers=managers,
            cache_control_header=CACHE_CONTROL_NO_STORE_HEADER,
        )
    )

    app.include_router(
        release_routes(
            journal,
            reviews,
            tenant,
            managers,
            trajectories,
            training_grants_active=training_sources_active,
            learning_enabled=runtime.environment not in {"staging", "production"},
        )
    )
    app.include_router(
        study_routes(
            journal,
            identify,
            tenant,
            blind_reviewers,
            telemetry,
            runtime,
            purpose_consents,
            adjudication_receipts,
            finance_adjudicators,
            source_coverage_owners,
        )
    )

    # /healthz and /readyz are mounted via apps.api.routers.health.build_health_router

    async def release_state(owner):
        row = await journal.load(owner, RELEASE_STATE_KEY)
        return row[1] if row else {}

    async def published_job(owner, job, *, expected_job_id=None):
        if not isinstance(job, dict):
            raise HTTPException(503, "Training job record requires owner review")
        if "payload_purged" in job and type(job.get("payload_purged")) is not bool:
            raise HTTPException(503, "Training job record requires owner review")
        if job.get("payload_purged"):
            if not valid_training_job_tombstone(
                job,
                tenant_id=owner,
                job_id=expected_job_id or job.get("job_id"),
            ):
                raise HTTPException(503, "Training job tombstone requires owner review")
            return {
                **job,
                "invalidation_events": training_invalidations.list_for_job(
                    owner, job["job_id"]
                ),
            }
        if (
            not isinstance(job.get("job_id"), str)
            or not job.get("job_id")
            or (expected_job_id is not None and job["job_id"] != expected_job_id)
        ):
            raise HTTPException(503, "Training job identity requires owner review")
        source_manifest = job.get("source_manifest", [])
        if (
            not isinstance(source_manifest, list)
            or any(not isinstance(source, dict) for source in source_manifest)
            or not valid_tito_training_job_binding(job)
            or not await asyncio.to_thread(
                tito_training_sources.job_binding_matches,
                tenant_id=owner,
                job_id=job.get("job_id", expected_job_id),
                job_document=job,
            )
        ):
            raise HTTPException(503, "Training job source lineage requires owner review")
        state = await release_state(owner)
        if "rollouts" in job:
            job = {
                **job,
                "rollouts": [public_trace(trace) for trace in job["rollouts"]],
            }
        job_sources = [
            source
            for source in job.get("source_manifest", [])
            if isinstance(source, dict)
        ]
        used_sources = [source for source in job_sources if source.get("used_for_update")]
        selected = {
            source["run_id"]
            for source in job_sources
            if source.get("source_kind", "journal_run") == "journal_run"
            if isinstance(source.get("run_id"), str)
        }
        if "source_manifest" not in job:
            selected.update(job.get("source_run_ids", []))
        revoked_run_ids = selected.intersection(state.get("revoked_sources", []))
        revoked_run_ids.update(
            selected.intersection(await trajectories.list_revoked(owner, list(selected)))
        )
        if revoked_run_ids or (
            job.get("checkpoint") or {}
        ).get("checkpoint_id") in state.get("revoked_checkpoints", []):
            affected_source = next(
                (
                    source
                    for source in job_sources
                    if source.get("source_kind", "journal_run") == "journal_run"
                    and source.get("run_id") in revoked_run_ids
                ),
                None,
            )
            tombstone = await scrub_revoked_training_job(
                owner,
                job["job_id"],
                grant_id=(affected_source or {}).get("training_grant_id"),
                source_run_id=(affected_source or {}).get("run_id")
                or next(iter(revoked_run_ids), None),
                reason="trajectory_revoked",
            )
            if tombstone is not None:
                return tombstone
            return dict(job, checkpoint=None, availability="revoked")
        checkpoint_value = job.get("checkpoint")
        if checkpoint_value is not None and not isinstance(checkpoint_value, dict):
            raise HTTPException(503, "Training checkpoint record requires owner review")
        checkpoint_id = (checkpoint_value or {}).get("checkpoint_id")
        checkpoint_lineage_value = job.get("checkpoint_lineage")
        checkpoint_lineage_sources = (
            checkpoint_lineage_value.get("sources")
            if isinstance(checkpoint_lineage_value, dict)
            else None
        )
        checkpoint_lineage_well_formed = (
            isinstance(checkpoint_lineage_value, dict)
            and isinstance(checkpoint_lineage_sources, list)
            and all(isinstance(source, dict) for source in checkpoint_lineage_sources)
        )
        checkpoint_lineage = (
            checkpoint_lineage_value if checkpoint_lineage_well_formed else {}
        )
        if not checkpoint_lineage_well_formed:
            checkpoint_lineage_sources = []
        expected_bindings = sorted(
            (
                source.get("source_kind", "journal_run"),
                source.get("run_id") or "",
                source.get("source_sha256") or "",
                source.get("training_grant_id") or "",
            )
            for source in used_sources
            if source.get("source_sha256") and source.get("training_grant_id")
        )
        recorded_bindings = sorted(
            (
                source.get("source_kind", "journal_run"),
                source.get("run_id") or "",
                source.get("source_sha256") or "",
                source.get("training_grant_id") or "",
            )
            for source in checkpoint_lineage_sources
        )
        recorded_by_id = {
            source.get("manifest_id"): source
            for source in checkpoint_lineage_sources
            if source.get("source_kind") == "tito_manifest"
        }
        tito_lineage_matches = all(
            isinstance(source.get("manifest_id"), str)
            and (recorded := recorded_by_id.get(source["manifest_id"])) is not None
            and all(
                recorded.get(field) == source.get(field)
                for field in (
                    "authorization_sha256",
                    "retention_grant_id",
                    "capture_grant_ids",
                    "outcome_receipt_sha256",
                    "source_family_id",
                    "source_family_registration_sha256",
                    "turns_sha256",
                    "turns",
                    "training_use_snapshot_sha256",
                    "purpose_use_receipt_ids",
                )
            )
            for source in used_sources
            if source.get("source_kind") == "tito_manifest"
        )
        lineage_matches = (
            checkpoint_lineage_well_formed
            and bool(used_sources)
            and checkpoint_lineage.get("checkpoint_id") == checkpoint_id
            and expected_bindings == recorded_bindings
            and tito_lineage_matches
        )
        grant_bindings_active = (
            await training_sources_active(owner, job_sources, job)
            if job_sources
            else False
        )
        if job.get("checkpoint") and not lineage_matches:
            if used_sources and not lineage_matches:
                for source in used_sources:
                    if source.get("training_grant_id") and source.get("source_sha256"):
                        training_invalidations.record(
                            owner, job, source, "checkpoint_lineage_mismatch"
                        )
            tombstone = await scrub_revoked_training_job(
                owner,
                job["job_id"],
                source_run_id=(used_sources[0] or {}).get("run_id") if used_sources else None,
                reason="checkpoint_lineage_mismatch",
            )
            if tombstone is not None:
                return tombstone
            return dict(job, checkpoint=None, availability="revoked")
        if job_sources and not grant_bindings_active:
            # Missing, expired, withdrawn or changed exact-source grants invalidate
            # the whole derived job, not only its visible checkpoint field.
            reasons = [
                await training_source_invalidation_reason(owner, source)
                for source in job_sources
            ]
            reason = next((item for item in reasons if item), "source_invalidated")
            tombstone = await scrub_revoked_training_job(
                owner,
                job["job_id"],
                grant_id=next(
                    (
                        source.get("training_grant_id")
                        for source, invalid_reason in zip(job_sources, reasons)
                        if invalid_reason
                    ),
                    None,
                ),
                source_run_id=next(
                    (
                        source.get("run_id")
                        for source, invalid_reason in zip(job_sources, reasons)
                        if invalid_reason
                    ),
                    None,
                ),
                reason=reason,
            )
            if tombstone is not None:
                return tombstone
        if job.get("availability") == "revoked":
            job = {
                **job,
                "invalidation_events": training_invalidations.list_for_job(
                    owner, job["job_id"]
                ),
            }
        return job

    @app.exception_handler(Conflict)
    async def conflict(request, exc):
        return JSONResponse(
            {"detail": "Run changed. Refresh before retrying."}, status_code=409
        )

    from apps.api.routers.session import build_session_router
    from apps.api.routers.vaultops_shadow import build_vaultops_shadow_router

    app.include_router(
        build_session_router(
            identify=identify,
            journal=journal,
            root=ROOT,
            policy=policy,
            tenant_catalog=tenant_catalog,
            fingerprint=fingerprint,
            blind_reviewers=blind_reviewers,
            managers=managers,
            purpose_grantors=purpose_grantors,
            session_response_model=SessionResponse,
            cache_control_header=CACHE_CONTROL_NO_STORE_HEADER,
        )
    )
    app.include_router(
        build_vaultops_shadow_router(
            tenant=tenant,
            reviews=reviews,
        )
    )

    from apps.api.routers.runs import build_runs_router

    app.include_router(
        build_runs_router(
            tenant=tenant,
            runtime=runtime,
            policy=policy,
            source_family_registry=source_family_registry,
            product_artifact_retention_deadline=product_artifact_retention_deadline,
            digest=digest,
            tenant_catalog=tenant_catalog,
            journal=journal,
            root=ROOT,
            fingerprint=fingerprint,
            products=PRODUCTS,
            emit=emit,
            purpose_consents=purpose_consents,
            advance=advance,
            load=load,
            training_source_digest=training_source_digest,
            approve=approve,
            terminal_statuses=TERMINAL,
            run_request_model=RunRequest,
            clarification_model=Clarification,
            approval_model=Approval,
            hosted_sensitive_purpose_response=hosted_sensitive_purpose_response,
            cache_control_header=CACHE_CONTROL_NO_STORE_HEADER,
        )
    )

    from apps.api.routers.proxy_evals_skills import build_proxy_evals_skills_router

    app.include_router(
        build_proxy_evals_skills_router(
            tenant=tenant,
            load=load,
            execute_preview=execute_preview,
            authorize_evaluation_request=authorize_evaluation_request,
            purpose_consents=purpose_consents,
            score_macro_mcc=score_macro_mcc,
            products=PRODUCTS,
            journal=journal,
            root=ROOT,
            policy=policy,
            tenant_catalog=tenant_catalog,
            ablate=ablate,
            apply_trigger_gate=apply_trigger_gate,
            proxy_call_model=ProxyCall,
            evaluation_request_model=EvaluationRequest,
            ablation_model=Ablation,
            hosted_sensitive_purpose_response=hosted_sensitive_purpose_response,
            cache_control_header=CACHE_CONTROL_NO_STORE_HEADER,
        )
    )

    from apps.api.routers.rl_jobs import build_rl_jobs_router

    app.include_router(
        build_rl_jobs_router(
            adjudication_receipts=adjudication_receipts,
            blind_reviewers=blind_reviewers,
            finance_adjudicators=finance_adjudicators,
            hosted_purpose_response=hosted_purpose_response,
            journal=journal,
            learning_controls=learning_controls,
            load=load,
            published_job=published_job,
            purpose_consents=purpose_consents,
            purpose_use_retention_days=purpose_use_retention_days,
            release_state=release_state,
            reviews=reviews,
            runtime=runtime,
            tenant=tenant,
            tito_training_sources=tito_training_sources,
            training_sources_active=training_sources_active,
            trajectories=trajectories,
        )
    )

    app.include_router(vaultops_writes.make_router(tenant, write_controls, managers))
    app.include_router(tito_gateway.make_router(tenant))
    app.include_router(citedesk_pilot.make_router(
        tenant, citedesk_evidence_store, purpose_consents, source_family_registry
    ))
    app.include_router(
        closed_loop.make_router(tenant, purpose_consents, named_tenant_operator)
    )
    app.include_router(forgeproof_pilot.make_router(tenant))
    app.include_router(fast_loop.make_router(tenant))
    app.include_router(decision_replay.make_router(tenant))
    frontend_dist = Path(__file__).resolve().parents[1] / "web" / "dist"
    if frontend_dist.is_dir():
        app.mount("/", SPAStaticFiles(directory=frontend_dist, html=True), name="web-console")

    original_openapi = app.openapi

    def openapi_with_no_store_response_headers():
        schema = original_openapi()
        schema.setdefault("components", {}).setdefault("headers", {})[
            "CacheControlNoStore"
        ] = {
            "description": "Prevents caching tenant-scoped data or control state.",
            "schema": {"type": "string", "const": "no-store"},
        }
        header_ref = {"$ref": "#/components/headers/CacheControlNoStore"}
        tenant_authenticated_exceptions = (
            HOSTED_SYNTHETIC_ROUTES
            | HOSTED_ROUTE_EXACT_PURPOSE_CONTROLS
            | HOSTED_ROUTE_PREPARATION_ONLY
            | HOSTED_ROUTE_CONTROL_ALLOWLIST
            | HOSTED_DYNAMIC_AUTH_CONTROLS
        )
        for method, path in tenant_authenticated_exceptions:
            operation = schema.get("paths", {}).get(path, {}).get(method.lower())
            if operation is not None:
                operation.setdefault("responses", {}).setdefault(
                    "401",
                    {
                        "description": "Tenant credential required.",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/PilotError"}
                            }
                        },
                    },
                )
        for path, path_item in schema.get("paths", {}).items():
            if not route_requires_no_store(path, path):
                continue
            for method, operation in path_item.items():
                if method not in {"get", "post", "put", "patch", "delete"}:
                    continue
                for response in operation.get("responses", {}).values():
                    response.setdefault("headers", {})["Cache-Control"] = header_ref
        return schema

    app.openapi = openapi_with_no_store_response_headers
    return app


app = create_app()
