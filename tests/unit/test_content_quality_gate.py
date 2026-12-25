"""Permanent CI content-quality gate for MML briefs and Frontier Signal Atlas trends (ADR-268)."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KNOWLEDGE_INDEX_JSON = ROOT / "apps" / "web" / "src" / "generated" / "knowledge-index.json"
CONSTELLATION_INDEX_JSON = ROOT / "apps" / "web" / "src" / "generated" / "constellation-index.json"
SOTA_RESEARCH_MAP_JSON = ROOT / "apps" / "web" / "src" / "generated" / "sota-research-map.json"

SOTA_VALID_PLANES = {"Plane 1", "Plane 2", "Plane 3", "Plane 4"}
SOTA_VALID_MATURITIES = {"systems_moat", "inflecting", "open_bottleneck"}
SOTA_VALID_JUMP_TABS = {"briefs", "playground", "atlas", "laws", "guide"}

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
    assert len(packets) == 47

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
    assert len(packets) == 47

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
    assert len(packets) == 47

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
    assert len(packets) == 47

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


def test_sota_research_map_structure_and_provenance() -> None:
    data = _load_json(SOTA_RESEARCH_MAP_JSON)
    assert data.get("schema_version") == "1.0.0"
    assert data.get("evidence_class") == "repository_local_only"
    assert data.get("external_m5_acceptance") == "not_established"
    assert str(data.get("title", "")).strip()

    pillars = data.get("pillars", [])
    assert len(pillars) == 9, f"Expected 9 pillars, got {len(pillars)}"

    expected_numbers = [f"{i:02d}" for i in range(1, 10)]
    actual_numbers = [p.get("number") for p in pillars]
    assert actual_numbers == expected_numbers, (
        f"Expected pillar numbers {expected_numbers}, got {actual_numbers}"
    )

    pillar_ids: set[str] = set()
    subtopic_ids: set[str] = set()
    total_subtopics = 0

    for p in pillars:
        pid = str(p.get("id", "")).strip()
        assert pid and pid not in pillar_ids, f"Missing or duplicate pillar id: {pid!r}"
        pillar_ids.add(pid)
        assert str(p.get("title", "")).strip(), f"Empty title for pillar {pid}"
        assert p.get("plane") in SOTA_VALID_PLANES, f"Invalid plane for {pid}: {p.get('plane')!r}"
        assert str(p.get("summary", "")).strip(), f"Empty summary for pillar {pid}"

        subtopics = p.get("subtopics", [])
        assert len(subtopics) == 3, f"Pillar {pid}: expected 3 subtopics, got {len(subtopics)}"
        total_subtopics += len(subtopics)
        for st in subtopics:
            sid = str(st.get("id", "")).strip()
            assert sid and sid not in subtopic_ids, f"Missing or duplicate subtopic id: {sid!r}"
            subtopic_ids.add(sid)

    assert total_subtopics == 27, f"Expected 27 subtopics, got {total_subtopics}"


def test_sota_research_map_subtopics_complete_and_valid() -> None:
    data = _load_json(SOTA_RESEARCH_MAP_JSON)
    violations: list[str] = []

    for p in data["pillars"]:
        for st in p["subtopics"]:
            sid = st.get("id", "<missing>")
            if not str(st.get("title", "")).strip():
                violations.append(f"{sid}: empty title")

            why_q = str(st.get("deep_why_question", "")).strip()
            if not why_q or not why_q.endswith("?"):
                violations.append(f"{sid}: deep_why_question must be non-empty and end with '?'")

            if st.get("fundamental_limit") not in FUNDAMENTAL_LIMITS:
                violations.append(
                    f"{sid}: invalid fundamental_limit={st.get('fundamental_limit')!r}"
                )

            if st.get("maturity") not in SOTA_VALID_MATURITIES:
                violations.append(f"{sid}: invalid maturity={st.get('maturity')!r}")

            if not str(st.get("research_problem", "")).strip():
                violations.append(f"{sid}: empty research_problem")

            approaches = st.get("solution_approaches", [])
            clean_approaches = [str(a).strip() for a in approaches if str(a).strip()]
            if len(clean_approaches) < 2:
                violations.append(
                    f"{sid}: expected >= 2 non-empty solution_approaches, got {len(clean_approaches)}"
                )

            if not str(st.get("what_still_fails", "")).strip():
                violations.append(f"{sid}: empty what_still_fails")

            controls = st.get("platform_controls", [])
            clean_controls = [str(c).strip() for c in controls if str(c).strip()]
            if not (1 <= len(clean_controls) <= 3):
                violations.append(
                    f"{sid}: expected 1-3 non-empty platform_controls, got {len(clean_controls)}"
                )

            if st.get("jump_tab") not in SOTA_VALID_JUMP_TABS:
                violations.append(f"{sid}: invalid jump_tab={st.get('jump_tab')!r}")

            if not str(st.get("jump_label", "")).strip():
                violations.append(f"{sid}: empty jump_label")

    assert not violations, "SOTA Research Map subtopic schema violations:\n" + "\n".join(violations)


def test_sota_research_map_no_cliches_or_circular_words() -> None:
    data = _load_json(SOTA_RESEARCH_MAP_JSON)
    forbidden = MARKETING_CLICHES + CIRCULAR_RESULT_WORDS
    violations: list[str] = []

    top_title = str(data.get("title", ""))
    hits = _find_forbidden_phrases(top_title, forbidden)
    if hits:
        violations.append(f"title: {hits}")

    for p in data["pillars"]:
        pid = p.get("id", "<missing>")
        for field in ("title", "summary"):
            hits = _find_forbidden_phrases(str(p.get(field, "")), forbidden)
            if hits:
                violations.append(f"{pid}.{field}: {hits}")

        for st in p["subtopics"]:
            sid = st.get("id", "<missing>")
            for field in (
                "title",
                "deep_why_question",
                "research_problem",
                "what_still_fails",
                "jump_label",
            ):
                hits = _find_forbidden_phrases(str(st.get(field, "")), forbidden)
                if hits:
                    violations.append(f"{sid}.{field}: {hits}")

            for idx, approach in enumerate(st.get("solution_approaches", [])):
                hits = _find_forbidden_phrases(str(approach), forbidden)
                if hits:
                    violations.append(f"{sid}.solution_approaches[{idx}]: {hits}")

            for idx, control in enumerate(st.get("platform_controls", [])):
                hits = _find_forbidden_phrases(str(control), forbidden)
                if hits:
                    violations.append(f"{sid}.platform_controls[{idx}]: {hits}")

    assert not violations, (
        "Banned clichés or circular result-words found in sota-research-map.json:\n"
        + "\n".join(violations)
    )


def test_cmu_11768_curriculum_complete_and_clean() -> None:
    data = _load_json(KNOWLEDGE_INDEX_JSON)
    cmu = data.get("cmu_curriculum", {})
    assignments = cmu.get("assignments", [])
    lectures = cmu.get("lectures", [])
    assert len(assignments) == 4, f"Expected 4 CMU assignments/project, got {len(assignments)}"
    assert len(lectures) == 23, f"Expected 23 CMU technical lectures, got {len(lectures)}"

    cmu_mml_slugs = {
        p["slug"] for p in data.get("packets", []) if p.get("course") == "cmu-11768"
    }
    assert len(cmu_mml_slugs) == 12, f"Expected 12 CMU MML briefs, got {len(cmu_mml_slugs)}"

    forbidden = MARKETING_CLICHES + CIRCULAR_RESULT_WORDS
    violations: list[str] = []

    for asgn in assignments:
        aid = asgn.get("id", "<missing>")
        if asgn.get("mml_slug") not in cmu_mml_slugs:
            violations.append(f"assignment {aid}: unknown mml_slug={asgn.get('mml_slug')!r}")
        if asgn.get("fundamental_limit") not in FUNDAMENTAL_LIMITS:
            violations.append(f"assignment {aid}: invalid limit={asgn.get('fundamental_limit')!r}")
        hits = _find_forbidden_phrases(str(asgn.get("summary", "")), forbidden)
        if hits:
            violations.append(f"assignment {aid}.summary: {hits}")

    video_count = 0
    for lec in lectures:
        code = lec.get("code", "<missing>")
        if lec.get("video_url"):
            video_count += 1
        if lec.get("mml_slug") not in cmu_mml_slugs:
            violations.append(f"lecture {code}: unknown mml_slug={lec.get('mml_slug')!r}")
        if lec.get("fundamental_limit") not in FUNDAMENTAL_LIMITS:
            violations.append(f"lecture {code}: invalid limit={lec.get('fundamental_limit')!r}")
        why_q = str(lec.get("deep_why_question", "")).strip()
        if not why_q.endswith("?"):
            violations.append(f"lecture {code}: deep_why_question must end with '?'")
        for field in ("first_principles_takeaway", "deep_why_question"):
            hits = _find_forbidden_phrases(str(lec.get(field, "")), forbidden)
            if hits:
                violations.append(f"lecture {code}.{field}: {hits}")

    assert video_count >= 20, f"Expected >= 20 published YouTube lecture videos, got {video_count}"
    assert not violations, "CMU 11-768 curriculum quality gate violations:\n" + "\n".join(violations)


def test_cmu_deep_5_whys_and_conference_deck_quality_gate() -> None:
    data = _load_json(KNOWLEDGE_INDEX_JSON)
    cmu = data.get("cmu_curriculum", {})
    deck = data.get("conference_deck", {})
    public_dir = ROOT / "apps" / "web" / "public"
    forbidden = MARKETING_CLICHES + CIRCULAR_RESULT_WORDS
    violations: list[str] = []

    for group_name in ("assignments", "lectures"):
        for item in cmu.get(group_name, []):
            ident = item.get("id") or item.get("code") or "<missing>"
            for field in (
                "why_it_is_a_problem",
                "why_it_is_challenging",
                "why_it_works",
                "everyday_picture",
            ):
                val = str(item.get(field, "")).strip()
                if len(val) < 15:
                    violations.append(f"{group_name}/{ident}.{field}: missing or too short")
                hits = _find_forbidden_phrases(val, forbidden)
                if hits:
                    violations.append(f"{group_name}/{ident}.{field}: {hits}")

            five_whys = item.get("five_whys", [])
            if not isinstance(five_whys, list) or len(five_whys) != 5:
                violations.append(f"{group_name}/{ident}.five_whys: expected 5 steps")
            else:
                for idx, step in enumerate(five_whys):
                    hits = _find_forbidden_phrases(str(step), forbidden)
                    if hits:
                        violations.append(f"{group_name}/{ident}.five_whys[{idx}]: {hits}")

            ill = str(item.get("illustration_asset", "")).lstrip("/")
            if not ill or not (public_dir / ill).is_file():
                violations.append(f"{group_name}/{ident}.illustration_asset missing on disk: {ill!r}")

    slides = deck.get("slides", [])
    assert len(slides) == 16, f"Expected 16 conference slides, got {len(slides)}"
    for s in slides:
        snum = s.get("slide_number")
        for field in ("title", "headline_thesis", "deep_why_callout", "speaker_notes"):
            val = str(s.get(field, "")).strip()
            if not val:
                violations.append(f"slide {snum}.{field}: empty")
            hits = _find_forbidden_phrases(val, forbidden)
            if hits:
                violations.append(f"slide {snum}.{field}: {hits}")
        for idx, b in enumerate(s.get("bullets", [])):
            hits = _find_forbidden_phrases(str(b), forbidden)
            if hits:
                violations.append(f"slide {snum}.bullets[{idx}]: {hits}")
        ill = str(s.get("illustration_url") or "").lstrip("/")
        if ill and not (public_dir / ill).is_file():
            violations.append(f"slide {snum}.illustration_url missing on disk: {ill!r}")

    for doc_name in ("WHITEPAPER.md", "CONFERENCE_DECK.md"):
        doc_path = ROOT / "knowledge" / "cmu-11768" / doc_name
        assert doc_path.is_file(), f"Missing {doc_path}"
        hits = _find_forbidden_phrases(doc_path.read_text(encoding="utf-8"), forbidden)
        if hits:
            violations.append(f"{doc_name}: {hits}")

    for html_name in ("cmu-11768-conference-deck.html", "cmu-11768-whitepaper.html"):
        html_path = public_dir / "exports" / html_name
        assert html_path.is_file(), f"Missing standalone export: {html_path}"
        hits = _find_forbidden_phrases(html_path.read_text(encoding="utf-8"), forbidden)
        if hits:
            violations.append(f"exports/{html_name}: {hits}")

    assert not violations, "ADR-277 Deep 5-Whys / Whitepaper / Deck gate violations:\n" + "\n".join(violations)


def test_adr280_no_analogies_or_vague_buzzwords_in_flagship_writeups() -> None:
    """Permanent ADR-280/281 gate: flagship whitepaper, 16-slide deck, course guide, laws, and HTML exports stay direct and jargon-free."""
    banned_analogies_and_vague = (
        "imagine cooking",
        "windowless room",
        "relay team",
        "like a chef",
        "like a librarian",
        "like a factory",
        "leverage",
        "streamline",
        "empower",
    )
    raw_snake_case_limits = (
        "waiting_or_movement",
        "boundary_constraint",
        "incentive_or_proxy_gap",
        "sample_support",
        "feedback_or_delay",
    )
    reader_docs = [
        ROOT / "knowledge" / "cmu-11768" / "WHITEPAPER.md",
        ROOT / "knowledge" / "cmu-11768" / "CONFERENCE_DECK.md",
        ROOT / "knowledge" / "cmu-11768" / "conference-deck.json",
        ROOT / "knowledge" / "cmu-11768" / "LECTURES_AND_ASSIGNMENTS.md",
        ROOT / "knowledge" / "cmu-11768" / "papers" / "durable-laws-vs-hacks.md",
        ROOT / "apps" / "web" / "public" / "exports" / "cmu-11768-conference-deck.html",
        ROOT / "apps" / "web" / "public" / "exports" / "cmu-11768-whitepaper.html",
    ]
    violations: list[str] = []
    for path in reader_docs + [SOTA_RESEARCH_MAP_JSON]:
        text = path.read_text(encoding="utf-8")
        hits = _find_forbidden_phrases(text, banned_analogies_and_vague)
        if hits:
            violations.append(f"{path.relative_to(ROOT)} (analogy/vague): {hits}")
    for path in reader_docs:
        text = path.read_text(encoding="utf-8")
        hits = _find_forbidden_phrases(text, raw_snake_case_limits)
        if hits:
            violations.append(f"{path.relative_to(ROOT)} (raw snake_case): {hits}")
    assert not violations, "ADR-280/281 plain-language gate violations:\n" + "\n".join(violations)


def test_adr282_all_cmu_writeups_and_decks_pass_editorial_review() -> None:
    """Permanent ADR-282 gate: all 29 CMU Markdown writeups + 2 standalone HTML exports pass the 6-dimension editorial review."""
    import subprocess
    import sys

    script = ROOT / "scripts" / "review_writeups_and_decks.py"
    scorecard = ROOT / "knowledge" / "cmu-11768" / "EDITORIAL_REVIEW_SCORECARD.md"
    assert script.is_file(), f"Missing editorial review script: {script}"
    assert scorecard.is_file(), f"Missing editorial scorecard: {scorecard}"

    proc = subprocess.run(
        [sys.executable, str(script), "--json"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, (
        f"Editorial review failed (exit={proc.returncode}):\n{proc.stdout}\n{proc.stderr}"
    )
    results = json.loads(proc.stdout)
    assert len(results) == 31, f"Expected 31 reviewed CMU artifacts (29 MD + 2 HTML), got {len(results)}"
    failed = [r["rel_path"] for r in results if not r["passed"]]
    assert not failed, f"Editorial review failures: {failed}"


def test_adr283_all_five_courses_pass_bespoke_editorial_review() -> None:
    """Permanent ADR-283 gate: all 67 artifacts across all 5 courses pass editorial review & all 9 bespoke 2.5D illustrations exist."""
    import subprocess
    import sys

    script = ROOT / "scripts" / "review_writeups_and_decks.py"
    scorecard = ROOT / "knowledge" / "EDITORIAL_REVIEW_SCORECARD.md"
    assert scorecard.is_file(), f"Missing all-5-courses editorial scorecard: {scorecard}"

    proc = subprocess.run(
        [sys.executable, str(script), "--all-courses", "--json"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, (
        f"All-5-courses editorial review failed (exit={proc.returncode}):\n{proc.stdout}\n{proc.stderr}"
    )
    results = json.loads(proc.stdout)
    assert len(results) == 67, f"Expected 67 reviewed artifacts across all 5 courses, got {len(results)}"
    failed = [r["rel_path"] for r in results if not r["passed"]]
    assert not failed, f"All-5-courses editorial review failures: {failed}"

    illustrations_dir = ROOT / "apps" / "web" / "public" / "illustrations"
    expected_25d = (
        "big-picture-4plane-os-25d.jpg",
        "plane1-harness-sandbox-25d.jpg",
        "plane2-harbor-evals-25d.jpg",
        "plane3-scottyrl-flywheel-25d.jpg",
        "plane4-human-trust-25d.jpg",
        "cs329z-compound-ai-25d.jpg",
        "cs146s-software-factory-25d.jpg",
        "cs329a-verifier-compute-25d.jpg",
        "advent-protocols-mesh-25d.jpg",
    )
    missing = [name for name in expected_25d if not (illustrations_dir / name).is_file()]
    assert not missing, f"Missing bespoke 2.5D Coffee-Cream illustrations: {missing}"


def test_adr285_wave1_horizon_commercial_whitepaper_and_decks() -> None:
    """Permanent ADR-285 gate: all 9 Pillars & 27 Subtopics include 3-5yr future & commercial fields, and all 3 new Coffee-Cream exports exist and are clean."""
    data = _load_json(SOTA_RESEARCH_MAP_JSON)
    forbidden = MARKETING_CLICHES + CIRCULAR_RESULT_WORDS
    violations: list[str] = []

    for p in data["pillars"]:
        pid = p["id"]
        fut = p.get("future_3_to_5_years") or {}
        com = p.get("commercial_opportunity") or {}
        for k in ("near_term_2026_2027", "long_term_2028_2030"):
            val = str(fut.get(k, "")).strip()
            if len(val) < 20:
                violations.append(f"{pid}.future_3_to_5_years.{k}: missing or too short")
            hits = _find_forbidden_phrases(val, forbidden)
            if hits:
                violations.append(f"{pid}.future_3_to_5_years.{k}: {hits}")
        for k in ("who_buys", "business_value", "winning_product_shape", "durable_moat"):
            val = str(com.get(k, "")).strip()
            if len(val) < 15:
                violations.append(f"{pid}.commercial_opportunity.{k}: missing or too short")
            hits = _find_forbidden_phrases(val, forbidden)
            if hits:
                violations.append(f"{pid}.commercial_opportunity.{k}: {hits}")

        for st in p["subtopics"]:
            sid = st["id"]
            if len(str(st.get("why_it_is_hard", "")).strip()) < 15:
                violations.append(f"{sid}.why_it_is_hard: missing or too short")
            sfut = st.get("future_3_to_5_years") or {}
            scom = st.get("commercial_opportunity") or {}
            for k in ("near_term_2026_2027", "long_term_2028_2030"):
                val = str(sfut.get(k, "")).strip()
                if len(val) < 15:
                    violations.append(f"{sid}.future_3_to_5_years.{k}: missing or too short")
                hits = _find_forbidden_phrases(val, forbidden)
                if hits:
                    violations.append(f"{sid}.future_3_to_5_years.{k}: {hits}")
            for k in ("who_buys", "business_value", "winning_product_shape", "durable_moat"):
                val = str(scom.get(k, "")).strip()
                if len(val) < 15:
                    violations.append(f"{sid}.commercial_opportunity.{k}: missing or too short")
                hits = _find_forbidden_phrases(val, forbidden)
                if hits:
                    violations.append(f"{sid}.commercial_opportunity.{k}: {hits}")

    whitepaper_md = ROOT / "docs" / "ALL-9-FIELDS-WHITEPAPER.md"
    assert whitepaper_md.is_file(), f"Missing {whitepaper_md}"
    wp_text = whitepaper_md.read_text(encoding="utf-8")
    assert len(wp_text.split()) >= 5000, "Expected comprehensive All-9-Fields whitepaper (>= 5000 words)"
    hits = _find_forbidden_phrases(wp_text, forbidden)
    if hits:
        violations.append(f"docs/ALL-9-FIELDS-WHITEPAPER.md: {hits}")

    exports_dir = ROOT / "apps" / "web" / "public" / "exports"
    for name in (
        "agent-os-investor-deck.html",
        "agent-os-enterprise-deck.html",
        "all-9-fields-whitepaper.html",
    ):
        p = exports_dir / name
        assert p.is_file(), f"Missing Wave 1 standalone export: {p}"
        txt = p.read_text(encoding="utf-8")
        hits = _find_forbidden_phrases(txt, forbidden)
        if hits:
            violations.append(f"exports/{name}: {hits}")

    assert not violations, "ADR-285 Wave 1 gate violations:\n" + "\n".join(violations)


def test_guide_route_and_distributable_exports_intact() -> None:
    """Ensure the renamed /guide drawing-set route and all 5 distributable Coffee-Cream exports stay wired end-to-end."""
    required_files = (
        ROOT / "apps" / "web" / "src" / "Guide.tsx",
        ROOT / "apps" / "web" / "src" / "guide.css",
        ROOT / "apps" / "web" / "e2e" / "guide.spec.ts",
        ROOT / "apps" / "web" / "public" / "exports" / "agent-os-investor-deck.html",
        ROOT / "apps" / "web" / "public" / "exports" / "agent-os-enterprise-deck.html",
        ROOT / "apps" / "web" / "public" / "exports" / "cmu-11768-conference-deck.html",
        ROOT / "apps" / "web" / "public" / "exports" / "all-9-fields-whitepaper.html",
        ROOT / "apps" / "web" / "public" / "exports" / "cmu-11768-whitepaper.html",
    )
    missing = [str(p.relative_to(ROOT)) for p in required_files if not p.is_file()]
    assert not missing, f"Missing required Guide/export files: {missing}"


def test_adr288_startup_patent_whitespace_and_keynote_deck() -> None:
    """Permanent ADR-288 gate: 9 startup categories, 36 startups, 6 USPTO patent clusters, 6 new 2.5D illustrations, and 18-slide Keynote Deck."""
    landscape_json = ROOT / "apps" / "web" / "src" / "generated" / "startup-patent-landscape.json"
    landscape_md = ROOT / "docs" / "STARTUP-PATENT-WHITESPACE-LANDSCAPE.md"
    keynote_html = ROOT / "apps" / "web" / "public" / "exports" / "agent-os-state-of-field-startups-patents-deck.html"
    assert landscape_json.is_file(), f"Missing {landscape_json}"
    assert landscape_md.is_file(), f"Missing {landscape_md}"
    assert keynote_html.is_file(), f"Missing {keynote_html}"

    data = _load_json(landscape_json)
    assert len(data.get("categories", [])) == 9
    assert sum(len(c.get("startups", [])) for c in data["categories"]) == 36
    assert len(data.get("notable_patent_clusters", [])) == 6
    assert len(data.get("open_whitespace_bets", [])) == 6

    forbidden = MARKETING_CLICHES + CIRCULAR_RESULT_WORDS
    for path in (landscape_md, keynote_html):
        hits = _find_forbidden_phrases(path.read_text(encoding="utf-8"), forbidden)
        assert not hits, f"Editorial violation in {path.relative_to(ROOT)}: {hits}"

    ill_dir = ROOT / "apps" / "web" / "public" / "illustrations"
    for name in (
        "landscape-startup-ecosystem-25d.jpg",
        "landscape-patent-terrain-25d.jpg",
        "landscape-whitespace-canyon-25d.jpg",
        "landscape-research-to-startup-25d.jpg",
        "landscape-compounding-moat-25d.jpg",
        "landscape-2030-horizon-25d.jpg",
    ):
        assert (ill_dir / name).is_file(), f"Missing ADR-288 2.5D illustration: {name}"


def test_adr291_sense_to_silicon_design_system_and_standalone_headers() -> None:
    """Permanent ADR-291 gate: all 6 standalone exports embed Sense-to-Silicon fonts/palette, S2S AI hardware SVG, and standalone subheaders."""
    exports_dir = ROOT / "apps" / "web" / "public" / "exports"
    all_exports = (
        "agent-os-state-of-field-startups-patents-deck.html",
        "all-9-fields-whitepaper.html",
        "agent-os-investor-deck.html",
        "agent-os-enterprise-deck.html",
        "cmu-11768-conference-deck.html",
        "cmu-11768-whitepaper.html",
    )
    required_s2s_tokens = (
        "Fraunces",
        "Inter Tight",
        "JetBrains Mono",
        "data:font/woff2;base64,",
        "#f4ede1",
        "#fbf8f2",
        "#9b4019",
    )
    for name in all_exports:
        html = (exports_dir / name).read_text(encoding="utf-8")
        missing = [tok for tok in required_s2s_tokens if tok not in html]
        assert not missing, f"{name} missing Sense-to-Silicon tokens: {missing}"

    for hw_export in (
        "agent-os-state-of-field-startups-patents-deck.html",
        "all-9-fields-whitepaper.html",
    ):
        html = (exports_dir / hw_export).read_text(encoding="utf-8")
        assert "s2s-hw-hatch" in html, f"{hw_export} missing S2S AI hardware silicon diagram (s2s-hw-hatch)"

    wp_text = (ROOT / "docs" / "ALL-9-FIELDS-WHITEPAPER.md").read_text(encoding="utf-8")
    banned_template_subheaders = (
        "#### The Problem",
        "#### Why It Is Hard",
        "#### What Works Today",
        "#### What Still Breaks",
        "#### The Next Three to Five Years",
        "#### Where Businesses Win",
    )
    found_generic = [h for h in banned_template_subheaders if h in wp_text]
    assert not found_generic, f"Generic non-standalone subheaders found in ALL-9-FIELDS-WHITEPAPER.md: {found_generic}"


def test_adr292_markdown_first_single_source_and_recursive_audit() -> None:
    """Permanent ADR-292 gate: all flagship decks pull from canonical .md sources and 100% of reader-facing .md files pass recursive_editorial_audit.py."""
    import subprocess
    import sys

    canonical_deck_mds = (
        ROOT / "docs" / "decks" / "INVESTOR-PITCH-DECK.md",
        ROOT / "docs" / "decks" / "ENTERPRISE-ROLLOUT-DECK.md",
        ROOT / "docs" / "decks" / "STATE-OF-FIELD-STARTUPS-PATENTS-KEYNOTE.md",
        ROOT / "docs" / "ALL-9-FIELDS-WHITEPAPER.md",
        ROOT / "knowledge" / "cmu-11768" / "WHITEPAPER.md",
        ROOT / "knowledge" / "cmu-11768" / "CONFERENCE_DECK.md",
    )
    missing = [str(p.relative_to(ROOT)) for p in canonical_deck_mds if not p.is_file()]
    assert not missing, f"Missing canonical Markdown sources: {missing}"

    script = ROOT / "scripts" / "recursive_editorial_audit.py"
    proc = subprocess.run(
        [sys.executable, str(script), "--json"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"Recursive editorial audit failed:\n{proc.stdout}\n{proc.stderr}"
    payload = json.loads(proc.stdout)
    assert payload["total"] >= 149, f"Expected >= 149 audited Markdown files (ADR-293), got {payload['total']}"
    assert payload["failed"] == 0, f"Recursive editorial audit failures: {[r for r in payload['results'] if not r['passed']]}"


def test_adr294_insightful_headlines_zero_internal_numbers() -> None:
    """Permanent ADR-294 gate: flagship decks, whitepapers, authored Markdown headings, and core React UI pages contain zero internal numbering clichés."""
    from scripts.recursive_editorial_audit import discover_reader_markdown_files

    flagship_mds = (
        ROOT / "docs" / "decks" / "INVESTOR-PITCH-DECK.md",
        ROOT / "docs" / "decks" / "ENTERPRISE-ROLLOUT-DECK.md",
        ROOT / "docs" / "decks" / "STATE-OF-FIELD-STARTUPS-PATENTS-KEYNOTE.md",
        ROOT / "docs" / "ALL-9-FIELDS-WHITEPAPER.md",
        ROOT / "docs" / "EXECUTIVE-DECK.md",
        ROOT / "docs" / "EXECUTIVE-WHITEPAPER.md",
        ROOT / "knowledge" / "cmu-11768" / "WHITEPAPER.md",
        ROOT / "knowledge" / "cmu-11768" / "CONFERENCE_DECK.md",
    )
    banned_heading_re = re.compile(
        r"^(#{1,3})\s+((\d+(?:\.\d+)?[\.\):\s]|Slide\s+\d+|Layer\s+[123]|5-Rung|Pillar\s+\d+|Plane\s+\d+|Part\s+\d+|Frontier Source Digest\s+\d+|Chapter\s+\d+)\b.*)",
        re.I,
    )
    md_violations: list[str] = []
    for p in discover_reader_markdown_files():
        rel = str(p.resolve().relative_to(ROOT.resolve()))
        for lineno, line in enumerate(p.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            if banned_heading_re.match(line.strip()):
                md_violations.append(f"{rel}:{lineno}: {line.strip()}")
    assert not md_violations, "Mechanical numbered/template headings found in authored Markdown:\n" + "\n".join(md_violations[:30])

    flagship_banned_phrases = (
        "## Slide ",
        "12-Slide",
        "10-Slide",
        "16-Slide",
        "18-Slide",
        "All-9-Fields",
    )
    flagship_violations: list[str] = []
    for p in flagship_mds:
        text = p.read_text(encoding="utf-8")
        rel = str(p.relative_to(ROOT))
        for phrase in flagship_banned_phrases:
            if phrase in text:
                flagship_violations.append(f"{rel}: contains {phrase!r}")
    assert not flagship_violations, "Internal count clichés found in flagship decks/whitepapers:\n" + "\n".join(flagship_violations)

    core_ui_files = (
        ROOT / "apps" / "web" / "src" / "Landing.tsx",
        ROOT / "apps" / "web" / "src" / "CourseVisualsAndDeck.tsx",
        ROOT / "apps" / "web" / "src" / "PlatformBlueprint.tsx",
        ROOT / "apps" / "web" / "src" / "KnowledgeLibrary.tsx",
        ROOT / "apps" / "web" / "src" / "SotaResearchMap.tsx",
        ROOT / "apps" / "web" / "src" / "DecisionReplay.tsx",
    )
    ui_banned_phrases = (
        "01 / COMMUNITY",
        "02 / TEAM",
        "03 / ENTERPRISE",
        "01 — 04",
        "16-Slide Conference Deck",
        "12-Slide",
        "10-Slide",
        "18-Slide",
        "6 Fundamental Limits × 4 Agent OS Planes",
        "5-Course Bespoke Visual Atlas",
        "Layer 1: Plain Words",
        "Layer 2: Analogy & Transfer Quiz",
        "Layer 3: Formal Terms & Proof",
        "Plane 1 · Policy",
        "Plane 2 · Knowledge",
        "Plane 3 · Self-Improving",
        "Plane 4 · Telemetry",
        "SOTA Research Map (9 Pillars)",
        "ADR-259 ·",
    )
    ui_violations: list[str] = []
    for p in core_ui_files:
        text = p.read_text(encoding="utf-8")
        rel = str(p.relative_to(ROOT))
        for phrase in ui_banned_phrases:
            if phrase in text:
                ui_violations.append(f"{rel}: contains {phrase!r}")
    assert not ui_violations, "Internal numbering clichés found in core React UI pages:\n" + "\n".join(ui_violations)


def test_adr295_s2s_markdown_landing_and_all_eight_exports() -> None:
    """Permanent ADR-295 gate: Landing Page compiles from docs/LANDING-PAGE.md, style.css loads self-hosted S2S fonts, and all 8 flagship whitepapers/decks export in S2S style."""
    import hashlib

    landing_md = ROOT / "docs" / "LANDING-PAGE.md"
    landing_json = ROOT / "apps" / "web" / "src" / "generated" / "landing-content.json"
    assert landing_md.is_file(), "Missing canonical docs/LANDING-PAGE.md"
    assert landing_json.is_file(), "Missing compiled apps/web/src/generated/landing-content.json"

    expected_sha = hashlib.sha256(landing_md.read_text(encoding="utf-8").encode("utf-8")).hexdigest()[:16]
    compiled = json.loads(landing_json.read_text(encoding="utf-8"))
    assert compiled.get("source_sha256") == expected_sha, (
        "apps/web/src/generated/landing-content.json is out of sync with docs/LANDING-PAGE.md; "
        "run python3 scripts/build_landing_content.py"
    )

    style_css = (ROOT / "apps" / "web" / "src" / "style.css").read_text(encoding="utf-8")
    for token in (
        "fraunces-latin-400-normal.woff2",
        "inter-tight-latin-400-normal.woff2",
        "jetbrains-mono-latin-400-normal.woff2",
        "#f4ede1",
        "#fbf8f2",
        "#9b4019",
    ):
        assert token in style_css, f"apps/web/src/style.css missing Sense-to-Silicon token: {token}"

    landing_tsx = (ROOT / "apps" / "web" / "src" / "Landing.tsx").read_text(encoding="utf-8")
    for banned in ("01 / REQUEST", "02 / SUPERVISE", "03 / VERIFY", "01 — 03", "01 — 05"):
        assert banned not in landing_tsx, f"Landing.tsx still contains internal numbering cliché: {banned!r}"

    exports_dir = ROOT / "apps" / "web" / "public" / "exports"
    all_eight = (
        "all-9-fields-whitepaper.html",
        "agent-os-executive-whitepaper.html",
        "cmu-11768-whitepaper.html",
        "agent-os-state-of-field-startups-patents-deck.html",
        "agent-os-investor-deck.html",
        "agent-os-enterprise-deck.html",
        "agent-os-executive-deck.html",
        "cmu-11768-conference-deck.html",
    )
    for filename in all_eight:
        path = exports_dir / filename
        assert path.is_file(), f"Missing Sense-to-Silicon HTML export: {filename}"
        html = path.read_text(encoding="utf-8")
        for tok in ("Fraunces", "Inter Tight", "JetBrains Mono", "#f4ede1", "#fbf8f2", "#9b4019"):
            assert tok in html, f"{filename} missing Sense-to-Silicon token: {tok}"


def test_adr296_platform_architecture_sota_keynote_and_whitepaper() -> None:
    """Permanent ADR-296 gate: Platform Architecture & SOTA Conference Keynote and Companion Whitepaper compile from canonical Markdown with handcrafted S2S SVGs."""
    keynote_md = ROOT / "docs" / "decks" / "PLATFORM-ARCHITECTURE-SOTA-KEYNOTE.md"
    wp_md = ROOT / "docs" / "PLATFORM-ARCHITECTURE-SOTA-WHITEPAPER.md"
    assert keynote_md.is_file(), "Missing docs/decks/PLATFORM-ARCHITECTURE-SOTA-KEYNOTE.md"
    assert wp_md.is_file(), "Missing docs/PLATFORM-ARCHITECTURE-SOTA-WHITEPAPER.md"

    exports_dir = ROOT / "apps" / "web" / "public" / "exports"
    keynote_html = (exports_dir / "agent-os-platform-architecture-sota-keynote.html").read_text(encoding="utf-8")
    wp_html = (exports_dir / "agent-os-platform-architecture-sota-whitepaper.html").read_text(encoding="utf-8")

    for name, html in (
        ("agent-os-platform-architecture-sota-keynote.html", keynote_html),
        ("agent-os-platform-architecture-sota-whitepaper.html", wp_html),
    ):
        for tok in ("Fraunces", "Inter Tight", "JetBrains Mono", "#f4ede1", "#fbf8f2", "#9b4019"):
            assert tok in html, f"{name} missing Sense-to-Silicon token: {tok}"

    for marker in (
        "Four Separated Operating Layers",
        "Reusable Platform Primitives",
        "Shared Module Reuse Across Finance, Code, Research, and Audits",
        "From Chip Math &amp; Memory Pipes",
        "Where Autonomous Software Is Headed",
        "Two-Speed Improvement",
    ):
        assert marker in keynote_html, f"Platform Architecture Keynote missing handcrafted SVG marker: {marker}"

    for marker in (
        "Four Separated Operating Layers",
        "Reusable Platform Primitives",
        "Shared Module Reuse Across Finance, Code, Research, and Audits",
        "Where Autonomous Software Is Headed",
    ):
        assert marker in wp_html, f"Platform Architecture Whitepaper missing inline SVG marker: {marker}"


