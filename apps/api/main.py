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
    # Deployment probes expose process/dependency state only and remain
    # reachable without tenant credentials.
    method = method.upper()
    if (method, path) in {("GET", "/healthz"), ("GET", "/readyz")}:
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
        if (
            runtime.environment in {"staging", "production"}
            and tokens
            and vaultops_writes.live_recovery_provider_ready()
        ):
            recovery_worker = asyncio.create_task(
                vaultops_writes.run_outbox_worker(tokens.keys(), controls=write_controls)
            )
        if runtime.environment in {"staging", "production"} and tokens:
            telemetry_retention_worker = asyncio.create_task(
                service_telemetry.run_retention_worker(list(tokens.keys()))
            )
        if runtime.environment in {"staging", "production"} and (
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

    @app.post(
        "/v1/operator/provider-deletion-evidence",
        status_code=201,
        responses={201: {"headers": {"Cache-Control": {"schema": {"type": "string"}}}}},
    )
    def report_provider_deletion_evidence(
        body: ProviderDeletionEvidenceInput,
        auth=Depends(named_tenant_operator),
    ):
        owner, actor = auth
        event_id = uuid4().hex
        try:
            result = provider_deletion_evidence.report(
                owner,
                event_id=event_id,
                actor_id=actor,
                target_type=body.target_type,
                checkpoint_id_sha256=body.checkpoint_id_sha256,
                target_id_sha256=body.target_id_sha256,
                source_family_id=body.source_family_id,
                worklist_sha256=body.worklist_sha256,
                provider_code=body.provider_code,
                outcome=body.outcome,
                evidence_sha256=body.evidence_sha256,
                reason_code=body.reason_code,
            )
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        return result

    @app.get(
        "/v1/operator/provider-deletion-evidence/{submission_id}",
        responses={200: {"headers": {"Cache-Control": {"schema": {"type": "string"}}}}},
    )
    def get_provider_deletion_evidence(
        submission_id: str, auth=Depends(named_tenant_operator)
    ):
        owner, _actor = auth
        evidence = provider_deletion_evidence.get_submission(owner, submission_id)
        if evidence is None:
            raise HTTPException(404, "Provider deletion evidence submission not found")
        return evidence

    @app.post(
        "/v1/operator/provider-deletion-evidence/{submission_id}/review",
        responses={200: {"headers": {"Cache-Control": {"schema": {"type": "string"}}}}},
    )
    def review_provider_deletion_evidence(
        submission_id: str,
        body: ProviderDeletionEvidenceReviewInput,
        auth=Depends(named_tenant_operator),
    ):
        owner, actor = auth
        try:
            return provider_deletion_evidence.review(
                owner,
                event_id=uuid4().hex,
                submission_id=submission_id,
                actor_id=actor,
                accepted=body.accepted,
                reason_code=body.reason_code,
            )
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        except IntegrityError as exc:
            raise HTTPException(409, "Provider deletion submission has already been reviewed") from exc

    @app.post(
        "/v1/consents/grants",
        status_code=201,
        response_model=PurposeGrantRecord,
        responses={
            201: {"headers": {"Cache-Control": {"schema": {"type": "string"}}}},
            403: {"model": PilotError, "description": "Configured purpose-grant authority required"},
            409: {"model": PilotError, "description": "Grant ID belongs to a different intent"},
        },
    )
    def create_purpose_grant(
        body: PurposeGrantInput, auth=Depends(purpose_grantor)
    ):
        owner, actor = auth
        try:
            return purpose_consents.create(owner, actor, body.model_dump())
        except InvalidGrant as exc:
            raise HTTPException(422, str(exc)) from exc
        except GrantConflict as exc:
            raise HTTPException(409, str(exc)) from exc

    @app.get(
        "/v1/consents/grants",
        response_model=PurposeGrantList,
        responses={
            **consent_authority_errors,
            200: {"headers": {"Cache-Control": {"schema": {"type": "string"}}}},
        },
    )
    def list_purpose_grants(
        purpose: ConsentPurpose,
        source_ref: str = Query(..., min_length=1, max_length=256),
        auth=Depends(purpose_grantor),
    ):
        owner, _ = auth
        return {
            "grants": purpose_consents.list(owner, purpose, source_ref),
        }

    @app.get(
        "/v1/consents/grants/{grant_id}",
        response_model=PurposeGrantRecord,
        responses={
            **consent_authority_errors,
            401: {"model": PilotError, "description": "Tenant credential required."},
            404: {"model": PilotError, "description": "Purpose grant unavailable"},
            200: {"headers": {"Cache-Control": {"schema": {"type": "string"}}}},
        },
    )
    def get_purpose_grant(
        grant_id: str,
        response: Response,
        auth=Depends(purpose_grantor),
    ):
        response.headers["Cache-Control"] = "no-store"
        owner, _ = auth
        grant = purpose_consents.get(owner, grant_id)
        if grant is None:
            raise HTTPException(404, "Purpose grant unavailable")
        return grant

    @app.get(
        "/v1/consents/grants/{grant_id}/cleanup-attempts",
        response_model=WithdrawalCleanupAttemptHistory,
        responses={
            **consent_authority_errors,
            401: {"model": PilotError, "description": "Tenant credential required."},
            404: {"model": PilotError, "description": "Purpose grant unavailable"},
            409: {"model": PilotError, "description": "Cleanup history changed during pagination"},
            200: {"headers": {"Cache-Control": {"schema": {"type": "string"}}}},
        },
    )
    def get_purpose_grant_cleanup_attempts(
        grant_id: str,
        request: Request,
        response: Response,
        limit: int = Query(default=20, ge=1, le=100),
        cursor: str | None = Query(default=None, max_length=2048),
        auth=Depends(purpose_grantor),
    ):
        response.headers["Cache-Control"] = "no-store"
        owner, _ = auth
        if purpose_consents.get(owner, grant_id) is None:
            raise HTTPException(404, "Purpose grant unavailable")
        if (
            len(request.query_params.getlist("cursor")) > 1
            or len(request.query_params.getlist("limit")) > 1
        ):
            raise HTTPException(422, "cleanup-history pagination parameters must be supplied once")
        try:
            return purpose_consents.page_cleanup_attempts(
                owner,
                target_type="purpose_grant",
                target_id=grant_id,
                limit=limit,
                cursor=cursor,
            )
        except InvalidGrant as exc:
            raise HTTPException(422, str(exc)) from exc
        except CleanupHistoryChanged as exc:
            raise HTTPException(409, str(exc)) from exc

    @app.post(
        "/v1/consents/grants/{grant_id}/withdraw",
        response_model=PurposeGrantRecord,
        responses={
            401: {"model": PilotError, "description": "Tenant credential required."},
            403: {"model": PilotError, "description": "Configured purpose-grant authority required"},
            404: {"model": PilotError, "description": "Purpose grant unavailable"},
            422: {"model": PilotError, "description": "Malformed purpose-grant withdrawal"},
            200: {
                "headers": {
                    "Cache-Control": {"schema": {"type": "string"}},
                    "X-Review-Events-Needs-Review": {"schema": {"type": "integer"}},
                    "X-TITO-Completion-Needs-Review": {"schema": {"type": "integer"}},
                    "X-TITO-Completion-Keys-SHA256": {"schema": {"type": "string"}},
                    "X-TITO-Training-Sources-Purged": {"schema": {"type": "integer"}},
                    "X-TITO-Training-Sources-Needs-Review": {"schema": {"type": "integer"}},
                    "X-TITO-Training-Sources-Candidate-IDs-SHA256": {"schema": {"type": "string"}},
                    "X-TITO-Training-Sources-Purged-IDs-SHA256": {"schema": {"type": "string"}},
                    "X-TITO-Training-Sources-Review-IDs-SHA256": {"schema": {"type": "string"}},
                    "X-TITO-Provider-Outcome-Needs-Review": {"schema": {"type": "integer"}},
                    "X-TITO-Provider-Outcome-Keys-SHA256": {"schema": {"type": "string"}},
                    "X-TITO-Cleanup-Status": {"schema": {"type": "string"}},
                    "X-Closed-Loop-Grant-Purged": {"schema": {"type": "integer"}},
                    "X-Closed-Loop-Grant-Needs-Review": {"schema": {"type": "integer"}},
                    "X-Closed-Loop-Outcome-Evidence-Purged": {"schema": {"type": "integer"}},
                    "X-Closed-Loop-Outcome-Evidence-Needs-Review": {"schema": {"type": "integer"}},
                    "X-Closed-Loop-Outcome-Evidence-IDs-SHA256": {"schema": {"type": "string"}},
                    "X-VaultOps-Grant-Bound-Receipts-Purged": {"schema": {"type": "integer"}},
                    "X-VaultOps-Receipt-Lineage-Needs-Review": {"schema": {"type": "integer"}},
                    "X-VaultOps-Receipt-Lineage-Candidates-SHA256": {"schema": {"type": "string"}},
                    "X-VaultOps-Study-Purge-Needs-Review": {"schema": {"type": "integer"}},
                    "X-Purpose-Bound-Runs-Purged": {"schema": {"type": "integer"}},
                    "X-Purpose-Bound-Runs-Needs-Review": {"schema": {"type": "integer"}},
                    "X-Cleanup-Needs-Review-Components": {"schema": {"type": "string"}},
                    "X-Withdrawal-Cleanup-Attempt-ID": {"schema": {"type": "string"}},
                    "X-Withdrawal-Cleanup-Result-SHA256": {"schema": {"type": "string"}},
                }
            },
            202: {
                "description": "Grant is withdrawn; dependent cleanup or intent integrity remains under review",
                "headers": {
                    "Cache-Control": {"schema": {"type": "string"}},
                    "X-TITO-Completion-Needs-Review": {"schema": {"type": "integer"}},
                    "X-TITO-Completion-Keys-SHA256": {"schema": {"type": "string"}},
                    "X-TITO-Training-Sources-Purged": {"schema": {"type": "integer"}},
                    "X-TITO-Training-Sources-Needs-Review": {"schema": {"type": "integer"}},
                    "X-TITO-Training-Sources-Candidate-IDs-SHA256": {"schema": {"type": "string"}},
                    "X-TITO-Training-Sources-Purged-IDs-SHA256": {"schema": {"type": "string"}},
                    "X-TITO-Training-Sources-Review-IDs-SHA256": {"schema": {"type": "string"}},
                    "X-TITO-Provider-Outcome-Needs-Review": {"schema": {"type": "integer"}},
                    "X-TITO-Provider-Outcome-Keys-SHA256": {"schema": {"type": "string"}},
                    "X-TITO-Cleanup-Status": {"schema": {"type": "string"}},
                    "X-Closed-Loop-Grant-Purged": {"schema": {"type": "integer"}},
                    "X-Closed-Loop-Grant-Needs-Review": {"schema": {"type": "integer"}},
                    "X-Closed-Loop-Outcome-Evidence-Purged": {"schema": {"type": "integer"}},
                    "X-Closed-Loop-Outcome-Evidence-Needs-Review": {"schema": {"type": "integer"}},
                    "X-Closed-Loop-Outcome-Evidence-IDs-SHA256": {"schema": {"type": "string"}},
                    "X-VaultOps-Grant-Bound-Receipts-Purged": {"schema": {"type": "integer"}},
                    "X-VaultOps-Receipt-Lineage-Needs-Review": {"schema": {"type": "integer"}},
                    "X-VaultOps-Receipt-Lineage-Candidates-SHA256": {"schema": {"type": "string"}},
                    "X-VaultOps-Study-Purge-Needs-Review": {"schema": {"type": "integer"}},
                    "X-Purpose-Bound-Runs-Purged": {"schema": {"type": "integer"}},
                    "X-Purpose-Bound-Runs-Needs-Review": {"schema": {"type": "integer"}},
                    "X-Cleanup-Needs-Review-Components": {"schema": {"type": "string"}},
                    "X-Withdrawal-Cleanup-Attempt-ID": {"schema": {"type": "string"}},
                    "X-Withdrawal-Cleanup-Result-SHA256": {"schema": {"type": "string"}},
                },
            },
        },
    )
    async def withdraw_purpose_grant(
        grant_id: str,
        body: PurposeGrantWithdrawal,
        response: Response,
        auth=Depends(purpose_grantor),
    ):
        response.headers["Cache-Control"] = "no-store"
        owner, actor = auth
        try:
            grant = purpose_consents.withdraw(
                owner,
                actor,
                grant_id,
                body.reason,
                start_cleanup_attempt=True,
            )
        except InvalidGrant as exc:
            raise HTTPException(422, str(exc)) from exc
        if grant is None:
            raise HTTPException(404, "Purpose grant unavailable")
        grant_integrity_invalid = grant.get("status") == "invalid"
        grant_revoked = grant.get("withdrawal") is not None
        if grant_integrity_invalid:
            response.status_code = 202
        cleanup_failures = set()
        cleanup_attempted = set()
        cleanup_attempt_info = grant.pop("_cleanup_attempt_start", None)
        if grant_integrity_invalid:
            cleanup_failures.add("grant_integrity")
        if cleanup_attempt_info is None:
            logger.error("Purpose-grant cleanup attempt was not atomically recorded")
            cleanup_failures.add("cleanup_ledger")
            response.status_code = 202
        unknown_candidates_digest = hashlib.sha256(
            b"cleanup_failure_candidate_ids_unavailable"
        ).hexdigest()
        empty_manifest_ids_digest = hashlib.sha256(b"[]").hexdigest()

        async def attempt_cleanup(component, operation, fallback):
            cleanup_attempted.add(component)
            try:
                result = operation()
                if hasattr(result, "__await__"):
                    result = await result
                return result
            except Exception:
                logger.error("Purpose-grant withdrawal cleanup failed for component %s", component)
                cleanup_failures.add(component)
                response.status_code = 202
                return fallback

        training_job_cleanup_incomplete = False
        if grant_revoked:
            await attempt_cleanup(
                "training_jobs_by_grant",
                lambda: scrub_training_jobs_for_revocation(
                    owner,
                    grant_id=grant_id,
                    reason="purpose_grant_withdrawn",
                ),
                0,
            )
            await attempt_cleanup(
                "training_jobs",
                lambda: scrub_training_jobs_with_inactive_sources(
                    owner,
                    reason="purpose_grant_withdrawn",
                ),
                0,
            )
            training_job_cleanup_incomplete = bool(
                {"training_jobs_by_grant", "training_jobs"} & cleanup_failures
            )

        purpose_run_cleanup = None
        if grant.get("purpose") in {"evaluation", "retention"} or grant_integrity_invalid:
            try:
                purpose_run_cleanup = await purge_purpose_bound_runs(
                    journal.engine, owner, grant_id=grant_id, apply=True
                )
            except Exception:
                logger.error("Purpose-bound run purge failed after grant withdrawal")
                cleanup_failures.add("purpose_bound_runs")
                purpose_run_cleanup = {
                    "purged_count": 0,
                    "invalid_lineage_count": 1,
                    "changed_during_purge": 0,
                    "status": "review_required",
                }
            response.headers["X-Purpose-Bound-Runs-Purged"] = str(
                purpose_run_cleanup["purged_count"]
            )
            response.headers["X-Purpose-Bound-Runs-Needs-Review"] = str(
                purpose_run_cleanup["invalid_lineage_count"]
                + purpose_run_cleanup["changed_during_purge"]
            )
        if citedesk_evidence_store is not None:
            await attempt_cleanup(
                "citedesk",
                lambda: citedesk_evidence_store.purge_for_grant(owner, grant_id),
                0,
            )
        if grant.get("purpose") in {"evaluation", "retention"} or grant_integrity_invalid:
            closed_loop_cleanup = await attempt_cleanup(
                "closed_loop",
                lambda: closed_loop.get_orchestrator().purge_for_grant(owner, grant_id),
                {"purged_count": 0, "review_required_count": 1},
            )
            response.headers["X-Closed-Loop-Grant-Purged"] = str(
                closed_loop_cleanup["purged_count"]
            )
            response.headers["X-Closed-Loop-Grant-Needs-Review"] = str(
                closed_loop_cleanup["review_required_count"]
            )
            outcome_cleanup = await attempt_cleanup(
                "closed_loop_outcomes",
                lambda: purge_closed_loop_outcome_evidence(
                    journal.engine, owner, retention_days=None, apply=True
                ),
                {
                    "purged_events": 0,
                    "purged_event_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
                    "lineage_review_groups": 1,
                    "invalid_or_missing_timestamps": 0,
                },
            )
            response.headers["X-Closed-Loop-Outcome-Evidence-Purged"] = str(
                outcome_cleanup.get("purged_events", 0)
            )
            response.headers["X-Closed-Loop-Outcome-Evidence-Needs-Review"] = str(
                outcome_cleanup.get("lineage_review_groups", 0)
                + outcome_cleanup.get("invalid_or_missing_timestamps", 0)
            )
            response.headers["X-Closed-Loop-Outcome-Evidence-IDs-SHA256"] = outcome_cleanup.get(
                "purged_event_ids_sha256", hashlib.sha256(b"[]").hexdigest()
            )
            if (
                closed_loop_cleanup["review_required_count"]
                or outcome_cleanup.get("lineage_review_groups", 0)
                or outcome_cleanup.get("invalid_or_missing_timestamps", 0)
            ):
                response.status_code = 202
                if closed_loop_cleanup["review_required_count"]:
                    cleanup_failures.add("closed_loop")
                if (
                    outcome_cleanup.get("lineage_review_groups", 0)
                    or outcome_cleanup.get("invalid_or_missing_timestamps", 0)
                ):
                    cleanup_failures.add("closed_loop_outcomes")
        if (
            grant.get("purpose") in {"evaluation", "retention"}
            or grant_integrity_invalid
        ):
            review_cleanup = await attempt_cleanup(
                "review_events",
                lambda: purge_review_events_for_grant(
                    journal.engine,
                    owner,
                    grant_id=grant_id,
                    source_ref=grant["source_ref"],
                    source_sha256=grant["source_sha256"],
                    apply=True,
                ),
                {"unbound_legacy_review_count": 1},
            )
            response.headers["X-Review-Events-Needs-Review"] = str(
                review_cleanup["unbound_legacy_review_count"]
            )
            if review_cleanup["unbound_legacy_review_count"]:
                response.status_code = 202
                cleanup_failures.add("review_events")
            await attempt_cleanup(
                "forgeproof",
                lambda: forgeproof_pilot.get_cage().purge_for_grant(
                    owner, grant_id, purpose_consents
                ),
                0,
            )
            study_cleanup = await attempt_cleanup(
                "vaultops",
                lambda: purge_expired_studies(
                    journal,
                    owner,
                    purpose_consents=purpose_consents,
                    receipt_store=adjudication_receipts,
                    # Purge studies lacking any active exact-source grant first;
                    # the targeted pass below also removes receipts bound to this
                    # grant when a replacement grant keeps the study itself valid.
                    apply=True,
                ),
                {
                    "consent_bound_receipts_purged": 0,
                    "consent_bound_receipts_review_required": 1,
                    "consent_bound_receipts_review_candidate_ids_sha256": unknown_candidates_digest,
                    "consent_check_errors": 1,
                },
            )
            study_purge_needs_review = (
                study_cleanup.get("consent_check_errors", 0)
                + study_cleanup.get("changed_during_purge", 0)
            )
            response.headers["X-VaultOps-Study-Purge-Needs-Review"] = str(
                study_purge_needs_review
            )
            response.headers["X-VaultOps-Grant-Bound-Receipts-Purged"] = str(
                study_cleanup["consent_bound_receipts_purged"]
            )
            response.headers["X-VaultOps-Receipt-Lineage-Needs-Review"] = str(
                study_cleanup["consent_bound_receipts_review_required"]
            )
            response.headers["X-VaultOps-Receipt-Lineage-Candidates-SHA256"] = study_cleanup[
                "consent_bound_receipts_review_candidate_ids_sha256"
            ]
            if study_cleanup["consent_bound_receipts_review_required"]:
                response.status_code = 202
                cleanup_failures.add("vaultops")
            if study_purge_needs_review:
                response.status_code = 202
                cleanup_failures.add("vaultops")
            if purpose_run_cleanup and purpose_run_cleanup["status"] != "complete":
                response.status_code = 202
                cleanup_failures.add("purpose_bound_runs")
        if grant_revoked:
            if training_job_cleanup_incomplete:
                manifest_cleanup = {
                    "purged_count": 0,
                    "needs_review_count": 1,
                    "status": "blocked_by_training_job_review",
                    "candidate_manifest_ids_sha256": unknown_candidates_digest,
                    "purged_manifest_ids_sha256": empty_manifest_ids_digest,
                    "review_manifest_ids_sha256": unknown_candidates_digest,
                }
                cleanup_failures.add("tito_training_sources")
                response.status_code = 202
            else:
                manifest_cleanup = await attempt_cleanup(
                    "tito_training_sources",
                    lambda: tito_training_sources.purge_for_grant(
                        tenant_id=owner,
                        grant_id=grant_id,
                        purged_at=datetime.now(timezone.utc),
                    ),
                    {
                        "purged_count": 0,
                        "needs_review_count": 1,
                        "candidate_manifest_ids_sha256": unknown_candidates_digest,
                        "purged_manifest_ids_sha256": empty_manifest_ids_digest,
                        "review_manifest_ids_sha256": unknown_candidates_digest,
                    },
                )
            response.headers["X-TITO-Training-Sources-Purged"] = str(
                manifest_cleanup["purged_count"]
            )
            response.headers["X-TITO-Training-Sources-Needs-Review"] = str(
                manifest_cleanup["needs_review_count"]
            )
            response.headers[
                "X-TITO-Training-Sources-Candidate-IDs-SHA256"
            ] = manifest_cleanup["candidate_manifest_ids_sha256"]
            response.headers[
                "X-TITO-Training-Sources-Purged-IDs-SHA256"
            ] = manifest_cleanup["purged_manifest_ids_sha256"]
            response.headers[
                "X-TITO-Training-Sources-Review-IDs-SHA256"
            ] = manifest_cleanup["review_manifest_ids_sha256"]
            if manifest_cleanup["needs_review_count"]:
                response.status_code = 202
                cleanup_failures.add("tito_training_sources")
            training_source_cleanup_incomplete = bool(
                manifest_cleanup["needs_review_count"]
            )
            if grant.get("purpose") in {"inference", "provider_processing", "retention"} or grant_integrity_invalid:
                if training_job_cleanup_incomplete or training_source_cleanup_incomplete:
                    block_reason = (
                        "blocked_by_training_job_review"
                        if training_job_cleanup_incomplete
                        else "blocked_by_training_source_review"
                    )
                    tito_cleanup = {
                        "pending_completion_count": 1,
                        "pending_completion_keys_sha256": unknown_candidates_digest,
                        "ambiguous_provider_outcome_count": 1,
                        "ambiguous_provider_outcome_keys_sha256": unknown_candidates_digest,
                        "status": block_reason,
                    }
                    cleanup_failures.add("tito")
                    response.status_code = 202
                else:
                    tito_cleanup = await attempt_cleanup(
                        "tito",
                        lambda: purge_tito_turns_for_inactive_grants(
                            journal.engine,
                            owner,
                            purpose_consents,
                            grant_id=grant_id,
                            apply=True,
                        ),
                        {
                            "pending_completion_count": 1,
                            "pending_completion_keys_sha256": unknown_candidates_digest,
                            "ambiguous_provider_outcome_count": 1,
                            "ambiguous_provider_outcome_keys_sha256": unknown_candidates_digest,
                            "status": "review_required",
                        },
                    )
                response.headers["X-TITO-Completion-Needs-Review"] = str(
                    tito_cleanup["pending_completion_count"]
                )
                response.headers["X-TITO-Completion-Keys-SHA256"] = tito_cleanup[
                    "pending_completion_keys_sha256"
                ]
                response.headers["X-TITO-Cleanup-Status"] = tito_cleanup["status"]
                response.headers["X-TITO-Provider-Outcome-Needs-Review"] = str(
                    tito_cleanup["ambiguous_provider_outcome_count"]
                )
                response.headers["X-TITO-Provider-Outcome-Keys-SHA256"] = tito_cleanup[
                    "ambiguous_provider_outcome_keys_sha256"
                ]
                if tito_cleanup["status"] != "complete":
                    response.status_code = 202
                    cleanup_failures.add("tito")
        if cleanup_failures:
            response.headers["X-Cleanup-Needs-Review-Components"] = ",".join(
                sorted(cleanup_failures)
            )
        try:
            if cleanup_attempt_info is None:
                raise RuntimeError("cleanup attempt start is missing")
            cleanup_attempt = purpose_consents.record_cleanup_attempt(
                owner,
                attempt_id=cleanup_attempt_info["attempt_id"],
                target_type="purpose_grant",
                target_id=grant_id,
                status=("review_required" if response.status_code == 202 or cleanup_failures else "complete"),
                started_at=cleanup_attempt_info["started_at"],
                completed_components=sorted(cleanup_attempted - cleanup_failures),
                failed_components=sorted(cleanup_failures),
            )
            response.headers["X-Withdrawal-Cleanup-Attempt-ID"] = cleanup_attempt[
                "attempt_id"
            ]
            response.headers["X-Withdrawal-Cleanup-Result-SHA256"] = cleanup_attempt[
                "result_sha256"
            ]
        except Exception:
            logger.error("Purpose-grant cleanup attempt could not be persisted")
            cleanup_failures.add("cleanup_ledger")
            response.status_code = 202
            response.headers["X-Cleanup-Needs-Review-Components"] = ",".join(
                sorted(cleanup_failures)
            )
        return grant

    @app.post(
        "/v1/source-families/{source_family_id}",
        status_code=201,
        responses={
            403: {"model": PilotError, "description": "Configured purpose-grant authority required"},
            409: {"model": PilotError, "description": "Source-family ID is already bound"},
        },
    )
    async def register_source_family(
        source_family_id: str,
        body: SourceFamilyRegistrationInput,
        auth=Depends(purpose_grantor),
    ):
        """Record an immutable named-owner family claim for verifier resolution."""
        owner, actor = auth
        try:
            return await source_family_registry.register(
                owner,
                source_family_id,
                authority_ref=body.authority_ref,
                authority_sha256=body.authority_sha256,
                registered_by=actor,
                members=[member.model_dump() for member in body.members],
            )
        except SourceFamilyConflict as exc:
            raise HTTPException(409, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post(
        "/v1/source-families/{source_family_id}/authorization",
        status_code=201,
        responses={
            403: {"model": PilotError, "description": "Configured purpose-grant authority required"},
            409: {"model": PilotError, "description": "Source-family authorization is already bound"},
        },
    )
    async def authorize_source_family(
        source_family_id: str,
        body: SourceFamilySourceAuthorizationInput,
        auth=Depends(purpose_grantor),
    ):
        """Bind exact VaultOps sources before product artifacts are created."""
        owner, actor = auth
        try:
            return await source_family_registry.authorize_sources(
                owner,
                source_family_id,
                authority_ref=body.authority_ref,
                authority_sha256=body.authority_sha256,
                authorized_by=actor,
                sources=[source.model_dump() for source in body.sources],
            )
        except SourceFamilyConflict as exc:
            raise HTTPException(409, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.get(
        "/v1/source-families/{source_family_id}",
        responses={
            403: {"model": PilotError, "description": "Configured purpose-grant authority required"},
            404: {"model": PilotError, "description": "Source family unavailable"},
        },
    )
    async def read_source_family(
        source_family_id: str,
        auth=Depends(purpose_grantor),
    ):
        owner, _ = auth
        registration = await source_family_registry.get(owner, source_family_id)
        if registration is None:
            raise HTTPException(404, "Source family unavailable")
        return registration

    @app.get(
        "/v1/source-families/{source_family_id}/cleanup-attempts",
        response_model=WithdrawalCleanupAttemptHistory,
        responses={
            401: {"model": PilotError, "description": "Tenant credential required."},
            403: {"model": PilotError, "description": "Configured purpose-grant authority required"},
            404: {"model": PilotError, "description": "Source family unavailable"},
            409: {"model": PilotError, "description": "Cleanup history changed during pagination"},
            200: {"headers": {"Cache-Control": {"schema": {"type": "string"}}}},
        },
    )
    async def get_source_family_cleanup_attempts(
        source_family_id: str,
        request: Request,
        response: Response,
        limit: int = Query(default=20, ge=1, le=100),
        cursor: str | None = Query(default=None, max_length=2048),
        auth=Depends(purpose_grantor),
    ):
        response.headers["Cache-Control"] = "no-store"
        owner, _ = auth
        if await source_family_registry.get(owner, source_family_id) is None:
            raise HTTPException(404, "Source family unavailable")
        if (
            len(request.query_params.getlist("cursor")) > 1
            or len(request.query_params.getlist("limit")) > 1
        ):
            raise HTTPException(422, "cleanup-history pagination parameters must be supplied once")
        try:
            return purpose_consents.page_cleanup_attempts(
                owner,
                target_type="source_family",
                target_id=source_family_id,
                limit=limit,
                cursor=cursor,
            )
        except InvalidGrant as exc:
            raise HTTPException(422, str(exc)) from exc
        except CleanupHistoryChanged as exc:
            raise HTTPException(409, str(exc)) from exc

    @app.post(
        "/v1/source-families/{source_family_id}/withdraw",
        responses={
            403: {"model": PilotError, "description": "Configured purpose-grant authority required"},
            404: {"model": PilotError, "description": "Source family unavailable"},
        },
    )
    async def withdraw_source_family(
        source_family_id: str,
        body: SourceFamilyWithdrawalInput,
        response: Response,
        auth=Depends(purpose_grantor),
    ):
        """Withdraw a source family, purge linked product evidence and derived artifacts, and report minimized lineage-review counts."""
        response.headers["Cache-Control"] = "no-store"
        owner, actor = auth
        registration = await source_family_registry.withdraw(
            owner,
            source_family_id,
            withdrawn_by=actor,
            reason=body.reason,
            start_cleanup_attempt=True,
        )
        if registration is None:
            raise HTTPException(404, "Source family unavailable")
        cleanup_attempt_info = registration.pop("_cleanup_attempt_start", None)
        citedesk_purged = 0
        forgeproof_purged = 0
        tito_family_purge = {
            "status": "complete",
            "candidate_turns": 0,
            "purged_turns": 0,
            "candidate_completions": 0,
            "purged_completions": 0,
            "scrubbed_provider_responses": 0,
            "pending_provider_operations": 0,
            "ambiguous_provider_operations": 0,
            "lineage_review": 0,
            "candidate_keys_sha256": hashlib.sha256(b"[]").hexdigest(),
        }
        cleanup_failures = set()
        cleanup_attempted = set()
        if cleanup_attempt_info is None:
            logger.error("Source-family cleanup attempt was not atomically recorded")
            cleanup_failures.add("cleanup_ledger")

        async def attempt_cleanup(component, operation, fallback):
            cleanup_attempted.add(component)
            try:
                result = operation()
                if hasattr(result, "__await__"):
                    result = await result
                return result
            except Exception:
                logger.error(
                    "Source-family withdrawal cleanup failed for component %s",
                    component,
                    exc_info=True,
                )
                cleanup_failures.add(component)
                return fallback

        registration["purpose_use_receipts"] = await attempt_cleanup(
            "purpose_use_receipt_summary",
            lambda: purpose_consents.family_use_summary(owner, source_family_id),
            {
                "status": "unavailable",
                "attributed_use_count": None,
                "attributed_use_ids_sha256": None,
                "legacy_unattributed_citedesk_use_count": None,
            },
        )

        training_job_cleanup_incomplete = False
        if registration["status"] == "withdrawn":
            member_source_ids = {
                member["record_id"]
                for member in registration.get("members", [])
                if isinstance(member, dict)
                and isinstance(member.get("record_id"), str)
            }
            listed_source_ids = await attempt_cleanup(
                "trajectory_source_inventory",
                lambda: trajectories.list_source_family_ids(owner, source_family_id),
                [],
            )
            affected_source_ids = member_source_ids | set(listed_source_ids)
            training_jobs_purged = await attempt_cleanup(
                "training_jobs",
                lambda: scrub_training_jobs_for_revocation(
                    owner,
                    source_run_ids=affected_source_ids,
                    source_family_id=source_family_id,
                    reason="source_family_withdrawn",
                ),
                0,
            )
            training_job_cleanup_incomplete = bool(
                {"training_jobs", "trajectory_source_inventory"} & cleanup_failures
            )

        purpose_bound_run_purge = await attempt_cleanup(
            "purpose_bound_runs",
            lambda: purge_purpose_bound_runs(
                journal.engine,
                owner,
                source_family_id=source_family_id,
                apply=True,
            ),
            {"purged_count": 0, "invalid_lineage_count": 1, "changed_during_purge": 0, "status": "review_required"},
        )
        if purpose_bound_run_purge["status"] != "complete":
            cleanup_failures.add("purpose_bound_runs_review")
        registration["purpose_bound_runs_purged"] = purpose_bound_run_purge["purged_count"]
        registration["purpose_bound_runs_lineage_review"] = (
            purpose_bound_run_purge["invalid_lineage_count"]
            + purpose_bound_run_purge["changed_during_purge"]
        )

        if registration["status"] == "withdrawn" and citedesk_evidence_store is not None:
            citedesk_purged = await attempt_cleanup(
                "citedesk",
                lambda: citedesk_evidence_store.purge_for_source_family(
                    owner, source_family_id
                ),
                0,
            )
        if registration["status"] == "withdrawn":
            if training_job_cleanup_incomplete:
                training_source_purge = {
                    "purged_count": 0,
                    "needs_review_count": 1,
                    "status": "blocked_by_training_job_review",
                    "candidate_manifest_ids_sha256": hashlib.sha256(
                        b"cleanup_failure_candidate_ids_unavailable"
                    ).hexdigest(),
                    "purged_manifest_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
                    "review_manifest_ids_sha256": hashlib.sha256(
                        b"cleanup_failure_candidate_ids_unavailable"
                    ).hexdigest(),
                }
                tito_family_purge = {
                    **tito_family_purge,
                    "status": "blocked_by_training_job_review",
                    "lineage_review": 1,
                }
                cleanup_failures.update(
                    {"tito_training_sources_review", "tito_family_payload_review"}
                )
            else:
                training_source_purge = await attempt_cleanup(
                    "tito_training_sources",
                    lambda: tito_training_sources.purge_for_source_family(
                        tenant_id=owner,
                        source_family_id=source_family_id,
                        purged_at=datetime.now(timezone.utc),
                    ),
                    {
                        "purged_count": 0,
                        "needs_review_count": 1,
                        "candidate_manifest_ids_sha256": hashlib.sha256(
                            b"cleanup_failure_candidate_ids_unavailable"
                        ).hexdigest(),
                        "purged_manifest_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
                        "review_manifest_ids_sha256": hashlib.sha256(
                            b"cleanup_failure_candidate_ids_unavailable"
                        ).hexdigest(),
                    },
                )
                if training_source_purge["needs_review_count"]:
                    tito_family_purge = {
                        **tito_family_purge,
                        "status": "blocked_by_training_source_review",
                        "lineage_review": 1,
                    }
                else:
                    tito_family_purge = await attempt_cleanup(
                        "tito_family_payloads",
                        lambda: purge_tito_turns_for_source_family(
                            journal.engine, owner, source_family_id, apply=True
                        ),
                        {
                            **tito_family_purge,
                            "status": "review_required",
                            "lineage_review": 1,
                        },
                    )
            registration["tito_training_sources_purged"] = training_source_purge[
                "purged_count"
            ]
            registration["tito_training_sources_needs_review"] = training_source_purge[
                "needs_review_count"
            ]
            registration["tito_training_sources_candidate_manifest_ids_sha256"] = (
                training_source_purge["candidate_manifest_ids_sha256"]
            )
            registration["tito_training_sources_purged_manifest_ids_sha256"] = (
                training_source_purge["purged_manifest_ids_sha256"]
            )
            registration["tito_training_sources_review_manifest_ids_sha256"] = (
                training_source_purge["review_manifest_ids_sha256"]
            )
            if training_source_purge["needs_review_count"]:
                cleanup_failures.add("tito_training_sources_review")
                cleanup_failures.add("tito_family_payload_review")
            if tito_family_purge.get("status") != "complete":
                cleanup_failures.add("tito_family_payload_review")
            forgeproof_purged = await attempt_cleanup(
                "forgeproof",
                lambda: forgeproof_pilot.get_cage().purge_for_source_family(
                    owner, source_family_id
                ),
                0,
            )
            integrity_receipts_purged = await attempt_cleanup(
                "trajectory_integrity_receipts",
                lambda: integrity_index.purge_source_family(owner, source_family_id),
                0,
            )
            trajectory_purge = await attempt_cleanup(
                "trajectory_manifests",
                lambda: trajectories.purge_source_family(owner, source_family_id),
                {"purged": 0, "status": "review_required", "lineage_review_candidate_count": 0},
            )
            split_purge = await attempt_cleanup(
                "trajectory_splits",
                lambda: splits.purge_source_family(owner, source_family_id),
                {"purged": 0, "status": "review_required", "lineage_review_candidate_count": 0},
            )
            vaultops_purge = await attempt_cleanup(
                "vaultops_studies_and_receipts",
                lambda: adjudication_receipts.purge_source_family(owner, source_family_id),
                {"studies_purged": 0, "receipts_purged": 0},
            )
            scottystudio_runs_purged = await attempt_cleanup(
                "scottystudio_runs",
                lambda: source_family_registry.purge_scottystudio_runs(
                    owner, source_family_id
                ),
                0,
            )
            closed_loop_purge = await attempt_cleanup(
                "closed_loop_cycles",
                lambda: closed_loop.get_orchestrator().purge_for_source_family(
                    owner, source_family_id
                ),
                {
                    "purged_count": 0,
                    "purged_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
                    "lineage_review_candidate_count": 0,
                    "lineage_review_candidate_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
                },
            )
            closed_loop_outcome_purge = await attempt_cleanup(
                "closed_loop_outcome_evidence",
                lambda: purge_closed_loop_outcome_evidence(
                    journal.engine, owner, retention_days=None, apply=True
                ),
                {
                    "status": "review_required",
                    "purged_events": 0,
                    "purged_event_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
                    "lineage_review_groups": 1,
                },
            )
        else:
            training_jobs_purged = 0
            integrity_receipts_purged = 0
            trajectory_purge = {"purged": 0, "status": "complete", "lineage_review_candidate_count": 0}
            split_purge = {"purged": 0, "status": "complete", "lineage_review_candidate_count": 0}
            vaultops_purge = {"studies_purged": 0, "receipts_purged": 0}
            scottystudio_runs_purged = 0
            closed_loop_purge = {
                "purged_count": 0,
                "purged_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
                "lineage_review_candidate_count": 0,
                "lineage_review_candidate_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
            }
            closed_loop_outcome_purge = {
                "status": "complete",
                "purged_events": 0,
                "purged_event_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
                "lineage_review_groups": 0,
            }
        registration["citedesk_evidence_payloads_purged"] = citedesk_purged
        registration["tito_family_payload_purge"] = tito_family_purge
        registration["forgeproof_bundles_purged"] = forgeproof_purged
        registration["trajectory_integrity_receipts_purged"] = integrity_receipts_purged
        registration["trajectory_manifests_purged"] = trajectory_purge["purged"]
        registration["trajectory_splits_purged"] = split_purge["purged"]
        registration["training_jobs_purged"] = training_jobs_purged
        registration["trajectory_manifest_lineage_review"] = {
            "status": trajectory_purge["status"],
            "candidate_count": trajectory_purge["lineage_review_candidate_count"],
            "candidate_ids_sha256": trajectory_purge.get(
                "lineage_review_candidate_ids_sha256"
            ),
            "changed_during_purge": trajectory_purge.get("changed_during_purge", 0),
        }
        registration["trajectory_split_lineage_review"] = {
            "status": split_purge["status"],
            "candidate_count": split_purge["lineage_review_candidate_count"],
            "candidate_ids_sha256": split_purge.get(
                "lineage_review_candidate_ids_sha256"
            ),
            "changed_during_purge": split_purge.get("changed_during_purge", 0),
        }
        registration["vaultops_studies_purged"] = vaultops_purge["studies_purged"]
        registration["vaultops_receipts_purged"] = vaultops_purge["receipts_purged"]
        registration["scottystudio_runs_purged"] = scottystudio_runs_purged
        registration["closed_loop_cycles_purged"] = closed_loop_purge["purged_count"]
        registration["closed_loop_cycle_purged_ids_sha256"] = closed_loop_purge[
            "purged_ids_sha256"
        ]
        registration["closed_loop_cycle_lineage_review"] = {
            "status": (
                "review_required"
                if closed_loop_purge["lineage_review_candidate_count"]
                else "clear"
            ),
            "candidate_count": closed_loop_purge["lineage_review_candidate_count"],
            "candidate_ids_sha256": closed_loop_purge[
                "lineage_review_candidate_ids_sha256"
            ],
        }
        registration["closed_loop_execution_intent_review"] = {
            "status": (
                "review_required"
                if closed_loop_purge.get("in_flight_intents_review_count", 0)
                else "clear"
            ),
            "candidate_count": closed_loop_purge.get("in_flight_intents_review_count", 0),
            "candidate_ids_sha256": closed_loop_purge.get(
                "in_flight_intents_review_ids_sha256",
                hashlib.sha256(b"[]").hexdigest(),
            ),
        }
        registration["closed_loop_outcome_evidence"] = {
            "status": (
                "review_required"
                if closed_loop_outcome_purge.get("lineage_review_groups", 0)
                or closed_loop_outcome_purge.get("invalid_or_missing_timestamps", 0)
                else "purged_or_clear"
            ),
            "purged_count": closed_loop_outcome_purge.get("purged_events", 0),
            "purged_event_ids_sha256": closed_loop_outcome_purge.get(
                "purged_event_ids_sha256", hashlib.sha256(b"[]").hexdigest()
            ),
            "lineage_review_count": closed_loop_outcome_purge.get(
                "lineage_review_groups", 0
            ),
        }
        registration["withdrawal_cleanup_status"] = (
            "review_required"
            if cleanup_failures
            or tito_family_purge.get("status") != "complete"
            or trajectory_purge["status"] != "complete"
            or split_purge["status"] != "complete"
            or closed_loop_purge["lineage_review_candidate_count"]
            or closed_loop_purge.get("in_flight_intents_review_count", 0)
            or closed_loop_outcome_purge.get("lineage_review_groups", 0)
            or closed_loop_outcome_purge.get("invalid_or_missing_timestamps", 0)
            else "complete"
        )
        registration["withdrawal_cleanup_failed_components"] = sorted(
            set(cleanup_failures)
        )
        registration["withdrawal_cleanup_retryable"] = (
            registration["withdrawal_cleanup_status"] == "review_required"
        )
        try:
            if cleanup_attempt_info is None:
                raise RuntimeError("cleanup attempt start is missing")
            registration["cleanup_attempt"] = purpose_consents.record_cleanup_attempt(
                owner,
                attempt_id=cleanup_attempt_info["attempt_id"],
                target_type="source_family",
                target_id=source_family_id,
                status=registration["withdrawal_cleanup_status"],
                started_at=cleanup_attempt_info["started_at"],
                completed_components=sorted(cleanup_attempted - cleanup_failures),
                failed_components=sorted(cleanup_failures),
            )
        except Exception:
            logger.error("Source-family cleanup attempt could not be persisted", exc_info=True)
            registration["withdrawal_cleanup_status"] = "review_required"
            registration["withdrawal_cleanup_retryable"] = True
            registration["withdrawal_cleanup_failed_components"] = sorted(
                set(cleanup_failures) | {"cleanup_ledger"}
            )
        return registration

    @app.get(
        "/v1/platform/slo",
        responses={200: {"headers": CACHE_CONTROL_NO_STORE_HEADER}},
    )
    async def read_service_slo(
        window_minutes: int = Query(default=60, ge=1, le=1440),
        owner=Depends(tenant),
    ):
        snapshot = await service_telemetry.snapshot(owner, window_minutes=window_minutes)
        snapshot["alert_evaluation"] = evaluate_slo(
            snapshot, slo_thresholds.get(owner, {})
        )
        snapshot["alert_delivery"] = await slo_alert_dispatcher.delivery_status(owner)
        return snapshot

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

    @app.post("/v1/trajectories", status_code=201, responses=hosted_purpose_response)
    async def submit_trajectory(manifest: TrajectoryManifest, owner=Depends(tenant)):
        """Persist a tenant-submitted proposal without treating claims as verified."""
        if manifest.tenant_id != owner:
            raise HTTPException(403, "Tenant mismatch")
        try:
            payload = await trajectories.put(owner, manifest)
        except Conflict as exc:
            raise HTTPException(409, str(exc)) from exc
        return {
            "status": "proposed_unverified",
            "eligible_for_evaluation": False,
            "eligible_for_training": False,
            "manifest": payload,
            "revocation": None,
        }

    @app.get("/v1/trajectories/{trajectory_id}", responses=hosted_purpose_response)
    async def get_trajectory(trajectory_id: str, owner=Depends(tenant)):
        payload = await trajectories.get(owner, trajectory_id)
        if payload is None:
            raise HTTPException(404, "Trajectory unavailable")
        revocation = await trajectories.get_revocation(owner, trajectory_id)
        return {
            "status": "revoked" if revocation else "proposed_unverified",
            "eligible_for_evaluation": False,
            "eligible_for_training": False,
            "manifest": payload,
            "revocation": revocation,
        }

    @app.get(
        "/v1/trajectories/{trajectory_id}/integrity",
        responses=hosted_purpose_response,
    )
    async def verify_trajectory_record_integrity(trajectory_id: str, owner=Depends(tenant)):
        """Check supported persisted record identity without granting eligibility."""
        payload = await trajectories.get(owner, trajectory_id)
        if payload is None:
            tombstone = await trajectories.get_withdrawal_tombstone(owner, trajectory_id)
            if tombstone is not None:
                family_id = tombstone["source_family_id"]
                family = await source_family_registry.get(owner, family_id)
                if family is not None and family["status"] == "withdrawn":
                    checks = [
                        {
                            "product": member["product"],
                            "record_id": member["record_id"],
                            "record_integrity_status": "revoked",
                            "reason": f"{member['product']}_source_family_withdrawn",
                            "digest_matches": False,
                            "version_matches": False,
                        }
                        for member in family["members"]
                    ]
                    resolution = await source_family_registry.resolve_verified_records(
                        owner, family_id, checks
                    )
                    return {
                        "trajectory_id": trajectory_id,
                        "record_integrity_checks": checks,
                        "source_family_resolution": resolution,
                        "revoked": True,
                        "evaluation_eligible": False,
                        "training_eligible": False,
                        "eligibility_reasons": ["source_family_withdrawn"],
                    }
            raise HTTPException(404, "Trajectory unavailable")
        manifest = TrajectoryManifest.model_validate(payload)
        result = await evidence_verifier.verify(owner, manifest)
        revocation = await trajectories.get_revocation(owner, trajectory_id)
        result["revoked"] = revocation is not None
        return result

    @app.post(
        "/v1/trajectories/{trajectory_id}/integrity/receipts",
        status_code=201,
        responses={
            **hosted_purpose_response,
            409: {"description": "Current four-product evidence verification failed"},
        },
    )
    async def record_trajectory_integrity_receipt(
        trajectory_id: str, owner=Depends(tenant)
    ):
        """Persist a receipt only after the server verifies all current evidence."""
        payload = await trajectories.get(owner, trajectory_id)
        if payload is None:
            raise HTTPException(404, "Trajectory unavailable")
        if await trajectories.get_revocation(owner, trajectory_id):
            raise HTTPException(409, "Revoked trajectories cannot receive integrity receipts")
        manifest = TrajectoryManifest.model_validate(payload)
        report = await evidence_verifier.verify(owner, manifest)
        if not report.get("cross_product_record_identity_match", False):
            raise HTTPException(
                409,
                "Current four-product evidence and source-family verification failed",
            )
        try:
            result = await integrity_index.record(owner, manifest, report)
        except IntegrityReceiptConflict as exc:
            raise HTTPException(409, str(exc)) from exc
        return {
            **result,
            "receipt_integrity_valid": True,
            "currently_verified": True,
            "eligible_for_evaluation": False,
            "eligible_for_training": False,
        }

    @app.get(
        "/v1/trajectories/{trajectory_id}/integrity/receipts/{receipt_id}",
        responses={
            **hosted_purpose_response,
            404: {"description": "Integrity receipt unavailable"},
        },
    )
    async def get_trajectory_integrity_receipt(
        trajectory_id: str, receipt_id: str, owner=Depends(tenant)
    ):
        stored = await integrity_index.get(owner, trajectory_id, receipt_id)
        if stored is None:
            raise HTTPException(404, "Integrity receipt unavailable")
        manifest_payload = await trajectories.get(owner, trajectory_id)
        revoked = await trajectories.get_revocation(owner, trajectory_id) is not None
        current = False
        current_sha256 = None
        if manifest_payload is not None:
            manifest = TrajectoryManifest.model_validate(manifest_payload)
            current_sha256 = manifest_digest(manifest)
            if not revoked:
                report = await evidence_verifier.verify(owner, manifest)
                latest = receipt_payload(
                    owner, manifest, report, stored["receipt"].get("checked_at", "")
                )
                current = (
                    stored["receipt_integrity_valid"]
                    and current_sha256 == stored["receipt"]["manifest_sha256"]
                    and latest["record_integrity_checks"]
                    == stored["receipt"]["record_integrity_checks"]
                    and latest["source_family_resolution"]
                    == stored["receipt"].get("source_family_resolution")
                    and report.get("cross_product_record_identity_match") is True
                )
        return {
            **stored,
            "currently_verified": current,
            "revoked": revoked,
            "current_manifest_sha256": current_sha256,
            "eligible_for_evaluation": False,
            "eligible_for_training": False,
        }

    @app.post(
        "/v1/trajectories/{trajectory_id}/revoke",
        responses={
            200: {"headers": CACHE_CONTROL_NO_STORE_HEADER},
            202: {
                "description": "Revocation recorded; dependent training cleanup needs owner review",
                "headers": CACHE_CONTROL_NO_STORE_HEADER,
            },
        },
    )
    async def revoke_trajectory(
        trajectory_id: str,
        body: TrajectoryRevocationRequest,
        request: Request,
        response: Response,
        owner=Depends(tenant),
    ):
        event = await trajectories.revoke(
            owner,
            trajectory_id,
            body.reason,
            getattr(request.state, "operator", None) or owner,
        )
        if event is None:
            raise HTTPException(404, "Trajectory unavailable")
        response.headers["Cache-Control"] = "no-store"
        training_cleanup_status = "complete"
        try:
            await scrub_training_jobs_for_revocation(
                owner,
                source_run_id=trajectory_id,
                reason="trajectory_revoked",
            )
        except Exception:
            logger.error("Trajectory revocation training cleanup needs owner review")
            response.status_code = 202
            training_cleanup_status = "review_required"
        return {
            "status": "revoked",
            "training_cleanup_status": training_cleanup_status,
            "eligible_for_evaluation": False,
            "eligible_for_training": False,
            "revocation": event,
        }

    @app.post(
        "/v1/trajectory-splits", status_code=201, responses=hosted_purpose_response
    )
    async def freeze_trajectory_split(body: FreezeSplitRequest, owner=Depends(tenant)):
        if body.tenant_id != owner:
            raise HTTPException(403, "Tenant mismatch")
        withdrawn_holdouts = await source_family_registry.list_withdrawn(
            owner, set(body.holdout_source_families)
        )
        if withdrawn_holdouts:
            raise HTTPException(
                409,
                "Withdrawn source families cannot enter a new split",
            )
        manifests = []
        for trajectory_id in body.trajectory_ids:
            if await trajectories.get_revocation(owner, trajectory_id):
                raise HTTPException(409, "Revoked trajectories cannot enter new splits")
            payload = await trajectories.get(owner, trajectory_id)
            if payload is None:
                raise HTTPException(404, "Trajectory unavailable")
            manifests.append(TrajectoryManifest.model_validate(payload))
        try:
            split = freeze_grouped_split(
                tenant_id=owner,
                split_id=body.split_id,
                manifests=manifests,
                holdout_source_families=set(body.holdout_source_families),
            )
            revoked_families = await source_family_registry.list_withdrawn(
                owner,
                set(split.train_source_families) | set(split.holdout_source_families),
            )
            if revoked_families:
                raise HTTPException(
                    409,
                    "Withdrawn source families cannot enter a new split",
                )
            payload = await splits.put(owner, split)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        except Conflict as exc:
            raise HTTPException(409, str(exc)) from exc
        return await get_trajectory_split(body.split_id, owner)

    @app.get(
        "/v1/trajectory-splits/{split_id}", responses=hosted_purpose_response
    )
    async def get_trajectory_split(split_id: str, owner=Depends(tenant)):
        payload = await splits.get(owner, split_id)
        if payload is None:
            raise HTTPException(404, "Split unavailable")
        try:
            split = GroupedSplit.model_validate(payload)
        except (TypeError, ValueError):
            return {
                "status": "lineage_review_required",
                "eligible_for_evaluation": False,
                "eligible_for_training": False,
                "split": None,
                "revoked_trajectory_ids": [],
                "revoked_source_family_ids": [],
                "lineage_review_candidate_count": 1,
                "lineage_review_candidate_ids_sha256": digest([owner, split_id]),
            }
        train_ids = list(split.train_trajectory_ids)
        holdout_ids = list(split.holdout_trajectory_ids)
        all_trajectory_ids = train_ids + holdout_ids
        revoked_ids = sorted(
            await trajectories.list_revoked(owner, all_trajectory_ids)
        )
        split_families = set(split.train_source_families) | set(split.holdout_source_families)
        revoked_families = sorted(
            await source_family_registry.list_withdrawn(owner, split_families)
        )
        current_manifests = await trajectories.get_many(owner, all_trajectory_ids)
        missing_ids = sorted(set(all_trajectory_ids) - set(current_manifests))
        expired_ids: list[str] = []
        lineage_review_ids: set[str] = set(missing_ids)
        manifest_models: list[TrajectoryManifest] = []
        expected_family_by_id = {
            **{trajectory_id: set(split.train_source_families) for trajectory_id in train_ids},
            **{trajectory_id: set(split.holdout_source_families) for trajectory_id in holdout_ids},
        }
        current_time = datetime.now(timezone.utc)
        for trajectory_id, document in current_manifests.items():
            try:
                manifest = TrajectoryManifest.model_validate(document)
            except (TypeError, ValueError):
                lineage_review_ids.add(trajectory_id)
                continue
            if manifest.tenant_id != owner or manifest.trajectory_id != trajectory_id:
                lineage_review_ids.add(trajectory_id)
                continue
            if manifest.source_family_id not in expected_family_by_id[trajectory_id]:
                lineage_review_ids.add(trajectory_id)
            if manifest.retention_until <= current_time:
                expired_ids.append(trajectory_id)
            manifest_models.append(manifest)
        if not missing_ids and not lineage_review_ids and not expired_ids:
            try:
                recomputed = freeze_grouped_split(
                    tenant_id=owner,
                    split_id=split_id,
                    manifests=manifest_models,
                    holdout_source_families=set(split.holdout_source_families),
                )
                if recomputed.model_dump(mode="json") != split.model_dump(mode="json"):
                    lineage_review_ids.update(all_trajectory_ids)
            except ValueError:
                lineage_review_ids.update(all_trajectory_ids)
        invalidated = bool(revoked_ids or revoked_families or expired_ids or lineage_review_ids)
        status = (
            "invalidated_by_revocation"
            if revoked_ids or revoked_families
            else "invalidated_by_retention"
            if expired_ids
            else "lineage_review_required"
            if lineage_review_ids
            else "frozen_unverified"
        )
        return {
            "status": status,
            "eligible_for_evaluation": False,
            "eligible_for_training": False,
            "split": None if invalidated else payload,
            "revoked_trajectory_ids": revoked_ids,
            "revoked_source_family_ids": revoked_families,
            "expired_trajectory_count": len(expired_ids),
            "expired_trajectory_ids_sha256": digest(sorted(expired_ids)),
            "lineage_review_candidate_count": len(lineage_review_ids),
            "lineage_review_candidate_ids_sha256": digest(sorted(lineage_review_ids)),
        }

    managers = json.loads(os.getenv("VAULTOPS_RELEASE_OPERATORS", "{}"))
    if not isinstance(managers, dict) or any(
        not isinstance(names, list) or not all(isinstance(name, str) for name in names)
        for names in managers.values()
    ):
        raise ValueError(
            "VAULTOPS_RELEASE_OPERATORS must map tenants to lists of operator names"
        )

    class LearningStopRequest(BaseModel):
        disabled: bool
        reason: str = Field(min_length=1, max_length=512)

    @app.get(
        "/v1/rl/kill-switch",
        responses={200: {"headers": CACHE_CONTROL_NO_STORE_HEADER}},
    )
    def get_learning_kill_switch(owner=Depends(tenant)):
        return learning_controls.get(owner)

    @app.put(
        "/v1/rl/kill-switch",
        responses={
            200: {"headers": CACHE_CONTROL_NO_STORE_HEADER},
            403: {"description": "Operator lacks control authority"},
        },
    )
    def set_learning_kill_switch(
        body: LearningStopRequest, request: Request, owner=Depends(tenant)
    ):
        actor = getattr(request.state, "operator", None)
        if not actor:
            raise HTTPException(403, "A named operator credential is required")
        if not body.disabled and actor not in managers.get(owner, []):
            raise HTTPException(403, "Only a configured release operator can re-enable learning")
        return learning_controls.set(owner, body.disabled, actor, body.reason)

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

    @app.get(
        "/v1/session",
        response_model=SessionResponse,
        responses={200: {"headers": CACHE_CONTROL_NO_STORE_HEADER}},
    )
    async def session(request: Request, response: Response, owner=Depends(identify)):
        response.headers["Cache-Control"] = "no-store"
        result = {"tenant_id": owner, "model_id": policy.model_id}
        if getattr(request.state, "blind_reviewer", False):
            return dict(
                **result,
                operator=request.state.operator,
                study_role="reviewer",
                skills=[],
                can_manage_governance=False,
            )
        catalog, _, _ = await tenant_catalog(journal, owner, ROOT / "skills", policy)
        result["skills"] = [
            dict(
                slug=skill.slug,
                name=skill.name,
                description=skill.description,
                sha256=fingerprint(skill),
            )
            for skill in catalog.values()
        ]
        if operator := getattr(request.state, "operator", None):
            result["operator"] = operator
            if blind_reviewers.get(owner):
                result["study_role"] = "coordinator"
            result["can_manage_routing"] = operator in managers.get(owner, [])
            result["can_manage_governance"] = operator in purpose_grantors.get(owner, [])
        return result

    pilot_responses = {
        200: {
            "headers": {
                "Cache-Control": {"schema": {"type": "string", "const": "no-store"}}
            }
        },
        401: {"model": PilotError, "description": "Tenant credential required."},
        503: {
            "model": PilotError,
            "description": "Hosted data-purpose operation is disabled until purpose-specific consent is enforced",
        },
    }
    snapshot_responses = {
        **pilot_responses,
        403: {
            "model": PilotError,
            "description": "Export tenant or operator attribution differs from the credential.",
        },
    }

    @app.post(
        "/v1/vaultops/shadow/reconcile",
        response_model=ShadowReport,
        summary="Reconcile support and billing exports",
        responses=snapshot_responses,
    )
    async def shadow(body: ShadowInput, response: Response, owner=Depends(tenant)):
        """Compare one current row per merchant and source ID as of its export time.
        Both exports must belong to the caller's tenant. Scoring uses the latest
        assessment for identical evidence. The source records remain read-only.
        """
        response.headers["Cache-Control"] = "no-store"
        return await reviews.report(owner, body)

    @app.post(
        "/v1/vaultops/shadow/cases/{case_id}/decisions",
        response_model=ReviewEntry,
        summary="Append an operator decision",
        responses={
            **snapshot_responses,
            404: {
                "model": PilotError,
                "description": "Case absent from the supplied import.",
            },
            409: {
                "model": PilotError,
                "description": "Stale evidence, conflicting revision, or missing routing assessment for a match.",
            },
        },
    )
    async def record_decision(
        case_id: str,
        body: Decision,
        request: Request,
        response: Response,
        owner=Depends(tenant),
    ):
        """Use the current case ID, evidence hash and revision from reconciliation.
        An exact retry returns the original entry. This appends only to the tenant audit journal.
        """
        response.headers["Cache-Control"] = "no-store"
        operator = getattr(request.state, "operator", None)
        if operator and body.operator != operator:
            raise HTTPException(
                403, "Operator does not match the authenticated credential"
            )
        return await reviews.record(owner, case_id, body, authenticated=bool(operator))

    @app.get(
        "/v1/vaultops/shadow/audit",
        response_model=ReviewHistory,
        summary="Read the tenant decision history",
        responses=pilot_responses,
    )
    async def audit(
        response: Response,
        case_id: str | None = None,
        before: int | None = None,
        owner=Depends(tenant),
    ):
        """Return up to 50 entries, newest first. Pass next_before as before to read the next page."""
        response.headers["Cache-Control"] = "no-store"
        return await reviews.history(owner, case_id, before)

    @app.post(
        "/v1/session",
        responses={200: {"headers": CACHE_CONTROL_NO_STORE_HEADER}},
    )
    def login(response: Response, request: Request, owner=Depends(identify)):
        response.headers["Cache-Control"] = "no-store"
        credential = request.headers.get("authorization", "").removeprefix("Bearer ")
        response.set_cookie(
            "agent_session",
            credential,
            httponly=True,
            samesite="strict",
            secure=request.url.scheme == "https",
        )
        return {"tenant_id": owner}

    @app.post(
        "/v1/runs",
        status_code=201,
        response_model=AgentRun,
        responses={
            **hosted_sensitive_purpose_response,
            201: {"headers": CACHE_CONTROL_NO_STORE_HEADER},
        },
    )
    async def launch(body: RunRequest, owner=Depends(tenant)):
        if owner != body.tenant_id:
            raise HTTPException(403, "Tenant mismatch")
        if body.product == "forgeproof" and runtime.environment in {"staging", "production"}:
            raise HTTPException(
                503,
                "ForgeProof execution is disabled until the hosted sandbox passes qualification.",
            )
        if body.model_id != policy.model_id or body.risk_policy_id not in (
            None,
            "fixture",
        ):
            raise HTTPException(422, "Unknown model or policy")
        purpose_binding = None
        if body.source_family_id is not None:
            family = await source_family_registry.get(owner, body.source_family_id)
            if family is None or family.get("status") != "active":
                raise HTTPException(403, "An active registered source family is required")
            if not any(
                isinstance(member, dict)
                and
                member.get("product") == body.product
                and member.get("source_ref") == body.source_ref
                and member.get("source_sha256") == body.source_sha256
                for member in family.get("members", [])
            ):
                raise HTTPException(403, "Run source does not match the registered family member")
            retention_until = product_artifact_retention_deadline(owner)
            if retention_until is None:
                raise HTTPException(
                    503,
                    "Source-bound runs require an owner-configured product retention horizon.",
                )
            grant_bindings = [
                {
                    "grant_id": body.evaluation_grant_id,
                    "purpose": "evaluation",
                    "source_ref": body.source_ref,
                    "source_sha256": body.source_sha256,
                },
                {
                    "grant_id": body.retention_grant_id,
                    "purpose": "retention",
                    "source_ref": body.source_ref,
                    "source_sha256": body.source_sha256,
                },
            ]
            snapshot_sha256 = digest(body.model_dump(mode="json"))
            purpose_binding = {
                "schema_version": "run-purpose-binding.v1",
                "tenant_id": owner,
                "source_family_id": body.source_family_id,
                "source_ref": body.source_ref,
                "source_sha256": body.source_sha256,
                "snapshot_sha256": snapshot_sha256,
                "grant_bindings": grant_bindings,
                "retention_until": retention_until,
            }
        catalog, releases, _ = await tenant_catalog(
            journal, owner, ROOT / "skills", policy
        )
        if set(body.skill_slugs) - catalog.keys():
            raise HTTPException(422, "Unknown skill")
        if any(
            slug not in body.skill_slugs or fingerprint(catalog[slug]) != expected
            for slug, expected in body.expected_skill_revisions.items()
        ):
            raise HTTPException(
                409, "The selected skill changed. Refresh and review its revision."
            )
        run = AgentRun(
            run_id=uuid4().hex,
            tenant_id=owner,
            product=body.product,
            model_id=policy.model_id,
            status="clarifying",
            pinned_rules_sha256=digest(body.pinned_rules),
        )
        doc = dict(
            run=run.model_dump(),
            request=body.model_dump(),
            skill_snapshot={
                slug: catalog[slug].model_dump() for slug in body.skill_slugs
            },
            skill_revisions={
                slug: {
                    "sha256": fingerprint(catalog[slug]),
                    "proof_id": releases.get(slug, {}).get("proof_id"),
                }
                for slug in body.skill_slugs
            },
            events=[],
            turns=[],
            answers={},
            cap_hash=None,
            purpose_binding=purpose_binding,
            retention_until=(purpose_binding or {}).get("retention_until"),
        )
        if body.clarify_first or body.product in {"forgeproof", "vaultops"}:
            questions = PRODUCTS[body.product][0].clarification_questions(body.task)
            emit(
                doc,
                "clarification_needed",
                questions=[q.model_dump() for q in questions],
            )
        if purpose_binding is not None and not purpose_consents.authorize_and_record_use_bundle(
            owner,
            purpose_binding["grant_bindings"],
            source_family_id=purpose_binding["source_family_id"],
            product=body.product,
            operation="supervised_run",
            snapshot_sha256=purpose_binding["snapshot_sha256"],
        ):
            raise HTTPException(
                403,
                "Active exact-source evaluation and retention grants are required.",
            )
        await journal.create(owner, run.run_id, doc)
        if not doc["events"]:
            await execute(doc, owner, 0)
        return doc["run"]

    async def execute(doc, owner, revision):
        if doc["run"]["product"] == "forgeproof" and runtime.environment in {"staging", "production"}:
            raise HTTPException(
                503,
                "ForgeProof execution is disabled until the hosted sandbox passes qualification.",
            )
        async def persist():
            nonlocal revision
            doc["lease_until"] = time.time() + 90
            await journal.save(owner, doc["run"]["run_id"], revision, doc)
            revision += 1

        try:
            await advance(doc, policy, persist)
        except Conflict:
            raise
        except Exception:
            doc["run"]["status"] = "failed"
            doc["cap_hash"] = None
            emit(
                doc,
                "verifier_completed",
                verified=False,
                reason="Execution failed before proof. Inspect provider or sandbox configuration.",
            )
        doc["lease_until"] = 0
        await journal.save(owner, doc["run"]["run_id"], revision, doc)

    @app.get(
        "/v1/runs/{key}",
        responses={
            **hosted_sensitive_purpose_response,
            200: {"headers": CACHE_CONTROL_NO_STORE_HEADER},
        },
    )
    async def read_run(key: str, owner=Depends(tenant)):
        _, doc = await load(owner, key)
        return {
            "run": doc["run"],
            "proof": doc.get("proof"),
            "draft_rule": doc.get("draft_rule"),
            "training_source_sha256": training_source_digest(doc),
        }

    @app.post(
        "/v1/runs/{key}/clarify",
        responses={
            **hosted_sensitive_purpose_response,
            200: {"headers": CACHE_CONTROL_NO_STORE_HEADER},
        },
    )
    async def clarify(key: str, body: Clarification, owner=Depends(tenant)):
        revision, doc = await load(owner, key)
        recovering = (
            doc["run"]["status"] == "running"
            and doc.get("lease_until", 0) < time.time()
            and doc["answers"] == body.answers
        )
        if doc["run"]["status"] != "clarifying" and not recovering:
            if doc["answers"] == body.answers:
                return doc["run"]
            raise HTTPException(409, "No clarification pending")
        if set(body.answers) != {"scope"} or not body.answers["scope"].strip():
            raise HTTPException(422, "Answer the scope question")
        doc["answers"] = body.answers
        await execute(doc, owner, revision)
        return doc["run"]

    @app.post(
        "/v1/runs/{key}/approve",
        responses={
            **hosted_sensitive_purpose_response,
            200: {"headers": CACHE_CONTROL_NO_STORE_HEADER},
        },
    )
    async def review(key: str, body: Approval, owner=Depends(tenant)):
        revision, doc = await load(owner, key)
        if doc.get("artifacts", {}).get("review") == body.model_dump():
            return doc["run"]
        try:
            approve(doc, body)
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        await journal.save(owner, key, revision, doc)
        return doc["run"]

    @app.get(
        "/v1/runs/{key}/stream",
        responses={
            **hosted_sensitive_purpose_response,
            200: {"headers": CACHE_CONTROL_NO_STORE_HEADER},
        },
    )
    async def stream(
        key: str,
        request: Request,
        owner=Depends(tenant),
        last_event_id: int = Header(0, ge=0),
    ):
        await load(owner, key)

        async def events():
            cursor = last_event_id
            while not await request.is_disconnected():
                _, doc = await load(owner, key)
                for event in doc["events"][cursor:]:
                    cursor = int(event["event_id"])
                    yield f"id: {cursor}\ndata: {json.dumps(event)}\n\n"
                if doc["run"]["status"] in TERMINAL:
                    break
                await asyncio.sleep(0.15)

        return StreamingResponse(
            events(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
        )

    @app.post(
        "/v1/proxy/execute",
        responses={
            **hosted_sensitive_purpose_response,
            200: {"headers": CACHE_CONTROL_NO_STORE_HEADER},
        },
    )
    async def proxy(
        body: ProxyCall, x_run_token: str = Header(), x_tenant_id: str = Header()
    ):
        _, doc = await load(x_tenant_id, body.run_id)
        return execute_preview(doc, x_run_token, body)

    @app.post(
        "/v1/evals/score",
        responses={
            **hosted_sensitive_purpose_response,
            200: {"headers": CACHE_CONTROL_NO_STORE_HEADER},
        },
    )
    def score(body: EvaluationRequest, response: Response, owner=Depends(tenant)):
        payload, binding = authorize_evaluation_request(
            owner, body, response, purpose_consents
        )
        try:
            report = score_macro_mcc(**payload)
            report.update(binding)
            return report
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post(
        "/v1/skills/ablate",
        responses={
            **hosted_sensitive_purpose_response,
            200: {"headers": CACHE_CONTROL_NO_STORE_HEADER},
        },
    )
    async def ablation(
        response: Response,
        body: Ablation | None = None,
        owner=Depends(tenant),
    ):
        response.headers["Cache-Control"] = "no-store"
        binding = None
        if body is not None:
            payload, binding = authorize_evaluation_request(
                owner, body, response, purpose_consents
            )
            body = Ablation.model_validate(payload)
        if body is None:
            fx = PRODUCTS["scottystudio"][0].fixture()
            baseline = fx["rubber_stamp_predictions"]
            body = Ablation(
                families=fx["eval_families"],
                terminal_family=fx["terminal_family"],
                ground_truth=fx["ground_truth"],
                predictions=baseline,
                candidate=baseline,
            )
        catalog, _, _ = await tenant_catalog(journal, owner, ROOT / "skills", policy)
        skill = catalog.get(body.skill_slug)
        if skill is None:
            raise HTTPException(422, "Unknown skill")
        try:
            report = ablate(
                body.families,
                body.terminal_family,
                body.ground_truth,
                body.predictions,
                body.candidate,
            )
            result = apply_trigger_gate(report, skill)
            if binding is not None:
                result.update(binding)
            return result
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post(
        "/v1/rl/tito-training-sources",
        status_code=201,
        responses={
            **hosted_purpose_response,
            403: {"description": "Tenant credential or manifest tenant binding is invalid"},
            409: {
                "description": "Manifest identity is already registered or its source bindings are no longer current"
            },
        },
    )
    async def register_tito_training_source(
        body: TitoTrainingSourceManifest,
        response: Response,
        owner=Depends(tenant),
    ):
        """Register a VaultOps-outcome-bound TITO source without admitting training."""
        response.headers["Cache-Control"] = "no-store"
        if runtime.environment in {"staging", "production"}:
            raise HTTPException(
                503,
                "TITO training-source registration remains held until governed training use is implemented",
            )
        if body.tenant_id != owner:
            raise HTTPException(403, "Tenant mismatch")
        if body.outcome.product != "vaultops":
            raise HTTPException(
                422,
                "TITO training sources currently require a registered VaultOps family and finance outcome",
            )
        family_member = body.outcome.source_family_member
        try:
            study_id, separator, case_id = body.outcome.record_id.partition("/")
            if not separator or not study_id or not case_id or "/" in case_id:
                raise ValueError("invalid finance outcome record identity")
            finance_outcomes = await adjudication_receipts.list_finance_outcomes_for_study(
                owner, study_id
            )
            receipt = finance_outcomes.get(case_id)
            expected_source_ref = f"vaultops-finance-outcome/{study_id}/{case_id}"
            current_study = await journal.load(owner, "blind-study-" + study_id)
            if current_study is None:
                raise ValueError("sealed VaultOps study is unavailable")
            study_revision, study_document = current_study
            if not isinstance(study_document, dict):
                raise ValueError("sealed VaultOps study is malformed")
            study_cases = study_document.get("cases")
            study_protocol = study_document.get("protocol")
            if not isinstance(study_cases, dict) or not isinstance(study_protocol, dict):
                raise ValueError("sealed VaultOps study cases or protocol are malformed")
            case = study_cases.get(case_id)
            adjudicator = receipt.get("adjudicator") if receipt else None
            histories_are_valid_and_independent = bool(study_cases) and all(
                isinstance(enrolled_case, dict)
                and isinstance(enrolled_case.get("history"), list)
                and all(
                    isinstance(entry, dict)
                    and entry.get("actor") != adjudicator
                    for entry in enrolled_case["history"]
                )
                for enrolled_case in study_cases.values()
            )
            adjudicator_independent = bool(
                adjudicator
                and adjudicator in finance_adjudicators.get(owner, [])
                and adjudicator not in blind_reviewers.get(owner, [])
                and adjudicator not in {
                    study_document.get("enrolled_by"),
                    study_document.get("sealed_by"),
                }
                and histories_are_valid_and_independent
            )
            if (
                receipt is None
                or study_document.get("status") != "sealed"
                or study_document.get("sealed_revision") != study_revision
                or receipt.get("study_revision") != study_revision
                or receipt.get("snapshot_sha256") != study_document.get("snapshot_sha256")
                or receipt.get("source_family_id")
                != study_protocol.get("cohort_ref")
                or not isinstance(case, dict)
                or case.get("evidence_hash") != receipt.get("case_evidence_sha256")
                or not adjudicator_independent
                or family_member.record_id != study_id
                or receipt.get("record_id") != body.outcome.record_id
                or receipt.get("source_family_id") != body.source_family_id
                or body.outcome.source_ref != expected_source_ref
                or body.outcome.source_sha256 != receipt.get("digest")
                or body.outcome.record_digest != receipt.get("digest")
                or body.outcome.record_version != receipt.get("version")
                or body.outcome.verifier_receipt_sha256 != receipt.get("digest")
                or body.outcome.verifier_version != "vaultops-finance-outcome.v1"
            ):
                raise ValueError("manifest does not match the current VaultOps finance outcome receipt")

            def verify_resolved_outcome(reference):
                return bool(
                    receipt
                    and reference == body.outcome
                    and reference.product == "vaultops"
                    and reference.record_id == receipt.get("record_id")
                    and reference.record_digest == receipt.get("digest")
                    and reference.record_version == receipt.get("version")
                    and reference.verifier_receipt_sha256 == receipt.get("digest")
                    and reference.verifier_version == "vaultops-finance-outcome.v1"
                    and reference.source_family_member == family_member
                    and body.source_family_id == receipt.get("source_family_id")
                )

            def verify_resolved_outcome_in_transaction(connection, manifest):
                if manifest != body:
                    return False
                resolved = resolve_vaultops_finance_outcome(
                    connection,
                    manifest,
                    finance_adjudicators=finance_adjudicators,
                    blind_reviewers=blind_reviewers,
                )
                return bool(
                    resolved
                    and resolved.get("record_id") == body.outcome.record_id
                    and resolved.get("digest")
                    == body.outcome.verifier_receipt_sha256
                    and resolved.get("source_family_id") == body.source_family_id
                )

            existing = tito_training_sources.get(
                tenant_id=owner, manifest_id=body.manifest_id
            )
            if existing is not None:
                if existing != body or not tito_training_sources.validate_for_preparation(
                    body,
                    ledger=purpose_consents,
                    verify_outcome=verify_resolved_outcome,
                    verify_outcome_in_transaction=verify_resolved_outcome_in_transaction,
                ):
                    raise HTTPException(409, "TITO training source identity is already bound")
                return {"status": "already_registered", "manifest_id": body.manifest_id,
                        "authorization_sha256": body.authorization_sha256,
                        "training_use_authorized": False}
            tito_training_sources.register(
                body,
                created_at=datetime.now(timezone.utc),
                ledger=purpose_consents,
                verify_outcome=verify_resolved_outcome,
                verify_outcome_in_transaction=verify_resolved_outcome_in_transaction,
            )
        except HTTPException:
            raise
        except IntegrityError as exc:
            raise HTTPException(409, "TITO training source identity cannot be reused") from exc
        except Conflict as exc:
            raise HTTPException(409, "VaultOps outcome receipt is no longer current") from exc
        except ValueError as exc:
            raise HTTPException(409, "TITO training source failed current receipt/grant validation") from exc
        except SQLAlchemyError as exc:
            logger.exception("TITO training-source registration failed")
            raise HTTPException(503, "TITO training-source storage is unavailable") from exc
        return {"status": "registered", "manifest_id": body.manifest_id,
                "authorization_sha256": body.authorization_sha256,
                "training_use_authorized": False}

    @app.post(
        "/v1/rl/jobs",
        status_code=201,
        response_model=TrainingResult,
        response_model_exclude_unset=True,
        responses={
            **hosted_purpose_response,
            **tito_gateway.TITO_BODY_LIMIT_RESPONSE,
            409: {
                "description": "Source authorization changed, or the request ID is already bound to a different training request"
            },
        },
    )
    async def train(body: TrainingRequest, response: Response, owner=Depends(tenant)):
        response.headers["Cache-Control"] = "no-store"
        if body.tenant_id != owner:
            raise HTTPException(403, "Tenant mismatch")
        if runtime.environment in {"staging", "production"}:
            raise HTTPException(
                503,
                "Model training and checkpoint scoring are disabled until purpose-specific consent is enforced",
            )
        tito_job = bool(body.tito_training_manifest_ids)
        if tito_job:
            if body.tito_training_request_id is None:
                raise HTTPException(422, "TITO training requires a stable request ID for retry safety")
            if len(set(body.tito_training_manifest_ids)) != len(body.tito_training_manifest_ids):
                raise HTTPException(422, "TITO training manifest IDs must be unique")
            if (body.algorithm != "sft_masked" or body.source_run_ids
                    or body.fresh_rollouts or body.vaultops_evaluation is not None):
                raise HTTPException(
                    422,
                    "TITO manifest training currently requires verified-only masked SFT with no mixed sources or fresh rollouts",
                )
        elif body.tito_training_request_id is not None:
            raise HTTPException(422, "TITO training request ID requires TITO manifest sources")
        if learning_controls.is_disabled(owner):
            raise HTTPException(423, "Model and learning work is disabled by tenant control")
        if body.algorithm == "async_grpo" and not body.importance_weights:
            raise HTTPException(422, "Behavior probabilities are required")
        state = await release_state(owner)
        fresh = body.fresh_rollouts
        job_id = (
            fresh.request_id if fresh
            else body.tito_training_request_id if tito_job
            else uuid4().hex
        )
        intent = digest(body.model_dump()) if fresh or tito_job else None

        async def prior_job():
            row = await journal.load(owner, "job-" + job_id)
            if row and row[1].get("request_digest") != intent:
                raise HTTPException(
                    409, "Training request ID already belongs to a different job"
                )
            return await published_job(
                owner, row[1], expected_job_id=job_id
            ) if row else None

        if fresh or tito_job:
            if existing := await prior_job():
                return existing
        if fresh:
            if (
                body.algorithm == "sft_masked"
                or not body.importance_weights
                or not 1 <= len(set(body.source_run_ids)) <= fresh.groups
            ):
                raise HTTPException(
                    422,
                    "Fresh sampling needs GRPO with importance weights and at least one group per selected source",
                )
        source_and_holdout_ids = body.source_run_ids + body.holdout_run_ids
        if set(source_and_holdout_ids).intersection(state.get("revoked_sources", [])):
            raise HTTPException(409, "A selected training source has been revoked")
        if await trajectories.list_revoked(owner, source_and_holdout_ids):
            raise HTTPException(409, "A selected training source has been revoked")
        groups = {}
        origin = None
        behavior_versions = {}
        source_manifest = []
        training_products = set()
        rollout_docs = []
        tito_manifests = []
        tito_outcomes = {}
        if tito_job:
            for manifest_id in body.tito_training_manifest_ids:
                try:
                    registered = await asyncio.to_thread(
                        tito_training_sources.get,
                        tenant_id=owner,
                        manifest_id=manifest_id,
                    )
                except TitoTrainingManifestIntegrityError as exc:
                    raise HTTPException(
                        409, "TITO training manifest requires owner integrity review"
                    ) from exc
                if registered is None:
                    raise HTTPException(409, "TITO training manifest is missing or purged")
                tito_manifests.append(registered)
            seen_turns = set()
            with tito_training_sources.database.connect(owner) as connection:
                for registered in tito_manifests:
                    resolved = resolve_vaultops_finance_outcome(
                        connection,
                        registered,
                        finance_adjudicators=finance_adjudicators,
                        blind_reviewers=blind_reviewers,
                    )
                    if resolved is None:
                        raise HTTPException(409, "TITO outcome receipt or exact grants are no longer current")
                    if resolved["outcome"] != "verified":
                        raise HTTPException(422, "Only independently verified VaultOps outcomes admit masked SFT")
                    payloads = {}
                    for reference in registered.turns:
                        identity = (reference.run_id, reference.turn_index)
                        if identity in seen_turns:
                            raise HTTPException(422, "TITO manifests cannot reuse the same captured turn")
                        seen_turns.add(identity)
                        row = connection.execute(
                            select(tito_turns.c.payload).where(
                                tito_turns.c.tenant_id == owner,
                                tito_turns.c.run_id == reference.run_id,
                                tito_turns.c.turn_index == reference.turn_index,
                                tito_turns.c.purged_at.is_(None),
                            )
                        ).fetchone()
                        if row is None:
                            raise HTTPException(409, "TITO capture turn is missing or purged")
                        payloads[identity] = row[0]
                    try:
                        episodes = build_tito_sft_episodes(
                            registered,
                            payloads,
                            resolved_outcome=resolved,
                            preserve_thinking=body.preserve_thinking,
                        )
                    except ValueError as exc:
                        raise HTTPException(409, "TITO source failed current SFT lineage validation") from exc
                    if not episodes:
                        raise HTTPException(422, "TITO source has no verified SFT episodes")
                    tito_outcomes[registered.manifest_id] = resolved
                    training_products.add("vaultops")
                    source_lineage = episodes[0]["lineage"]
                    source_version = episodes[0]["policy_version"]
                    if any(
                        item["lineage"] != source_lineage
                        or item["policy_version"] != source_version
                        for item in episodes[1:]
                    ):
                        raise HTTPException(
                            422,
                            "One TITO manifest cannot combine different behavior checkpoints or sampling versions",
                        )
                    if (origin is not None
                            and origin.training_target != source_lineage.training_target):
                        raise HTTPException(422, "TITO sources must share one provider, base checkpoint, and tokenizer")
                    origin = source_lineage
                    if (behavior_versions.setdefault(
                        source_version, source_lineage.behavior_checkpoint
                    ) != source_lineage.behavior_checkpoint):
                        raise HTTPException(422, "One policy version identifies conflicting behavior checkpoints")
                    turn_refs = [reference.model_dump(mode="json") for reference in registered.turns]
                    source_entry = dict(
                        source_kind="tito_manifest",
                        source_id=registered.manifest_id,
                        run_id=registered.manifest_id,
                        manifest_id=registered.manifest_id,
                        product="vaultops",
                        model_id=body.base_model,
                        source_sha256=registered.authorization_sha256,
                        authorization_sha256=registered.authorization_sha256,
                        turns_sha256=digest(turn_refs),
                        turns=turn_refs,
                        capture_grant_ids=sorted({
                            grant_id for reference in registered.turns
                            for grant_id in reference.capture_grant_ids
                        }),
                        training_grant_id=registered.training_grant_id,
                        retention_grant_id=registered.retention_grant_id,
                        outcome_receipt_sha256=registered.outcome.verifier_receipt_sha256,
                        source_family_id=registered.source_family_id,
                        source_family_registration_sha256=registered.source_family_registration_sha256,
                        lineage=source_lineage.model_dump(),
                        policy_version=source_version,
                        used_for_update=False,
                    )
                    source_manifest.append(source_entry)
                    for episode in episodes:
                        group_key = (
                            "vaultops",
                            "verified_tito_sft",
                            registered.manifest_id,
                            episode["run_id"],
                            episode["policy_version"],
                            episode["lineage"].behavior_checkpoint,
                        )
                        groups.setdefault(group_key, []).append(
                            (episode["trajectory"], episode["reward"], registered.manifest_id)
                        )

        for source in (() if tito_job else dict.fromkeys(body.source_run_ids)):
            _, doc = await load(owner, source)
            if (
                doc.get("run", {}).get("model_id") != body.base_model
                or not doc.get("proof")
                or not doc["turns"]
            ):
                raise HTTPException(
                    422, "Source lacks machine-checked evidence or matching model"
                )
            training_products.add(doc["run"]["product"])
            reward = float(doc["proof"]["verified"])
            if body.algorithm == "sft_masked" and reward == 0:
                continue
            source_sha256 = training_source_digest(doc)
            training_grant = purpose_consents.active_grant(
                owner, "training", source, source_sha256
            )
            if training_grant is None:
                raise HTTPException(
                    409,
                    "Training requires an active purpose grant for the exact source digest",
                )
            if fresh:
                if not reward or doc["run"]["status"] not in TERMINAL:
                    raise HTTPException(
                        422,
                        "Fresh sampling requires a completed source with a verified product artifact",
                    )
                rollout_docs.append(doc)
            try:
                turns = [TITOTurn.model_validate(t) for t in doc["turns"]]
                lineage, version = episode_origin(turns)
            except ValueError as exc:
                raise HTTPException(
                    422, "Source contains invalid or incomplete sampling lineage"
                ) from exc
            if origin is not None and origin.training_target != lineage.training_target:
                raise HTTPException(
                    422,
                    "Training sources must share a provider, base checkpoint and tokenizer revision",
                )
            origin = lineage
            if (
                behavior_versions.setdefault(version, lineage.behavior_checkpoint)
                != lineage.behavior_checkpoint
            ):
                raise HTTPException(
                    422,
                    "One policy version identifies conflicting behavior checkpoints",
                )
            source_manifest.append(
                dict(
                    source_kind="journal_run",
                    run_id=source,
                    product=doc["run"]["product"],
                    model_id=body.base_model,
                    lineage=lineage.model_dump(),
                    policy_version=version,
                    turns_sha256=digest(doc["turns"]),
                    proof_sha256=digest(doc["proof"]),
                    source_sha256=source_sha256,
                    training_grant_id=training_grant["grant_id"],
                    skill_revisions=doc.get("skill_revisions"),
                    used_for_update=False,
                )
            )
            if fresh:
                continue
            group_key = (
                doc["run"]["product"],
                doc["request"]["task"],
                doc["run"]["pinned_rules_sha256"],
                digest(doc["answers"]),
                digest(turns[0].prompt_token_ids),
                version,
                lineage.behavior_checkpoint,
            )
            group = groups.setdefault(group_key, [])
            group.append(
                (stitch_trajectory(turns, body.preserve_thinking), reward, source)
            )
        holdouts = []
        target = origin.training_target if origin else None
        for run_id in sorted(set(body.holdout_run_ids)):
            _, doc = await load(owner, run_id)
            try:
                case = freeze_case(
                    run_id, doc, body.base_model, training_products, target
                )
            except ValueError as exc:
                raise HTTPException(422, str(exc)) from exc
            holdouts.append(case)
            target = case[1][0].lineage.training_target
        job = dict(
            job_id=job_id,
            tenant_id=owner,
            status="awaiting_samples",
            checkpoint=None,
            max_staleness=0
            if body.algorithm == "sync_grpo"
            else min(4, body.max_staleness),
            source_run_ids=body.source_run_ids,
            source_manifest=source_manifest,
            release_protocol=1,
        )
        if tito_job:
            job["request_digest"] = intent
        if holdouts:
            manifest = [entry for entry, _ in holdouts]
            job["holdout"] = dict(
                metric="reference_action_nll",
                status="awaiting_checkpoint",
                suite_sha256=digest(manifest),
                manifest=manifest,
                capture_base_checkpoint=manifest[0]["lineage"]["base_checkpoint"],
            )
        if body.vaultops_evaluation is not None:
            if "vaultops" in training_products:
                raise HTTPException(
                    422, "VaultOps evaluation requires a disjoint training product"
                )
            pilot = await reviews.report(owner, body.vaultops_evaluation)
            try:
                routing, prompts = freeze_routing_suite(pilot)
            except ValueError as exc:
                raise HTTPException(422, str(exc)) from exc
            job["vaultops_evaluation"] = routing
            await reserve(journal.engine, owner, pilot)
            job["evaluation_families_reserved"] = True
            if not prompts:
                routing["status"] = "awaiting_reviews"
        if groups or fresh:
            size = 1 if body.algorithm == "sft_masked" else body.group_size_g
            producers = recorded_producers(groups, size)
            if producers or fresh:
                revision = 0
                if tito_job:
                    job["status"] = "training"

                    def verify_tito_outcome_in_transaction(connection, manifest):
                        current = resolve_vaultops_finance_outcome(
                            connection,
                            manifest,
                            finance_adjudicators=finance_adjudicators,
                            blind_reviewers=blind_reviewers,
                        )
                        return current is not None and current == tito_outcomes.get(
                            manifest.manifest_id
                        )

                    try:
                        job, admitted_new = await asyncio.to_thread(
                            tito_training_sources.admit_job,
                            tenant_id=owner,
                            job_id=job_id,
                            job_document=job,
                            manifests=tito_manifests,
                            receipt_retention_days=purpose_use_retention_days.get(owner),
                            verify_outcome=verify_tito_outcome_in_transaction,
                        )
                        if not admitted_new:
                            return await published_job(owner, job)
                    except ValueError as exc:
                        raise HTTPException(409, "TITO authorization changed before durable job admission") from exc
                    except IntegrityError as exc:
                        existing = await prior_job()
                        if existing is not None:
                            return existing
                        logger.exception("TITO training job admission identity conflicted")
                        raise HTTPException(503, "TITO training admission conflicted before commit") from exc
                    except SQLAlchemyError as exc:
                        logger.exception("TITO training job admission failed")
                        raise HTTPException(503, "TITO training admission storage is unavailable") from exc
                    source_manifest = job.get("source_manifest", [])
                if fresh:
                    job.update(
                        request_digest=intent,
                        status="sampling",
                        rollouts=[],
                        fresh_rollouts=fresh.model_dump(),
                    )
                    try:
                        await journal.create(owner, "job-" + job_id, job)
                    except IntegrityError:
                        return await prior_job()

                async def persist_group(group):
                    nonlocal revision
                    trace = group.trace
                    trace.update(
                        disposition=group.disposition,
                        consumed_at_version=group.consumed_at_version,
                        consumption_order=revision,
                    )
                    if group.disposition == "accepted":
                        trace["published_to_learner"] = trainer.checkpoints[
                            trainer.version
                        ]
                    job["checkpoint_version"] = trainer.version
                    for entry in source_manifest:
                        entry["used_for_update"] = (
                            entry["run_id"] in trainer.used_sources
                        )
                    await journal.save(owner, "job-" + job_id, revision, job)
                    revision += 1

                async def check_active():
                    if learning_controls.is_disabled(owner):
                        raise HTTPException(423, "Model and learning work was stopped by tenant control")
                    async with journal.engine.connect() as conn:
                        await set_tenant_context(conn, owner)
                        status = await conn.scalar(
                            select(records.c.document["status"].as_string()).where(
                                records.c.tenant == owner,
                                records.c.id == "job-" + job_id,
                            )
                        )
                    if status not in {"sampling", "training"}:
                        raise Conflict("Training job interrupted")
                    current_state = await release_state(owner)
                    if set(body.source_run_ids).intersection(
                        current_state.get("revoked_sources", [])
                    ):
                        raise ValueError("Training source withdrawn")
                    if await trajectories.list_revoked(owner, source_and_holdout_ids):
                        raise ValueError("Training source withdrawn")
                    if not await training_sources_active(owner, source_manifest, job):
                        raise ValueError("Training purpose grant expired or was withdrawn")

                async def save_outcome():
                    try:
                        await journal.save(owner, "job-" + job_id, revision, job)
                    except Conflict:
                        existing = await prior_job()
                        if existing["status"] == "interrupted":
                            return existing
                        raise
                    return await published_job(owner, job)

                try:
                    learner = learner_for(body.base_model, origin)
                    if fresh:
                        producers = await fresh_producers(
                            learner, rollout_docs, fresh, size, origin, job["rollouts"]
                        )
                    trainer = AsyncGRPOTrainer(
                        learner,
                        max_staleness=job["max_staleness"],
                        base_checkpoint=learner.reference_baseline_id
                        if fresh
                        else origin.base_checkpoint,
                    )
                    job["checkpoint"] = await trainer.fit(
                        producers,
                        body.algorithm,
                        on_group=persist_group if fresh else None,
                        check_active=check_active if fresh or tito_job else None,
                    )
                except Exception as exc:
                    if fresh or tito_job:
                        if isinstance(exc, HTTPException) and exc.status_code == 423:
                            job.update(status="interrupted", error=str(exc.detail), checkpoint=None)
                            return await save_outcome()
                        reason = (
                            str(exc)
                            if isinstance(exc, IncompatibleTrainingTarget)
                            else "Sampling or training failed before a checkpoint was published."
                        )
                        job.update(status="failed", error=reason, checkpoint=None)
                        if isinstance(exc, ValueError) and str(exc).startswith(
                            "Training purpose grant"
                        ):
                            job["availability"] = "revoked"
                        return await save_outcome()
                    if isinstance(exc, IncompatibleTrainingTarget):
                        raise HTTPException(422, str(exc)) from exc
                    raise
                job["status"] = "completed" if job["checkpoint"] else "awaiting_samples"
                job["zero_variance_groups"] = trainer.zero_variance
                job["dropped_groups"] = trainer.dropped
                job["checkpoint_version"] = trainer.version
                for entry in source_manifest:
                    entry["used_for_update"] = entry["run_id"] in trainer.used_sources
                if job["checkpoint"]:
                    used_sources = [
                        entry
                        for entry in source_manifest
                        if entry["used_for_update"]
                    ]
                    job["checkpoint_lineage"] = {
                        "checkpoint_id": job["checkpoint"]["checkpoint_id"],
                        "sources": [
                            {
                                "source_kind": entry.get("source_kind", "journal_run"),
                                "run_id": entry["run_id"],
                                "source_sha256": entry["source_sha256"],
                                "training_grant_id": entry["training_grant_id"],
                                **(
                                    {
                                        key: entry.get(key)
                                        for key in (
                                            "manifest_id",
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
                                    }
                                    if entry.get("source_kind") == "tito_manifest"
                                    else {}
                                ),
                            }
                            for entry in used_sources
                        ],
                    }
                if job["checkpoint"] and not await training_sources_active(
                    owner, used_sources, job,
                ):
                    job["checkpoint"] = None
                    job["availability"] = "revoked"
                    job["error"] = "Training authorization became inactive before publication."
                if holdouts and job["checkpoint"]:
                    report = job["holdout"]
                    report["baseline_checkpoint"] = learner.reference_baseline_id
                    report["candidate_checkpoint"] = job["checkpoint"]["checkpoint_id"]
                    try:
                        report.update(
                            await evaluate(learner, job["checkpoint"], holdouts)
                        )
                    except Exception:
                        # A sampler failure must preserve the optimizer result and never publish partial scores.
                        report["status"] = "scoring_failed"
                if (
                    body.vaultops_evaluation is not None
                    and prompts
                    and job["checkpoint"]
                ):
                    routing["candidate_checkpoint"] = job["checkpoint"]["checkpoint_id"]
                    try:
                        routing.update(
                            await compare_routing(
                                learner, job["checkpoint"], routing, prompts
                            )
                        )
                    except Exception:
                        routing["status"] = "scoring_failed"
            else:
                job.update(
                    zero_variance_groups=0, dropped_groups=0, checkpoint_version=0
                )
        if learning_controls.is_disabled(owner):
            if fresh or tito_job:
                job.update(
                    status="interrupted",
                    checkpoint=None,
                    error="Model and learning work was stopped by tenant control.",
                )
            else:
                raise HTTPException(
                    423, "Model and learning work was stopped by tenant control"
                )
        if fresh:
            return await save_outcome()
        if tito_job:
            try:
                await journal.save(owner, "job-" + job_id, revision, job)
            except Conflict:
                existing = await prior_job()
                return existing or await published_job(owner, job)
            return await published_job(owner, job)
        await journal.create(owner, "job-" + job_id, job)
        return await published_job(owner, job)

    @app.get("/v1/rl/jobs/{key}", responses=hosted_purpose_response)
    async def get_job(key: str, response: Response, owner=Depends(tenant)):
        response.headers["Cache-Control"] = "no-store"
        job = (await load(owner, "job-" + key, run=False))[1]
        return await published_job(
            owner,
            job | {"job_id": job.get("job_id", key)},
            expected_job_id=key,
        )

    @app.post(
        "/v1/rl/jobs/{key}/interrupt",
        responses={
            200: {"headers": CACHE_CONTROL_NO_STORE_HEADER},
            409: {"description": "Job is not an unfinished sampling or authorized TITO training job"},
        },
    )
    async def interrupt_job(key: str, response: Response, owner=Depends(tenant)):
        response.headers["Cache-Control"] = "no-store"
        revision, job = await load(owner, "job-" + key, run=False)
        if job["status"] == "interrupted":
            return await published_job(owner, job)
        interruptible_training = (
            job["status"] == "training"
            and isinstance(job.get("tito_training_binding_sha256"), str)
        )
        if job["status"] != "sampling" and not interruptible_training:
            raise HTTPException(
                409, "Only an unfinished sampling or authorized TITO training job can be interrupted"
            )
        job.update(
            status="interrupted",
            checkpoint=None,
            error="Publication stopped. An operation already submitted may finish.",
        )
        await journal.save(owner, "job-" + key, revision, job)
        return await published_job(owner, job)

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
