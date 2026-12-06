"""Blinded, tenant-local pilot comparisons. Source exports remain transient."""

from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import AwareDatetime, Field, StringConstraints, model_validator
from sqlalchemy import insert, select
from sqlalchemy.exc import IntegrityError

from packages.core.database import (
    Conflict,
    records,
    set_tenant_context,
    source_family_registrations,
    source_family_withdrawals,
)
from packages.products.vaultops.shadow import (
    Identifier,
    Refund,
    ShadowInput,
    Source,
    Ticket,
    shadow_input_sha256,
    source_export_sha256,
)
from packages.products.vaultops.study import results
from packages.plane3_flywheel.vaultops_receipts import (
    VaultOpsReceiptStore,
    receipt_digest,
)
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
NO_STORE_HEADERS = {
    "Cache-Control": {
        "description": "Prevents caching tenant-scoped study evidence and adjudications.",
        "schema": {"type": "string", "const": "no-store"},
    }
}
NO_STORE_200 = {200: {"headers": NO_STORE_HEADERS}}
NO_STORE_201 = {201: {"headers": NO_STORE_HEADERS}}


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


class OmittedCaseCount(Source):
    reason: Literal[
        "source_join_unmatched",
        "required_fields_missing",
        "source_import_failure",
        "other_predeclared",
    ]
    count: int = Field(strict=True, ge=1, le=1_000_000)


class SourceCoverageDetails(Source):
    source_query_sha256: Fingerprint
    evidence_manifest_sha256: Fingerprint
    source_window_start: AwareDatetime
    source_window_end: AwareDatetime
    source_cutoff: AwareDatetime
    eligible_cases: int = Field(strict=True, ge=1, le=128)
    selection_method: Literal["consecutive"]
    omitted_cases_by_reason: list[OmittedCaseCount] = Field(max_length=16)

    @model_validator(mode="after")
    def validate_source_window_and_reasons(self):
        if self.source_window_start >= self.source_window_end:
            raise ValueError("source_window_start must precede source_window_end")
        if self.source_cutoff < self.source_window_end:
            raise ValueError("source_cutoff must be at or after source_window_end")
        reasons = [item.reason for item in self.omitted_cases_by_reason]
        if len(reasons) != len(set(reasons)):
            raise ValueError("omission reasons must be unique")
        return self


class SourceCoverageSubmission(SourceCoverageDetails):
    expected_revision: int = Field(strict=True, ge=0)


class SourceCoverageAttestation(SourceCoverageDetails):
    enrolled_cases: int
    omitted_cases_after_eligibility: int
    attested_by: Identifier
    attested_at: JournalTimestamp
    submission_sha256: Fingerprint
    attestation_sha256: Fingerprint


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


class FinanceOutcomeSubmission(Source):
    evidence_hash: Fingerprint
    outcome: Literal["verified", "unresolved", "reversed", "not_verified"]
    authoritative_source_ref_sha256: Fingerprint
    authoritative_evidence_sha256: Fingerprint


class FinanceOutcomeEvidenceCase(Source):
    case_id: Fingerprint
    evidence_hash: Fingerprint
    merchant_id: str
    reference: str
    tickets: list[Ticket]
    refunds: list[Refund]


class FinanceOutcomeEvidence(Source):
    study_id: StudyId
    snapshot_sha256: Fingerprint
    cases: list[FinanceOutcomeEvidenceCase]


class FinanceOutcomeReceipt(Source):
    case_id: Fingerprint
    outcome: Literal["verified", "unresolved", "reversed", "not_verified"]
    record_id: str
    digest: Fingerprint
    version: Literal["vaultops-finance-outcome.v1"]
    source_family_id: str
    adjudicator: str
    adjudicated_at: JournalTimestamp
    authoritative_source_ref_sha256: Fingerprint
    authoritative_evidence_sha256: Fingerprint


