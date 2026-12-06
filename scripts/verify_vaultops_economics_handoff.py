"""Reconcile a VaultOps economics ledger against its finance-outcome export.

This local verifier checks digest consistency and one-to-one case references. It
does not authenticate the export, the authority of the underlying sources, or
the independence of the adjudicator.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import sys
from pathlib import Path
from typing import Any

from scripts.pilot_economics import calculate_report


MAX_INPUT_BYTES = 16 * 1024 * 1024
HEX = frozenset("0123456789abcdef")
OUTCOMES = frozenset({"verified", "unresolved", "reversed", "not_verified"})


def _sha256(value: Any, field: str, length: int = 64) -> str:
    if (
        not isinstance(value, str)
        or len(value) != length
        or any(char not in HEX for char in value)
    ):
        raise ValueError(f"{field} must be a {length}-character lowercase SHA-256 digest")
    return value


def _canonical_digest(value: dict[str, Any]) -> str:
    encoded = json.dumps(
        value, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _read_json(path: Path, label: str) -> dict[str, Any]:
    try:
        if not stat.S_ISREG(path.stat().st_mode):
            raise ValueError(f"{label} must be a regular JSON file")
        with path.open("rb") as source:
            raw = source.read(MAX_INPUT_BYTES + 1)
    except OSError as exc:
        raise ValueError(f"Cannot read {label}") from exc
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError(f"{label} must be a regular JSON file no larger than 16 MiB")
    try:
        value = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"{label} is not readable UTF-8 JSON") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{label} must contain a JSON object")
    return value


def verify_handoff(export: dict[str, Any], ledger: dict[str, Any]) -> dict[str, Any]:
    """Return an operator-attested economics report only for an exact receipt join."""
    study_id = export.get("study_id")
    if (
        not isinstance(study_id, str)
        or len(study_id) != 32
        or any(char not in HEX for char in study_id)
    ):
        raise ValueError("Study export has an invalid study ID")
    snapshot_sha256 = _sha256(export.get("snapshot_sha256"), "Study export snapshot_sha256")
    export_sha256 = _sha256(export.get("export_sha256"), "Study export export_sha256")
    unsigned_export = {
        key: value for key, value in export.items()
        if key not in {"export_sha256", "exported_at", "retention_until"}
    }
    if _canonical_digest(unsigned_export) != export_sha256:
        raise ValueError("Study export digest does not match its contents")

    exported_cases = export.get("cases")
    if not isinstance(exported_cases, list) or not exported_cases:
        raise ValueError("Study export has no eligible cases")
    eligible_case_ids = set()
    for case in exported_cases:
        if not isinstance(case, dict):
            raise ValueError("Study export contains an invalid case")
        case_id = _sha256(case.get("case_id"), "Study export case_id")
        if case_id in eligible_case_ids:
            raise ValueError("Study export contains duplicate eligible cases")
        eligible_case_ids.add(case_id)

    receipts = export.get("finance_outcomes")
    coverage = export.get("finance_outcome_coverage")
    if not isinstance(receipts, list) or not isinstance(coverage, dict):
        raise ValueError("Study export is missing finance outcome coverage")
    if coverage != {
        "eligible_cases": len(eligible_case_ids),
        "adjudicated_cases": len(receipts),
        "missing_cases": len(eligible_case_ids) - len(receipts),
    }:
        raise ValueError("Finance outcome coverage does not match exported receipt rows")
    if len(receipts) != len(eligible_case_ids):
        raise ValueError("Every eligible case needs one active finance outcome receipt")

    receipt_by_case = {}
    for receipt in receipts:
        if not isinstance(receipt, dict):
            raise ValueError("Study export contains an invalid finance outcome receipt")
        case_id = _sha256(receipt.get("case_id"), "Finance receipt case_id")
        receipt_digest = _sha256(receipt.get("digest"), "Finance receipt digest")
        if case_id not in eligible_case_ids or case_id in receipt_by_case:
            raise ValueError("Finance receipts do not map one-to-one to eligible cases")
        if receipt.get("version") != "vaultops-finance-outcome.v1":
            raise ValueError("Finance receipt version is unsupported")
        if receipt.get("outcome") not in OUTCOMES:
            raise ValueError("Finance receipt has an unsupported outcome")
        if receipt.get("record_id") != f"{study_id}/{case_id}":
            raise ValueError("Finance receipt identity does not match its study and case")
        receipt_by_case[case_id] = {
            "digest": receipt_digest,
            "outcome": receipt["outcome"],
        }
    if set(receipt_by_case) != eligible_case_ids:
        raise ValueError("Finance outcome receipts do not cover the complete eligible cohort")

    if ledger.get("study_id") != study_id:
        raise ValueError("Economics ledger study_id does not match the export")
    if ledger.get("snapshot_sha256") != snapshot_sha256:
        raise ValueError("Economics ledger snapshot digest does not match the export")
    economics = calculate_report(ledger)
    ledger_cases = ledger["cases"]
    if {case["case_ref"] for case in ledger_cases} != eligible_case_ids:
        raise ValueError("Economics ledger must contain every eligible case exactly once")
    for case in ledger_cases:
        receipt = receipt_by_case[case["case_ref"]]
        if case["adjudication_ref"] != receipt["digest"]:
            raise ValueError("Economics adjudication_ref must equal the exported receipt digest")
        if case["outcome"] != receipt["outcome"]:
            raise ValueError("Economics outcome does not match its finance receipt")
    economics_summary = {
        key: value for key, value in economics.items() if key != "case_evidence"
    }
    economics_summary["case_evidence_rows"] = len(economics["case_evidence"])

    return {
        "format": "vaultops-finance-receipt-economics-handoff.v1",
        "handoff_status": "matched_complete_cohort",
        "validation_basis": "local_digest_consistency_and_one_to_one_case_join",
        "source_export_sha256": export_sha256,
        "eligible_cases": len(eligible_case_ids),
        "finance_receipts_matched": len(receipt_by_case),
        "operator_attested_outcome_labels_matched": len(ledger_cases),
        "economics": economics_summary,
        "limitations": [
            "This command does not authenticate who produced the export or ledger.",
            "Receipt matching does not prove source authority or adjudicator independence.",
            "Sampling completeness, cost evidence, and reviewer-time evidence remain operator-attested.",
            "The economics report is not independent M5 outcome verification.",
        ],
    }


def _write_output(result: dict[str, Any], path: Path | None) -> None:
    rendered = json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if path is None:
        sys.stdout.write(rendered)
        return
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    descriptor = os.open(path, flags, 0o600)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as output:
            output.write(rendered)
    except Exception:
        try:
            path.unlink()
        except OSError:
            pass
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study-export", required=True, type=Path)
    parser.add_argument("--ledger", required=True, type=Path)
    parser.add_argument("--output", type=Path, help="Create a new mode-0600 report file")
    args = parser.parse_args()
    try:
        export = _read_json(args.study_export, "Study export")
        ledger = _read_json(args.ledger, "Economics ledger")
        result = verify_handoff(export, ledger)
        _write_output(result, args.output)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
