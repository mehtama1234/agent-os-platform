#!/usr/bin/env python3
"""Unified deterministic verification runner across all 5 courses (36 Zero-GPU Labs).

Discovers and validates `knowledge/<course>/data/exports/lab-verification-results.json`
for all 5 required courses:
  - cmu-11768
  - google-advent-of-agents
  - stanford-cs146s
  - stanford-cs329a
  - stanford-cs329z

With `--rerun`, re-executes each course's deterministic Python lab runner script
prior to validating its exported JSON artifact.

Exits 0 when all 5 courses pass schema, invariant, and content-quality checks;
exits 1 if any course is missing, fails execution, or fails validation.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
KNOWLEDGE_DIR = ROOT / "knowledge"

EXPECTED_COURSES: tuple[str, ...] = (
    "cmu-11768",
    "google-advent-of-agents",
    "stanford-cs146s",
    "stanford-cs329a",
    "stanford-cs329z",
)

REQUIRED_TOP_KEYS = {"course", "labs_total", "labs_passed", "all_passed", "results"}
REQUIRED_ENTRY_KEYS = {"lab_id", "topic", "fundamental_limit", "metrics", "takeaway"}

VALID_FUNDAMENTAL_LIMITS = {
    "information",
    "waiting_or_movement",
    "feedback_or_delay",
    "sample_support",
    "boundary_constraint",
    "incentive_or_proxy_gap",
}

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


def discover_courses(knowledge_dir: Path = KNOWLEDGE_DIR) -> list[str]:
    """Return sorted union of expected courses and any course directories in knowledge/."""
    discovered = set(EXPECTED_COURSES)
    if knowledge_dir.is_dir():
        for child in knowledge_dir.iterdir():
            if child.is_dir() and not child.name.startswith("."):
                discovered.add(child.name)
    return sorted(discovered)


def find_runner_script(course_dir: Path) -> Path | None:
    """Locate a course's executable lab runner script under `<course>/labs/`."""
    labs_dir = course_dir / "labs"
    if not labs_dir.is_dir():
        return None

    direct = labs_dir / "run_all_labs.py"
    if direct.is_file():
        return direct

    verification_runners = sorted(labs_dir.glob("run_*_verification_labs.py"))
    if verification_runners:
        return verification_runners[0]

    fallback = sorted(labs_dir.glob("run_*.py"))
    if fallback:
        return fallback[0]

    return None


def _find_forbidden_phrases(text: str, phrases: tuple[str, ...]) -> list[str]:
    lowered = text.lower()
    hits: list[str] = []
    for phrase in phrases:
        if re.search(r"\b" + re.escape(phrase.lower()) + r"\b", lowered):
            hits.append(phrase)
    return hits


