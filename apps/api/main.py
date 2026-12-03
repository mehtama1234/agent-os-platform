import asyncio
import hmac
import json
import os
import time
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.security import APIKeyCookie, APIKeyHeader
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select

from packages.core import AgentRun, EvalRun, RLJob
from packages.core.database import Conflict, Journal, records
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
from .shadow_contract import (
    Decision,
    PilotError,
    ReviewEntry,
    ReviewHistory,
    ShadowReport,
)
from .shadow_reviews import ReviewStore
from .vaultops_studies import study_routes
from .runtime_config import (
    load_runtime_config,
    parse_json_mapping,
    validate_reviewer_config,
)
from .telemetry import PilotTelemetry
from .release_cohorts import reserve
from .vaultops_releases import KEY as RELEASE_STATE_KEY, release_routes
from .proxy import execute_preview
from .runs import advance, approve, emit
from . import (
    citedesk_pilot,
    closed_loop,
    fast_loop,
    forgeproof_pilot,
    tito_gateway,
    vaultops_writes,
)

TERMINAL = {"succeeded", "failed", "blocked_by_monitor"}


class FreshRollouts(BaseModel):
    request_id: str = Field(pattern="^[a-f0-9]{32}$")
    groups: int = Field(ge=1, le=16)
    seed: int = Field(default=0, ge=0, le=2**31 - 17)


class TrainingRequest(RLJob):
    source_run_ids: list[str] = Field(default_factory=list, max_length=128)
    holdout_run_ids: list[str] = Field(default_factory=list, max_length=128)
    vaultops_evaluation: ShadowInput | None = None
    fresh_rollouts: FreshRollouts | None = None


class Ablation(EvalRun):
    candidate: list[list[str]]
    skill_slug: str = "scoped-review"


