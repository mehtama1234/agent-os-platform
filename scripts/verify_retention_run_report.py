"""Verify the integrity and custody mode of an owner retention run report."""

from __future__ import annotations

import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys


REPORT_FORMAT = "agent-os-retention-run-report/v1"
SHA256_RE = re.compile(r"^[a-f0-9]{64}$")
MAX_REPORT_BYTES = 8 * 1024 * 1024
RETENTION_RUN_STATUSES = {"complete", "review_required", "partial_failure", "failed"}


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("JSON object contains duplicate keys")
        result[key] = value
    return result


def _reject_constant(value: str):
    raise ValueError(f"JSON constant {value} is unsupported")


def verify_report(path: Path) -> dict:
    resolved = path.resolve()
    repository_root = Path(__file__).resolve().parents[1]
    if resolved.is_relative_to(repository_root):
        raise ValueError("retention report must be outside the repository")
    try:
        with resolved.open("rb") as source:
            metadata = os.fstat(source.fileno())
            if not stat.S_ISREG(metadata.st_mode):
                raise ValueError("retention report must be a regular file")
            if stat.S_IMODE(metadata.st_mode) & 0o077:
                raise ValueError("retention report permissions expose it to group or other users")
            raw = source.read(MAX_REPORT_BYTES + 1)
    except OSError as exc:
        raise ValueError("retention report is unreadable JSON") from exc
    if len(raw) > MAX_REPORT_BYTES:
        raise ValueError("retention report exceeds the 8 MiB limit")
    try:
        envelope = json.loads(
            raw, object_pairs_hook=_unique_object, parse_constant=_reject_constant
        )
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError, ValueError) as exc:
        raise ValueError("retention report is unreadable JSON") from exc
    if not isinstance(envelope, dict) or set(envelope) != {
        "format", "mode", "created_at", "report", "evidence_sha256"
    }:
        raise ValueError("retention report fields are invalid")
    if envelope["format"] != REPORT_FORMAT:
        raise ValueError("retention report format is unsupported")
    report = envelope["report"]
    if not isinstance(report, dict):
        raise ValueError("retention report result is invalid")
    status = report.get("status")
    if not isinstance(status, str) or status not in RETENTION_RUN_STATUSES:
        raise ValueError("retention report status is invalid")
    mode = envelope["mode"]
    if not isinstance(mode, str) or mode not in {"dry_run", "apply"}:
        raise ValueError("retention report mode is invalid")
    try:
        created_at = datetime.fromisoformat(envelope["created_at"])
    except (TypeError, ValueError) as exc:
        raise ValueError("retention report timestamp is invalid") from exc
    if created_at.tzinfo is None or created_at.utcoffset() is None:
        raise ValueError("retention report timestamp must include a timezone")
    if status == "failed":
        if set(report) != {"status", "error_class"} or not isinstance(
            report["error_class"], str
        ) or not report["error_class"].isidentifier():
            raise ValueError("retention failure report is invalid")
    elif report.get("mode") != mode:
        raise ValueError("retention result mode or status is invalid")
    evidence_sha256 = envelope["evidence_sha256"]
    if not isinstance(evidence_sha256, str) or not SHA256_RE.fullmatch(evidence_sha256):
        raise ValueError("retention report evidence digest is invalid")
    unsigned = {key: value for key, value in envelope.items() if key != "evidence_sha256"}
    canonical = json.dumps(unsigned, sort_keys=True, separators=(",", ":"))
    expected = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    if evidence_sha256 != expected:
        raise ValueError("retention report evidence digest does not match")
    return {
        "status": report["status"],
        "mode": mode,
        "evidence_sha256": evidence_sha256,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    args = parser.parse_args(argv)
    try:
        result = verify_report(args.report)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(
        "retention report verified; "
        f"status={result['status']}; mode={result['mode']}; "
        f"evidence_sha256={result['evidence_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
