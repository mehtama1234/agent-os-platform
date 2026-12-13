"""Permanent CI content-quality gate for MML briefs and Frontier Signal Atlas trends (ADR-268)."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KNOWLEDGE_INDEX_JSON = ROOT / "apps" / "web" / "src" / "generated" / "knowledge-index.json"
CONSTELLATION_INDEX_JSON = ROOT / "apps" / "web" / "src" / "generated" / "constellation-index.json"

FUNDAMENTAL_LIMITS = {
    "information",
    "waiting_or_movement",
    "feedback_or_delay",
    "sample_support",
    "boundary_constraint",
    "incentive_or_proxy_gap",
}

WHY_LADDER_RUNGS = (
    "what_changed",
    "why_it_helps",
    "why_that_matters",
    "simple_picture",
    "disproof_test",
)

THREE_LENS_FIELDS = (
    "academia_signal",
    "industrial_lab_signal",
    "industry_signal",
    "gap_diagnosis",
)

MARKETING_CLICHES = (
    "revolutionary",
    "paradigm shift",
    "state-of-the-art",
    "holistic",
    "unlocks",
    "seamless",
    "game-changer",
    "synergy",
    "cutting-edge",
    "next-generation",
)

CIRCULAR_RESULT_WORDS = (
    "more robust",
    "more efficient",
    "works better",
    "better performance",
    "higher accuracy",
    "more scalable",
)


def _find_forbidden_phrases(text: str, phrases: tuple[str, ...]) -> list[str]:
    lowered = text.lower()
    hits: list[str] = []
    for phrase in phrases:
        pattern = r"\b" + re.escape(phrase.lower()) + r"\b"
        if re.search(pattern, lowered):
            hits.append(phrase)
    return hits


def _load_json(path: Path) -> dict:
    assert path.is_file(), f"Missing generated index: {path}"
    return json.loads(path.read_text(encoding="utf-8"))


def test_mml_briefs_layer1_no_marketing_cliches() -> None:
    data = _load_json(KNOWLEDGE_INDEX_JSON)
    packets = data["packets"]
    assert len(packets) == 43

    violations: list[str] = []
    for p in packets:
        l1 = p.get("layer_1", {})
        for field in ("question", "plain_answer"):
            text = str(l1.get(field, ""))
            hits = _find_forbidden_phrases(text, MARKETING_CLICHES)
            if hits:
                violations.append(f"{p['course']}/{p['slug']} layer_1.{field}: {hits}")

    assert not violations, "Marketing clichés found in MML Layer 1:\n" + "\n".join(violations)


def test_mml_briefs_why_it_helps_no_circular_result_words() -> None:
    data = _load_json(KNOWLEDGE_INDEX_JSON)
    packets = data["packets"]
    assert len(packets) == 43

    violations: list[str] = []
    for p in packets:
        why_it_helps = str(p.get("why_ladder", {}).get("why_it_helps", ""))
        hits = _find_forbidden_phrases(why_it_helps, CIRCULAR_RESULT_WORDS)
        if hits:
            violations.append(f"{p['course']}/{p['slug']} why_ladder.why_it_helps: {hits}")

    assert not violations, "Circular result-words found in why_it_helps:\n" + "\n".join(violations)


def test_mml_briefs_everyday_words_populated() -> None:
    data = _load_json(KNOWLEDGE_INDEX_JSON)
    packets = data["packets"]
    assert len(packets) == 43

    violations: list[str] = []
    for p in packets:
        words = p.get("layer_1", {}).get("everyday_words", [])
        clean_words = [str(w).strip() for w in words if str(w).strip()]
        if len(clean_words) < 3:
            violations.append(
                f"{p['course']}/{p['slug']}: expected >= 3 everyday_words, got {len(clean_words)} ({clean_words!r})"
            )

    assert not violations, "Missing or insufficient everyday_words:\n" + "\n".join(violations)


def test_mml_briefs_complete_five_rung_why_ladder_and_limit() -> None:
    data = _load_json(KNOWLEDGE_INDEX_JSON)
    packets = data["packets"]
    assert len(packets) == 43

    violations: list[str] = []
    for p in packets:
        limit = p.get("fundamental_limit")
        if limit not in FUNDAMENTAL_LIMITS:
            violations.append(f"{p['course']}/{p['slug']}: invalid fundamental_limit={limit!r}")
        wl = p.get("why_ladder", {})
        for rung in WHY_LADDER_RUNGS:
            val = str(wl.get(rung, "")).strip()
            if len(val) < 20:
                violations.append(
                    f"{p['course']}/{p['slug']} why_ladder.{rung}: length {len(val)} < 20"
                )

    assert not violations, "Incomplete Why-Ladder rungs or invalid limit:\n" + "\n".join(violations)


def test_constellation_trends_plain_answer_no_cliches_or_circular_words() -> None:
    data = _load_json(CONSTELLATION_INDEX_JSON)
    trends = data["trends"]
    assert len(trends) >= 95

    forbidden = MARKETING_CLICHES + CIRCULAR_RESULT_WORDS
    violations: list[str] = []
    for t in trends:
        plain_answer = str(t.get("plain_answer", ""))
        assert plain_answer.strip(), f"Empty plain_answer for trend {t.get('slug')}"
        hits = _find_forbidden_phrases(plain_answer, forbidden)
        if hits:
            violations.append(f"{t.get('slug')} plain_answer: {hits}")

    assert not violations, (
        "Marketing clichés or circular result-words found in Frontier Signal Atlas trends:\n"
        + "\n".join(violations)
    )


def test_constellation_trends_complete_three_lenses() -> None:
    data = _load_json(CONSTELLATION_INDEX_JSON)
    trends = data["trends"]
    assert len(trends) >= 95

    violations: list[str] = []
    for t in trends:
        for field in THREE_LENS_FIELDS:
            val = str(t.get(field, "")).strip()
            if not val:
                violations.append(f"{t.get('slug')}: empty {field}")

    assert not violations, "Missing 3-Lens fields in Frontier Signal Atlas trends:\n" + "\n".join(
        violations
    )
