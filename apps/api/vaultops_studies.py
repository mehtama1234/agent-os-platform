"""Blinded, tenant-local pilot comparisons. Source exports remain transient."""

from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import AwareDatetime, Field, StringConstraints, model_validator
from sqlalchemy import and_, insert, or_, select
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
from packages.products.vaultops.study import (
    DETERMINISTIC_BASELINE_REF,
    DETERMINISTIC_BASELINE_SHA256,
    deterministic_baseline,
    results,
)
from packages.plane3_flywheel.vaultops_receipts import (
    VaultOpsReceiptStore,
    receipt_digest,
)
from packages.plane3_flywheel.source_family_registry import async_source_family_source_authorized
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
    deterministic_baseline: Routing | None = None
    baseline_reference: Identifier | None = None
    incumbent_time: HandlingTime | None = None
    vaultops_time: HandlingTime | None = None

    @model_validator(mode="after")
    def check_reference(self):
        if bool(self.charge_id) == bool(self.ticket_id):
            raise ValueError(
                "Use a charge ID, or the ticket ID for a ticket without a charge"
            )
        if bool(self.deterministic_baseline) != bool(self.baseline_reference):
            raise ValueError(
                "A deterministic baseline decision and its evidence reference must be supplied together"
            )
        return self


class Protocol(Source):
    workflow: Identifier
    eligibility: Note
    cohort_ref: Identifier
    deterministic_baseline_ref: Identifier | None = Field(
        default=None,
        description=(
            "Frozen deterministic baseline rule identifier. New study enrollment "
            "executes vaultops-baseline/review-all.v1."
        ),
    )
    deterministic_baseline_sha256: Fingerprint | None = Field(
        default=None,
        description="SHA-256 digest of the frozen baseline rule specification.",
    )
    observations: list[Observation] = Field(min_length=1, max_length=128)

    @model_validator(mode="after")
    def validate_deterministic_baseline(self):
        if bool(self.deterministic_baseline_ref) != bool(self.deterministic_baseline_sha256):
            raise ValueError(
                "A frozen deterministic baseline reference and digest must be supplied together"
            )
        if any(row.deterministic_baseline is not None for row in self.observations) and not self.deterministic_baseline_sha256:
            raise ValueError(
                "Baseline decisions require a pre-registered rule reference and digest"
            )
        return self


class OmittedCaseIdentities(Source):
    reason: Literal[
        "source_join_unmatched",
        "required_fields_missing",
        "source_import_failure",
        "other_predeclared",
    ]
    case_ids: list[Fingerprint] = Field(min_length=1, max_length=128)


class SourceCoverageDetails(Source):
    source_query_sha256: Fingerprint
    evidence_manifest_sha256: Fingerprint
    source_window_start: AwareDatetime
    source_window_end: AwareDatetime
    source_cutoff: AwareDatetime
    eligible_cases: int = Field(strict=True, ge=1, le=128)
    eligible_case_ids: list[Fingerprint] = Field(min_length=1, max_length=128)
    selection_method: Literal["consecutive"]
    omitted_cases_by_reason: list[OmittedCaseIdentities] = Field(max_length=16)

    @model_validator(mode="after")
    def validate_source_window_and_reasons(self):
        if self.source_window_start >= self.source_window_end:
            raise ValueError("source_window_start must precede source_window_end")
        if self.source_cutoff < self.source_window_end:
            raise ValueError("source_cutoff must be at or after source_window_end")
        if self.eligible_cases != len(self.eligible_case_ids):
            raise ValueError("eligible_cases must match the eligible case identity list")
        if len(self.eligible_case_ids) != len(set(self.eligible_case_ids)):
            raise ValueError("eligible case identities must be unique")
        reasons = [item.reason for item in self.omitted_cases_by_reason]
        omitted_ids = [
            case_id
            for item in self.omitted_cases_by_reason
            for case_id in item.case_ids
        ]
        if len(reasons) != len(set(reasons)):
            raise ValueError("omission reasons must be unique")
        if len(omitted_ids) != len(set(omitted_ids)):
            raise ValueError("omitted case identities must be unique")
        if not set(omitted_ids).issubset(self.eligible_case_ids):
            raise ValueError("omitted case identities must belong to the eligible population")
        return self


class SourceCoverageSubmission(SourceCoverageDetails):
    expected_revision: int = Field(strict=True, ge=0)


class SourceCoverageAttestation(SourceCoverageDetails):
    snapshot_sha256: Fingerprint
    enrolled_cases: int
    enrolled_case_ids: list[Fingerprint] = Field(min_length=1, max_length=128)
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
    adjudicator: Identifier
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


class StudyEvidenceAssurance(Source):
    source_authority: Literal["owner_attested_unverified"]
    sampling_completeness: Literal["owner_attested_unverified"]
    finance_outcomes: Literal["adjudicator_attested_unverified"]
    cost_and_reviewer_time: Literal["operator_attested_unverified"]
    independent_external_review: Literal["not_run"]
    external_m5_acceptance: Literal["not_established"]