class FinanceOutcomeCoverage(Source):
    enrolled_cases: int = Field(
        description=(
            "Count of cases enrolled in the sealed study; this does not establish "
            "the upstream source-eligible denominator."
        )
    )
    eligible_cases: int = Field(
        deprecated=True,
        description="Deprecated alias for enrolled_cases; not the upstream source-eligible denominator.",
    )
    adjudicated_cases: int
    missing_cases: int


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
    score_denominator: int = Field(
        description="Paired cases used to calculate incumbent and VaultOps routing scores."
    )
    unscored_cases: int = Field(
        description="Enrolled cases excluded from paired routing scores."
    )
    score_coverage: float | None = Field(
        ge=0,
        le=1,
        description="Paired score denominator divided by enrolled cases, or null for an empty cohort.",
    )
    paired_exceptions: int
    timed_exceptions: int
    untimed_exceptions: int = Field(
        description="Paired review exceptions missing incumbent or VaultOps handling time."
    )
    exception_time_coverage: float | None = Field(
        ge=0,
        le=1,
        description="Timed paired review exceptions divided by paired review exceptions, or null when none exist.",
    )
    incumbent: StudyRoutingScore | None
    vaultops: StudyRoutingScore | None
    time: StudyTimeComparison | None


class StudyAdjudicationReceipt(Source):
    record_id: str
    digest: Fingerprint
    version: Literal["vaultops-adjudication.v1"]
    source_family_id: str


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
    adjudication_receipt: StudyAdjudicationReceipt | None = None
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
    finance_outcomes: list[FinanceOutcomeReceipt] = Field(default_factory=list)
    finance_outcome_coverage: FinanceOutcomeCoverage | None = None
    source_coverage: SourceCoverageAttestation | None = None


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
    return shadow_input_sha256(snapshots)


def source_bindings(snapshots):
    return [
        {
            "source_ref": export.source,
            "source_sha256": source_export_sha256(export),
        }
        for export in (snapshots.tickets, snapshots.billing)
    ]


def missing_study_grants(purpose_consents, owner, bindings):
    """List missing exact-source evaluation/retention grants without source rows."""
    if not isinstance(bindings, list) or len(bindings) != 2 or any(
        not isinstance(binding, dict)
        or set(binding) != {"source_ref", "source_sha256"}
        or not isinstance(binding.get("source_ref"), str)
        or not binding["source_ref"]
        or not isinstance(binding.get("source_sha256"), str)
        or len(binding["source_sha256"]) != 64
        or any(char not in "0123456789abcdef" for char in binding["source_sha256"])
        for binding in bindings
    ):
        return [("evaluation", ""), ("retention", "")]
    missing = []
    for binding in bindings:
        for purpose in ("evaluation", "retention"):
            if not purpose_consents.has_active_grant(
                owner,
                purpose,
                binding["source_ref"],
                binding["source_sha256"],
            ):
                missing.append((purpose, binding["source_ref"]))
    return missing


async def purge_expired_studies(
    journal, owner, *, purpose_consents=None, receipt_store=None, now=None, apply=False
):
    """Find expired or consent-invalid studies and optionally delete them."""
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        raise ValueError("purge time must include a timezone")
    async with journal.engine.connect() as conn:
        await set_tenant_context(conn, owner)
        rows = (
            await conn.execute(
                select(records.c.id, records.c.revision, records.c.document).where(
                    records.c.tenant == owner,
                    records.c.id.startswith(PREFIX),
                )
            )
        ).all()

    candidates = {}
    expired_count = 0
    consent_invalid_count = 0
    consent_check_errors = 0
    invalid_deadline = 0
    for row in rows:
        if not isinstance(row.document, dict):
            invalid_deadline += 1
            continue

        reasons = []
        if purpose_consents is not None:
            bindings = row.document.get("source_bindings")
            if not isinstance(bindings, list) or len(bindings) != 2:
                consent_invalid_count += 1
                reasons.append("consent_invalid")
            else:
                try:
                    if missing_study_grants(purpose_consents, owner, bindings):
                        consent_invalid_count += 1
                        reasons.append("consent_invalid")
                except Exception:
                    consent_check_errors += 1

        deadline = row.document.get("retention_until")
        try:
            expires_at = datetime.fromisoformat(deadline)
            if expires_at.tzinfo is None or expires_at.utcoffset() is None:
                raise ValueError("retention deadline lacks timezone")
        except (TypeError, ValueError):
            invalid_deadline += 1
        else:
            if expires_at.astimezone(timezone.utc) <= current.astimezone(timezone.utc):
                expired_count += 1
                reasons.append("retention_expired")
        if reasons and row.id not in candidates:
            candidates[row.id] = (row.revision, set(reasons))
        elif reasons:
            candidates[row.id][1].update(reasons)

    deleted = 0
    changed = 0
    deleted_keys = []
    if apply:
        for key, (revision, reasons) in candidates.items():
            reason = (
                "consent_invalid"
                if "consent_invalid" in reasons
                else "retention_expired"
            )
            if receipt_store is not None and key.startswith(PREFIX):
                deleted_study = await receipt_store.purge_study_and_delete(
                    owner, key[len(PREFIX) :], revision, reason=reason
                )
            else:
                deleted_study = await journal.delete(owner, key, revision)
            if deleted_study:
                deleted += 1
                deleted_keys.append(key)
            else:
                changed += 1
    receipt_grant_cleanup = (
        await receipt_store.purge_inactive_grant_receipts(owner, apply=apply)
        if receipt_store is not None
        else {
            "purged": 0,
            "candidates": 0,
            "review_required": 0,
            "candidate_ids_sha256": digest([]),
            "review_candidate_ids_sha256": digest([]),
        }
    )
    return {
        "tenant_id": owner,
        "scanned": len(rows),
        "expired_candidates": expired_count,
        "consent_invalid_candidates": consent_invalid_count,
        "candidate_count": len(candidates),
        "candidate_study_ids_sha256": digest(sorted(candidates)),
        "deleted": deleted,
        "deleted_study_ids_sha256": digest(sorted(deleted_keys)),
        "changed_during_purge": changed,
        "invalid_or_missing_deadline": invalid_deadline,
        "consent_check_errors": consent_check_errors,
        "consent_bound_receipts_candidates": receipt_grant_cleanup["candidates"],
        "consent_bound_receipts_purged": receipt_grant_cleanup["purged"],
        "consent_bound_receipts_candidate_ids_sha256": receipt_grant_cleanup[
            "candidate_ids_sha256"
        ],
        "consent_bound_receipts_review_required": receipt_grant_cleanup[
            "review_required"
        ],
        "consent_bound_receipts_review_candidate_ids_sha256": receipt_grant_cleanup[
            "review_candidate_ids_sha256"
        ],
        "mode": "apply" if apply else "dry_run",
    }


