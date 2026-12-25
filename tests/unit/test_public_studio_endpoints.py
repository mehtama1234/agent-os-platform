"""Unit tests for public press-kit, ROI estimator endpoints, and launch playbook."""

from __future__ import annotations

import hashlib
from pathlib import Path

from fastapi.testclient import TestClient

from apps.api.main import create_app, hosted_purpose_consent_required

ROOT = Path(__file__).resolve().parents[2]
EXPORTS_DIR = ROOT / "apps" / "web" / "public" / "exports"
EXPECTED_EXPORTS = (
    "agent-os-investor-deck.html",
    "agent-os-enterprise-deck.html",
    "cmu-11768-conference-deck.html",
    "all-9-fields-whitepaper.html",
    "cmu-11768-whitepaper.html",
    "agent-os-state-of-field-startups-patents-deck.html",
)


def test_public_press_kit_returns_all_six_exports_and_metrics(tmp_path) -> None:
    db_url = f"sqlite+aiosqlite:///{(tmp_path / 'presskit.sqlite3').as_posix()}"
    app = create_app(url=db_url)
    with TestClient(app) as client:
        response = client.get("/api/v1/public/press-kit")
        assert response.status_code == 200
        body = response.json()

    assert body["theme"] == "coffee-cream"
    assert body["export_count"] == 6
    assert body["platform_metrics"] == {
        "fields": 9,
        "open_problems": 27,
        "approaches": 81,
        "course_briefs": 47,
        "zero_gpu_labs": 36,
    }
    assert body["evidence_note"]

    by_name = {item["filename"]: item for item in body["exports"]}
    assert tuple(by_name.keys()) == EXPECTED_EXPORTS
    for filename in EXPECTED_EXPORTS:
        disk_path = EXPORTS_DIR / filename
        raw = disk_path.read_bytes()
        expected_prefix = hashlib.sha256(raw).hexdigest()[:12]
        item = by_name[filename]
        assert item["exists"] is True
        assert item["size_bytes"] == len(raw)
        assert item["size_bytes"] > 0
        assert item["sha256_prefix"] == expected_prefix
        assert item["url"] == f"/exports/{filename}"


def test_public_roi_estimate_returns_deterministic_verified_math(tmp_path) -> None:
    db_url = f"sqlite+aiosqlite:///{(tmp_path / 'roi.sqlite3').as_posix()}"
    app = create_app(url=db_url)
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/public/roi-estimate",
            json={
                "monthly_tasks": 10000,
                "turns_per_task": 12,
                "step_reliability_pct": 90.0,
            },
        )
        assert response.status_code == 200
        body = response.json()

        # Verify UI alias compatibility for Landing.tsx
        alias_response = client.post(
            "/api/v1/public/roi-estimate",
            json={
                "monthly_tasks": 10000,
                "avg_turns_per_task": 12,
                "single_step_reliability_pct": 90.0,
                "single_step_reliability": 0.9,
            },
        )
        assert alias_response.status_code == 200
        assert alias_response.json() == body

    assert body["prefix_rework_saved_pct"] == 91.67
    assert body["five_step_baseline_pct"] == 59.05
    assert body["five_step_checkpointed_pct"] == 95.1
    assert body["five_step_reliability_lift_pts"] == 36.05
    assert body["monthly_review_hours_saved"] == 360.5
    assert body["repeated_math_saved_pct"] == 91.67
    assert body["human_review_hours_saved_per_month"] == 360.5
    assert "Deterministic analytical model" in body["evidence_note"]


def test_public_roi_estimate_enforces_pydantic_bounds(tmp_path) -> None:
    db_url = f"sqlite+aiosqlite:///{(tmp_path / 'roi-bounds.sqlite3').as_posix()}"
    app = create_app(url=db_url)
    with TestClient(app) as client:
        assert (
            client.post(
                "/api/v1/public/roi-estimate",
                json={
                    "monthly_tasks": 0,
                    "turns_per_task": 5,
                    "step_reliability_pct": 90.0,
                },
            ).status_code
            == 422
        )
        assert (
            client.post(
                "/api/v1/public/roi-estimate",
                json={
                    "monthly_tasks": 100,
                    "turns_per_task": 0,
                    "step_reliability_pct": 90.0,
                },
            ).status_code
            == 422
        )
        assert (
            client.post(
                "/api/v1/public/roi-estimate",
                json={
                    "monthly_tasks": 100,
                    "turns_per_task": 5,
                    "step_reliability_pct": 100.5,
                },
            ).status_code
            == 422
        )


def test_public_studio_routes_stay_public_in_hosted_mode_without_lifting_holds(
    tmp_path, monkeypatch
) -> None:
    for env in ("staging", "production"):
        assert not hosted_purpose_consent_required(env, "GET", "/api/v1/public/press-kit")
        assert not hosted_purpose_consent_required(env, "POST", "/api/v1/public/roi-estimate")
        assert hosted_purpose_consent_required(env, "POST", "/api/v1/public/press-kit")
        assert hosted_purpose_consent_required(env, "GET", "/api/v1/public/roi-estimate")

    monkeypatch.setenv("AGENT_ENV", "staging")
    db_url = f"sqlite+aiosqlite:///{(tmp_path / 'hosted-studio.sqlite3').as_posix()}"
    app = create_app(
        url=db_url,
        access={"tenant-a": {"Owner": "tenant-a-owner-token-long-enough"}},
    )
    with TestClient(app) as client:
        assert client.get("/api/v1/public/press-kit").status_code == 200
        assert (
            client.post(
                "/api/v1/public/roi-estimate",
                json={
                    "monthly_tasks": 5000,
                    "turns_per_task": 10,
                    "step_reliability_pct": 92.0,
                },
            ).status_code
            == 200
        )


def test_enterprise_investor_launch_playbook_covers_all_four_sections() -> None:
    playbook = (
        ROOT / "docs" / "deployment" / "ENTERPRISE-INVESTOR-LAUNCH-PLAYBOOK.md"
    ).read_text(encoding="utf-8")
    assert "SSO/OIDC" in playbook
    assert "Multi-Tenant RBAC" in playbook
    assert "OpenTelemetry" in playbook
    assert "Community Open-Lab" in playbook
    assert "30-Day Enterprise Design-Partner" in playbook
