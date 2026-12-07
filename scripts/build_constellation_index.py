#!/usr/bin/env python3
"""Compile the 93-trend Frontier Signal Atlas + 28-course Why-Ladder Constellation into a static JSON index."""
from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_PARENT = ROOT.parent
TRENDS_DIR = WORKSPACE_PARENT / "frontier-signal-atlas" / "analysis" / "trends"
OUT_JSON = ROOT / "apps" / "web" / "src" / "generated" / "constellation-index.json"

FUNDAMENTAL_LIMITS: tuple[str, ...] = (
    "information",
    "waiting_or_movement",
    "feedback_or_delay",
    "sample_support",
    "boundary_constraint",
    "incentive_or_proxy_gap",
)

COURSE_LABELS: dict[str, str] = {
    "ai-safety-mechanistic-interp-concepts-research": "AI Safety & Mechanistic Interp",
    "ammi-geometric-deep-learning-2022": "AMMI Geometric Deep Learning",
    "cmu-10714-deep-learning-systems-concepts-research": "CMU 10-714 Deep Learning Systems",
    "cmu-11768-ai-agents-concepts-research": "CMU 11-768 AI Agents",
    "cmu-mlip-ai-engineering-concepts-research": "CMU MLIP AI Engineering",
    "david-mackay-information-theory-concepts-research": "MacKay Information Theory",
    "eigensteve-concepts-research": "EigenSteve Dynamical Systems",
    "gravity-light-course-concepts-research": "Gravity & Light (GR / Differential Geometry)",
    "lmu-physics-course-concepts-research": "LMU Theoretical Physics",
    "mit-64210-robotic-manipulation-concepts-research": "MIT 6.4210 Robotic Manipulation",
    "mit-65840-distributed-systems-concepts-research": "MIT 6.5840 Distributed Systems",
    "mit-65940-efficient-ai-concepts-research": "MIT 6.5940 Efficient AI",
    "mit-68210-underactuated-robotics-concepts-research": "MIT 6.8210 Underactuated Robotics",
    "mit-6s184-flow-matching-diffusion-concepts-research": "MIT 6.S184 Flow Matching & Diffusion",
    "mit-game-theory-concepts-research": "MIT Game Theory",
    "mit-mmai-concepts-research": "MIT Multimodal AI (MMAI)",
    "rl-first-principles": "RL First Principles",
    "stanford-aa203-optimal-learning-control-concepts-research": "Stanford AA203 Optimal Control",
    "stanford-course-concepts-research": "Stanford ML / Systems Foundations",
    "stanford-cs146s-modern-software-dev-concepts-research": "Stanford CS146S Modern Software Dev",
    "stanford-cs149-parallel-computing-concepts-research": "Stanford CS149 Parallel Computing",
    "stanford-cs329a-self-improving-ai-agents-concepts-research": "Stanford CS329A Self-Improving Agents",
    "stanford-cs329h-human-preferences-concepts-research": "Stanford CS329H Human Preferences",
    "stanford-cs336-lm-from-scratch-concepts-research": "Stanford CS336 LM from Scratch",
    "stanford-ee364a-convex-optimization-concepts-research": "Stanford EE364A Convex Optimization",
    "statistical-rethinking-2026-concepts-research": "Statistical Rethinking 2026",
    "topology-geometry-course-concepts-research": "Topology & Geometry",
    "upenn-cis6280-world-models-concepts-research": "UPenn CIS 6280 World Models",
}


def _course_label(slug: str) -> str:
    if slug in COURSE_LABELS:
        return COURSE_LABELS[slug]
    cleaned = slug.replace("-concepts-research", "").replace("-", " ").strip()
    return cleaned.title()


def _extract_course_anchors(raw_anchors: Any) -> list[str]:
    if not isinstance(raw_anchors, list):
        return []
    anchors: list[str] = []
    seen: set[str] = set()
    for item in raw_anchors:
        if isinstance(item, str):
            val = item.strip()
        elif isinstance(item, dict):
            repo = str(item.get("repo", "")).strip()
            path = str(item.get("path", "")).strip()
            val = f"{repo}/{path}" if repo and path else (repo or path)
        else:
            continue
        if val and val not in seen:
            seen.add(val)
            anchors.append(val)
    return anchors


