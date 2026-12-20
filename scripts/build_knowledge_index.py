#!/usr/bin/env python3
"""Compile all 5 curated agentic courses in knowledge/ + durable laws into a static JSON index for /library."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
KNOWLEDGE_DIR = ROOT / "knowledge"
DURABLE_LAWS_MD = ROOT / "docs" / "vision" / "durable-laws-vs-hacks.md"
OUT_JSON = ROOT / "apps" / "web" / "src" / "generated" / "knowledge-index.json"

COURSE_META: dict[str, dict[str, str]] = {
    "cmu-11768": {
        "slug": "cmu-11768",
        "name": "CMU 11-768: AI Agents",
        "term": "Fall 2026",
        "instructors": "Graham Neubig & Daniel Fried",
        "plane_focus": "Planes 1–3 · Agents, Sandboxes & Async RL",
    },
    "stanford-cs146s": {
        "slug": "stanford-cs146s",
        "name": "Stanford CS146S: Modern Software Dev",
        "term": "Fall 2026",
        "instructors": "Stanford CS",
        "plane_focus": "Planes 1 & 4 · Software Factories & MCP",
    },
    "stanford-cs329a": {
        "slug": "stanford-cs329a",
        "name": "Stanford CS329A: Self-Improving Agents",
        "term": "2026",
        "instructors": "Stanford CS",
        "plane_focus": "Planes 2 & 3 · Process Supervision & Verifiers",
    },
    "stanford-cs329z": {
        "slug": "stanford-cs329z",
        "name": "Stanford CS329Z: Engineering AI Agents",
        "term": "Fall 2026",
        "instructors": "Diyi Yang, Michael Ryan & John Yang",
        "plane_focus": "Planes 1–4 · Harnesses, GEPA, 4-Tuple Evals & Privacy",
    },
    "google-advent-of-agents": {
        "slug": "google-advent-of-agents",
        "name": "Google Cloud Advent of Agents (S1–S4)",
        "term": "Dec 2025 – Dec 2026",
        "instructors": "Google Cloud DevRel (91 Days)",
        "plane_focus": "Planes 1–4 · ADK, WebMCP, A2A, A2UI & 3-Tier Pyramid",
    },
}

LIMIT_TO_PLANE: dict[str, str] = {
    "boundary_constraint": "Plane 1 · Execution & Security",
    "waiting_or_movement": "Plane 1 · Execution & Context",
    "incentive_or_proxy_gap": "Plane 2 · Verification & Evals",
    "information": "Plane 2 · Grounding & Memory",
    "sample_support": "Plane 3 · Self-Improving Flywheel",
    "feedback_or_delay": "Plane 4 · Trust & Human Control",
}


def _collect_mml_packets() -> list[dict[str, Any]]:
    packets: list[dict[str, Any]] = []
    for course_slug, meta in COURSE_META.items():
        cdir = KNOWLEDGE_DIR / course_slug
        if not cdir.is_dir():
            continue
        candidates = sorted(cdir.glob("mml/*.json")) + sorted(cdir.glob("*.json"))
        seen: set[Path] = set()
        for fp in candidates:
            if fp in seen or fp.name == "manifest.json":
                continue
            seen.add(fp)
            try:
                raw = json.loads(fp.read_text(encoding="utf-8"))
            except Exception:
                continue
            if not isinstance(raw, dict) or "why_ladder" not in raw:
                continue
            wl = raw.get("why_ladder", {})
            mml = raw.get("mml") if isinstance(raw.get("mml"), dict) else {}
            mml_fallback = mml if mml else raw
            l1 = mml.get("layer_1") if isinstance(mml.get("layer_1"), dict) else mml_fallback
            l2 = mml.get("layer_2") if isinstance(mml.get("layer_2"), dict) else mml_fallback
            l3 = mml.get("layer_3") if isinstance(mml.get("layer_3"), dict) else mml_fallback
            raw_everyday_words = (
                l1.get("everyday_words")
                or mml.get("everyday_words")
                or raw.get("everyday_words")
                or []
            )
            limit = str(wl.get("fundamental_limit", "information"))
            transfer = l2.get("transfer", {}) if isinstance(l2.get("transfer"), dict) else {}
            rubric = (
                transfer.get("rubric")
                if isinstance(transfer.get("rubric"), dict)
                else (l2.get("rubric") if isinstance(l2.get("rubric"), dict) else {})
            )
            ev = l3.get("evidence", {}) if isinstance(l3.get("evidence"), dict) else {}
            prov = raw.get("provenance", {}) if isinstance(raw.get("provenance"), dict) else {}
            packets.append(
                {
                    "id": str(raw.get("id", fp.stem)),
                    "slug": fp.stem,
                    "course": course_slug,
                    "course_name": meta["name"],
                    "title": str(raw.get("title", fp.stem)),
                    "fundamental_limit": limit,
                    "plane": LIMIT_TO_PLANE.get(limit, "Plane 1 · Execution & Security"),
                    "review_status": str(raw.get("review_status", "draft_awaiting_meaning_review")),
                    "claims_allowed": bool(raw.get("claims_allowed", False)),
                    "source_sha256": str(
                        raw.get("source_sha256")
                        or ev.get("source_sha256")
                        or prov.get("source_sha256", "")
                    )[:64],
                    "why_ladder": {
                        "what_changed": str(wl.get("what_changed", "")),
                        "why_it_helps": str(wl.get("why_it_helps", "")),
                        "why_that_matters": str(wl.get("why_that_matters", "")),
                        "simple_picture": str(wl.get("simple_picture", "")),
                        "disproof_test": str(wl.get("disproof_test", "")),
                    },
                    "layer_1": {
                        "question": str(l1.get("question_and_purpose", "")),
                        "everyday_words": [str(w) for w in raw_everyday_words],
                        "plain_answer": str(l1.get("layer_1_plain_answer", "")),
                        "answer_changing_condition": str(l1.get("answer_changing_condition", "")),
                    },
                    "layer_2": {
                        "familiar_situation": str(l2.get("familiar_situation", "")),
                        "what_analogy_does_not_preserve": str(l2.get("what_analogy_does_not_preserve", "")),
                        "transfer_prompt": str(transfer.get("prompt") or transfer.get("unfamiliar_puzzle", "")),
                        "rubric": {
                            "strong": str(rubric.get("strong", "")),
                            "partial": str(rubric.get("partial", "")),
                            "misconception": str(rubric.get("misconception", "")),
                        },
                    },
                    "layer_3": {
                        "precise_terms": [
                            {
                                "term": str(t.get("term", "")),
                                "plain_anchor": str(t.get("plain_anchor", "")),
                                "role": str(t.get("role", "")),
                            }
                            for t in l3.get("precise_terms", [])
                            if isinstance(t, dict)
                        ],
                        "scope_limits": str(
                            ev.get("evidence_boundaries")
                            or ev.get("scope_limits", "")
                        ),
                    },
                }
            )
    return packets


def _collect_labs() -> list[dict[str, Any]]:
    labs: list[dict[str, Any]] = []
    for course_slug, meta in COURSE_META.items():
        fp = KNOWLEDGE_DIR / course_slug / "data" / "exports" / "lab-verification-results.json"
        if not fp.is_file():
            continue
        raw = json.loads(fp.read_text(encoding="utf-8"))
        entries = (
            raw.get("results") or raw.get("labs")
            if isinstance(raw, dict)
            else raw
        )
        if not isinstance(entries, list):
            continue
        for item in entries:
            if not isinstance(item, dict):
                continue
            labs.append(
                {
                    "lab_id": str(item.get("lab_id", "")),
                    "course": course_slug,
                    "course_name": meta["name"],
                    "topic": str(item.get("topic", "")),
                    "fundamental_limit": str(item.get("fundamental_limit", "")),
                    "takeaway": str(item.get("takeaway", "")),
                    "metrics": item.get("metrics", {}),
                }
            )
    return labs


def _collect_durable_laws() -> dict[str, list[dict[str, str]]]:
    buckets: dict[str, list[dict[str, str]]] = {
        "durable_law": [],
        "active_systems_moat": [],
        "temporary_harness_patch": [],
    }
    if not DURABLE_LAWS_MD.is_file():
        return buckets
    text = DURABLE_LAWS_MD.read_text(encoding="utf-8")
    current_bucket = "durable_law"
    for line in text.splitlines():
        lower = line.lower()
        if line.startswith("## "):
            if "durable" in lower:
                current_bucket = "durable_law"
            elif "moat" in lower or "systems" in lower:
                current_bucket = "active_systems_moat"
            elif "temporary" in lower or "hack" in lower or "patch" in lower:
                current_bucket = "temporary_harness_patch"
            continue
        m = re.match(r"^\s*[-*]\s+\*\*(.+?)\*\*[:\s—–-]+(.+)$", line)
        if m:
            buckets[current_bucket].append(
                {
                    "title": m.group(1).strip(),
                    "detail": m.group(2).strip(),
                    "category": current_bucket,
                }
            )
    return buckets


def _load_cmu_curriculum() -> dict[str, Any]:
    fp = KNOWLEDGE_DIR / "cmu-11768" / "curriculum.json"
    if not fp.is_file():
        return {"assignments": [], "lectures": [], "grading": {}}
    raw = json.loads(fp.read_text(encoding="utf-8"))
    return raw if isinstance(raw, dict) else {"assignments": [], "lectures": [], "grading": {}}


def _load_conference_deck() -> dict[str, Any]:
    fp = KNOWLEDGE_DIR / "cmu-11768" / "conference-deck.json"
    if not fp.is_file():
        return {"title": "", "subtitle": "", "total_slides": 0, "slides": []}
    raw = json.loads(fp.read_text(encoding="utf-8"))
    return raw if isinstance(raw, dict) else {"title": "", "subtitle": "", "total_slides": 0, "slides": []}


def build_index() -> dict[str, Any]:
    packets = _collect_mml_packets()
    labs = _collect_labs()
    laws = _collect_durable_laws()
    cmu_curriculum = _load_cmu_curriculum()
    conference_deck = _load_conference_deck()
    courses = []
    for slug, meta in COURSE_META.items():
        c_packets = [p for p in packets if p["course"] == slug]
        c_labs = [l for l in labs if l["course"] == slug]
        courses.append(
            {
                **meta,
                "packet_count": len(c_packets),
                "lab_count": len(c_labs),
            }
        )
    payload: dict[str, Any] = {
        "schema_version": "knowledge-library/v1",
        "evidence_class": "repository_local_only",
        "external_m5_acceptance": "not_established",
        "courses": courses,
        "total_packets": len(packets),
        "total_labs": len(labs),
        "packets": packets,
        "labs": labs,
        "durable_laws": laws,
        "cmu_curriculum": cmu_curriculum,
        "conference_deck": conference_deck,
    }
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    payload["index_sha256"] = hashlib.sha256(canonical).hexdigest()
    return payload


def main() -> int:
    payload = build_index()
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    cmu_lecs = len(payload.get("cmu_curriculum", {}).get("lectures", []))
    cmu_asgns = len(payload.get("cmu_curriculum", {}).get("assignments", []))
    deck_slides = len(payload.get("conference_deck", {}).get("slides", []))
    print(
        f"Built {OUT_JSON.relative_to(ROOT)}: "
        f"{len(payload['courses'])} courses, {payload['total_packets']} MML briefs, "
        f"{payload['total_labs']} Zero-GPU labs, {cmu_lecs} CMU lectures, {cmu_asgns} assignments, "
        f"{deck_slides} conference slides, sha256={payload['index_sha256'][:12]}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
