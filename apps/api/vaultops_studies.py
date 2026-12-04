"""Blinded, tenant-local pilot comparisons. Source exports remain transient."""

from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import Field, StringConstraints, model_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from packages.core.database import Conflict, records, set_tenant_context
from packages.products.vaultops.shadow import (
    Identifier,
    Refund,
    ShadowInput,
    Source,
    Ticket,
)
from packages.products.vaultops.study import results
from .shadow_contract import (
    FamilyScore,
    Fingerprint,
    JournalTimestamp,
    OperatorRouting,
    PilotError,
    Routing,
)
from .shadow_reviews import digest, events, identified_report

StudyId = Annotated[str, Field(pattern="^[a-f0-9]{32}$")]
Note = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1200)
]
Seconds = Annotated[int, Field(strict=True, ge=0, le=8640000)]
PREFIX = "blind-study-"


class HandlingTime(Source):
    support_seconds: Seconds
    finance_seconds: Seconds


class Observation(Source):
    merchant_id: Identifier
    charge_id: Identifier | None = None
    ticket_id: Identifier | None = None
    record_ref: Identifier
    routing: Routing | None
    incumbent_time: HandlingTime | None = None
    vaultops_time: HandlingTime | None = None

    @model_validator(mode="after")
    def check_reference(self):
        if bool(self.charge_id) == bool(self.ticket_id):
            raise ValueError(
                "Use a charge ID, or the ticket ID for a ticket without a charge"
            )
        return self


class Protocol(Source):
    workflow: Identifier
    eligibility: Note
    cohort_ref: Identifier
    observations: list[Observation] = Field(min_length=1, max_length=128)


class Enrollment(Source):
    study_id: StudyId
    snapshots: ShadowInput
    protocol: Protocol


class Judgment(Source):
    case_id: Fingerprint
    evidence_hash: Fingerprint
    expected_revision: int = Field(ge=0, strict=True)
    routing: OperatorRouting
    reason: Note


class Seal(Source):
    expected_revision: int = Field(ge=0, strict=True)
    reason: Note


class StudyListItem(Source):
    study_id: StudyId
    status: Literal["open", "sealed"]


class StudyPage(Source):
    studies: list[StudyListItem]
    next_after: StudyId | None


class StudyHeader(StudyListItem):
    revision: int
    enrolled: int
    reviewed: int


class StudyEntry(Source):
    revision: int
    routing: OperatorRouting
    reason: str
    actor: str
    at: JournalTimestamp


class StudyEvidenceCase(Source):
    case_id: Fingerprint
    evidence_hash: Fingerprint
    merchant_id: str
    reference: str
    tickets: list[Ticket]
    refunds: list[Refund]
    revision: int
    editable: bool
    own_judgment: StudyEntry | None


class StudyEvidence(StudyHeader):
    tickets_as_of: datetime
    billing_as_of: datetime
    cases: list[StudyEvidenceCase]


class StudyRate(Source):
    value: float
    lower: float
    upper: float
    n: int


class StudyRoutingScore(FamilyScore):
    precision: StudyRate | None
    recall: StudyRate | None


class StudyTimeTotal(Source):
    support_seconds: int
    finance_seconds: int
    total_seconds: int


class StudyTimeComparison(Source):
    incumbent: StudyTimeTotal
    vaultops: StudyTimeTotal
    saved_seconds: int
    reduction: float | None


class StudyStats(Source):
    enrolled: int
    pending: int
    uncertain: int
    missing_incumbent: int
    paired: int
    paired_exceptions: int
    timed_exceptions: int
    incumbent: StudyRoutingScore | None
    vaultops: StudyRoutingScore | None
    time: StudyTimeComparison | None


class StudyResultCase(Source):
    case_id: Fingerprint
    merchant_id: str
    reference: str
    charge_id: str | None
    vaultops: Routing
    incumbent: Routing | None
    judgment: OperatorRouting | None
    observation_reference: str | None
    incumbent_time: HandlingTime | None
    vaultops_time: HandlingTime | None
    history: list[StudyEntry]