EVIDENCE_ASSURANCE = {
    "source_authority": "owner_attested_unverified",
    "sampling_completeness": "owner_attested_unverified",
    "finance_outcomes": "adjudicator_attested_unverified",
    "cost_and_reviewer_time": "operator_attested_unverified",
    "independent_external_review": "not_run",
    "external_m5_acceptance": "not_established",
}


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
    actor: Identifier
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
    value: float = Field(
        ge=0,
        le=1,
        description="Observed routing precision or recall on its stated denominator.",
    )
    lower: float = Field(
        ge=0,
        le=1,
        description="Lower endpoint of the two-sided 95% Wilson score interval.",
    )
    upper: float = Field(
        ge=0,
        le=1,
        description="Upper endpoint of the two-sided 95% Wilson score interval.",
    )
    n: int = Field(
        strict=True,
        ge=1,
        description="Precision or recall denominator for this interval.",
    )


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


class StudyThreeTrackComparison(Source):
    denominator: int = Field(
        description=(
            "Enrolled cases with a determinate final routing judgment and all three track decisions."
        )
    )
    coverage: float | None = Field(
        ge=0,
        le=1,
        description="Three-track denominator divided by enrolled cases, or null for an empty cohort.",
    )
    partner_workflow: StudyRoutingScore | None
    deterministic_baseline: StudyRoutingScore | None
    vaultops: StudyRoutingScore | None


class StudyStats(Source):
    enrolled: int
    pending: int
    uncertain: int
    missing_incumbent: int
    missing_baseline: int = Field(
        description="Enrolled cases without a deterministic baseline decision."
    )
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
    three_track: StudyThreeTrackComparison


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
    deterministic_baseline: Routing | None = None
    baseline_reference: str | None = None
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
    deterministic_baseline_ref: Identifier | None = Field(
        default=None,
        description="Frozen deterministic baseline rule identifier persisted in the study protocol.",
    )
    deterministic_baseline_sha256: Fingerprint | None = Field(
        default=None,
        description="SHA-256 digest of the frozen baseline rule specification.",
    )


class StudyResults(Source):
    study_id: StudyId
    protocol: StudyPlan
    enrolled_by: Identifier
    enrolled_at: JournalTimestamp
    sealed_by: Identifier
    sealed_at: JournalTimestamp
    seal_reason: str
    snapshot_sha256: Fingerprint
    overall: StudyStats
    merchants: dict[str, StudyStats]
    cases: list[StudyResultCase]
    finance_outcomes: list[FinanceOutcomeReceipt] = Field(default_factory=list)
    finance_outcome_coverage: FinanceOutcomeCoverage | None = None
    source_coverage: SourceCoverageAttestation | None = None
    source_coverage_attesters: list[Identifier] = Field(default_factory=list)
    evidence_assurance: StudyEvidenceAssurance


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


def _retention_grant_through_deadline(
    purpose_consents, owner, binding, retention_until, *, now=None
):
    """Choose one active exact-source retention grant covering a deadline."""
    try:
        deadline = (
            datetime.fromisoformat(retention_until)
            if isinstance(retention_until, str)
            else retention_until
        )
    except (TypeError, ValueError):
        return None
    if (
        not isinstance(deadline, datetime)
        or deadline.tzinfo is None
        or deadline.utcoffset() is None
    ):
        return None
    deadline = deadline.astimezone(timezone.utc)
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        return None
    current = current.astimezone(timezone.utc)
    eligible = []
    for grant in purpose_consents.list(owner, "retention", binding["source_ref"]):
        if (
            grant["source_sha256"] != binding["source_sha256"]
            or grant["status"] != "active"
        ):
            continue
        try:
            expiry = datetime.fromisoformat(grant["expires_at"])
        except (KeyError, TypeError, ValueError):
            continue
        if expiry.tzinfo is None or expiry.utcoffset() is None:
            continue
        expiry = expiry.astimezone(timezone.utc)
        if expiry > current and expiry >= deadline:
            eligible.append((expiry, grant))
    return max(eligible, key=lambda item: item[0])[1] if eligible else None


def _valid_study_source_bindings(bindings):
    return (
        isinstance(bindings, list)
        and len(bindings) == 2
        and all(
            isinstance(binding, dict)
            and set(binding) == {"source_ref", "source_sha256"}
            and isinstance(binding.get("source_ref"), str)
            and bool(binding["source_ref"])
            and isinstance(binding.get("source_sha256"), str)
            and len(binding["source_sha256"]) == 64
            and all(char in "0123456789abcdef" for char in binding["source_sha256"])
            for binding in bindings
        )
        and len({binding["source_ref"] for binding in bindings}) == 2
    )


_RETENTION_DEADLINE_UNSET = object()


