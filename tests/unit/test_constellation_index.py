"""Unit tests for the Frontier Signal Atlas + Constellation index builder (ADR-264)."""
from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILDER_PATH = ROOT / "scripts" / "build_constellation_index.py"
GENERATED_JSON = ROOT / "apps" / "web" / "src" / "generated" / "constellation-index.json"

FUNDAMENTAL_LIMITS = {
    "information",
    "waiting_or_movement",
    "feedback_or_delay",
    "sample_support",
    "boundary_constraint",
    "incentive_or_proxy_gap",
}


def _load_builder():
    spec = importlib.util.spec_from_file_location("build_constellation_index", BUILDER_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_generated_constellation_index_exists_and_is_compact() -> None:
    assert GENERATED_JSON.is_file(), f"Missing generated index: {GENERATED_JSON}"
    size_bytes = GENERATED_JSON.stat().st_size
    assert size_bytes > 0
    assert size_bytes < 320 * 1024, f"constellation-index.json too large: {size_bytes} bytes"


def test_constellation_index_counts_and_honesty_flags() -> None:
    data = json.loads(GENERATED_JSON.read_text(encoding="utf-8"))

    assert data["schema_version"] == "1.0.0"
    assert data["evidence_class"] == "repository_local_only"
    assert data["external_m5_acceptance"] == "not_established"

    assert data["total_trends"] >= 95
    assert len(data["trends"]) == data["total_trends"]
    assert any(t["slug"] == "recursive-self-improvement-mfl-pivot-gap" for t in data["trends"])
    assert any(
        t["slug"] == "multi-agent-single-writer-dual-ledger-and-in-model-swarms"
        for t in data["trends"]
    )
    assert data["total_constellation_briefs"] >= 400
    assert data["total_courses"] == len(data["courses"])
    assert data["total_courses"] >= 20
    assert sum(c["brief_count"] for c in data["courses"]) == data["total_constellation_briefs"]
    assert sum(t["count"] for t in data["themes"]) == data["total_trends"]


def test_constellation_all_six_fundamental_limits_present() -> None:
    data = json.loads(GENERATED_JSON.read_text(encoding="utf-8"))
    limits = data["fundamental_limits"]
    assert len(limits) == 6
    assert {item["limit"] for item in limits} == FUNDAMENTAL_LIMITS
    for item in limits:
        assert item["trend_count"] > 0
        assert item["brief_count"] > 0
        assert isinstance(item["courses"], list) and len(item["courses"]) > 0
    assert sum(item["trend_count"] for item in limits) == data["total_trends"]


def test_every_trend_preserves_provenance_and_three_lenses() -> None:
    data = json.loads(GENERATED_JSON.read_text(encoding="utf-8"))
    for trend in data["trends"]:
        assert trend["id"]
        assert trend["slug"]
        assert trend["theme_id"]
        assert trend["title"]
        assert trend["fundamental_limit"] in FUNDAMENTAL_LIMITS
        assert re.fullmatch(r"[0-9a-f]{64}", trend["source_sha256"]), (
            f"Invalid source_sha256 for {trend['slug']}: {trend['source_sha256']!r}"
        )
        assert trend["review_status"]
        assert isinstance(trend["claims_allowed"], bool)
        assert trend["academia_signal"]
        assert trend["industrial_lab_signal"]
        assert trend["industry_signal"]
        assert trend["gap_diagnosis"]
        assert trend["plain_answer"]
        assert isinstance(trend["course_anchors"], list)


def test_constellation_index_deterministic_sha256() -> None:
    import hashlib

    on_disk = json.loads(GENERATED_JSON.read_text(encoding="utf-8"))
    assert re.fullmatch(r"[0-9a-f]{64}", on_disk["index_sha256"])

    payload_without_hash = {k: v for k, v in on_disk.items() if k != "index_sha256"}
    canonical = json.dumps(
        payload_without_hash,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    assert hashlib.sha256(canonical).hexdigest() == on_disk["index_sha256"]

    builder = _load_builder()
    if builder.TRENDS_DIR.is_dir():
        first = builder.build_index()
        second = builder.build_index()
        assert first["index_sha256"] == second["index_sha256"]
        assert on_disk["index_sha256"] == first["index_sha256"]