class StudyPlan(Source):
    workflow: Identifier
    eligibility: Note
    cohort_ref: Identifier


class StudyResults(Source):
    study_id: StudyId
    protocol: StudyPlan
    enrolled_by: str
    enrolled_at: JournalTimestamp
    sealed_by: str
    sealed_at: JournalTimestamp
    seal_reason: str
    snapshot_sha256: Fingerprint
    overall: StudyStats
    merchants: dict[str, StudyStats]
    cases: list[StudyResultCase]


class StudyExport(StudyResults):
    exported_at: JournalTimestamp
    export_sha256: Fingerprint
    retention_until: JournalTimestamp


class StudyTelemetry(Source):
    enrollments: int
    evidence_opened: int
    judgments_recorded: int
    seals: int
    exports: int
    rejections: int


def stamp():
    return datetime.now(timezone.utc).isoformat()


def snapshot_digest(snapshots):
    data = snapshots.model_dump(mode="json")
    for key, identifier in (("tickets", "ticket_id"), ("billing", "refund_id")):
        data[key]["records"].sort(key=lambda row: (row["merchant_id"], row[identifier]))
    return digest(data)


def summary(study, revision):
    return dict(
        study_id=study["study_id"],
        revision=revision,
        status=study["status"],
        enrolled=len(study["cases"]),
        reviewed=sum(bool(c["history"]) for c in study["cases"].values()),
    )


def new_study(owner, actor, body, fingerprint, identity):
    report = identified_report(owner, body.snapshots)
    if not 1 <= len(report["cases"]) <= 128:
        raise HTTPException(422, "Supply a complete cohort of 1 to 128 cases")
    observations = {
        (r.merchant_id, r.charge_id, r.ticket_id): r for r in body.protocol.observations
    }
    if len(observations) != len(body.protocol.observations) or not any(
        r.routing for r in observations.values()
    ):
        raise HTTPException(
            422,
            "Supply distinct observations with at least one recorded workflow decision",
        )
    cases = {}
    for case in report["cases"]:
        merchant, charge = case["merchant_id"], case["charge_id"]
        ticket = None if charge else case["tickets"][0].ticket_id
        observed = observations.pop((merchant, charge, ticket), None)
        key = case["case_id"]
        cases[key] = dict(
            merchant_id=merchant,
            reference=charge or ticket,
            charge_id=charge,
            ticket_ids=[t.ticket_id for t in case["tickets"]],
            refund_ids=[r.refund_id for r in case["refunds"]],
            routing=case["disposition"],
            evidence_hash=digest([fingerprint, key]),
            observation=observed.model_dump() if observed else None,
            history=[],
        )
    if observations:
        raise HTTPException(
            422, "A workflow observation references a case outside the enrolled exports"
        )
    return dict(
        study_id=body.study_id,
        status="open",
        enrolled_by=actor,
        enrolled_at=stamp(),
        intent=identity,
        snapshot_sha256=fingerprint,
        protocol=body.protocol.model_dump(exclude={"observations"}),
        cases=cases,
    )


