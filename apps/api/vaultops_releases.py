"""Tenant-local, read-only routing releases. The rules queue remains the recovery path."""

from datetime import datetime, timezone
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import func, insert, select, update
from sqlalchemy.exc import IntegrityError

from packages.core.database import Conflict, records, set_tenant_context
from packages.plane1_execution.tool_dispatch import digest
from packages.plane2_verification.macro_mcc import score_macro_mcc
from packages.plane3_flywheel.tinker_adapter import open_checkpoint
from packages.products.vaultops.routing_eval import (
    freeze_routing_suite,
    routing_choice,
    routing_prompts,
)
from packages.products.vaultops.shadow import ShadowInput, Source
from .release_cohorts import reserve
from .shadow_reviews import events, identified_report
from .shadow_contract import PilotError, Routing, RoutingCalibration

KEY = "vaultops-routing-state"
Id = Annotated[str, Field(pattern="^[a-f0-9]{32}$")]


class Evaluation(Source):
    request_id: Id
    job_id: Id
    snapshots: ShadowInput


class Change(Source):
    request_id: Id
    expected_revision: int = Field(ge=0)
    action: Literal["promote", "rollback", "revoke_checkpoint", "revoke_source"]
    target_id: str = Field(min_length=1, max_length=1024)
    reason: str = Field(min_length=1, max_length=1000, pattern=r"\S")


class ReleaseRef(BaseModel):
    job_id: Id
    checkpoint_id: str
    sources: list[str]
    evaluation_id: Id


class ReleaseEvent(Change):
    actor: str
    at: str
    intent: str
    active: Id | None
    target_redacted: bool = False


class ReleaseState(BaseModel):
    revision: int
    stack: list[ReleaseRef]
    revoked_checkpoints: list[str]
    revoked_sources: list[str]
    history: list[ReleaseEvent]
    invalidations: list[dict] = Field(default_factory=list)


class DecisionTrace(BaseModel):
    disposition: Routing
    prompt_token_ids: list[int]
    output_token_ids: list[int]
    sampling_logprobs: list[float]
    action_loss_mask: list[int]
    choice_token_ids: list[int]
    choice_logprobs: list[float]


class ReleaseCase(BaseModel):
    case_id: str
    evidence_hash: str
    review_revision: int
    incumbent: Routing
    expected: Routing
    operator_source: Literal["credential"]
    prompt_sha256: str


class ReleaseSuite(BaseModel):
    suite_sha256: str
    manifest: list[ReleaseCase]
    total: int
    eligible: int


class ReleaseEvaluation(BaseModel):
    evaluation_id: Id
    status: Literal["pending", "eligible", "rejected"]
    revision: int
    actor: str
    created_at: str
    reference: ReleaseRef
    incumbent: ReleaseRef | None
    suite: ReleaseSuite
    candidate: RoutingCalibration | None = None
    rules: RoutingCalibration | None = None
    incumbent_score: RoutingCalibration | None = None
    decisions: dict[str, DecisionTrace] | None = None
    incumbent_decisions: dict[str, DecisionTrace] | None = None


class RoutingPrediction(BaseModel):
    source: Literal["rules", "checkpoint"]
    reason: str | None = None
    prediction_id: Id | None = None
    at: str | None = None
    revision: int | None = None
    release: ReleaseRef | None = None
    traces: dict[str, DecisionTrace] | None = None
    evidence: dict[str, str] | None = None
    decisions: dict[str, Routing]


def clock():
    return datetime.now(timezone.utc).isoformat()


def empty_state():
    return dict(
        revision=0, stack=[], revoked_checkpoints=[], revoked_sources=[], history=[],
        invalidations=[],
    )


