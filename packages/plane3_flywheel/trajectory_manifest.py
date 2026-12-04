"""Validated, tenant-scoped evidence and accounting contracts for the flywheel.

These models validate submitted metadata; they do not independently verify an
external source, grant, receipt, adjudication, or provider claim.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, StrictBool, model_validator

from packages.core.schemas import Product


PRODUCTS = {"forgeproof", "vaultops", "citedesk", "scottystudio"}


class ProductEvidenceReference(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    product: Product
    record_id: str = Field(min_length=1, max_length=256)
    digest: str = Field(pattern=r"^[a-f0-9]{64}$")
    version: str = Field(min_length=1, max_length=128)
    source_family_id: str = Field(min_length=1, max_length=256)
    status: Literal["current", "stale", "revoked", "missing"] = "current"
    independently_verified: StrictBool


class PurposeConsent(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    tenant_id: str = Field(min_length=1, max_length=256)
    purpose: Literal["evaluation", "training"]
    consent_id: str = Field(min_length=1, max_length=256)
    granted_at: datetime
    expires_at: datetime | None = None
    withdrawn_at: datetime | None = None

    @model_validator(mode="after")
    def require_timezone(self):
        if any(
            value is not None and value.utcoffset() is None
            for value in (self.granted_at, self.expires_at, self.withdrawn_at)
        ):
            raise ValueError("consent timestamps must include a timezone")
        return self


class TrajectoryCosts(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    currency: Literal["USD"] = "USD"
    inference_usd: FiniteFloat = Field(ge=0)
    sandbox_usd: FiniteFloat = Field(ge=0)
    storage_usd: FiniteFloat = Field(ge=0)
    connector_usd: FiniteFloat = Field(ge=0)
    human_review_usd: FiniteFloat = Field(ge=0)

    @property
    def total_usd(self) -> float:
        return sum(
            (
                self.inference_usd,
                self.sandbox_usd,
                self.storage_usd,
                self.connector_usd,
                self.human_review_usd,
            )
        )


class TrajectoryManifest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["trajectory.v1"] = "trajectory.v1"
    tenant_id: str = Field(min_length=1, max_length=256)
    trajectory_id: str = Field(min_length=1, max_length=256)
    task_family: str = Field(min_length=1, max_length=256)
    source_family_id: str = Field(min_length=1, max_length=256)
    evidence: list[ProductEvidenceReference] = Field(min_length=4, max_length=4)
    authority_grant_ref: str = Field(min_length=1, max_length=256)
    policy_ref: str = Field(min_length=1, max_length=256)
    model_checkpoint: str = Field(min_length=1, max_length=512)
    tokenizer_revision: str = Field(min_length=1, max_length=512)
    tito_qualified: StrictBool
    sandbox_image_digest: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    verifier_version: str = Field(min_length=1, max_length=128)
    proposed_action_ref: str = Field(min_length=1, max_length=256)
    provider_receipt_ref: str | None = Field(default=None, max_length=256)
    disposition: Literal["pending", "resolved", "unresolved", "reversed"]
    independently_adjudicated: StrictBool
    revoked_at: datetime | None = None
    retention_until: datetime
    consents: list[PurposeConsent] = Field(default_factory=list)
    costs: TrajectoryCosts
    unauthorized_action: StrictBool = False

    @model_validator(mode="after")
    def validate_lineage(self):
        products = [reference.product for reference in self.evidence]
        if len(products) != len(set(products)) or set(products) != PRODUCTS:
            raise ValueError("evidence must include exactly one reference for each product")
        if any(reference.source_family_id != self.source_family_id for reference in self.evidence):
            raise ValueError("evidence references must share the declared source family")
        if any(consent.tenant_id != self.tenant_id for consent in self.consents):
            raise ValueError("consent tenant must match the trajectory tenant")
        purposes = [consent.purpose for consent in self.consents]
        if len(purposes) != len(set(purposes)):
            raise ValueError("consent may contain at most one grant per purpose")
        if any(
            value is not None and value.utcoffset() is None
            for value in (self.revoked_at, self.retention_until)
        ):
            raise ValueError("trajectory timestamps must include a timezone")
        return self


class TrajectoryEligibility(BaseModel):
    trajectory_id: str
    evaluation_eligible: bool
    training_eligible: bool
    verified_resolution: bool
    reasons: list[str]
    total_cost_usd: float


def evaluate_trajectory(
    manifest: TrajectoryManifest, *, now: datetime | None = None
) -> TrajectoryEligibility:
    """Return conservative eligibility; incomplete evidence never enters training."""
    now = now or datetime.now(timezone.utc)
    if now.utcoffset() is None:
        raise ValueError("evaluation time must include a timezone")
    reasons: list[str] = []
    if manifest.revoked_at is not None:
        reasons.append("trajectory_revoked")
    if manifest.retention_until <= now:
        reasons.append("retention_expired")
    for reference in manifest.evidence:
        if reference.status != "current":
            reasons.append(f"{reference.product}_evidence_{reference.status}")
        if not reference.independently_verified:
            reasons.append(f"{reference.product}_evidence_unverified")

    consent_by_purpose = {consent.purpose: consent for consent in manifest.consents}
    for purpose in ("evaluation", "training"):
        consent = consent_by_purpose.get(purpose)
        if consent is None:
            reasons.append(f"{purpose}_consent_missing")
        elif consent.granted_at > now:
            reasons.append(f"{purpose}_consent_not_yet_active")
        elif consent.withdrawn_at is not None:
            reasons.append(f"{purpose}_consent_withdrawn")
        elif consent.expires_at is not None and consent.expires_at <= now:
            reasons.append(f"{purpose}_consent_expired")

    base_eligible = not any(
        reason in {"trajectory_revoked", "retention_expired"}
        or reason.endswith("_evidence_stale")
        or reason.endswith("_evidence_revoked")
        or reason.endswith("_evidence_missing")
        or reason.endswith("_evidence_unverified")
        or reason == "evaluation_consent_missing"
        or reason == "evaluation_consent_withdrawn"
        or reason == "evaluation_consent_expired"
        or reason == "evaluation_consent_not_yet_active"
        for reason in reasons
    )
    verified_resolution = bool(
        base_eligible
        and manifest.disposition == "resolved"
        and manifest.independently_adjudicated
    )
    training_eligible = bool(
        verified_resolution
        and manifest.tito_qualified
        and not manifest.unauthorized_action
        and manifest.disposition != "reversed"
        and not any(reason.startswith("training_consent_") or reason == "training_consent_missing" for reason in reasons)
    )
    if manifest.disposition == "reversed":
        reasons.append("resolution_reversed")
    elif manifest.disposition != "resolved" or not manifest.independently_adjudicated:
        reasons.append("no_independently_verified_resolution")
    if not manifest.tito_qualified:
        reasons.append("tito_not_qualified")
    if manifest.unauthorized_action:
        reasons.append("unauthorized_action")
    return TrajectoryEligibility(
        trajectory_id=manifest.trajectory_id,
        evaluation_eligible=base_eligible,
        training_eligible=training_eligible,
        verified_resolution=verified_resolution,
        reasons=reasons,
        total_cost_usd=manifest.costs.total_usd,
    )


def cost_accounting_report(
    manifests: list[TrajectoryManifest], *, now: datetime | None = None
) -> dict:
    """Aggregate consented cases, retaining failed-attempt spend in the numerator."""
    ids = [manifest.trajectory_id for manifest in manifests]
    if len(ids) != len(set(ids)):
        raise ValueError("trajectory IDs must be unique within an accounting report")
    results = [(manifest, evaluate_trajectory(manifest, now=now)) for manifest in manifests]
    included = [(manifest, result) for manifest, result in results if result.evaluation_eligible]
    verified_count = sum(result.verified_resolution for _, result in included)
    components = {
        name: sum(getattr(manifest.costs, name) for manifest, _ in included)
        for name in (
            "inference_usd",
            "sandbox_usd",
            "storage_usd",
            "connector_usd",
            "human_review_usd",
        )
    }
    total_cost = sum(components.values())
    return {
        "basis": "evaluation-consented linked trajectories; all attempt costs included",
        "eligible_case_count": len(included),
        "excluded_case_count": len(manifests) - len(included),
        "verified_resolution_denominator": verified_count,
        "reversal_count": sum(manifest.disposition == "reversed" for manifest, _ in included),
        "unauthorized_action_count": sum(manifest.unauthorized_action for manifest, _ in included),
        "cost_by_component_usd": components,
        "total_cost_usd": total_cost,
        "cost_per_verified_resolution_usd": total_cost / verified_count if verified_count else None,
        "training_eligible_count": sum(result.training_eligible for _, result in included),
        "eligibility": [result.model_dump() for _, result in results],
    }