def receipt_grant_bindings(purpose_consents, owner, bindings):
    """Return exact active grant IDs for every source and required purpose."""
    if purpose_consents is None or missing_study_grants(purpose_consents, owner, bindings):
        return None
    result = []
    for purpose in ("evaluation", "retention"):
        for binding in sorted(bindings, key=lambda item: item["source_ref"]):
            active_ids = sorted(
                grant["grant_id"]
                for grant in purpose_consents.list(owner, purpose, binding["source_ref"])
                if grant["source_sha256"] == binding["source_sha256"]
                and grant["status"] == "active"
            )
            if not active_ids:
                return None
            result.append(
                {
                    "purpose": purpose,
                    "source_ref": binding["source_ref"],
                    "source_sha256": binding["source_sha256"],
                    "grant_ids": active_ids,
                }
            )
    return result


async def issue_adjudication_receipts(
    receipt_store, purpose_consents, reviewers, owner, study, study_revision
):
    """Mint only from a sealed study, a distinct configured reviewer, and exact grants."""
    if receipt_store is None or study.get("status") != "sealed":
        return {}
    bindings = study.get("source_bindings")
    grants = receipt_grant_bindings(purpose_consents, owner, bindings)
    if grants is None:
        return {}
    reviewer_names = set(reviewers.get(owner, []))
    receipts = {}
    for case_id, case in study.get("cases", {}).items():
        history = case.get("history") or []
        if not history:
            continue
        judgment = history[-1]
        reviewer = judgment.get("actor")
        if (
            not isinstance(reviewer, str)
            or reviewer not in reviewer_names
            or reviewer in {study.get("enrolled_by"), study.get("sealed_by")}
        ):
            continue
        judgment_payload = {
            "actor": reviewer,
            "routing": judgment.get("routing"),
            "revision": judgment.get("revision"),
            "at": judgment.get("at"),
            "reason_sha256": receipt_digest({"reason": judgment.get("reason", "")}),
        }
        payload = {
            "receipt_version": "vaultops-adjudication.v1",
            "tenant_id": owner,
            "study_id": study["study_id"],
            "study_revision": study_revision,
            "snapshot_sha256": study["snapshot_sha256"],
            "source_family_id": study["protocol"]["cohort_ref"],
            "case_id": case_id,
            "evidence_hash": case["evidence_hash"],
            "adjudication_sha256": receipt_digest(judgment_payload),
            "judgment": judgment_payload["routing"],
            "reviewer": reviewer,
            "enrolled_by": study["enrolled_by"],
            "sealed_by": study["sealed_by"],
            "sealed_at": study["sealed_at"],
            "retention_until": study["retention_until"],
            "grant_bindings": grants,
        }
        try:
            receipts[case_id] = await receipt_store.issue(
                owner, study["study_id"], case_id, payload
            )
        except PermissionError as exc:
            raise HTTPException(
                410, "Study source family or exact-purpose grant is unavailable"
            ) from exc
    return receipts