def create_app(url=None, access=None):
    runtime = load_runtime_config(explicit_access=access is not None)
    journal = Journal(
        url or os.getenv("DATABASE_URL", "sqlite+aiosqlite:///agent-os.sqlite3")
    )
    tokens = (
        access
        if access is not None
        else parse_json_mapping(
            os.getenv("AGENT_TENANT_KEYS", "{}"), "AGENT_TENANT_KEYS"
        )
    )
    policy = get_policy()

    @asynccontextmanager
    async def lifespan(app):
        await journal.open()
        try:
            yield
        finally:
            await journal.engine.dispose()

    app = FastAPI(title="Agent OS", lifespan=lifespan)
    app.state.journal = journal
    reviews = ReviewStore(journal.engine, runtime.audit_page_size)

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
    telemetry = PilotTelemetry()
    app.state.runtime = runtime
    app.state.telemetry = telemetry
    app.state.auth_enforced = bool(tokens)

    def identify(
        request: Request,
        authorization=Depends(tenant_header),
        session_key=Depends(tenant_cookie),
    ):
        auth = (authorization or "").removeprefix("Bearer ") or session_key or ""
        if not tokens and not auth:
            return "demo"
        for name, grant in tokens.items():
            credentials = grant if isinstance(grant, dict) else {None: grant}
            for operator, key in credentials.items():
                if key and hmac.compare_digest(auth.encode(), key.encode()):
                    request.state.operator = operator
                    request.state.blind_reviewer = operator in blind_reviewers.get(
                        name, []
                    )
                    return name
        raise HTTPException(401, "Tenant credential required")

    def tenant(request: Request, owner=Depends(identify)):
        if getattr(request.state, "blind_reviewer", False):
            raise HTTPException(
                403, "This credential is restricted to blind adjudication"
            )
        return owner

    async def load(owner, key, *, run=True):
        row = await journal.load(owner, key)
        if not row or (run and "run" not in row[1]):
            raise HTTPException(404, "Record unavailable")
        return row

    managers = json.loads(os.getenv("VAULTOPS_RELEASE_OPERATORS", "{}"))
    if not isinstance(managers, dict) or any(
        not isinstance(names, list) or not all(isinstance(name, str) for name in names)
        for names in managers.values()
    ):
        raise ValueError(
            "VAULTOPS_RELEASE_OPERATORS must map tenants to lists of operator names"
        )
    app.include_router(release_routes(journal, reviews, tenant, managers))
    app.include_router(
        study_routes(journal, identify, tenant, blind_reviewers, telemetry, runtime)
    )

    @app.get("/healthz", include_in_schema=False)
    async def healthz():
        return {"status": "ok", "environment": runtime.environment}

    async def release_state(owner):
        row = await journal.load(owner, RELEASE_STATE_KEY)
        return row[1] if row else {}

    async def published_job(owner, job):
        state = await release_state(owner)
        if "rollouts" in job:
            job = {
                **job,
                "rollouts": [public_trace(trace) for trace in job["rollouts"]],
            }
        selected = {
            s["run_id"] for s in job.get("source_manifest", []) if s["used_for_update"]
        }
        if "source_manifest" not in job:
            selected.update(job.get("source_run_ids", []))
        if selected.intersection(state.get("revoked_sources", [])) or (
            job.get("checkpoint") or {}
        ).get("checkpoint_id") in state.get("revoked_checkpoints", []):
            public = dict(job, checkpoint=None, availability="revoked")
            for key in ("holdout", "vaultops_evaluation"):
                evaluation = job.get(key) or {}
                checkpoint_id = evaluation.get("candidate_checkpoint")
                if (
                    checkpoint_id
                    and (job.get("checkpoint") or {}).get("path") == checkpoint_id
                ):
                    public[key] = dict(
                        evaluation,
                        candidate_checkpoint="sha256:" + digest(checkpoint_id),
                    )
            return public
        return job

    @app.exception_handler(Conflict)
    async def conflict(request, exc):
        return JSONResponse(
            {"detail": "Run changed. Refresh before retrying."}, status_code=409
        )

    @app.get("/v1/session")
    async def session(request: Request, response: Response, owner=Depends(identify)):
        response.headers["Cache-Control"] = "no-store"
        result = {"tenant_id": owner, "model_id": policy.model_id}
        if getattr(request.state, "blind_reviewer", False):
            return dict(
                **result,
                operator=request.state.operator,
                study_role="reviewer",
                skills=[],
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
        return result

    pilot_responses = {
        200: {
            "headers": {
                "Cache-Control": {"schema": {"type": "string", "const": "no-store"}}
            }
        },
        401: {"model": PilotError, "description": "Tenant credential required."},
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

    @app.post("/v1/session")
    def login(response: Response, request: Request, owner=Depends(identify)):
        credential = request.headers.get("authorization", "").removeprefix("Bearer ")
        response.set_cookie(
            "agent_session",
            credential,
            httponly=True,
            samesite="strict",
            secure=request.url.scheme == "https",
        )
        return {"tenant_id": owner}

    @app.post("/v1/runs", status_code=201, response_model=AgentRun)
    async def launch(body: RunRequest, owner=Depends(tenant)):
        if owner != body.tenant_id:
            raise HTTPException(403, "Tenant mismatch")
        if body.model_id != policy.model_id or body.risk_policy_id not in (
            None,
            "fixture",
        ):
            raise HTTPException(422, "Unknown model or policy")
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
        )
        if body.clarify_first or body.product in {"forgeproof", "vaultops"}:
            questions = PRODUCTS[body.product][0].clarification_questions(body.task)
            emit(
                doc,
                "clarification_needed",
                questions=[q.model_dump() for q in questions],
            )
        await journal.create(owner, run.run_id, doc)
        if not doc["events"]:
            await execute(doc, owner, 0)
        return doc["run"]

    async def execute(doc, owner, revision):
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

    @app.get("/v1/runs/{key}")
    async def read_run(key: str, owner=Depends(tenant)):
        _, doc = await load(owner, key)
        return {
            "run": doc["run"],
            "proof": doc.get("proof"),
            "draft_rule": doc.get("draft_rule"),
        }

    @app.post("/v1/runs/{key}/clarify")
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

    @app.post("/v1/runs/{key}/approve")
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

    @app.get("/v1/runs/{key}/stream")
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
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @app.post("/v1/proxy/execute")
    async def proxy(
        body: ProxyCall, x_run_token: str = Header(), x_tenant_id: str = Header()
    ):
        _, doc = await load(x_tenant_id, body.run_id)
        return execute_preview(doc, x_run_token, body)

    @app.post("/v1/evals/score")
    def score(body: EvalRun, owner=Depends(tenant)):
        try:
            return score_macro_mcc(**body.model_dump())
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/v1/skills/ablate")
    async def ablation(body: Ablation | None = None, owner=Depends(tenant)):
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
            return apply_trigger_gate(report, skill)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/v1/rl/jobs", status_code=201)
    async def train(body: TrainingRequest, response: Response, owner=Depends(tenant)):
        response.headers["Cache-Control"] = "no-store"
        if body.tenant_id != owner:
            raise HTTPException(403, "Tenant mismatch")
        if body.algorithm == "async_grpo" and not body.importance_weights:
            raise HTTPException(422, "Behavior probabilities are required")
        state = await release_state(owner)
        fresh = body.fresh_rollouts
        job_id = fresh.request_id if fresh else uuid4().hex
        intent = digest(body.model_dump()) if fresh else None

        async def prior_job():
            row = await journal.load(owner, "job-" + job_id)
            if row and row[1].get("request_digest") != intent:
                raise HTTPException(
                    409, "Training request ID already belongs to a different job"
                )
            return await published_job(owner, row[1]) if row else None

        if fresh:
            if existing := await prior_job():
                return existing
            if (
                body.algorithm == "sft_masked"
                or not body.importance_weights
                or not 1 <= len(set(body.source_run_ids)) <= fresh.groups
            ):
                raise HTTPException(
                    422,
                    "Fresh sampling needs GRPO with importance weights and at least one group per selected source",
                )
        if set(body.source_run_ids).intersection(state.get("revoked_sources", [])):
            raise HTTPException(409, "A selected training source has been revoked")
        groups = {}
        origin = None
        behavior_versions = {}
        source_manifest = []
        training_products = set()
        rollout_docs = []
        for source in dict.fromkeys(body.source_run_ids):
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
            if fresh:
                if not reward or doc["run"]["status"] not in TERMINAL:
                    raise HTTPException(
                        422,
                        "Fresh sampling requires a completed source with a verified product artifact",
                    )
                rollout_docs.append(doc)
            if body.algorithm == "sft_masked" and reward == 0:
                continue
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
                    run_id=source,
                    product=doc["run"]["product"],
                    model_id=body.base_model,
                    lineage=lineage.model_dump(),
                    policy_version=version,
                    turns_sha256=digest(doc["turns"]),
                    proof_sha256=digest(doc["proof"]),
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
                    async with journal.engine.connect() as conn:
                        status = await conn.scalar(
                            select(records.c.document["status"].as_string()).where(
                                records.c.tenant == owner,
                                records.c.id == "job-" + job_id,
                            )
                        )
                    if status != "sampling":
                        raise Conflict("Training job interrupted")
                    current_state = await release_state(owner)
                    if set(body.source_run_ids).intersection(
                        current_state.get("revoked_sources", [])
                    ):
                        raise ValueError("Training source withdrawn")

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
                        check_active=check_active if fresh else None,
                    )
                except Exception as exc:
                    if fresh:
                        reason = (
                            str(exc)
                            if isinstance(exc, IncompatibleTrainingTarget)
                            else "Sampling or training failed before a checkpoint was published."
                        )
                        job.update(status="failed", error=reason, checkpoint=None)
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
        if fresh:
            return await save_outcome()
        await journal.create(owner, "job-" + job_id, job)
        return await published_job(owner, job)

    @app.get("/v1/rl/jobs/{key}")
    async def get_job(key: str, response: Response, owner=Depends(tenant)):
        response.headers["Cache-Control"] = "no-store"
        return await published_job(
            owner, (await load(owner, "job-" + key, run=False))[1]
        )

    @app.post("/v1/rl/jobs/{key}/interrupt")
    async def interrupt_job(key: str, response: Response, owner=Depends(tenant)):
        response.headers["Cache-Control"] = "no-store"
        revision, job = await load(owner, "job-" + key, run=False)
        if job["status"] == "interrupted":
            return await published_job(owner, job)
        if job["status"] != "sampling":
            raise HTTPException(
                409, "Only an unfinished fresh rollout job can be interrupted"
            )
        job.update(
            status="interrupted",
            checkpoint=None,
            error="Publication stopped. A sampler request already submitted may finish.",
        )
        await journal.save(owner, "job-" + key, revision, job)
        return await published_job(owner, job)

    app.include_router(vaultops_writes.make_router(tenant))
    app.include_router(tito_gateway.make_router(tenant))
    app.include_router(citedesk_pilot.make_router(tenant))
    app.include_router(closed_loop.make_router(tenant))
    app.include_router(forgeproof_pilot.make_router(tenant))
    app.include_router(fast_loop.make_router(tenant))
    return app


app = create_app()
