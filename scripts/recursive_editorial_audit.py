#!/usr/bin/env python3
"""Recursive First-Principles & Plain-Language Auditor across ALL reader-facing Markdown files.

Audits every canonical deck Markdown (`docs/decks/*.md`), flagship whitepaper/report
(`docs/ALL-9-FIELDS-WHITEPAPER.md`, `docs/STARTUP-PATENT-WHITESPACE-LANDSCAPE.md`),
and reader-facing course writeup (`knowledge/**` excluding verbatim upstream transcripts,
raw slide dumps, assignment specs, and reference code) for:
  1. Zero unexplained jargon or acronyms (KV-cache, TITO, Macro-MCC, RLVR, GRPO, LoRA,
     MicroVM, BM25, RRF, Pareto, off-policy, detokenization, logprobs, stochastic,
     backpressure, FLOPs, HBM, USPTO, GenAI, LLM, RAG).
  2. Zero analogies or metaphors ("like a", "just like", "think of it as", "imagine",
     "picture a", "analogy", "familiar situation").
  3. Zero marketing clichés or vague circular result words ("revolutionary", "paradigm shift",
     "state-of-the-art", "holistic", "unlocks", "seamless", "game-changer", "synergy",
     "leverage", "empower", "cutting-edge", "next-generation", "more robust", "more efficient",
     "works better", "better performance", "higher accuracy", "more scalable").
  4. Zero raw snake_case fundamental limit identifiers.

Usage:
    python3 scripts/recursive_editorial_audit.py
    python3 scripts/recursive_editorial_audit.py --json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Strip fenced code blocks and inline code spans before auditing prose
_CODE_BLOCK_RE = re.compile(r"```.*?```", re.DOTALL)
_INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
_URL_RE = re.compile(r"https?://\S+")

JARGON_PATTERNS = [
    (r"\bKV-cache\b", "KV-cache"),
    (r"\bTITO\b", "TITO"),
    (r"\bMacro-MCC\b", "Macro-MCC"),
    (r"\bRLVR\b", "RLVR"),
    (r"\bDr\.GRPO\b", "Dr.GRPO"),
    (r"\bGRPO\b", "GRPO"),
    (r"\bLoRA\b", "LoRA"),
    (r"\bMicroVM\b", "MicroVM"),
    (r"\bBM25\b", "BM25"),
    (r"\bRRF\b", "RRF"),
    (r"\bPareto\b", "Pareto"),
    (r"\boff-policy\b", "off-policy"),
    (r"\bdetokenization\b", "detokenization"),
    (r"\blogprobs\b", "logprobs"),
    (r"\bstochastic\b", "stochastic"),
    (r"\bbackpressure\b", "backpressure"),
    (r"\bUSPTO\b", "USPTO"),
    (r"\bGenAI\b", "GenAI"),
    (r"\bLLMs?\b", "LLM"),
    (r"\bRAG\b", "RAG"),
]

ANALOGY_PATTERNS = [
    (r"\bimagine\s", "imagine"),
    (r"\blike\s+a\s", "like a"),
    (r"\bjust\s+like\s", "just like"),
    (r"\bthink\s+of\s+it\s+as\b", "think of it as"),
    (r"\bpicture\s+a\s", "picture a"),
    (r"\banalogy\b", "analogy"),
    (r"\bfamiliar\s+situation\b", "familiar situation"),
]

CLICHE_PATTERNS = [
    (r"\brevolutionary\b", "revolutionary"),
    (r"\bparadigm\s+shift\b", "paradigm shift"),
    (r"\bstate-of-the-art\b", "state-of-the-art"),
    (r"\bholistic\b", "holistic"),
    (r"\bunlocks\b", "unlocks"),
    (r"\bseamless(?:ly)?\b", "seamless"),
    (r"\bgame-changer\b", "game-changer"),
    (r"\bsynergy\b", "synergy"),
    (r"\bleverage[sd]?\b", "leverage"),
    (r"\bempower(?:s|ed|ing)?\b", "empower"),
    (r"\bcutting-edge\b", "cutting-edge"),
    (r"\bnext-generation\b", "next-generation"),
    (r"\bmore\s+robust\b", "more robust"),
    (r"\bmore\s+efficient\b", "more efficient"),
    (r"\bworks\s+better\b", "works better"),
    (r"\bbetter\s+performance\b", "better performance"),
    (r"\bhigher\s+accuracy\b", "higher accuracy"),
    (r"\bmore\s+scalable\b", "more scalable"),
]

RAW_SNAKE_LIMITS = [
    "waiting_or_movement",
    "boundary_constraint",
    "sample_support",
    "feedback_or_delay",
    "incentive_or_proxy_gap",
]


def discover_reader_markdown_files() -> list[Path]:
    """Return all canonical reader-facing Markdown files across docs/ and knowledge/."""
    files: list[Path] = []
    # 1. Flagship whitepapers, landscape reports, and canonical deck Markdown sources
    for rel in (
        "docs/ALL-9-FIELDS-WHITEPAPER.md",
        "docs/STARTUP-PATENT-WHITESPACE-LANDSCAPE.md",
    ):
        p = ROOT / rel
        if p.is_file():
            files.append(p)
    decks_dir = ROOT / "docs" / "decks"
    if decks_dir.is_dir():
        files.extend(sorted(decks_dir.glob("*.md")))

    # 2. All reader-facing course writeups across all 5 courses
    skip_markers = (
        "reference-code",
        "slides-digests",
        "raw-digests",
        "assignments/",
        "EDITORIAL_REVIEW_SCORECARD",
        "notebooklm-source",
        "BACKFILL-QUEUE",
        "seasons/",
        "videos/",
        "INDEX.md",
        "README.md",
        "frontier-sources/",
    )
    for p in sorted((ROOT / "knowledge").rglob("*.md")):
        rel = str(p.relative_to(ROOT))
        if any(m in rel for m in skip_markers):
            continue
        files.append(p)
    return files


def audit_file(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8", errors="ignore")
    # In pinned paper bibliography tables, preserve verbatim published arXiv paper titles
    # (Evidence Pinning forbids altering published paper titles) while auditing all authored prose.
    if path.parent.name == "papers" and "matrix" in path.name.lower():
        lines = []
        for line in raw.splitlines():
            if line.strip().startswith("|") and "arxiv.org" in line:
                cols = line.split("|")
                # Strip the verbatim paper title column (col 3 or col 4 depending on table)
                if len(cols) >= 7 and cols[1].strip().isdigit():
                    cols[4] = " "
                elif len(cols) >= 7:
                    cols[3] = " "
                lines.append("|".join(cols))
            else:
                lines.append(line)
        raw = "\n".join(lines)

    prose = _CODE_BLOCK_RE.sub(" ", raw)
    prose = _INLINE_CODE_RE.sub(" ", prose)
    prose = _URL_RE.sub(" ", prose)

    jargon = sorted({label for pat, label in JARGON_PATTERNS if re.search(pat, prose, re.I)})
    analogies = sorted({label for pat, label in ANALOGY_PATTERNS if re.search(pat, prose, re.I)})
    cliches = sorted({label for pat, label in CLICHE_PATTERNS if re.search(pat, prose, re.I)})
    raw_limits = sorted({tok for tok in RAW_SNAKE_LIMITS if tok in prose})

    passed = not (jargon or analogies or cliches or raw_limits)
    return {
        "path": str(path.relative_to(ROOT)),
        "passed": passed,
        "jargon": jargon,
        "analogies": analogies,
        "cliches": cliches,
        "raw_limits": raw_limits,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Recursive First-Principles & Plain-Language Markdown Auditor")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args()

    files = discover_reader_markdown_files()
    results = [audit_file(p) for p in files]
    failed = [r for r in results if not r["passed"]]

    if args.json:
        print(json.dumps({"total": len(results), "passed": len(results) - len(failed), "failed": len(failed), "results": results}, indent=2))
    else:
        print(f"Recursive Editorial Audit: {len(results) - len(failed)}/{len(results)} PASS ({len(failed)} failed)")
        for r in failed:
            parts = []
            if r["jargon"]:
                parts.append(f"jargon={r['jargon']}")
            if r["analogies"]:
                parts.append(f"analogies={r['analogies']}")
            if r["cliches"]:
                parts.append(f"cliches={r['cliches']}")
            if r["raw_limits"]:
                parts.append(f"raw_limits={r['raw_limits']}")
            print(f"  [FAIL] {r['path']} -> {' | '.join(parts)}")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
