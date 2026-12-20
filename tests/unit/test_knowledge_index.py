"""Unit tests for the static 5-course knowledge index builder (ADR-263)."""
from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILDER_PATH = ROOT / "scripts" / "build_knowledge_index.py"
GENERATED_JSON = ROOT / "apps" / "web" / "src" / "generated" / "knowledge-index.json"

EXPECTED_COURSES = {
    "cmu-11768",
    "stanford-cs146s",
    "stanford-cs329a",
    "stanford-cs329z",
    "google-advent-of-agents",
}

FUNDAMENTAL_LIMITS = {
    "information",
    "waiting_or_movement",
    "feedback_or_delay",
    "sample_support",
    "boundary_constraint",
    "incentive_or_proxy_gap",
}


def _load_builder():
    spec = importlib.util.spec_from_file_location("build_knowledge_index", BUILDER_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_build_index_counts_and_courses() -> None:
    builder = _load_builder()
    idx = builder.build_index()

    course_slugs = {c["slug"] for c in idx["courses"]}
    assert course_slugs == EXPECTED_COURSES
    assert len(idx["courses"]) == 5

    assert idx["total_packets"] == 47
    assert len(idx["packets"]) == 47
    cmu = idx.get("cmu_curriculum", {})
    assert len(cmu.get("assignments", [])) == 4
    assert len(cmu.get("lectures", [])) == 23

    assert idx["total_labs"] == 36
    assert len(idx["labs"]) == 36
    assert all(c["lab_count"] > 0 for c in idx["courses"])


def test_build_index_honesty_labels_and_schema() -> None:
    builder = _load_builder()
    idx = builder.build_index()

    assert idx["schema_version"] == "knowledge-library/v1"
    assert idx["evidence_class"] == "repository_local_only"
    assert idx["external_m5_acceptance"] == "not_established"


def test_build_index_durable_laws_structure() -> None:
    builder = _load_builder()
    idx = builder.build_index()

    durable_laws = idx["durable_laws"]
    assert isinstance(durable_laws, dict)
    assert len(durable_laws) > 0
    for key in ("durable_law", "active_systems_moat", "temporary_harness_patch"):
        assert key in durable_laws
        assert isinstance(durable_laws[key], list)


def test_build_index_deterministic_sha256() -> None:
    builder = _load_builder()
    first = builder.build_index()
    second = builder.build_index()

    sha1 = first["index_sha256"]
    sha2 = second["index_sha256"]
    assert re.fullmatch(r"[0-9a-f]{64}", sha1)
    assert sha1 == sha2

    if GENERATED_JSON.is_file():
        on_disk = json.loads(GENERATED_JSON.read_text(encoding="utf-8"))
        assert on_disk["index_sha256"] == sha1


def test_packets_and_labs_have_required_first_principles_fields() -> None:
    builder = _load_builder()
    idx = builder.build_index()

    for packet in idx["packets"]:
        assert packet["fundamental_limit"] in FUNDAMENTAL_LIMITS
        assert packet["plane"].startswith("Plane ")
        assert isinstance(packet["claims_allowed"], bool)
        assert packet["review_status"]
        wl = packet["why_ladder"]
        for rung in (
            "what_changed",
            "why_it_helps",
            "why_that_matters",
            "simple_picture",
            "disproof_test",
        ):
            assert rung in wl

    for lab in idx["labs"]:
        assert lab["lab_id"]
        assert lab["fundamental_limit"] in FUNDAMENTAL_LIMITS
        assert lab["takeaway"]
        assert isinstance(lab["metrics"], dict)
