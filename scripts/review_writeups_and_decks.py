#!/usr/bin/env python3
"""Customized Editorial Reviewer for CMU 11-768 Writeups and Conference Decks.

Audits every reader-facing Markdown writeup in ``knowledge/cmu-11768/`` and
both standalone Coffee-Cream HTML exports in ``apps/web/public/exports/``
against six plain-language, zero-jargon, zero-analogy editorial checks.

Usage:
    python3 scripts/review_writeups_and_decks.py
    python3 scripts/review_writeups_and_decks.py --write-scorecard
    python3 scripts/review_writeups_and_decks.py --report-only
"""

from __future__ import annotations

import argparse
import html as html_lib
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CMU_DIR = REPO_ROOT / "knowledge" / "cmu-11768"
SCORECARD_PATH = CMU_DIR / "EDITORIAL_REVIEW_SCORECARD.md"
HTML_EXPORTS = [
    REPO_ROOT / "apps" / "web" / "public" / "exports" / "cmu-11768-conference-deck.html",
    REPO_ROOT / "apps" / "web" / "public" / "exports" / "cmu-11768-whitepaper.html",
]

RAW_LIMIT_NAMES = [
    "waiting_or_movement",
    "boundary_constraint",
    "sample_support",
    "feedback_or_delay",
    "incentive_or_proxy_gap",
]

UNEXPLAINED_JARGON = [
    r"\bKV-cache\b",
    r"\bTITO\b",
    r"\bMacro-MCC\b",
    r"\bRLVR\b",
    r"\bDr\.GRPO\b",
    r"\bGRPO\b",
    r"\bLoRA\b",
    r"\bMicroVM\b",
    r"\bBM25\b",
    r"\bRRF\b",
    r"\bPareto\b",
    r"\boff-policy\b",
    r"\bdetokenization\b",
    r"\blogprobs\b",
    r"\bstochastic\b",
    r"\bbackpressure\b",
    r"\basyncio\.Queue\b",
    r"\bPDA\b",
]

ANALOGY_PATTERNS = [
    r"\bimagine\s",
    r"\blike\s+a\s",
    r"\bjust\s+like\s",
    r"\bthink\s+of\s+it\s+as\b",
    r"\bpicture\s+a\s",
    r"\banalogy\b",
    r"\bfamiliar\s+situation\b",
]

CLICHE_AND_VAGUE_PATTERNS = [
    r"\brevolutionary\b",
    r"\bparadigm\s+shift\b",
    r"\bstate-of-the-art\b",
    r"\bholistic\b",
    r"\bunlocks\b",
    r"\bseamless\b",
    r"\bgame-changer\b",
    r"\bsynergy\b",
    r"\bmore\s+robust\b",
    r"\bmore\s+efficient\b",
    r"\bworks\s+better\b",
    r"\bbetter\s+performance\b",
    r"\bhigher\s+accuracy\b",
    r"\bmore\s+scalable\b",
]


@dataclass
class FileReviewResult:
    rel_path: str
    category: str
    raw_limit_hits: list[str] = field(default_factory=list)
    jargon_hits: list[str] = field(default_factory=list)
    analogy_hits: list[str] = field(default_factory=list)
    cliche_hits: list[str] = field(default_factory=list)
    avg_sentence_words: float = 0.0
    word_count: int = 0
    heading_count: int = 0
    passed: bool = True


def _strip_markdown_non_prose(text: str) -> str:
    # Remove fenced code blocks
    cleaned = re.sub(r"```[\s\S]*?```", " ", text)
    # Remove inline code spans (often filenames, CLI flags, or exact identifiers)
    cleaned = re.sub(r"`[^`\n]+`", " ", cleaned)
    # Replace markdown links [label](url) with just label
    cleaned = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", cleaned)
    # Remove raw URLs
    cleaned = re.sub(r"https?://\S+", " ", cleaned)
    return cleaned