async def scrub_release_artifacts_for_job(journal, tenant_id: str, job_id: str, reason: str) -> None:
    """Remove revoked job references from routing state and tombstone its evaluations."""
    from packages.core.database import Conflict, records, set_tenant_context

    now = clock()
    async with journal.engine.connect() as connection:
        await set_tenant_context(connection, tenant_id)
        rows = (await connection.execute(
            select(records.c.id, records.c.revision, records.c.document)
            .where(records.c.tenant == tenant_id, records.c.id.like("release-%"))
        )).all()

    invalidated_evaluations: dict[str, str] = {}
    private_identifiers = {job_id}
    for row in rows:
        document = row.document
        if not isinstance(document, dict):
            continue
        refs = [document.get(name) for name in ("reference", "incumbent")]
        matches = [ref for ref in refs if isinstance(ref, dict) and ref.get("job_id") == job_id]
        if not matches:
            continue
        evaluation_id = document.get("evaluation_id")
        if isinstance(evaluation_id, str):
            invalidated_evaluations[evaluation_id] = row.id
            private_identifiers.add(evaluation_id)
        for ref in matches:
            sources = ref.get("sources")
            if not isinstance(sources, list):
                sources = []
            for identifier in [ref.get("checkpoint_id"), *sources]:
                if isinstance(identifier, str):
                    private_identifiers.add(identifier)
        tombstone = {
            "evaluation_id": evaluation_id,
            "tenant_id": tenant_id,
            "status": "revoked",
            "payload_purged": True,
            "payload_purged_at": now,
            "purge_reason_code": reason,
            "release_payload_sha256": digest(document),
            "job_id_sha256": digest(job_id),
            "external_checkpoint_deletion": "not_verified",
        }
        try:
            await journal.save(tenant_id, row.id, row.revision, tombstone)
        except Conflict:
            current = await journal.load(tenant_id, row.id)
            if current and current[1].get("payload_purged"):
                continue
            raise

    state_key = KEY
    for _ in range(3):
        loaded = await journal.load(tenant_id, state_key)
        if loaded is None:
            break
        revision, state = loaded
        if not isinstance(state, dict):
            break
        stack = state.get("stack", [])
        matching = [ref for ref in stack if isinstance(ref, dict) and ref.get("job_id") == job_id]
        if not matching and not invalidated_evaluations:
            break
        for ref in matching:
            evaluation_id = ref.get("evaluation_id")
            if isinstance(evaluation_id, str):
                invalidated_evaluations.setdefault(evaluation_id, "")
                private_identifiers.add(evaluation_id)
            sources = ref.get("sources")
            if not isinstance(sources, list):
                sources = []
            private_identifiers.update(
                identifier for identifier in [ref.get("checkpoint_id"), *sources]
                if isinstance(identifier, str)
            )
        state_changed = bool(matching)
        state["stack"] = [ref for ref in stack if ref not in matching]
        state.setdefault("invalidations", [])
        existing = {item.get("evaluation_id") for item in state["invalidations"] if isinstance(item, dict)}
        for evaluation_id in sorted(invalidated_evaluations):
            if evaluation_id in existing:
                continue
            state["invalidations"].append({
                "evaluation_id": evaluation_id,
                "reference_sha256": digest(next((ref for ref in matching if ref.get("evaluation_id") == evaluation_id), evaluation_id)),
                "reason_code": reason,
                "invalidated_at": now,
            })
            state_changed = True
        for event in state.get("history", []):
            if isinstance(event, dict) and event.get("target_id") in private_identifiers:
                event["target_id"] = "sha256:" + digest(event["target_id"])
                event["target_redacted"] = True
                event["reason"] = "revoked_source_invalidated"
                state_changed = True
        if not state_changed:
            break
        state["revision"] = int(state.get("revision", 0)) + 1
        try:
            await journal.save(tenant_id, state_key, revision, state)
            break
        except Conflict:
            continue


def eligible_release(ref, state):
    return ref["checkpoint_id"] not in state["revoked_checkpoints"] and not set(
        ref["sources"]
    ).intersection(state["revoked_sources"])


def grade(labels, predictions):
    return score_macro_mcc(
        ["review"],
        "review",
        [["review"] if x == "review" else [] for x in labels],
        [["review"] if x == "review" else [] for x in predictions],
    )