def missing_study_grants(
    purpose_consents,
    owner,
    bindings,
    *,
    retention_until=_RETENTION_DEADLINE_UNSET,
):
    """List missing exact-source evaluation and deadline-covering retention grants."""
    if not _valid_study_source_bindings(bindings):
        return [("evaluation", ""), ("retention", "")]
    missing = []
    for binding in bindings:
        if not purpose_consents.has_active_grant(
            owner,
            "evaluation",
            binding["source_ref"],
            binding["source_sha256"],
        ):
            missing.append(("evaluation", binding["source_ref"]))
        retention_grant = (
            _retention_grant_through_deadline(
                purpose_consents,
                owner,
                binding,
                retention_until,
            )
            if retention_until is not _RETENTION_DEADLINE_UNSET
            else purpose_consents.active_grant(
                owner,
                "retention",
                binding["source_ref"],
                binding["source_sha256"],
            )
        )
        if retention_grant is None:
            missing.append(("retention", binding["source_ref"]))
    return missing


async def _study_access_status_in_transaction(
    connection, owner, study_id, expected_revision, expected_document
):
    """Linearize hosted study access against source-family and grant withdrawal."""
    from .purpose_consent import (
        purpose_consent_grants,
        purpose_consent_withdrawals,
        purpose_grant_intent_matches,
    )

    protocol = (
        expected_document.get("protocol")
        if isinstance(expected_document, dict)
        else None
    )
    family_id = protocol.get("cohort_ref") if isinstance(protocol, dict) else None
    bindings = (
        expected_document.get("source_bindings")
        if isinstance(expected_document, dict)
        else None
    )
    if (
        not isinstance(family_id, str)
        or not family_id
        or not _valid_study_source_bindings(bindings)
    ):
        return "consent_invalid"

    registration_query = select(
        source_family_registrations.c.registration_sha256
    ).where(
        source_family_registrations.c.tenant_id == owner,
        source_family_registrations.c.source_family_id == family_id,
    )
    if connection.dialect.name == "postgresql":
        registration_query = registration_query.with_for_update()
    registration = (await connection.execute(registration_query)).scalar_one_or_none()
    if registration is None:
        return "consent_invalid"
    withdrawal = await connection.scalar(
        select(source_family_withdrawals.c.withdrawal_sha256).where(
            source_family_withdrawals.c.tenant_id == owner,
            source_family_withdrawals.c.source_family_id == family_id,
        )
    )
    if withdrawal is not None:
        return "source_family_withdrawn"

    for binding in sorted(bindings, key=lambda item: item["source_ref"]):
        if not await async_source_family_source_authorized(
            connection,
            owner,
            family_id,
            binding["source_ref"],
            binding["source_sha256"],
        ):
            return "consent_invalid"

    try:
        retention_deadline = datetime.fromisoformat(
            expected_document["retention_until"]
        )
    except (KeyError, TypeError, ValueError):
        return "retention_review"
    if retention_deadline.tzinfo is None or retention_deadline.utcoffset() is None:
        return "retention_review"
    retention_deadline = retention_deadline.astimezone(timezone.utc)

    required = [
        (purpose, binding["source_ref"], binding["source_sha256"])
        for binding in bindings
        for purpose in ("evaluation", "retention")
    ]
    grant_predicates = [
        and_(
            purpose_consent_grants.c.purpose == purpose,
            purpose_consent_grants.c.source_ref == source_ref,
            purpose_consent_grants.c.source_sha256 == source_sha256,
        )
        for purpose, source_ref, source_sha256 in required
    ]
    grant_query = select(purpose_consent_grants).where(
        purpose_consent_grants.c.tenant_id == owner,
        or_(*grant_predicates),
    ).order_by(purpose_consent_grants.c.grant_id)
    if connection.dialect.name == "postgresql":
        grant_query = grant_query.with_for_update()
    grants = (await connection.execute(grant_query)).mappings().all()
    grant_ids = [grant["grant_id"] for grant in grants]
    withdrawn_ids = set()
    if grant_ids:
        withdrawn_ids = set(
            (
                await connection.execute(
                    select(purpose_consent_withdrawals.c.grant_id).where(
                        purpose_consent_withdrawals.c.tenant_id == owner,
                        purpose_consent_withdrawals.c.grant_id.in_(grant_ids),
                    )
                )
            ).scalars().all()
        )

    current_query = select(records.c.revision, records.c.document).where(
        records.c.tenant == owner,
        records.c.id == PREFIX + study_id,
    )
    if connection.dialect.name == "postgresql":
        current_query = current_query.with_for_update()
    current_row = (await connection.execute(current_query)).mappings().one_or_none()
    if (
        current_row is None
        or current_row["revision"] != expected_revision
        or current_row["document"] != expected_document
    ):
        return "study_changed"

    authorized_at = datetime.now(timezone.utc)
    if retention_deadline <= authorized_at:
        return "retention_expired"
    for purpose, source_ref, source_sha256 in required:
        eligible = False
        for grant in grants:
            if (
                grant["purpose"] != purpose
                or grant["source_ref"] != source_ref
                or grant["source_sha256"] != source_sha256
                or grant["grant_id"] in withdrawn_ids
                or not purpose_grant_intent_matches(grant)
            ):
                continue
            try:
                expiry = datetime.fromisoformat(grant["expires_at"])
            except (TypeError, ValueError):
                continue
            if expiry.tzinfo is None or expiry.utcoffset() is None:
                continue
            expiry = expiry.astimezone(timezone.utc)
            if expiry <= authorized_at:
                continue
            if purpose == "retention" and expiry < retention_deadline:
                continue
            eligible = True
            break
        if not eligible:
            return "consent_invalid"
    return "authorized"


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
        deadline = row.document.get("retention_until")
        expires_at = None
        try:
            expires_at = datetime.fromisoformat(deadline)
            if expires_at.tzinfo is None or expires_at.utcoffset() is None:
                raise ValueError("retention deadline lacks timezone")
        except (TypeError, ValueError):
            invalid_deadline += 1
            expires_at = None
        else:
            if expires_at.astimezone(timezone.utc) <= current.astimezone(timezone.utc):
                expired_count += 1
                reasons.append("retention_expired")

        if purpose_consents is not None:
            bindings = row.document.get("source_bindings")
            if not isinstance(bindings, list) or len(bindings) != 2:
                consent_invalid_count += 1
                reasons.append("consent_invalid")
            else:
                try:
                    if missing_study_grants(
                        purpose_consents,
                        owner,
                        bindings,
                        retention_until=(
                            expires_at
                            if expires_at is not None
                            else _RETENTION_DEADLINE_UNSET
                        ),
                    ):
                        consent_invalid_count += 1
                        reasons.append("consent_invalid")
                except Exception:
                    consent_check_errors += 1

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