def _strip_html_to_visible_text(text: str) -> str:
    cleaned = re.sub(r"<script[\s\S]*?</script>", " ", text, flags=re.IGNORECASE)
    cleaned = re.sub(r"<style[\s\S]*?</style>", " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"<svg[\s\S]*?</svg>", " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"<code[\s\S]*?</code>", " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"<pre[\s\S]*?</pre>", " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    cleaned = html_lib.unescape(cleaned)
    return cleaned


def _compute_sentence_stats(prose: str) -> tuple[float, int]:
    # Split prose into paragraphs/bullet items so list items without trailing
    # periods are not merged into artificial run-on sentences.
    chunks: list[str] = []
    for raw_line in prose.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("#") or line.startswith("|") or re.fullmatch(r"[-=*_]{3,}", line):
            continue
        # Strip leading markdown list markers and blockquote markers
        line = re.sub(r"^(?:[-*+]|\d+\.)\s+", "", line)
        line = re.sub(r"^>\s*", "", line)
        chunks.append(line)

    all_words: list[str] = []
    sentence_lengths: list[int] = []
    for chunk in chunks:
        words = re.findall(r"[A-Za-z0-9']+", chunk)
        all_words.extend(words)
        parts = [s.strip() for s in re.split(r"[.!?]+", chunk) if len(re.findall(r"[A-Za-z0-9']+", s)) >= 3]
        if parts:
            sentence_lengths.extend(len(re.findall(r"[A-Za-z0-9']+", s)) for s in parts)
        elif len(words) >= 3:
            sentence_lengths.append(len(words))

    if not all_words:
        return 0.0, 0
    if not sentence_lengths:
        return float(len(all_words)), len(all_words)
    return round(sum(sentence_lengths) / len(sentence_lengths), 1), len(all_words)


def _find_pattern_hits(text: str, patterns: list[str]) -> list[str]:
    hits: list[str] = []
    for pat in patterns:
        matches = re.findall(pat, text, flags=re.IGNORECASE)
        if matches:
            hits.append(f"{matches[0].strip()} (x{len(matches)})")
    return hits


def _classify(rel_path: str) -> str:
    if rel_path.endswith(".html"):
        return "Standalone HTML Export"
    if "/deep-surveys/" in rel_path:
        return "Deep Survey"
    if "/mml/" in rel_path:
        return "Plain-Language Brief"
    if "/assignments/" in rel_path:
        return "Assignment Guide"
    if "/papers/" in rel_path:
        return "Paper Synthesis"
    return "Flagship Writeup"


ALL_COURSES_SCORECARD_PATH = REPO_ROOT / "knowledge" / "EDITORIAL_REVIEW_SCORECARD.md"


def collect_target_files(all_courses: bool = False) -> list[Path]:
    md_files: list[Path] = []
    for p in sorted(CMU_DIR.rglob("*.md")):
        if "refs" in p.parts or "reference-code" in p.parts or "assignments" in p.parts:
            continue
        if p.name == SCORECARD_PATH.name:
            continue
        md_files.append(p)

    if all_courses:
        knowledge_root = REPO_ROOT / "knowledge"
        extra_globs = [
            knowledge_root / "google-advent-of-agents" / "mml",
            knowledge_root / "stanford-cs146s",
            knowledge_root / "stanford-cs329a",
            knowledge_root / "stanford-cs329z" / "mml",
        ]
        for folder in extra_globs:
            if not folder.exists():
                continue
            for p in sorted(folder.glob("*.md")):
                if p.name in ("INDEX.md", "README.md"):
                    continue
                md_files.append(p)
        cs329z_matrix = knowledge_root / "stanford-cs329z" / "papers" / "cs329z-38-paper-matrix.md"
        if cs329z_matrix.exists():
            md_files.append(cs329z_matrix)

    html_files = [p for p in HTML_EXPORTS if p.exists()]
    return md_files + html_files


def review_file(path: Path) -> FileReviewResult:
    rel_path = str(path.relative_to(REPO_ROOT))
    raw_text = path.read_text(encoding="utf-8")

    if path.suffix == ".html":
        prose = _strip_html_to_visible_text(raw_text)
        heading_count = len(re.findall(r"<h[1-4]\b", raw_text, flags=re.IGNORECASE))
    else:
        prose = _strip_markdown_non_prose(raw_text)
        heading_count = len(re.findall(r"^#{1,4}\s+", raw_text, flags=re.MULTILINE))

    raw_limit_hits = [
        f"{tok} (x{len(re.findall(re.escape(tok), prose))})"
        for tok in RAW_LIMIT_NAMES
        if re.search(re.escape(tok), prose)
    ]
    jargon_hits = _find_pattern_hits(prose, UNEXPLAINED_JARGON)
    analogy_hits = _find_pattern_hits(prose, ANALOGY_PATTERNS)
    cliche_hits = _find_pattern_hits(prose, CLICHE_AND_VAGUE_PATTERNS)
    avg_sentence_words, word_count = _compute_sentence_stats(prose)

    passed = (
        not raw_limit_hits
        and not jargon_hits
        and not analogy_hits
        and not cliche_hits
        and heading_count >= 1
        and word_count >= 50
        and avg_sentence_words <= 28.0
    )

    return FileReviewResult(
        rel_path=rel_path,
        category=_classify(rel_path),
        raw_limit_hits=raw_limit_hits,
        jargon_hits=jargon_hits,
        analogy_hits=analogy_hits,
        cliche_hits=cliche_hits,
        avg_sentence_words=avg_sentence_words,
        word_count=word_count,
        heading_count=heading_count,
        passed=passed,
    )


def render_scorecard_markdown(results: list[FileReviewResult], title: str = "CMU 11-768 Editorial Review Scorecard") -> str:
    total = len(results)
    passed_count = sum(1 for r in results if r.passed)
    avg_words = round(
        sum(r.avg_sentence_words for r in results) / max(1, total), 1
    )

    lines = [
        f"# {title}",
        "",
        "Every reader-facing writeup and standalone presentation file is checked against six writing rules:",
        "",
        "1. **Zero raw code-style limit labels** in readable prose.",
        "2. **Zero unexplained technical shorthand** (every specialized term is written in plain everyday words).",
        "3. **Zero analogies or metaphors** (direct cause-and-effect explanations only).",
        "4. **Zero marketing clichés or vague praise** (concrete mechanisms instead of empty adjectives).",
        "5. **Short, clear sentences** (average sentence length at or below 28 words).",
        "6. **Complete structure** (clear section headings and grounded text).",
        "",
        f"**Overall Result:** `{passed_count} / {total}` files passed | **Average sentence length:** `{avg_words}` words",
        "",
        "| File | Category | Avg Words / Sentence | Raw Labels | Jargon | Analogies | Clichés | Status |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |",
    ]

    for r in results:
        status = "PASS" if r.passed else "NEEDS POLISH"
        lines.append(
            f"| `{r.rel_path}` | {r.category} | {r.avg_sentence_words:.1f} | "
            f"{len(r.raw_limit_hits)} | {len(r.jargon_hits)} | "
            f"{len(r.analogy_hits)} | {len(r.cliche_hits)} | **{status}** |"
        )

    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Review all CMU 11-768 and 5-course writeups and decks.")
    parser.add_argument("--all-courses", action="store_true", help="Audit all 5 courses (67 artifacts)")
    parser.add_argument("--write-scorecard", action="store_true", help="Write EDITORIAL_REVIEW_SCORECARD.md")
    parser.add_argument("--json", action="store_true", help="Output JSON report to stdout")
    parser.add_argument("--report-only", action="store_true", help="Exit 0 even if files need polish")
    args = parser.parse_args()

    targets = collect_target_files(all_courses=args.all_courses)
    results = [review_file(p) for p in targets]

    if args.write_scorecard:
        if args.all_courses:
            ALL_COURSES_SCORECARD_PATH.write_text(
                render_scorecard_markdown(results, title="All-5-Courses Editorial Review Scorecard"),
                encoding="utf-8",
            )
        else:
            SCORECARD_PATH.write_text(render_scorecard_markdown(results), encoding="utf-8")

    if args.json:
        print(json.dumps([asdict(r) for r in results], indent=2))
    else:
        passed_count = sum(1 for r in results if r.passed)
        print(f"Editorial Review Summary: {passed_count}/{len(results)} PASS")
        for r in results:
            tag = "PASS" if r.passed else "FAIL"
            details = []
            if r.raw_limit_hits:
                details.append(f"raw={r.raw_limit_hits}")
            if r.jargon_hits:
                details.append(f"jargon={r.jargon_hits}")
            if r.analogy_hits:
                details.append(f"analogy={r.analogy_hits}")
            if r.cliche_hits:
                details.append(f"cliche={r.cliche_hits}")
            if r.avg_sentence_words > 28.0:
                details.append(f"avg_words={r.avg_sentence_words}")
            suffix = f" -> {'; '.join(details)}" if details else ""
            print(f"  [{tag}] {r.rel_path} (avg={r.avg_sentence_words:.1f}w){suffix}")

    all_passed = all(r.passed for r in results)
    return 0 if (all_passed or args.report_only) else 1


if __name__ == "__main__":
    sys.exit(main())