def validate_course_export(course: str, export_path: Path) -> tuple[bool, dict[str, Any], list[str]]:
    """Validate one course's lab-verification-results.json against the unified contract."""
    errors: list[str] = []
    if not export_path.is_file():
        return False, {}, [f"Missing export file: {export_path}"]

    try:
        payload = json.loads(export_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return False, {}, [f"Invalid JSON in {export_path}: {exc}"]

    if not isinstance(payload, dict):
        return False, {}, [f"Top-level JSON must be an object in {export_path}"]

    missing_top = REQUIRED_TOP_KEYS - set(payload.keys())
    if missing_top:
        errors.append(f"Missing top-level keys: {sorted(missing_top)}")

    if payload.get("course") != course:
        errors.append(f"Course mismatch: expected '{course}', found '{payload.get('course')}'")

    labs_total = payload.get("labs_total")
    labs_passed = payload.get("labs_passed")
    all_passed = payload.get("all_passed")
    results = payload.get("results")

    if not isinstance(labs_total, int) or labs_total <= 0:
        errors.append(f"Invalid labs_total: {labs_total!r}")
    if not isinstance(labs_passed, int) or labs_passed != labs_total:
        errors.append(f"labs_passed ({labs_passed!r}) != labs_total ({labs_total!r})")
    if all_passed is not True:
        errors.append(f"all_passed must be True, found {all_passed!r}")
    if not isinstance(results, list) or len(results) != labs_total:
        errors.append(
            f"results length ({len(results) if isinstance(results, list) else 'non-list'}) "
            f"!= labs_total ({labs_total!r})"
        )
        return False, payload, errors

    seen_ids: set[str] = set()
    for idx, entry in enumerate(results):
        if not isinstance(entry, dict):
            errors.append(f"results[{idx}] must be an object")
            continue
        missing_entry = REQUIRED_ENTRY_KEYS - set(entry.keys())
        if missing_entry:
            errors.append(f"results[{idx}] missing keys: {sorted(missing_entry)}")
            continue

        lab_id = entry["lab_id"]
        if not isinstance(lab_id, str) or not lab_id.strip():
            errors.append(f"results[{idx}] empty lab_id")
        elif lab_id in seen_ids:
            errors.append(f"Duplicate lab_id: {lab_id}")
        else:
            seen_ids.add(lab_id)

        limit = entry["fundamental_limit"]
        if limit not in VALID_FUNDAMENTAL_LIMITS:
            errors.append(f"{lab_id}: invalid fundamental_limit '{limit}'")

        metrics = entry["metrics"]
        if not isinstance(metrics, dict) or len(metrics) == 0:
            errors.append(f"{lab_id}: metrics must be a non-empty dict")

        for field in ("topic", "takeaway"):
            text = entry[field]
            if not isinstance(text, str) or not text.strip():
                errors.append(f"{lab_id}.{field}: must be a non-empty string")
                continue
            cliches = _find_forbidden_phrases(text, MARKETING_CLICHES)
            circular = _find_forbidden_phrases(text, CIRCULAR_RESULT_WORDS)
            if cliches:
                errors.append(f"{lab_id}.{field}: banned clichés {cliches}")
            if circular:
                errors.append(f"{lab_id}.{field}: circular result-words {circular}")

    return len(errors) == 0, payload, errors


def run_verification(
    rerun: bool = False,
    knowledge_dir: Path = KNOWLEDGE_DIR,
) -> dict[str, Any]:
    """Run (optional) and validate all discovered courses' verification lab exports."""
    courses = discover_courses(knowledge_dir)
    course_reports: list[dict[str, Any]] = []
    total_labs = 0
    total_passed = 0
    all_courses_ok = True

    for course in courses:
        course_dir = knowledge_dir / course
        export_path = course_dir / "data" / "exports" / "lab-verification-results.json"
        runner_script = find_runner_script(course_dir)
        errors: list[str] = []
        rerun_ms: float | None = None

        if rerun:
            if runner_script is None:
                errors.append(f"No runnable lab script found in {course_dir / 'labs'}")
            else:
                start = time.perf_counter()
                proc = subprocess.run(
                    [sys.executable, str(runner_script)],
                    cwd=str(ROOT),
                    capture_output=True,
                    text=True,
                    check=False,
                )
                rerun_ms = round((time.perf_counter() - start) * 1000.0, 1)
                if proc.returncode != 0:
                    stderr_tail = (proc.stderr or proc.stdout or "").strip().splitlines()[-3:]
                    errors.append(
                        f"Runner {runner_script.name} exited {proc.returncode}: "
                        + " | ".join(stderr_tail)
                    )

        valid, payload, val_errors = validate_course_export(course, export_path)
        errors.extend(val_errors)
        passed_flag = valid and len(errors) == 0

        labs_total = int(payload.get("labs_total", 0)) if isinstance(payload, dict) else 0
        labs_passed = int(payload.get("labs_passed", 0)) if isinstance(payload, dict) else 0
        limits_covered = sorted(
            {
                str(r.get("fundamental_limit"))
                for r in payload.get("results", [])
                if isinstance(r, dict) and r.get("fundamental_limit") in VALID_FUNDAMENTAL_LIMITS
            }
        ) if isinstance(payload, dict) and isinstance(payload.get("results"), list) else []

        total_labs += labs_total
        if passed_flag:
            total_passed += labs_passed
        else:
            all_courses_ok = False

        course_reports.append(
            {
                "course": course,
                "labs_passed": labs_passed,
                "labs_total": labs_total,
                "all_passed": passed_flag,
                "limits_covered": limits_covered,
                "runner_script": str(runner_script.relative_to(ROOT)) if runner_script else None,
                "rerun_ms": rerun_ms,
                "errors": errors,
            }
        )

    return {
        "courses_total": len(courses),
        "courses_passed": sum(1 for r in course_reports if r["all_passed"]),
        "labs_total": total_labs,
        "labs_passed": total_passed,
        "all_passed": all_courses_ok and len(courses) >= len(EXPECTED_COURSES),
        "rerun_executed": rerun,
        "courses": course_reports,
    }


def _print_summary_table(summary: dict[str, Any]) -> None:
    show_time = bool(summary["rerun_executed"])
    header = (
        f"{'Course':<26} {'Labs':<9} {'Limits':<8} "
        + (f"{'Runtime':<10} " if show_time else "")
        + f"{'Status':<8} Runner"
    )
    sep = "-" * len(header)
    print(header)
    print(sep)
    for row in summary["courses"]:
        labs_str = f"{row['labs_passed']}/{row['labs_total']}"
        limits_str = f"{len(row['limits_covered'])}/6"
        status_str = "PASS" if row["all_passed"] else "FAIL"
        runner_str = row["runner_script"] or "-"
        time_col = f"{row['rerun_ms']:.1f}ms" if (show_time and row["rerun_ms"] is not None) else "-"
        line = (
            f"{row['course']:<26} {labs_str:<9} {limits_str:<8} "
            + (f"{time_col:<10} " if show_time else "")
            + f"{status_str:<8} {runner_str}"
        )
        print(line)
        for err in row["errors"]:
            print(f"    ! {err}")
    print(sep)
    overall = "PASS" if summary["all_passed"] else "FAIL"
    print(
        f"TOTAL: {summary['courses_passed']}/{summary['courses_total']} courses passed | "
        f"{summary['labs_passed']}/{summary['labs_total']} labs passed | status={overall}"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Discover and validate all 5 courses' zero-GPU verification lab exports."
    )
    parser.add_argument(
        "--rerun",
        action="store_true",
        help="Re-execute each course's deterministic Python lab script before validating exports.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON summary instead of the formatted table.",
    )
    args = parser.parse_args(argv)

    summary = run_verification(rerun=args.rerun)
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        _print_summary_table(summary)

    return 0 if summary["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