async def reviews_match(conn, owner, manifest):
    expected = {row["case_id"]: row["review_revision"] for row in manifest}
    rows = await conn.execute(
        select(events.c.case_id, func.max(events.c.revision))
        .where(events.c.tenant == owner, events.c.case_id.in_(expected))
        .group_by(events.c.case_id)
    )
    return dict(rows.all()) == expected


async def latest_reviews(engine, owner, manifest):
    async with engine.connect() as conn:
        await set_tenant_context(conn, owner)
        return await reviews_match(conn, owner, manifest)


def release_routes(
    journal,
    reviews,
    tenant,
    managers,
    trajectories=None,
    *,
    training_grants_active=None,
    learning_enabled=True,
):
    router = APIRouter(
        prefix="/v1/vaultops/routing",
        responses={
            401: {"model": PilotError, "description": "Tenant credential required"},
        },
    )
    manager_errors = {
        403: {
            "model": PilotError,
            "description": "Named release authority required for this tenant",
        },
        404: {"model": PilotError, "description": "Selected tenant record unavailable"},
    }
    change_errors = {
        **manager_errors,
        409: {
            "model": PilotError,
            "description": "Cohort, revision, grant or request identity conflict",
        },
        503: {
            "model": PilotError,
            "description": "Checkpoint promotion is disabled until purpose-specific consent is enforced",
        },
    }

    async def operator(request: Request, owner=Depends(tenant)):
        name = getattr(request.state, "operator", None)
        if name is None or name not in managers.get(owner, []):
            raise HTTPException(403, "A named release operator is required")
        return owner, name

    async def eligible_for_release(owner, ref, state):
        if not eligible_release(ref, state):
            return False
        if training_grants_active is not None:
            job_row = await journal.load(owner, "job-" + ref["job_id"])
            if job_row is None:
                return False
            used = [
                source
                for source in job_row[1].get("source_manifest", [])
                if source.get("used_for_update")
            ]
            if not used or not await training_grants_active(owner, used, job_row[1]):
                return False
        if trajectories is not None:
            return not await trajectories.list_revoked(owner, ref["sources"])
        return True

    async def record(owner, key):
        row = await journal.load(owner, key)
        if row is None:
            raise HTTPException(404, "Tenant record unavailable")
        return row

    async def state_for(owner):
        row = await journal.load(owner, KEY)
        state = row[1] if row else empty_state()
        state["stack"] = [
            ref
            for ref in state["stack"]
            if await eligible_for_release(owner, ref, state)
        ]
        return state

    async def run_candidate(owner, job_id, prompts):
        _, job = await record(owner, "job-" + job_id)
        if training_grants_active is not None:
            used = [
                source
                for source in job.get("source_manifest", [])
                if source.get("used_for_update")
            ]
            if not used or not await training_grants_active(owner, used, job):
                raise ValueError("Checkpoint training authorization is inactive")
        encode, scorer = await open_checkpoint(job)
        return {
            key: await routing_choice(encode, scorer, prompt)
            for key, prompt in prompts.items()
        }

    @router.get(
        "/state",
        response_model=ReleaseState,
        responses={
            503: {
                "model": PilotError,
                "description": "Hosted data-purpose operation is disabled until purpose-specific consent is enforced",
            }
        },
    )
    async def state(response: Response, owner=Depends(tenant)):
        response.headers["Cache-Control"] = "no-store"
        return await state_for(owner)

    @router.post(
        "/evaluations",
        responses={
            **change_errors,
            410: {"model": PilotError, "description": "Release evaluation was purged after source revocation"},
            503: {
                "model": PilotError,
                "description": "Sampler unavailable or hosted scoring is disabled until purpose-specific consent is enforced.",
            },
        },
        response_model=ReleaseEvaluation,
        response_model_exclude_unset=True,
    )
    async def evaluate(body: Evaluation, response: Response, auth=Depends(operator)):
        response.headers["Cache-Control"] = "no-store"
        if not learning_enabled:
            raise HTTPException(
                503,
                "Checkpoint scoring is disabled until purpose-specific consent is enforced",
            )
        owner, actor = auth
        identity = digest([actor, body.model_dump(mode="json")])
        key = "release-" + body.request_id
        existing = await journal.load(owner, key)
        if existing is None:
            _, job = await record(owner, "job-" + body.job_id)
            if job.get("payload_purged") or job.get("availability") == "revoked":
                raise HTTPException(409, "Checkpoint or training source revoked")
            sources = job.get("source_manifest") or []
            if (
                not job.get("checkpoint")
                or not any(s["used_for_update"] for s in sources)
                or any(s["product"] == "vaultops" for s in sources)
                or job.get("release_protocol") != 1
            ):
                raise HTTPException(
                    422,
                    "Release requires a tracked checkpoint trained outside VaultOps",
                )
            state = await state_for(owner)
            ref = dict(
                job_id=body.job_id,
                checkpoint_id=job["checkpoint"]["checkpoint_id"],
                sources=[s["run_id"] for s in sources if s["used_for_update"]],
                evaluation_id=body.request_id,
            )
            if not await eligible_for_release(owner, ref, state):
                raise HTTPException(409, "Checkpoint or training source revoked")
            pilot = await reviews.report(owner, body.snapshots)
            try:
                suite, prompts = freeze_routing_suite(pilot)
            except ValueError as exc:
                raise HTTPException(422, str(exc)) from exc
            manifest = suite["manifest"]
            if (
                suite["eligible"] != suite["total"]
                or {e.get("expected") for e in manifest} != {"review", "matched"}
                or any(e.get("operator_source") != "credential" for e in manifest)
            ):
                raise HTTPException(
                    422,
                    "Every release case needs a current named review and the cohort needs both routing classes",
                )
            attempt = dict(
                evaluation_id=body.request_id,
                intent=identity,
                actor=actor,
                created_at=clock(),
                revision=state["revision"],
                reference=ref,
                suite=suite,
                prompts=prompts,
                incumbent=state["stack"][-1] if state["stack"] else None,
                status="pending",
            )
            try:
                await reserve(journal.engine, owner, pilot, attempt=attempt)
            except IntegrityError:
                pass  # A retry raced the same immutable request ID.
            existing = await record(owner, key)
        version, attempt = existing
        if attempt.get("payload_purged"):
            raise HTTPException(410, "Release evaluation payload was purged after source revocation")
        if attempt["intent"] != identity:
            raise HTTPException(409, "Evaluation ID belongs to another request")
        if attempt["status"] != "pending":
            return attempt
        state = await state_for(owner)
        if attempt["revision"] != state["revision"]:
            raise HTTPException(
                409, "Release state changed since the cohort was reserved"
            )
        if not await eligible_for_release(owner, attempt["reference"], state):
            raise HTTPException(409, "Checkpoint training authorization is inactive")
        prompts = attempt["prompts"]
        try:
            chosen = await run_candidate(owner, body.job_id, prompts)
            current = attempt["incumbent"]
            previous = (
                await run_candidate(owner, current["job_id"], prompts)
                if current
                else None
            )
        except Exception as exc:
            raise HTTPException(
                503, "Sampler unavailable. Retry the same evaluation ID."
            ) from exc
        if not await eligible_for_release(
            owner, attempt["reference"], await state_for(owner)
        ):
            raise HTTPException(409, "Checkpoint training authorization is inactive")
        manifest = attempt["suite"]["manifest"]
        labels = [e["expected"] for e in manifest]
        rules = grade(labels, [e["incumbent"] for e in manifest])
        candidate = grade(
            labels, [chosen[e["case_id"]]["disposition"] for e in manifest]
        )
        incumbent = (
            grade(labels, [previous[e["case_id"]]["disposition"] for e in manifest])
            if previous
            else rules
        )
        c = candidate["per_family"]["review"]
        passed = (
            candidate["macro_mcc"] > 0
            and not candidate["constant_predictions"]
            and all(
                candidate["macro_mcc"] > baseline["macro_mcc"]
                and c["fn"] <= baseline["per_family"]["review"]["fn"]
                and c["fp"] <= baseline["per_family"]["review"]["fp"]
                for baseline in (incumbent, rules)
            )
        )
        attempt.update(
            status="eligible" if passed else "rejected",
            candidate=candidate,
            rules=rules,
            incumbent_score=incumbent,
            decisions=chosen,
            incumbent_decisions=previous,
        )
        try:
            await journal.save(owner, key, version, attempt)
        except Conflict:
            return (await record(owner, key))[1]
        return attempt

    @router.get(
        "/evaluations/{evaluation_id}",
        responses={
            **manager_errors,
            410: {"model": PilotError, "description": "Release evaluation was purged after source revocation"},
            503: {
                "model": PilotError,
                "description": "Hosted evaluation access is disabled until purpose-specific consent is enforced",
            },
        },
        response_model=ReleaseEvaluation,
        response_model_exclude_unset=True,
    )
    async def get_evaluation(
        evaluation_id: Id, response: Response, auth=Depends(operator)
    ):
        response.headers["Cache-Control"] = "no-store"
        evaluation = (await record(auth[0], "release-" + evaluation_id))[1]
        if evaluation.get("payload_purged"):
            raise HTTPException(410, "Release evaluation payload was purged after source revocation")
        return evaluation

    @router.post("/changes", response_model=ReleaseState, responses=change_errors)
    async def change(body: Change, response: Response, auth=Depends(operator)):
        response.headers["Cache-Control"] = "no-store"
        owner, actor = auth
        if body.action == "promote" and not learning_enabled:
            raise HTTPException(
                503,
                "Checkpoint promotion is disabled until purpose-specific consent is enforced",
            )
        state = await state_for(owner)
        intent = digest([actor, body.model_dump()])
        for event in state["history"]:
            if event["request_id"] == body.request_id:
                if event["intent"] == intent:
                    return state
                raise HTTPException(409, "Release change ID belongs to another request")
        revision = state["revision"]
        if body.expected_revision != revision:
            raise HTTPException(409, "Refresh the release state before changing it")
        stack = state["stack"]
        if body.action == "promote":
            _, evaluation = await record(owner, "release-" + body.target_id)
            ref = evaluation["reference"]
            if (
                evaluation["status"] != "eligible"
                or evaluation["revision"] != revision
                or not await eligible_for_release(owner, ref, state)
                or not await latest_reviews(
                    journal.engine, owner, evaluation["suite"]["manifest"]
                )
            ):
                raise HTTPException(409, "Release evaluation is ineligible or stale")
            stack.append(ref)
        elif body.action == "rollback":
            if not stack or body.target_id != stack[-1]["evaluation_id"]:
                raise HTTPException(409, "Rollback must identify the current release")
            stack.pop()
        elif body.action == "revoke_checkpoint":
            _, job = await record(owner, "job-" + body.target_id)
            if job.get("payload_purged"):
                # A purged job is already ineligible; retain the release-state
                # action without requiring the erased checkpoint reference.
                pass
            elif not job.get("checkpoint"):
                raise HTTPException(422, "Job has no checkpoint")
            else:
                ident = job["checkpoint"]["checkpoint_id"]
                if ident not in state["revoked_checkpoints"]:
                    state["revoked_checkpoints"].append(ident)
        else:
            _, source = await record(owner, body.target_id)
            if source.get("run", {}).get("run_id") != body.target_id:
                raise HTTPException(422, "Expected a training run")
            if body.target_id not in state["revoked_sources"]:
                state["revoked_sources"].append(body.target_id)
        eligible_stack = []
        for ref in stack:
            if await eligible_for_release(owner, ref, state):
                eligible_stack.append(ref)
        state["stack"] = eligible_stack
        while state["stack"] and body.action != "promote":
            previous = state["stack"][-1]
            _, evaluation = await record(owner, "release-" + previous["evaluation_id"])
            if await latest_reviews(
                journal.engine, owner, evaluation["suite"]["manifest"]
            ):
                break
            state["stack"].pop()
        state["revision"] += 1
        state["history"].append(
            dict(
                **body.model_dump(),
                actor=actor,
                at=clock(),
                intent=intent,
                active=state["stack"][-1]["evaluation_id"] if state["stack"] else None,
            )
        )
        if revision:
            await journal.save(owner, KEY, revision - 1, state)
        else:
            try:
                await journal.create(owner, KEY, state)
            except IntegrityError as exc:
                raise Conflict() from exc
        return state

    @router.post(
        "/predict",
        responses={
            503: {
                "model": PilotError,
                "description": "Hosted data-purpose operation is disabled until purpose-specific consent is enforced",
            },
            403: {
                "model": PilotError,
                "description": "Exports must belong to the authenticated tenant",
            }
        },
        response_model=RoutingPrediction,
        response_model_exclude_unset=True,
    )
    async def predict(body: ShadowInput, response: Response, owner=Depends(tenant)):
        response.headers["Cache-Control"] = "no-store"
        pilot = identified_report(owner, body)
        state = await state_for(owner)
        active = state["stack"][-1] if state["stack"] else None
        if active and not await eligible_for_release(owner, active, state):
            active = None
        fallback = {c["case_id"]: c["disposition"] for c in pilot["cases"]}
        if active:
            if not learning_enabled:
                return dict(
                    source="rules",
                    reason="hosted_model_scoring_disabled_until_purpose_consent",
                    decisions=fallback,
                )
            if len(fallback) > 128:
                raise HTTPException(
                    422, "Checkpoint inference accepts at most 128 cases"
                )
            _, evaluation = await record(owner, "release-" + active["evaluation_id"])
            if not await latest_reviews(
                journal.engine, owner, evaluation["suite"]["manifest"]
            ):
                return dict(
                    source="rules", reason="release_reviews_changed", decisions=fallback
                )
            await reserve(journal.engine, owner, pilot)
            try:
                choices = await run_candidate(
                    owner, active["job_id"], routing_prompts(pilot)
                )
            except Exception:
                return dict(
                    source="rules", reason="sampler_unavailable", decisions=fallback
                )
            async with journal.engine.begin() as conn:
                await set_tenant_context(conn, owner)
                # Serialize issuing a prediction receipt with rollback and revocation.
                lock = await conn.execute(
                    update(records)
                    .where(
                        records.c.tenant == owner,
                        records.c.id == KEY,
                        records.c.revision == state["revision"] - 1,
                    )
                    .values(revision=records.c.revision)
                )
                if lock.rowcount != 1:
                    return dict(
                        source="rules", reason="release_changed", decisions=fallback
                    )
                if not await reviews_match(
                    conn, owner, evaluation["suite"]["manifest"]
                ):
                    return dict(
                        source="rules",
                        reason="release_reviews_changed",
                        decisions=fallback,
                    )
                if not await eligible_for_release(owner, active, state):
                    return dict(
                        source="rules",
                        reason="checkpoint_training_authorization_inactive",
                        decisions=fallback,
                    )
                receipt = dict(
                    prediction_id=uuid4().hex,
                    at=clock(),
                    source="checkpoint",
                    revision=state["revision"],
                    release=active,
                    traces=choices,
                    evidence={c["case_id"]: c["evidence_hash"] for c in pilot["cases"]},
                    decisions={k: v["disposition"] for k, v in choices.items()},
                )
                await conn.execute(
                    insert(records).values(
                        tenant=owner,
                        id="routing-prediction-" + receipt["prediction_id"],
                        revision=0,
                        document=receipt,
                    )
                )
                return receipt
        return dict(source="rules", decisions=fallback)

    return router
