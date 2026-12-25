"""Public read-only press-kit and deterministic ROI estimator router."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from fastapi import APIRouter
from pydantic import AliasChoices, BaseModel, ConfigDict, Field

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_EXPORTS_DIRS = (
    REPO_ROOT / "apps" / "web" / "public" / "exports",
    REPO_ROOT / "apps" / "web" / "dist" / "exports",
)

PRESS_KIT_EXPORTS: tuple[dict[str, str], ...] = (
    {
        "filename": "agent-os-investor-deck.html",
        "title": "Agent OS Investor Briefing Deck",
        "audience": "Investors",
    },
    {
        "filename": "agent-os-enterprise-deck.html",
        "title": "Agent OS Enterprise Architecture & Governance Deck",
        "audience": "Enterprise Buyers",
    },
    {
        "filename": "cmu-11768-conference-deck.html",
        "title": "CMU 11-768 Conference Technical Deck",
        "audience": "Conference & Research",
    },
    {
        "filename": "all-9-fields-whitepaper.html",
        "title": "All-9 Fields First-Principles Synthesis Whitepaper",
        "audience": "Technical Leadership",
    },
    {
        "filename": "cmu-11768-whitepaper.html",
        "title": "CMU 11-768 Systems & Verification Whitepaper",
        "audience": "Course & Systems Reference",
    },
    {
        "filename": "agent-os-state-of-field-startups-patents-deck.html",
        "title": "Agent OS 18-Slide State-of-Field, Startups & Patents Keynote Deck",
        "audience": "Founders, Investors & IP Strategy",
    },
)

PLATFORM_METRICS: dict[str, int] = {
    "fields": 9,
    "open_problems": 27,
    "approaches": 81,
    "course_briefs": 47,
    "zero_gpu_labs": 36,
}


class RoiEstimateRequest(BaseModel):
    """Bounded input payload for deterministic workflow ROI estimation."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    monthly_tasks: int = Field(
        ge=1,
        le=100_000_000,
        description="Estimated monthly multi-turn agent tasks.",
    )
    turns_per_task: int = Field(
        ge=1,
        le=200,
        validation_alias=AliasChoices("turns_per_task", "avg_turns_per_task"),
        description="Average conversation or tool turns per task.",
    )
    step_reliability_pct: float = Field(
        ge=1.0,
        le=99.9,
        validation_alias=AliasChoices(
            "step_reliability_pct", "single_step_reliability_pct"
        ),
        description="Baseline single-step reliability percentage (1.0 to 99.9).",
    )


class RoiEstimateResponse(BaseModel):
    """Deterministic ROI math output for prefix caching and checkpointed verification."""

    monthly_tasks: int
    turns_per_task: int
    step_reliability_pct: float
    prefix_rework_saved_pct: float
    five_step_baseline_pct: float
    five_step_checkpointed_pct: float
    five_step_reliability_lift_pts: float
    monthly_review_hours_saved: float
    repeated_math_saved_pct: float
    human_review_hours_saved_per_month: float
    evidence_note: str


def _resolve_export_path(
    filename: str, exports_dirs: tuple[Path, ...]
) -> Path | None:
    for directory in exports_dirs:
        candidate = directory / filename
        if candidate.is_file():
            return candidate
    return None


def _inspect_export_file(
    entry: dict[str, str], exports_dirs: tuple[Path, ...]
) -> dict[str, Any]:
    filename = entry["filename"]
    path = _resolve_export_path(filename, exports_dirs)
    if path is None:
        return {
            "filename": filename,
            "title": entry["title"],
            "audience": entry["audience"],
            "url": f"/exports/{filename}",
            "exists": False,
            "size_bytes": 0,
            "sha256_prefix": "",
        }
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    return {
        "filename": filename,
        "title": entry["title"],
        "audience": entry["audience"],
        "url": f"/exports/{filename}",
        "exists": True,
        "size_bytes": len(raw),
        "sha256_prefix": digest[:12],
    }


def compute_roi_estimate(payload: RoiEstimateRequest) -> RoiEstimateResponse:
    """Compute deterministic prefix-cache savings, 5-step reliability lift, and review hours."""
    p = payload.step_reliability_pct / 100.0
    prefix_rework_saved_pct = round(
        ((payload.turns_per_task - 1) / payload.turns_per_task) * 100.0, 2
    )
    five_step_baseline_pct = round((p**5) * 100.0, 2)
    checked_step = min(0.998, 1.0 - ((1.0 - p) ** 2))
    five_step_checkpointed_pct = round((checked_step**5) * 100.0, 2)
    lift_pts = round(max(0.0, five_step_checkpointed_pct - five_step_baseline_pct), 2)
    avoided_failures = round(payload.monthly_tasks * (lift_pts / 100.0))
    monthly_review_hours_saved = round(avoided_failures * 0.1, 1)

    evidence_note = (
        "Deterministic analytical model (not a measured tenant benchmark): "
        "prefix_rework_saved_pct = (turns - 1) / turns; "
        "five_step_baseline_pct = p^5; "
        "five_step_checkpointed_pct = min(0.998, 1 - (1 - p)^2)^5 with one verifier-gated retry; "
        "monthly_review_hours_saved assumes 0.1 hours (6 minutes) of human review per avoided failure."
    )
    return RoiEstimateResponse(
        monthly_tasks=payload.monthly_tasks,
        turns_per_task=payload.turns_per_task,
        step_reliability_pct=payload.step_reliability_pct,
        prefix_rework_saved_pct=prefix_rework_saved_pct,
        five_step_baseline_pct=five_step_baseline_pct,
        five_step_checkpointed_pct=five_step_checkpointed_pct,
        five_step_reliability_lift_pts=lift_pts,
        monthly_review_hours_saved=monthly_review_hours_saved,
        repeated_math_saved_pct=prefix_rework_saved_pct,
        human_review_hours_saved_per_month=monthly_review_hours_saved,
        evidence_note=evidence_note,
    )


def build_public_studio_router(*, exports_dir: Path | None = None) -> APIRouter:
    """Create public, non-tenant press-kit and ROI routes outside the tenant OpenAPI contract."""
    exports_dirs = (exports_dir,) if exports_dir is not None else DEFAULT_EXPORTS_DIRS
    studio_router = APIRouter(prefix="/api/v1/public", tags=["public-studio"])

    @studio_router.get("/press-kit", include_in_schema=False)
    async def get_press_kit() -> dict[str, Any]:
        exports = [
            _inspect_export_file(entry, exports_dirs) for entry in PRESS_KIT_EXPORTS
        ]
        return {
            "theme": "coffee-cream",
            "export_count": len(exports),
            "exports": exports,
            "platform_metrics": dict(PLATFORM_METRICS),
            "evidence_note": (
                "File sizes and SHA-256 prefixes are computed live from the distributable "
                "Coffee-Cream HTML exports on disk."
            ),
        }

    @studio_router.post(
        "/roi-estimate",
        response_model=RoiEstimateResponse,
        include_in_schema=False,
    )
    async def post_roi_estimate(payload: RoiEstimateRequest) -> RoiEstimateResponse:
        return compute_roi_estimate(payload)

    return studio_router


router = build_public_studio_router()