def summary(study, revision):
    return dict(
        study_id=study["study_id"],
        revision=revision,
        status=study["status"],
        enrolled=len(study["cases"]),
        reviewed=sum(bool(c["history"]) for c in study["cases"].values()),
    )


def source_coverage_submission_digest(submission: SourceCoverageSubmission) -> str:
    details = SourceCoverageDetails.model_validate(
        submission.model_dump(mode="json", exclude={"expected_revision"})
    )
    return digest(details.model_dump(mode="json"))


def create_source_coverage_attestation(
    submission: SourceCoverageSubmission, enrolled_cases: int, actor: str
) -> dict:
    omitted_cases = sum(item.count for item in submission.omitted_cases_by_reason)
    if submission.eligible_cases < enrolled_cases:
        raise HTTPException(422, "Eligible case count cannot be lower than enrolled cases")
    if omitted_cases != submission.eligible_cases - enrolled_cases:
        raise HTTPException(
            422,
            "Omission reason counts must reconcile eligible and enrolled cases",
        )
    values = submission.model_dump(mode="json", exclude={"expected_revision"})
    values.update(
        enrolled_cases=enrolled_cases,
        omitted_cases_after_eligibility=omitted_cases,
        attested_by=actor,
        attested_at=stamp(),
        submission_sha256=source_coverage_submission_digest(submission),
    )
    normalized = SourceCoverageAttestation.model_validate(values).model_dump(mode="json")
    normalized["attestation_sha256"] = digest(normalized)
    return SourceCoverageAttestation.model_validate(normalized).model_dump(mode="json")


def validate_source_coverage_attestation(value, enrolled_cases: int) -> dict | None:
    if value is None:
        return None
    try:
        record = SourceCoverageAttestation.model_validate(value)
    except Exception:
        return None
    if (
        record.enrolled_cases != enrolled_cases
        or record.omitted_cases_after_eligibility != record.eligible_cases - enrolled_cases
        or sum(item.count for item in record.omitted_cases_by_reason)
        != record.omitted_cases_after_eligibility
    ):
        return None
    submitted_details = record.model_dump(
        mode="json",
        exclude={
            "enrolled_cases",
            "omitted_cases_after_eligibility",
            "attested_by",
            "attested_at",
            "submission_sha256",
            "attestation_sha256",
        },
    )
    if digest(submitted_details) != record.submission_sha256:
        return None
    payload = record.model_dump(mode="json", exclude={"attestation_sha256"})
    if digest(payload) != record.attestation_sha256:
        return None
    return record.model_dump(mode="json")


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
        source_bindings=source_bindings(body.snapshots),
        protocol=body.protocol.model_dump(exclude={"observations"}),
        cases=cases,
    )