def receipt_grant_bindings(purpose_consents, owner, bindings, *, retention_until):
    """Return exact active grant IDs for every source and required purpose."""
    if purpose_consents is None or missing_study_grants(
        purpose_consents,
        owner,
        bindings,
        retention_until=retention_until,
    ):
        return None
    try:
        retention_deadline = datetime.fromisoformat(retention_until)
    except (TypeError, ValueError):
        return None
    if retention_deadline.tzinfo is None or retention_deadline.utcoffset() is None:
        return None
    retention_deadline = retention_deadline.astimezone(timezone.utc)
    result = []
    for purpose in ("evaluation", "retention"):
        for binding in sorted(bindings, key=lambda item: item["source_ref"]):
            selected = (
                _retention_grant_through_deadline(
                    purpose_consents, owner, binding, retention_deadline
                )
                if purpose == "retention"
                else purpose_consents.active_grant(
                    owner,
                    purpose,
                    binding["source_ref"],
                    binding["source_sha256"],
                )
            )
            if selected is None:
                return None
            result.append(
                {
                    "purpose": purpose,
                    "source_ref": binding["source_ref"],
                    "source_sha256": binding["source_sha256"],
                    "grant_ids": [selected["grant_id"]],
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
    grants = receipt_grant_bindings(
        purpose_consents,
        owner,
        bindings,
        retention_until=study.get("retention_until"),
    )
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


def source_coverage_submission_digest(
    submission: SourceCoverageSubmission, snapshot_sha256: str
) -> str:
    details = SourceCoverageDetails.model_validate(
        submission.model_dump(mode="json", exclude={"expected_revision"})
    )
    return digest(
        details.model_dump(mode="json") | {"snapshot_sha256": snapshot_sha256}
    )


def _source_coverage_identity_counts(
    eligible_case_ids: list[str],
    omitted_groups: list[OmittedCaseIdentities],
    enrolled_case_ids: list[str],
) -> int:
    """Require exact eligible/omitted identity sets and a contiguous enrollment slice."""
    if (
        not eligible_case_ids
        or len(eligible_case_ids) != len(set(eligible_case_ids))
        or not enrolled_case_ids
        or len(enrolled_case_ids) != len(set(enrolled_case_ids))
    ):
        raise ValueError("Source-coverage case identities must be non-empty and unique")
    eligible_set = set(eligible_case_ids)
    enrolled_set = set(enrolled_case_ids)
    omitted_ids = [case_id for group in omitted_groups for case_id in group.case_ids]
    omitted_set = set(omitted_ids)
    if (
        len(omitted_ids) != len(omitted_set)
        or not enrolled_set.issubset(eligible_set)
        or enrolled_set & omitted_set
        or omitted_set != eligible_set - enrolled_set
    ):
        raise ValueError("Source-coverage identities do not reconcile enrolled and omitted cases")
    positions = sorted(eligible_case_ids.index(case_id) for case_id in enrolled_case_ids)
    if positions != list(range(len(positions))):
        raise ValueError("Enrolled cases must be the prefix of the eligible source order")
    return len(omitted_set)


def create_source_coverage_attestation(
    submission: SourceCoverageSubmission,
    enrolled_case_ids: list[str],
    actor: str,
    snapshot_sha256: str,
) -> dict:
    enrolled_case_ids = sorted(enrolled_case_ids)
    enrolled_cases = len(enrolled_case_ids)
    try:
        omitted_cases = _source_coverage_identity_counts(
            submission.eligible_case_ids,
            submission.omitted_cases_by_reason,
            enrolled_case_ids,
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    if submission.eligible_cases < enrolled_cases:
        raise HTTPException(422, "Eligible case count cannot be lower than enrolled cases")
    if omitted_cases != submission.eligible_cases - enrolled_cases:
        raise HTTPException(422, "Omitted case identities do not match the eligible denominator")
    values = submission.model_dump(mode="json", exclude={"expected_revision"})
    values.update(
        snapshot_sha256=snapshot_sha256,
        enrolled_cases=enrolled_cases,
        enrolled_case_ids=enrolled_case_ids,
        omitted_cases_after_eligibility=omitted_cases,
        attested_by=actor,
        attested_at=stamp(),
        submission_sha256=source_coverage_submission_digest(
            submission, snapshot_sha256
        ),
    )
    normalized = SourceCoverageAttestation.model_validate(values).model_dump(mode="json")
    normalized["attestation_sha256"] = digest(normalized)
    return SourceCoverageAttestation.model_validate(normalized).model_dump(mode="json")


def validate_source_coverage_attestation(
    value, enrolled_case_ids: list[str], snapshot_sha256: str
) -> dict | None:
    if value is None:
        return None
    try:
        record = SourceCoverageAttestation.model_validate(value)
    except Exception:
        return None
    enrolled_case_ids = sorted(enrolled_case_ids)
    try:
        omitted_cases = _source_coverage_identity_counts(
            record.eligible_case_ids,
            record.omitted_cases_by_reason,
            enrolled_case_ids,
        )
    except (TypeError, ValueError):
        return None
    if (
        record.snapshot_sha256 != snapshot_sha256
        or record.enrolled_cases != len(enrolled_case_ids)
        or record.enrolled_case_ids != enrolled_case_ids
        or record.omitted_cases_after_eligibility != omitted_cases
        or record.omitted_cases_after_eligibility
        != record.eligible_cases - len(enrolled_case_ids)
    ):
        return None
    submitted_details = record.model_dump(
        mode="json",
        exclude={
            "enrolled_cases",
            "enrolled_case_ids",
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


def valid_legacy_source_coverage_attestation(
    value, enrolled_case_ids: list[str], snapshot_sha256: str
) -> bool:
    """Recognize only intact count-only attestations so an owner can replace them."""
    legacy_fields = {
        "source_query_sha256", "evidence_manifest_sha256", "source_window_start",
        "source_window_end", "source_cutoff", "snapshot_sha256", "eligible_cases",
        "selection_method", "omitted_cases_by_reason", "enrolled_cases",
        "omitted_cases_after_eligibility", "attested_by", "attested_at",
        "submission_sha256", "attestation_sha256",
    }
    if not isinstance(value, dict) or set(value) != legacy_fields:
        return False
    enrolled_case_ids = sorted(enrolled_case_ids)
    eligible_cases = value.get("eligible_cases")
    enrolled_cases = len(enrolled_case_ids)
    omitted_cases = value.get("omitted_cases_after_eligibility")
    if (
        value.get("snapshot_sha256") != snapshot_sha256
        or type(eligible_cases) is not int
        or not 1 <= eligible_cases <= 128
        or type(value.get("enrolled_cases")) is not int
        or value["enrolled_cases"] != enrolled_cases
        or type(omitted_cases) is not int
        or omitted_cases != eligible_cases - enrolled_cases
        or value.get("selection_method") != "consecutive"
        or not isinstance(value.get("attested_by"), str)
        or not value["attested_by"].strip()
        or value["attested_by"] != value["attested_by"].strip()
        or len(value["attested_by"]) > 160
        or not isinstance(value.get("attested_at"), str)
    ):
        return False
    try:
        if any(
            datetime.fromisoformat(value[key].replace("Z", "+00:00")).utcoffset()
            is None
            for key in (
                "source_window_start",
                "source_window_end",
                "source_cutoff",
                "attested_at",
            )
        ):
            return False
    except (TypeError, ValueError, KeyError):
        return False
    start = datetime.fromisoformat(value["source_window_start"].replace("Z", "+00:00"))
    end = datetime.fromisoformat(value["source_window_end"].replace("Z", "+00:00"))
    cutoff = datetime.fromisoformat(value["source_cutoff"].replace("Z", "+00:00"))
    if start >= end or cutoff < end:
        return False
    for key in (
        "source_query_sha256",
        "evidence_manifest_sha256",
        "submission_sha256",
        "attestation_sha256",
    ):
        if not isinstance(value.get(key), str) or len(value[key]) != 64 or any(
            char not in "0123456789abcdef" for char in value[key]
        ):
            return False
    omissions = value.get("omitted_cases_by_reason")
    if not isinstance(omissions, list) or len(omissions) > 16:
        return False
    reasons: set[str] = set()
    omitted_total = 0
    allowed_reasons = {
        "source_join_unmatched", "required_fields_missing",
        "source_import_failure", "other_predeclared",
    }
    for item in omissions:
        if not isinstance(item, dict) or set(item) != {"reason", "count"}:
            return False
        reason, count = item.get("reason"), item.get("count")
        if reason not in allowed_reasons or reason in reasons or type(count) is not int or not 1 <= count <= 1_000_000:
            return False
        reasons.add(reason)
        omitted_total += count
    if omitted_total != omitted_cases:
        return False
    legacy_submission = {
        key: value[key]
        for key in (
            "source_query_sha256", "evidence_manifest_sha256", "source_window_start",
            "source_window_end", "source_cutoff", "eligible_cases", "selection_method",
            "omitted_cases_by_reason",
        )
    } | {"snapshot_sha256": snapshot_sha256}
    if digest(legacy_submission) != value["submission_sha256"]:
        return False
    legacy_attestation = {key: item for key, item in value.items() if key != "attestation_sha256"}
    return digest(legacy_attestation) == value["attestation_sha256"]


def source_coverage_owner_names(study) -> set[str] | None:
    """Return current and historical source-coverage owners, or fail closed."""
    history = study.get("source_coverage_history", [])
    if not isinstance(history, list):
        return None
    owners = set()
    for entry in history:
        if not isinstance(entry, dict) or set(entry) != {
            "submission_sha256", "attestation_sha256", "attested_by", "attested_at"
        }:
            return None
        if (
            not isinstance(entry["attested_by"], str)
            or not entry["attested_by"].strip()
            or len(entry["attested_by"]) > 160
            or entry["attested_by"] != entry["attested_by"].strip()
            or any(
                not isinstance(entry[key], str)
                or len(entry[key]) != 64
                or any(char not in "0123456789abcdef" for char in entry[key])
                for key in ("submission_sha256", "attestation_sha256")
            )
            or not isinstance(entry["attested_at"], str)
        ):
            return None
        owners.add(entry["attested_by"])
    current = study.get("source_coverage")
    if isinstance(current, dict):
        owner = current.get("attested_by")
        if (
            not isinstance(owner, str)
            or not owner.strip()
            or len(owner) > 160
            or owner != owner.strip()
        ):
            return None
        owners.add(owner)
    elif current is not None:
        return None
    return owners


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
    if (
        body.protocol.deterministic_baseline_ref not in (None, DETERMINISTIC_BASELINE_REF)
        or body.protocol.deterministic_baseline_sha256
        not in (None, DETERMINISTIC_BASELINE_SHA256)
    ):
        raise HTTPException(422, "The deterministic baseline rule is fixed for this study version")
    cases = {}
    for case in report["cases"]:
        merchant, charge = case["merchant_id"], case["charge_id"]
        ticket = None if charge else case["tickets"][0].ticket_id
        observed = observations.pop((merchant, charge, ticket), None)
        key = case["case_id"]
        baseline_decision, baseline_reference = deterministic_baseline(key, fingerprint)
        if observed and observed.deterministic_baseline is not None and (
            observed.deterministic_baseline != baseline_decision
            or observed.baseline_reference != baseline_reference
        ):
            raise HTTPException(
                422,
                "A supplied deterministic baseline result does not match the frozen baseline runner",
            )
        cases[key] = dict(
            merchant_id=merchant,
            reference=charge or ticket,
            charge_id=charge,
            ticket_ids=[t.ticket_id for t in case["tickets"]],
            refund_ids=[r.refund_id for r in case["refunds"]],
            routing=case["disposition"],
            deterministic_baseline=baseline_decision,
            baseline_reference=baseline_reference,
            evidence_hash=digest([fingerprint, key]),
            observation=(
                observed.model_copy(
                    update={
                        "deterministic_baseline": baseline_decision,
                        "baseline_reference": baseline_reference,
                    }
                ).model_dump()
                if observed
                else None
            ),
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
        protocol=body.protocol.model_dump(exclude={"observations"})
        | {
            "deterministic_baseline_ref": DETERMINISTIC_BASELINE_REF,
            "deterministic_baseline_sha256": DETERMINISTIC_BASELINE_SHA256,
        },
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

    def require_study_grants(
        owner, bindings, *, source_family_id, snapshot_sha256, retention_until
    ):
        if not consent_enforced:
            return
        if purpose_consents is None:
            raise HTTPException(
                403,
                "Active evaluation and retention grants are required for each source export",
            )
        # Resolve and record each exact-source grant pair atomically with the
        # consent ledger. A read-only active-grant check here would race with
        # withdrawal and leave no durable record of the authorized enrollment.
        for source in bindings:
            grant_bindings = []
            for purpose in ("evaluation", "retention"):
                if purpose == "retention":
                    grant = _retention_grant_through_deadline(
                        purpose_consents, owner, source, retention_until
                    )
                else:
                    grant = purpose_consents.active_grant(
                        owner,
                        purpose,
                        source["source_ref"],
                        source["source_sha256"],
                    )
                if grant is None:
                    raise HTTPException(
                        403,
                        (
                            "An active retention grant through the study deadline is required"
                            if purpose == "retention"
                            else "An active evaluation grant is required for each source export"
                        ),
                    )
                grant_bindings.append(
                    {
                        "grant_id": grant["grant_id"],
                        "purpose": purpose,
                        "source_ref": source["source_ref"],
                        "source_sha256": source["source_sha256"],
                    }
                )
            if not purpose_consents.authorize_and_record_use_bundle(
                owner,
                grant_bindings,
                source_family_id=source_family_id,
                product="vaultops",
                operation="vaultops_study_enrollment",
                snapshot_sha256=snapshot_sha256,
                source_family_member_sha256=source["source_sha256"],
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
        document = row[1]
        if not isinstance(document, dict):
            raise HTTPException(409, "Study lineage requires owner review")

        try:
            retention_deadline = datetime.fromisoformat(document.get("retention_until"))
        except (TypeError, ValueError):
            access_status = "retention_review"
        else:
            if retention_deadline.tzinfo is None or retention_deadline.utcoffset() is None:
                access_status = "retention_review"
            elif retention_deadline.astimezone(timezone.utc) <= datetime.now(timezone.utc):
                access_status = "retention_expired"
            elif consent_enforced:
                if purpose_consents is None:
                    access_status = "consent_invalid"
                else:
                    async with journal.engine.begin() as connection:
                        await set_tenant_context(connection, owner)
                        access_status = await _study_access_status_in_transaction(
                            connection, owner, study_id, row[0], document
                        )
            else:
                protocol = document.get("protocol")
                family_id = protocol.get("cohort_ref") if isinstance(protocol, dict) else None
                async with journal.engine.connect() as connection:
                    await set_tenant_context(connection, owner)
                    access_status = (
                        "source_family_withdrawn"
                        if await connection.scalar(
                            select(source_family_withdrawals.c.withdrawal_sha256).where(
                                source_family_withdrawals.c.tenant_id == owner,
                                source_family_withdrawals.c.source_family_id == family_id,
                            )
                        )
                        is not None
                        else "authorized"
                    )

        if access_status == "source_family_withdrawn":
            if receipt_store is not None:
                await receipt_store.purge_study_and_delete(
                    owner, study_id, row[0], reason="source_family_withdrawn"
                )
            else:
                await journal.delete(owner, key, row[0])
            raise HTTPException(410, "Study source family has been withdrawn")
        if access_status == "study_changed":
            raise HTTPException(409, "Study changed during authorization; retry")
        if access_status == "retention_review":
            raise HTTPException(409, "Study retention deadline requires owner review")
        if access_status in {"consent_invalid", "retention_expired"}:
            reason = (
                "retention_expired"
                if access_status == "retention_expired"
                else "consent_invalid"
            )
            if receipt_store is not None:
                await receipt_store.purge_study_and_delete(
                    owner, study_id, row[0], reason=reason
                )
            else:
                await journal.delete(owner, key, row[0])
            raise HTTPException(
                410,
                "Study retention window has expired"
                if reason == "retention_expired"
                else "Study consent is unavailable",
            )
        return row

    async def independent_study(owner, actor, study_id):
        revision, study = await load(owner, study_id)
        coverage = validate_source_coverage_attestation(
            study.get("source_coverage"),
            sorted(study.get("cases", {})),
            study["snapshot_sha256"],
        )
        if study.get("source_coverage") is not None and coverage is None:
            raise HTTPException(409, "Stored source-coverage attestation requires owner review")
        coverage_owners = source_coverage_owner_names(study)
        if coverage_owners is None:
            raise HTTPException(409, "Source-coverage attester history requires owner review")
        if actor in coverage_owners:
            raise HTTPException(
                403,
                "A current or prior source-coverage owner cannot submit routing judgments for the same cohort",
            )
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
        coverage = validate_source_coverage_attestation(
            study.get("source_coverage"),
            sorted(study.get("cases", {})),
            study["snapshot_sha256"],
        )
        if consent_enforced and coverage is None:
            raise HTTPException(409, "A valid source-coverage attestation is required for finance adjudication")
        coverage_owners = source_coverage_owner_names(study)
        if coverage_owners is None:
            raise HTTPException(409, "Source-coverage attester history requires owner review")
        if actor in coverage_owners:
            raise HTTPException(
                403,
                "A current or prior source-coverage owner cannot adjudicate finance outcomes for the same cohort",
            )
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
        scanned = rows[:50]
        page = [dict(study_id=k[len(PREFIX) :], status=v) for k, v in scanned]
        # Advance from the last scanned row, even when consent filtering hides
        # every visible entry in this page. Using the last returned entry can
        # strand the client on an empty page and make later studies unreachable.
        next_after = scanned[-1][0][len(PREFIX) :] if len(rows) > 50 and scanned else None
        if consent_enforced:
            visible = []
            for item in page:
                try:
                    await load(owner, item["study_id"])
                except HTTPException as exc:
                    if exc.status_code in {404, 409, 410}:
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
        fingerprint = snapshot_digest(body.snapshots)
        bindings = source_bindings(body.snapshots)
        retention_until = (
            datetime.now(timezone.utc) + timedelta(days=runtime.study_retention_days)
        )
        require_study_grants(
            owner,
            bindings,
            source_family_id=body.protocol.cohort_ref,
            snapshot_sha256=fingerprint,
            retention_until=retention_until,
        )
        identity = digest([actor, fingerprint, body.protocol.model_dump()])
        study = new_study(owner, actor, body, fingerprint, identity)
        study["retention_until"] = retention_until.isoformat()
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
        if any(
            entry.get("actor") == actor
            for case in study.get("cases", {}).values()
            for entry in case.get("history", [])
        ):
            raise HTTPException(403, "Source-coverage owner must be distinct from routing reviewers")
        current_value = study.get("source_coverage")
        if source_coverage_owner_names(study) is None:
            raise HTTPException(409, "Source-coverage attester history requires owner review")
        if current_value is not None:
            current = validate_source_coverage_attestation(
                current_value,
                sorted(study.get("cases", {})),
                study["snapshot_sha256"],
            )
            legacy_current = current is None and valid_legacy_source_coverage_attestation(
                current_value,
                sorted(study.get("cases", {})),
                study["snapshot_sha256"],
            )
            if current is None and not legacy_current:
                raise HTTPException(409, "Stored source coverage attestation requires owner review")
            if current is not None:
                if current["submission_sha256"] == source_coverage_submission_digest(
                    body, study["snapshot_sha256"]
                ):
                    return current
                raise HTTPException(
                    409,
                    "Identity-bound source coverage is frozen; create a new study to change its cohort",
                )
        cases = study.get("cases")
        if not isinstance(cases, dict):
            raise HTTPException(409, "Study case inventory requires owner review")
        for case in cases.values():
            if (
                not isinstance(case, dict)
                or not isinstance(case.get("history", []), list)
            ):
                raise HTTPException(409, "Study review history requires owner review")
            if case.get("history"):
                raise HTTPException(
                    409,
                    "Source coverage must be frozen before routing judgments are recorded",
                )
        if revision != body.expected_revision:
            raise HTTPException(409, "Refresh the study revision before recording source coverage")
        attestation = create_source_coverage_attestation(
            body,
            sorted(study.get("cases", {})),
            actor,
            study["snapshot_sha256"],
        )
        if current_value is not None and current is None:
            legacy_entry = {
                "submission_sha256": current_value["submission_sha256"],
                "attestation_sha256": current_value["attestation_sha256"],
                "attested_by": current_value["attested_by"],
                "attested_at": current_value["attested_at"],
            }
            history = study.setdefault("source_coverage_history", [])
            if not any(
                entry.get("attestation_sha256") == legacy_entry["attestation_sha256"]
                for entry in history
            ):
                history.append(legacy_entry)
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
        grants = receipt_grant_bindings(
            purpose_consents,
            owner,
            bindings,
            retention_until=study.get("retention_until"),
        )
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
            study.get("source_coverage"),
            sorted(study.get("cases", {})),
            study["snapshot_sha256"],
        )
        if study.get("source_coverage") is not None and source_coverage is None:
            raise HTTPException(409, "Stored source coverage attestation requires owner review")
        if consent_enforced and source_coverage is None:
            raise HTTPException(409, "Partner source coverage must be attested before sealing")
        coverage_owners = source_coverage_owner_names(study)
        if coverage_owners is None:
            raise HTTPException(409, "Source-coverage attester history requires owner review")
        if actor in coverage_owners:
            raise HTTPException(403, "Coordinator sealing must be distinct from every source-coverage owner")
        if any(
            entry.get("actor") == actor
            for case in study.get("cases", {}).values()
            for entry in case.get("history", [])
        ):
            raise HTTPException(403, "Study sealer must be distinct from routing reviewers")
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
            study.get("source_coverage"),
            sorted(study.get("cases", {})),
            study["snapshot_sha256"],
        )
        if study.get("source_coverage") is not None and source_coverage is None:
            raise HTTPException(409, "Stored source coverage attestation requires owner review")
        coverage_owners = source_coverage_owner_names(study)
        if coverage_owners is None:
            raise HTTPException(409, "Source-coverage attester history requires owner review")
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
            source_coverage_attesters=sorted(coverage_owners),
            evidence_assurance=dict(EVIDENCE_ASSURANCE),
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
            study.get("source_coverage"),
            sorted(study.get("cases", {})),
            study["snapshot_sha256"],
        )
        if study.get("source_coverage") is not None and source_coverage is None:
            raise HTTPException(409, "Stored source coverage attestation requires owner review")
        coverage_owners = source_coverage_owner_names(study)
        if coverage_owners is None:
            raise HTTPException(409, "Source-coverage attester history requires owner review")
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
            source_coverage_attesters=sorted(coverage_owners),
            evidence_assurance=dict(EVIDENCE_ASSURANCE),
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
