"""Digest-pinned MissionSpec <-> AgentOS contract bridge (ADR-275).

Connects Layer 1 (Signal-Desk Studio / Frontier Signal Atlas / 11 Course OSes) to Layer 2
(Agent OS 4-Plane Execution Substrate) with fail-closed SHA-256 verification and
human-review-gated DriftProposalReceipt emission (`claims_allowed: false`).
"""

from __future__ import annotations

import base64
import hashlib
import json
from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


def canonical_sha256(payload: Any) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class MissionSpecHandoff(BaseModel):
    """Source-pinned mission handoff emitted by Signal-Desk Studio (`?handoff_b64=`)."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["mission-spec-handoff.v1"] = "mission-spec-handoff.v1"
    mission_id: str = Field(min_length=3, max_length=128)
    source_repo: str = Field(min_length=2, max_length=160)
    source_path: str = Field(min_length=2, max_length=300)
    source_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    target_product: str = Field(min_length=2, max_length=64)
    fundamental_limit: Literal[
        "information",
        "waiting_or_movement",
        "feedback_or_delay",
        "sample_support",
        "boundary_constraint",
        "incentive_or_proxy_gap",
    ]
    objective: str = Field(min_length=5, max_length=1000)
    max_budget_usd: float = Field(gt=0.0, le=100_000.0)
    max_latency_ms: int = Field(ge=10, le=3_600_000)
    payload_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")

    def unsigned_body(self) -> dict[str, Any]:
        data = self.model_dump(mode="json")
        data.pop("payload_sha256", None)
        return data

    def verify_integrity(self) -> bool:
        return canonical_sha256(self.unsigned_body()) == self.payload_sha256

    @classmethod
    def create_signed(
        cls,
        *,
        mission_id: str,
        source_repo: str,
        source_path: str,
        source_sha256: str,
        target_product: str,
        fundamental_limit: str,
        objective: str,
        max_budget_usd: float,
        max_latency_ms: int,
    ) -> "MissionSpecHandoff":
        body = {
            "schema_version": "mission-spec-handoff.v1",
            "mission_id": mission_id,
            "source_repo": source_repo,
            "source_path": source_path,
            "source_sha256": source_sha256,
            "target_product": target_product,
            "fundamental_limit": fundamental_limit,
            "objective": objective,
            "max_budget_usd": max_budget_usd,
            "max_latency_ms": max_latency_ms,
        }
        return cls(**body, payload_sha256=canonical_sha256(body))

    def to_b64(self) -> str:
        raw = json.dumps(self.model_dump(mode="json"), sort_keys=True, separators=(",", ":")).encode("utf-8")
        return base64.urlsafe_b64encode(raw).decode("ascii")

    @classmethod
    def from_b64(cls, token: str) -> "MissionSpecHandoff":
        try:
            raw = base64.urlsafe_b64decode(token.encode("ascii"))
            obj = json.loads(raw.decode("utf-8"))
        except Exception as exc:
            raise ValueError("Invalid base64/JSON MissionSpecHandoff token") from exc
        handoff = cls.model_validate(obj)
        if not handoff.verify_integrity():
            raise ValueError("MissionSpecHandoff payload_sha256 integrity mismatch")
        return handoff


class DriftProposalReceipt(BaseModel):
    """Immutable drift/outcome receipt returned to Signal-Desk Studio (`?drift_b64=`).

    Always remains `review_status: "draft_awaiting_meaning_review"` and `claims_allowed: false`
    until an independent human completes Meaning Review.
    """

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["drift-proposal-receipt.v1"] = "drift-proposal-receipt.v1"
    mission_id: str = Field(min_length=3, max_length=128)
    mission_payload_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    product_id: str = Field(min_length=2, max_length=64)
    verified: bool
    observed_delta: str = Field(min_length=3, max_length=1000)
    disproof_triggered: bool = False
    review_status: Literal["draft_awaiting_meaning_review"] = "draft_awaiting_meaning_review"
    claims_allowed: Literal[False] = False
    emitted_at: str
    receipt_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")

    @classmethod
    def create_signed(
        cls,
        *,
        handoff: MissionSpecHandoff,
        verified: bool,
        observed_delta: str,
        disproof_triggered: bool = False,
        emitted_at: str | None = None,
    ) -> "DriftProposalReceipt":
        ts = emitted_at or datetime.now(timezone.utc).isoformat()
        body = {
            "schema_version": "drift-proposal-receipt.v1",
            "mission_id": handoff.mission_id,
            "mission_payload_sha256": handoff.payload_sha256,
            "product_id": handoff.target_product,
            "verified": verified,
            "observed_delta": observed_delta,
            "disproof_triggered": disproof_triggered,
            "review_status": "draft_awaiting_meaning_review",
            "claims_allowed": False,
            "emitted_at": ts,
        }
        return cls(**body, receipt_sha256=canonical_sha256(body))

    def verify_integrity(self) -> bool:
        body = self.model_dump(mode="json")
        sig = body.pop("receipt_sha256", None)
        return canonical_sha256(body) == sig

    def to_b64(self) -> str:
        raw = json.dumps(self.model_dump(mode="json"), sort_keys=True, separators=(",", ":")).encode("utf-8")
        return base64.urlsafe_b64encode(raw).decode("ascii")