def _collect_trends(trends_dir: Path = TRENDS_DIR) -> list[dict[str, Any]]:
    trends: list[dict[str, Any]] = []
    if not trends_dir.is_dir():
        return trends
    for fp in sorted(trends_dir.glob("*.json")):
        raw = json.loads(fp.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            continue
        wl = raw.get("why_ladder") if isinstance(raw.get("why_ladder"), dict) else {}
        tl = raw.get("three_lenses") if isinstance(raw.get("three_lenses"), dict) else {}
        mml = raw.get("mml") if isinstance(raw.get("mml"), dict) else {}
        l1 = mml.get("layer_1") if isinstance(mml.get("layer_1"), dict) else {}
        l3 = mml.get("layer_3") if isinstance(mml.get("layer_3"), dict) else {}

        limit = str(wl.get("fundamental_limit") or raw.get("fundamental_limit") or "").strip()
        trends.append(
            {
                "id": str(raw.get("id", f"trend:{fp.stem}")),
                "slug": str(raw.get("slug", fp.stem)),
                "theme_id": str(raw.get("theme_id", "uncategorized")),
                "title": str(raw.get("title", fp.stem)),
                "maturity": str(raw.get("maturity", "unknown")),
                "fundamental_limit": limit,
                "source_repo": str(raw.get("source_repo", "")),
                "source_sha256": str(raw.get("source_sha256", ""))[:64],
                "review_status": str(raw.get("review_status", "draft_awaiting_meaning_review")),
                "claims_allowed": bool(raw.get("claims_allowed", False)),
                "academia_signal": str(tl.get("academia_signal", "")),
                "industrial_lab_signal": str(tl.get("industrial_lab_signal", "")),
                "industry_signal": str(tl.get("industry_signal", "")),
                "gap_diagnosis": str(tl.get("gap_diagnosis", "")),
                "plain_answer": str(l1.get("layer_1_plain_answer", "")),
                "course_anchors": _extract_course_anchors(l3.get("course_anchors", [])),
            }
        )
    trends.sort(key=lambda t: t["slug"])
    return trends


def _collect_course_briefs(
    workspace_parent: Path = WORKSPACE_PARENT,
) -> tuple[list[dict[str, Any]], Counter[str], dict[str, set[str]], int]:
    courses: list[dict[str, Any]] = []
    limit_brief_counts: Counter[str] = Counter()
    limit_courses: dict[str, set[str]] = defaultdict(set)
    total_briefs = 0

    if not workspace_parent.is_dir():
        return courses, limit_brief_counts, limit_courses, total_briefs

    for repo_dir in sorted(workspace_parent.iterdir()):
        if not repo_dir.is_dir():
            continue
        wl_dir = repo_dir / "analysis" / "why-ladder"
        if not wl_dir.is_dir():
            continue

        course_brief_count = 0
        course_limits: set[str] = set()
        for fp in sorted(wl_dir.rglob("*.json")):
            try:
                raw = json.loads(fp.read_text(encoding="utf-8"))
            except Exception:
                continue
            if not isinstance(raw, dict):
                continue
            wl = raw.get("why_ladder") if isinstance(raw.get("why_ladder"), dict) else {}
            limit = str(wl.get("fundamental_limit") or raw.get("fundamental_limit") or "").strip()
            if not limit:
                continue
            course_brief_count += 1
            total_briefs += 1
            limit_brief_counts[limit] += 1
            course_limits.add(limit)
            limit_courses[limit].add(repo_dir.name)

        if course_brief_count > 0:
            courses.append(
                {
                    "slug": repo_dir.name,
                    "label": _course_label(repo_dir.name),
                    "brief_count": course_brief_count,
                    "limits": sorted(course_limits),
                }
            )

    courses.sort(key=lambda c: (-c["brief_count"], c["slug"]))
    return courses, limit_brief_counts, limit_courses, total_briefs


def build_index(
    trends_dir: Path = TRENDS_DIR,
    workspace_parent: Path = WORKSPACE_PARENT,
) -> dict[str, Any]:
    trends = _collect_trends(trends_dir)
    courses, limit_brief_counts, limit_courses, total_briefs = _collect_course_briefs(workspace_parent)

    theme_counts: Counter[str] = Counter(t["theme_id"] for t in trends)
    themes = [
        {"theme_id": theme_id, "count": count}
        for theme_id, count in sorted(theme_counts.items(), key=lambda kv: (-kv[1], kv[0]))
    ]

    trend_limit_counts: Counter[str] = Counter(t["fundamental_limit"] for t in trends)
    fundamental_limits = [
        {
            "limit": limit,
            "trend_count": trend_limit_counts.get(limit, 0),
            "brief_count": limit_brief_counts.get(limit, 0),
            "courses": sorted(limit_courses.get(limit, set())),
        }
        for limit in FUNDAMENTAL_LIMITS
    ]

    payload: dict[str, Any] = {
        "schema_version": "1.0.0",
        "evidence_class": "repository_local_only",
        "external_m5_acceptance": "not_established",
        "total_trends": len(trends),
        "total_courses": len(courses),
        "total_constellation_briefs": total_briefs,
        "themes": themes,
        "fundamental_limits": fundamental_limits,
        "courses": courses,
        "trends": trends,
    }
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    payload["index_sha256"] = hashlib.sha256(canonical).hexdigest()
    return payload


def main() -> int:
    payload = build_index()
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    # Compact JSON keeps the frontend bundle lean (<300 KB) while remaining deterministic.
    rendered = json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n"
    OUT_JSON.write_text(rendered, encoding="utf-8")
    size_kb = OUT_JSON.stat().st_size / 1024
    print(
        f"Wrote {OUT_JSON.relative_to(ROOT)} "
        f"({size_kb:.1f} KB | trends={payload['total_trends']}, "
        f"courses={payload['total_courses']}, "
        f"briefs={payload['total_constellation_briefs']}, "
        f"sha256={payload['index_sha256'][:12]})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
