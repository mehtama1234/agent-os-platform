"""Wire models for the VaultOps pilot and its tenant-local review history."""

from typing import Annotated, Literal

from pydantic import AwareDatetime, Field, StringConstraints
from typing_extensions import NotRequired, TypedDict

from packages.products.vaultops.shadow import (
    Identifier,
    Refund,
    ShadowInput,
    Source,
    Ticket,
)

Fingerprint = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
ReviewAction = Literal["review_complete", "follow_up"]
Routing = Literal["review", "matched"]
OperatorRouting = Literal["review", "matched", "uncertain"]
# Journal timestamps retain their stored ISO representation, including the offset.
JournalTimestamp = Annotated[str, Field(json_schema_extra={"format": "date-time"})]


class Decision(Source):
    snapshots: ShadowInput
    evidence_hash: Fingerprint
    expected_revision: int = Field(ge=0, strict=True)
    operator: Identifier
    decision: ReviewAction
    expected_disposition: OperatorRouting | None = None
    reason: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
    ]


class ReviewEntry(TypedDict):
    case_id: Fingerprint
    evidence_hash: Fingerprint
    revision: int
    merchant_id: Identifier
    charge_id: Identifier | None
    operator: Identifier
    operator_source: Literal["credential", "self_reported"]
    decision: ReviewAction
    reason: str
    expected_disposition: NotRequired[OperatorRouting]
    vaultops_disposition: NotRequired[Routing]
    recorded_at: JournalTimestamp
    tickets_source: Identifier
    billing_source: Identifier
    tickets_as_of: JournalTimestamp
    billing_as_of: JournalTimestamp
    flags: list[str]
    ticket_ids: list[Identifier]
    refund_ids: list[Identifier]


class ReviewEventTombstone(Source):
    format: Literal["vaultops-review-event-tombstone/v1"]
    event_sha256: Fingerprint
    case_id_sha256: Fingerprint
    revision: int
    grant_id_sha256: Fingerprint
    source_sha256: Fingerprint
    purge_reason: Literal["purpose_grant_withdrawn"]
    purged_at: JournalTimestamp


class ReviewHistory(Source):
    entries: list[ReviewEntry] = Field(max_length=50)
    tombstones: list[ReviewEventTombstone] = Field(default_factory=list, max_length=50)
    next_before: int | None


class CaseAssessment(Source):
    outcome: Literal["agreed", "wrong", "needs_review"]
    detail: str


class ReconciledCase(Source):
    case_id: Fingerprint
    evidence_hash: Fingerprint
    revision: int
    merchant_id: Identifier
    charge_id: Identifier | None
    disposition: Routing
    queue_state: Literal["review", "reviewed", "matched"]
    reasons: list[str]
    tickets: list[Ticket]
    refunds: list[Refund]
    latest_decision: ReviewEntry | None
    assessment: CaseAssessment


class FamilyScore(Source):
    tp: int
    tn: int
    fp: int
    fn: int
    support: int
    insufficient_support: bool
    mcc: float
    accuracy: float


class RoutingFamilies(Source):
    review: FamilyScore


class RoutingCalibration(Source):
    per_family: RoutingFamilies
    macro_mcc: float
    macro_accuracy: float
    constant_predictions: bool


class PilotScorecard(Source):
    agreed: int
    wrong: int
    needs_review: int
    scored: int
    total: int
    calibration: RoutingCalibration | None


class ShadowReport(Source):
    tickets_source: Identifier
    billing_source: Identifier
    tickets_as_of: AwareDatetime
    billing_as_of: AwareDatetime
    review_count: int
    cases: list[ReconciledCase]
    scorecard: PilotScorecard


class PilotError(Source):
    detail: str