def study_routes(journal, identify, tenant, reviewer_grants, telemetry, runtime):
    router = APIRouter(
        prefix="/v1/vaultops/studies",
        tags=["VaultOps blinded studies"],
        responses={
            401: {"model": PilotError, "description": "Tenant credential required"},
            403: {
                "model": PilotError,
                "description": "Study role or source tenant mismatch",
            },
            404: {"model": PilotError, "description": "Study unavailable"},
            409: {
                "model": PilotError,
                "description": "Cohort, evidence or revision conflict",
            },
        },
    )

    def named(request: Request, response: Response, owner=Depends(identify)):
        response.headers["Cache-Control"] = "no-store"
        actor = getattr(request.state, "operator", None)
        if not actor or not reviewer_grants.get(owner):
            raise HTTPException(
                403,
                "A named study credential and a configured independent reviewer are required",
            )
        return owner, actor

    def coordinator(auth=Depends(named), owner=Depends(tenant)):
        return auth

    def reviewer(auth=Depends(named)):
        owner, actor = auth
        if actor not in reviewer_grants.get(owner, []):
            raise HTTPException(403, "Independent reviewer credential required")
        return auth

    async def load(owner, study_id):
        row = await journal.load(owner, PREFIX + study_id)
        if row is None:
            raise HTTPException(404, "Study unavailable")
        if row[1].get("retention_until") and row[1]["retention_until"] < stamp():
            await telemetry.increment("rejection", owner)
            raise HTTPException(410, "Study retention window has expired")
        return row

    async def independent_study(owner, actor, study_id):
        revision, study = await load(owner, study_id)
        async with journal.engine.connect() as conn:
            await set_tenant_context(conn, owner)
            prior = await conn.scalar(
                select(events.c.id)
                .where(
                    events.c.tenant == owner,
                    events.c.case_id.in_(list(study["cases"])),
                    events.c.event["operator"].as_string() == actor,
                    events.c.event["operator_source"].as_string() == "credential",
                )
                .limit(1)
            )
        if actor == study["enrolled_by"] or prior is not None:
            raise HTTPException(
                403, "Select a reviewer independent of the enrolled cases"
            )
        return revision, study

    @router.get("", response_model=StudyPage)
    async def list_studies(after: StudyId | None = None, auth=Depends(named)):
        owner, _ = auth
        query = select(records.c.id, records.c.document["status"].as_string()).where(
            records.c.tenant == owner, records.c.id.startswith(PREFIX)
        )
        if after:
            query = query.where(records.c.id > PREFIX + after)
        async with journal.engine.connect() as conn:
            await set_tenant_context(conn, owner)
            rows = (await conn.execute(query.order_by(records.c.id).limit(51))).all()
        page = [dict(study_id=k[len(PREFIX) :], status=v) for k, v in rows[:50]]
        return dict(
            studies=page, next_after=page[-1]["study_id"] if len(rows) > 50 else None
        )

    @router.post("", status_code=201, response_model=StudyHeader)
    async def enroll(body: Enrollment, auth=Depends(coordinator)):
        owner, actor = auth
        fingerprint = snapshot_digest(body.snapshots)
        identity = digest([actor, fingerprint, body.protocol.model_dump()])
        study = new_study(owner, actor, body, fingerprint, identity)
        study["retention_until"] = (
            datetime.now(timezone.utc) + timedelta(days=runtime.study_retention_days)
        ).isoformat()
        try:
            await journal.create(owner, PREFIX + body.study_id, study)
        except IntegrityError:
            revision, study = await load(owner, body.study_id)
            if study["intent"] != identity:
                raise HTTPException(409, "Study ID is bound to a different enrollment")
            return summary(study, revision)
        await telemetry.increment("enrollment", owner)
        return summary(study, 0)

    @router.get("/{study_id}", response_model=StudyHeader)
    async def status(study_id: StudyId, auth=Depends(named)):
        revision, study = await load(auth[0], study_id)
        return summary(study, revision)

    @router.get("/{study_id}/telemetry", response_model=StudyTelemetry)
    async def study_telemetry(study_id: StudyId, auth=Depends(coordinator)):
        await load(auth[0], study_id)
        return await telemetry.snapshot(auth[0])

    @router.post("/{study_id}/evidence", response_model=StudyEvidence)
    async def evidence(study_id: StudyId, body: ShadowInput, auth=Depends(reviewer)):
        owner, actor = auth
        revision, study = await independent_study(owner, actor, study_id)
        if body.tickets.tenant_id != owner or body.billing.tenant_id != owner:
            raise HTTPException(403, "Both exports must belong to the reviewer tenant")
        if snapshot_digest(body) != study["snapshot_sha256"]:
            raise HTTPException(409, "Reopen the original enrolled exports")
        tickets = {(t.merchant_id, t.ticket_id): t for t in body.tickets.records}
        refunds = {(r.merchant_id, r.refund_id): r for r in body.billing.records}
        rows = []
        for key in sorted(study["cases"], key=lambda k: digest([study_id, k])):
            case = study["cases"][key]
            merchant = case["merchant_id"]
            last = case["history"][-1] if case["history"] else None
            rows.append(
                dict(
                    case_id=key,
                    evidence_hash=case["evidence_hash"],
                    merchant_id=merchant,
                    reference=case["reference"],
                    tickets=[tickets[merchant, t] for t in case["ticket_ids"]],
                    refunds=[refunds[merchant, r] for r in case["refund_ids"]],
                    revision=len(case["history"]),
                    editable=study["status"] == "open"
                    and (not last or last["actor"] == actor),
                    own_judgment=last if last and last["actor"] == actor else None,
                )
            )
        await telemetry.increment("evidence", owner)
        return dict(
            **summary(study, revision),
            tickets_as_of=body.tickets.exported_at,
            billing_as_of=body.billing.exported_at,
            cases=rows,
        )

    @router.post("/{study_id}/judgments", response_model=StudyEntry)
    async def judge(study_id: StudyId, body: Judgment, auth=Depends(reviewer)):
        owner, actor = auth
        # Concurrent reviewers on different cases may safely rebase their writes.
        for _ in range(5):
            revision, study = await independent_study(owner, actor, study_id)
            case = study["cases"].get(body.case_id)
            if case is None or case["evidence_hash"] != body.evidence_hash:
                raise HTTPException(
                    409, "Review the enrolled evidence before submitting"
                )
            history = case["history"]
            entry = dict(
                actor=actor,
                routing=body.routing,
                reason=body.reason,
                revision=body.expected_revision + 1,
            )
            if body.expected_revision < len(history):
                previous = history[body.expected_revision]
                if all(previous[k] == v for k, v in entry.items()):
                    return previous
            if (
                study["status"] != "open"
                or len(history) != body.expected_revision
                or history
                and history[-1]["actor"] != actor
            ):
                raise HTTPException(409, "Study sealed or case revision changed")
            entry["at"] = stamp()
            history.append(entry)
            try:
                await journal.save(owner, PREFIX + study_id, revision, study)
                await telemetry.increment("judgment", owner)
                return entry
            except Conflict:
                continue
        raise HTTPException(409, "Concurrent study updates. Retry the judgment.")

    @router.post("/{study_id}/seal", response_model=StudyHeader)
    async def seal(study_id: StudyId, body: Seal, auth=Depends(coordinator)):
        owner, actor = auth
        revision, study = await load(owner, study_id)
        seal_intent = digest([actor, body.model_dump()])
        if study.get("seal_intent") == seal_intent:
            return summary(study, revision)
        if study["status"] != "open" or revision != body.expected_revision:
            raise HTTPException(409, "Refresh the cohort counts before sealing")
        study.update(
            status="sealed",
            sealed_by=actor,
            sealed_at=stamp(),
            seal_intent=seal_intent,
            seal_reason=body.reason,
        )
        await journal.save(owner, PREFIX + study_id, revision, study)
        await telemetry.increment("seal", owner)
        return summary(study, revision + 1)

    @router.get("/{study_id}/results", response_model=StudyResults)
    async def report(study_id: StudyId, auth=Depends(coordinator)):
        _, study = await load(auth[0], study_id)
        if study["status"] != "sealed":
            raise HTTPException(
                409,
                "Seal the cohort before comparing either workflow with the judgments",
            )
        return dict(**results(study), seal_reason=study["seal_reason"])

    @router.get("/{study_id}/export", response_model=StudyExport)
    async def export(study_id: StudyId, auth=Depends(coordinator)):
        owner, _ = auth
        _, study = await load(owner, study_id)
        if study["status"] != "sealed":
            raise HTTPException(
                409, "Seal the cohort before exporting its derived report"
            )
        report = dict(**results(study), seal_reason=study["seal_reason"])
        digest_value = digest(report)
        await telemetry.increment("export", owner)
        return dict(
            **report,
            exported_at=stamp(),
            export_sha256=digest_value,
            retention_until=study.get("retention_until", stamp()),
        )

    return router