def study_routes(
    journal,
    identify,
    tenant,
    reviewer_grants,
    telemetry,
    runtime,
    purpose_consents=None,
    receipt_store: VaultOpsReceiptStore | None = None,
    finance_adjudicators=None,
    source_coverage_owners=None,
):
    router = APIRouter(
        prefix="/v1/vaultops/studies",
        tags=["VaultOps blinded studies"],
        responses={
            401: {
                "model": PilotError,
                "description": "Tenant credential required",
                "headers": NO_STORE_HEADERS,
            },
            403: {
                "model": PilotError,
                "description": "Study role, tenant, or configured source authorization required",
                "headers": NO_STORE_HEADERS,
            },
            404: {
                "model": PilotError,
                "description": "Study unavailable",
                "headers": NO_STORE_HEADERS,
            },
            409: {
                "model": PilotError,
                "description": "Cohort, evidence or revision conflict",
                "headers": NO_STORE_HEADERS,
            },
            410: {
                "model": PilotError,
                "description": "Study retention or source consent is unavailable",
                "headers": NO_STORE_HEADERS,
            },
            503: {
                "model": PilotError,
                "description": "Hosted study data handling is disabled until purpose-specific consent is enforced",
                "headers": NO_STORE_HEADERS,
            },
            422: {
                "description": "Validation Error",
                "headers": NO_STORE_HEADERS,
                "content": {
                    "application/json": {
                        "schema": {"$ref": "#/components/schemas/HTTPValidationError"}
                    }
                },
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

    def finance_adjudicator(
        request: Request,
        response: Response,
        owner=Depends(identify),
    ):
        response.headers["Cache-Control"] = "no-store"
        actor = getattr(request.state, "operator", None)
        if (
            not actor
            or actor not in (finance_adjudicators or {}).get(owner, [])
            or actor in reviewer_grants.get(owner, [])
        ):
            raise HTTPException(
                403,
                "A separately configured finance adjudicator credential is required",
            )
        return owner, actor

    def source_coverage_owner(
        request: Request,
        response: Response,
        owner=Depends(identify),
    ):
        response.headers["Cache-Control"] = "no-store"
        actor = getattr(request.state, "operator", None)
        if actor not in (source_coverage_owners or {}).get(owner, []):
            raise HTTPException(403, "Configured source coverage owner credential required")
        return owner, actor

    consent_enforced = runtime.environment in {"staging", "production"}

    def require_study_grants(owner, bindings):
        if not consent_enforced:
            return
        if purpose_consents is None or missing_study_grants(
            purpose_consents, owner, bindings
        ):
            raise HTTPException(
                403,
                "Active evaluation and retention grants are required for each source export",
            )

    async def load(owner, study_id):
        key = PREFIX + study_id
        row = await journal.load(owner, key)
        if row is None:
            raise HTTPException(404, "Study unavailable")
        family_id = row[1].get("protocol", {}).get("cohort_ref")
        async with journal.engine.connect() as connection:
            await set_tenant_context(connection, owner)
            family_withdrawal = await connection.scalar(
                select(source_family_withdrawals.c.withdrawal_sha256).where(
                    source_family_withdrawals.c.tenant_id == owner,
                    source_family_withdrawals.c.source_family_id == family_id,
                )
            )
        if family_withdrawal is not None:
            if receipt_store is not None:
                await receipt_store.purge_study_and_delete(
                    owner, study_id, row[0], reason="source_family_withdrawn"
                )
            else:
                await journal.delete(owner, key, row[0])
            raise HTTPException(410, "Study source family has been withdrawn")
        if consent_enforced:
            document = row[1]
            bindings = (
                document.get("source_bindings", [])
                if isinstance(document, dict)
                else []
            )
            if not bindings or purpose_consents is None or missing_study_grants(
                purpose_consents, owner, bindings
            ):
                if receipt_store is not None:
                    await receipt_store.purge_study_and_delete(
                        owner, study_id, row[0], reason="consent_invalid"
                    )
                else:
                    await journal.delete(owner, key, row[0])
                raise HTTPException(410, "Study consent is unavailable")
        if row[1].get("retention_until") and row[1]["retention_until"] < stamp():
            # Expired blinded-study evidence is purged from the tenant journal.
            # Revision matching prevents deleting a concurrently changed row.
            if receipt_store is not None:
                await receipt_store.purge_study_and_delete(
                    owner, study_id, row[0], reason="retention_expired"
                )
            else:
                await journal.delete(owner, key, row[0])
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

    async def independent_finance_study(owner, actor, study_id):
        revision, study = await load(owner, study_id)
        if study.get("status") != "sealed":
            raise HTTPException(409, "Finance outcomes require a sealed study")
        if actor in {study.get("enrolled_by"), study.get("sealed_by")} or any(
            entry.get("actor") == actor
            for case in study.get("cases", {}).values()
            for entry in case.get("history", [])
        ):
            raise HTTPException(
                403,
                "Finance adjudicator must be independent of enrollment, sealing, and routing review",
            )
        return revision, study

    @router.get("", response_model=StudyPage, responses=NO_STORE_200)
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
        next_after = page[-1]["study_id"] if len(rows) > 50 and page else None
        if consent_enforced:
            visible = []
            for item in page:
                try:
                    await load(owner, item["study_id"])
                except HTTPException as exc:
                    if exc.status_code in {404, 410}:
                        continue
                    raise
                visible.append(item)
            page = visible
        return dict(
            studies=page, next_after=next_after
        )

    @router.post("", status_code=201, response_model=StudyHeader, responses=NO_STORE_201)
    async def enroll(body: Enrollment, auth=Depends(coordinator)):
        owner, actor = auth
        require_study_grants(owner, source_bindings(body.snapshots))
        fingerprint = snapshot_digest(body.snapshots)
        identity = digest([actor, fingerprint, body.protocol.model_dump()])
        study = new_study(owner, actor, body, fingerprint, identity)
        study["retention_until"] = (
            datetime.now(timezone.utc) + timedelta(days=runtime.study_retention_days)
        ).isoformat()
        try:
            async with journal.engine.begin() as connection:
                await set_tenant_context(connection, owner)
                registration = await connection.scalar(
                    select(source_family_registrations.c.registration_sha256)
                    .where(
                        source_family_registrations.c.tenant_id == owner,
                        source_family_registrations.c.source_family_id
                        == body.protocol.cohort_ref,
                    ).with_for_update()
                )
                if consent_enforced and registration is None:
                    raise HTTPException(
                        403,
                        "An active registered source family is required before hosted study enrollment",
                    )
                withdrawal = await connection.scalar(
                    select(source_family_withdrawals.c.withdrawal_sha256).where(
                        source_family_withdrawals.c.tenant_id == owner,
                        source_family_withdrawals.c.source_family_id
                        == body.protocol.cohort_ref,
                    )
                )
                if withdrawal is not None:
                    raise HTTPException(410, "Study source family has been withdrawn")
                await connection.execute(insert(records).values(
                    tenant=owner,
                    id=PREFIX + body.study_id,
                    revision=0,
                    document=study,
                ))
        except IntegrityError:
            revision, study = await load(owner, body.study_id)
            if study["intent"] != identity:
                raise HTTPException(409, "Study ID is bound to a different enrollment")
            return summary(study, revision)
        await telemetry.increment("enrollment", owner, body.study_id)
        return summary(study, 0)

    @router.post(
        "/{study_id}/source-coverage",
        response_model=SourceCoverageAttestation,
        responses=NO_STORE_200,
    )
    async def attest_source_coverage(
        study_id: StudyId,
        body: SourceCoverageSubmission,
        auth=Depends(source_coverage_owner),
    ):
        owner, actor = auth
        revision, study = await load(owner, study_id)
        if study.get("status") != "open":
            raise HTTPException(409, "Source coverage must be attested before sealing")
        if actor == study.get("enrolled_by"):
            raise HTTPException(403, "Source coverage owner must be distinct from the coordinator")
        current_value = study.get("source_coverage")
        if current_value is not None:
            current = validate_source_coverage_attestation(
                current_value, len(study.get("cases", {}))
            )
            if current is None:
                raise HTTPException(409, "Stored source coverage attestation requires owner review")
            if (
                current["attested_by"] == actor
                and current["submission_sha256"]
                == source_coverage_submission_digest(body)
            ):
                return current
        if revision != body.expected_revision:
            raise HTTPException(409, "Refresh the study revision before recording source coverage")
        attestation = create_source_coverage_attestation(
            body, len(study.get("cases", {})), actor
        )
        study["source_coverage"] = attestation
        study.setdefault("source_coverage_history", []).append(
            {
                "submission_sha256": attestation["submission_sha256"],
                "attestation_sha256": attestation["attestation_sha256"],
                "attested_by": actor,
                "attested_at": attestation["attested_at"],
            }
        )
        try:
            await journal.save(owner, PREFIX + study_id, revision, study)
        except Conflict as exc:
            raise HTTPException(409, "Study changed while source coverage was being recorded") from exc
        return attestation

    @router.get("/{study_id}", response_model=StudyHeader, responses=NO_STORE_200)
    async def status(study_id: StudyId, auth=Depends(named)):
        revision, study = await load(auth[0], study_id)
        return summary(study, revision)

    @router.get("/{study_id}/telemetry", response_model=StudyTelemetry, responses=NO_STORE_200)
    async def study_telemetry(study_id: StudyId, auth=Depends(coordinator)):
        await load(auth[0], study_id)
        return await telemetry.snapshot(auth[0], study_id)

    @router.post("/{study_id}/evidence", response_model=StudyEvidence, responses=NO_STORE_200)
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
        await telemetry.increment("evidence", owner, study_id)
        return dict(
            **summary(study, revision),
            tickets_as_of=body.tickets.exported_at,
            billing_as_of=body.billing.exported_at,
            cases=rows,
        )

    @router.post(
        "/{study_id}/finance-evidence",
        response_model=FinanceOutcomeEvidence,
        responses=NO_STORE_200,
    )
    async def finance_evidence(
        study_id: StudyId,
        body: ShadowInput,
        auth=Depends(finance_adjudicator),
    ):
        owner, actor = auth
        _, study = await independent_finance_study(owner, actor, study_id)
        if body.tickets.tenant_id != owner or body.billing.tenant_id != owner:
            raise HTTPException(403, "Both source exports must belong to the adjudicator tenant")
        if snapshot_digest(body) != study["snapshot_sha256"]:
            raise HTTPException(409, "Finance adjudicator must inspect the enrolled snapshot")
        tickets = {(ticket.merchant_id, ticket.ticket_id): ticket for ticket in body.tickets.records}
        refunds = {(refund.merchant_id, refund.refund_id): refund for refund in body.billing.records}
        cases = []
        for case_id, case in sorted(study["cases"].items()):
            merchant = case["merchant_id"]
            cases.append(
                {
                    "case_id": case_id,
                    "evidence_hash": case["evidence_hash"],
                    "merchant_id": merchant,
                    "reference": case["reference"],
                    "tickets": [tickets[(merchant, ticket_id)] for ticket_id in case["ticket_ids"]],
                    "refunds": [refunds[(merchant, refund_id)] for refund_id in case["refund_ids"]],
                }
            )
        return {
            "study_id": study_id,
            "snapshot_sha256": study["snapshot_sha256"],
            "cases": cases,
        }

    @router.post(
        "/{study_id}/finance-outcomes/{case_id}",
        response_model=FinanceOutcomeReceipt,
        status_code=201,
        responses=NO_STORE_201,
    )
    async def record_finance_outcome(
        study_id: StudyId,
        case_id: Fingerprint,
        body: FinanceOutcomeSubmission,
        auth=Depends(finance_adjudicator),
    ):
        owner, actor = auth
        _, study = await independent_finance_study(owner, actor, study_id)
        case = study["cases"].get(case_id)
        if case is None or case.get("evidence_hash") != body.evidence_hash:
            raise HTTPException(409, "Outcome does not match an enrolled case")
        if receipt_store is None:
            raise HTTPException(503, "Finance outcome receipt storage is unavailable")
        bindings = study.get("source_bindings")
        grants = receipt_grant_bindings(purpose_consents, owner, bindings)
        if grants is None:
            raise HTTPException(403, "Active exact evaluation and retention grants are required")
        payload = {
            "receipt_version": "vaultops-finance-outcome.v1",
            "tenant_id": owner,
            "study_id": study_id,
            "study_revision": study.get("sealed_revision"),
            "snapshot_sha256": study["snapshot_sha256"],
            "source_family_id": study["protocol"]["cohort_ref"],
            "case_id": case_id,
            "case_evidence_sha256": case["evidence_hash"],
            "outcome": body.outcome,
            "adjudicator": actor,
            "adjudicated_at": stamp(),
            "authoritative_source_ref_sha256": body.authoritative_source_ref_sha256,
            "authoritative_evidence_sha256": body.authoritative_evidence_sha256,
            "retention_until": study["retention_until"],
            "grant_bindings": grants,
        }
        try:
            issued = await receipt_store.issue_finance_outcome(
                owner, study_id, case_id, payload
            )
        except PermissionError as exc:
            raise HTTPException(
                410,
                "Study source family or exact-purpose grant is no longer active",
            ) from exc
        except Conflict as exc:
            raise HTTPException(409, str(exc)) from exc
        return {"case_id": case_id, **issued}

    @router.post("/{study_id}/judgments", response_model=StudyEntry, responses=NO_STORE_200)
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
                await telemetry.increment("judgment", owner, study_id)
                return entry
            except Conflict:
                continue
        raise HTTPException(409, "Concurrent study updates. Retry the judgment.")

    @router.post("/{study_id}/seal", response_model=StudyHeader, responses=NO_STORE_200)
    async def seal(study_id: StudyId, body: Seal, auth=Depends(coordinator)):
        owner, actor = auth
        revision, study = await load(owner, study_id)
        seal_intent = digest([actor, body.model_dump()])
        if study.get("seal_intent") == seal_intent:
            await issue_adjudication_receipts(
                receipt_store, purpose_consents, reviewer_grants, owner, study, revision
            )
            return summary(study, revision)
        if study["status"] != "open" or revision != body.expected_revision:
            raise HTTPException(409, "Refresh the cohort counts before sealing")
        source_coverage = validate_source_coverage_attestation(
            study.get("source_coverage"), len(study.get("cases", {}))
        )
        if study.get("source_coverage") is not None and source_coverage is None:
            raise HTTPException(409, "Stored source coverage attestation requires owner review")
        if consent_enforced and source_coverage is None:
            raise HTTPException(409, "Partner source coverage must be attested before sealing")
        if source_coverage and actor == source_coverage["attested_by"]:
            raise HTTPException(403, "Coordinator sealing must be distinct from the source coverage owner")
        study.update(
            status="sealed",
            sealed_by=actor,
            sealed_at=stamp(),
            sealed_revision=revision + 1,
            seal_intent=seal_intent,
            seal_reason=body.reason,
        )
        await journal.save(owner, PREFIX + study_id, revision, study)
        await issue_adjudication_receipts(
            receipt_store,
            purpose_consents,
            reviewer_grants,
            owner,
            study,
            revision + 1,
        )
        await telemetry.increment("seal", owner, study_id)
        return summary(study, revision + 1)

    @router.get("/{study_id}/results", response_model=StudyResults, responses=NO_STORE_200)
    async def report(study_id: StudyId, auth=Depends(coordinator)):
        owner, _ = auth
        _, study = await load(owner, study_id)
        if study["status"] != "sealed":
            raise HTTPException(
                409,
                "Seal the cohort before comparing either workflow with the judgments",
            )
        source_coverage = validate_source_coverage_attestation(
            study.get("source_coverage"), len(study.get("cases", {}))
        )
        if study.get("source_coverage") is not None and source_coverage is None:
            raise HTTPException(409, "Stored source coverage attestation requires owner review")
        receipts = await receipt_store.list_for_study(owner, study_id) if receipt_store else {}
        outcomes = (
            await receipt_store.list_finance_outcomes_for_study(owner, study_id)
            if receipt_store
            else {}
        )
        outcome_rows = [
            {"case_id": case_id, **outcome}
            for case_id, outcome in sorted(outcomes.items())
        ]
        return dict(
            **results(study, receipts),
            seal_reason=study["seal_reason"],
            finance_outcomes=outcome_rows,
            finance_outcome_coverage={
                "enrolled_cases": len(study["cases"]),
                "eligible_cases": len(study["cases"]),
                "adjudicated_cases": len(outcomes),
                "missing_cases": max(0, len(study["cases"]) - len(outcomes)),
            },
            source_coverage=source_coverage,
        )

    @router.get("/{study_id}/export", response_model=StudyExport, responses=NO_STORE_200)
    async def export(study_id: StudyId, auth=Depends(coordinator)):
        owner, _ = auth
        _, study = await load(owner, study_id)
        if study["status"] != "sealed":
            raise HTTPException(
                409, "Seal the cohort before exporting its derived report"
            )
        source_coverage = validate_source_coverage_attestation(
            study.get("source_coverage"), len(study.get("cases", {}))
        )
        if study.get("source_coverage") is not None and source_coverage is None:
            raise HTTPException(409, "Stored source coverage attestation requires owner review")
        receipts = await receipt_store.list_for_study(owner, study_id) if receipt_store else {}
        outcomes = (
            await receipt_store.list_finance_outcomes_for_study(owner, study_id)
            if receipt_store
            else {}
        )
        report = dict(
            **results(study, receipts),
            seal_reason=study["seal_reason"],
            finance_outcomes=[
                {"case_id": case_id, **outcome}
                for case_id, outcome in sorted(outcomes.items())
            ],
            finance_outcome_coverage={
                "enrolled_cases": len(study["cases"]),
                "eligible_cases": len(study["cases"]),
                "adjudicated_cases": len(outcomes),
                "missing_cases": max(0, len(study["cases"]) - len(outcomes)),
            },
            source_coverage=source_coverage,
        )
        canonical_report = StudyResults.model_validate(report).model_dump(mode="json")
        digest_value = digest(canonical_report)
        await telemetry.increment("export", owner, study_id)
        return dict(
            **canonical_report,
            exported_at=stamp(),
            export_sha256=digest_value,
            retention_until=study.get("retention_until", stamp()),
        )

    return router
