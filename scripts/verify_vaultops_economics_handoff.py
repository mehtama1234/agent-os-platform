"""Reconcile enrolled VaultOps cases and source coverage with finance outcomes.

This local verifier checks source-coverage and export digests, plus a one-to-one
finance receipt join for service-enrolled cases. Source cases omitted before
enrollment remain aggregate-only in this handoff. It does not authenticate the
export, source authority, or adjudicator independence.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from scripts.pilot_economics import calculate_report


MAX_INPUT_BYTES = 16 * 1024 * 1024
HEX = frozenset("0123456789abcdef")
OUTCOMES = frozenset({"verified", "unresolved", "reversed", "not_verified"})
OMISSION_REASONS = frozenset({
    "source_join_unmatched",
    "required_fields_missing",
    "source_import_failure",
    "other_predeclared",
})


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
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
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


def _aware_timestamp(value: Any, field: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError(f"Source coverage {field} must be an aware timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"Source coverage {field} must be an aware timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"Source coverage {field} must be an aware timestamp")
    return parsed


def _verify_source_coverage(value: Any, enrolled_cases: int) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError("Study export is missing partner source coverage attestation")
    expected_fields = {
        "source_query_sha256",
        "evidence_manifest_sha256",
        "source_window_start",
        "source_window_end",
        "source_cutoff",
        "eligible_cases",
        "selection_method",
        "omitted_cases_by_reason",
        "enrolled_cases",
        "omitted_cases_after_eligibility",
        "attested_by",
        "attested_at",
        "submission_sha256",
        "attestation_sha256",
    }
    if set(value) != expected_fields:
        raise ValueError("Source coverage attestation fields are incomplete or unsupported")
    source_query_sha256 = _sha256(value.get("source_query_sha256"), "Source query digest")
    evidence_manifest_sha256 = _sha256(
        value.get("evidence_manifest_sha256"), "Source evidence manifest digest"
    )
    _sha256(value.get("submission_sha256"), "Source coverage submission digest")
    attestation_sha256 = _sha256(
        value.get("attestation_sha256"), "Source coverage attestation digest"
    )
    attested_by = value.get("attested_by")
    if not isinstance(attested_by, str) or not attested_by.strip() or len(attested_by) > 160:
        raise ValueError("Source coverage attested_by must be a non-empty bounded identity")
    _aware_timestamp(value.get("attested_at"), "attested_at")
    window_start = _aware_timestamp(value.get("source_window_start"), "source_window_start")
    window_end = _aware_timestamp(value.get("source_window_end"), "source_window_end")
    cutoff = _aware_timestamp(value.get("source_cutoff"), "source_cutoff")
    if window_start >= window_end or cutoff < window_end:
        raise ValueError("Source coverage window and cutoff are inconsistent")
    if value.get("selection_method") != "consecutive":
        raise ValueError("Source coverage must declare consecutive selection")
    eligible_cases = value.get("eligible_cases")
    if type(eligible_cases) is not int or not 1 <= eligible_cases <= 128:
        raise ValueError("Source coverage eligible_cases must be a positive bounded integer")
    if type(value.get("enrolled_cases")) is not int or value["enrolled_cases"] != enrolled_cases:
        raise ValueError("Source coverage enrolled count does not match the exported cases")
    omitted = value.get("omitted_cases_after_eligibility")
    if type(omitted) is not int or omitted != eligible_cases - enrolled_cases or omitted < 0:
        raise ValueError("Source coverage omitted count does not reconcile eligible and enrolled cases")
    omissions = value.get("omitted_cases_by_reason")
    if not isinstance(omissions, list) or len(omissions) > 16:
        raise ValueError("Source coverage omitted_cases_by_reason must be a bounded list")
    reasons: set[str] = set()
    omitted_total = 0
    for item in omissions:
        if not isinstance(item, dict) or set(item) != {"reason", "count"}:
            raise ValueError("Source coverage contains an invalid omission reason")
        reason, count = item.get("reason"), item.get("count")
        if not isinstance(reason, str) or reason not in OMISSION_REASONS or reason in reasons:
            raise ValueError("Source coverage omission reasons must be unique and predeclared")
        if type(count) is not int or not 1 <= count <= 1_000_000:
            raise ValueError("Source coverage omission counts must be positive bounded integers")
        reasons.add(reason)
        omitted_total += count
    if omitted_total != omitted:
        raise ValueError("Source coverage reason counts do not reconcile to omitted cases")

    submitted_details = {
        key: value[key]
        for key in (
            "source_query_sha256",
            "evidence_manifest_sha256",
            "source_window_start",
            "source_window_end",
            "source_cutoff",
            "eligible_cases",
            "selection_method",
            "omitted_cases_by_reason",
        )
    }
    if _canonical_digest(submitted_details) != value.get("submission_sha256"):
        raise ValueError("Source coverage submission digest does not match its fields")
    unsigned_attestation = {
        key: item for key, item in value.items() if key != "attestation_sha256"
    }
    if _canonical_digest(unsigned_attestation) != attestation_sha256:
        raise ValueError("Source coverage attestation digest does not match its contents")
    return {
        "eligible_cases": eligible_cases,
        "enrolled_cases": enrolled_cases,
        "omitted_cases_after_eligibility": omitted,
        "selection_method": "consecutive",
        "source_query_sha256": source_query_sha256,
        "evidence_manifest_sha256": evidence_manifest_sha256,
        "submission_sha256": value["submission_sha256"],
        "attestation_sha256": attestation_sha256,
        "attested_by": attested_by,
        "attested_at": value["attested_at"],
        "source_window_start": value["source_window_start"],
        "source_window_end": value["source_window_end"],
        "source_cutoff": value["source_cutoff"],
        "omitted_cases_by_reason": omissions,
    }


def verify_handoff(export: dict[str, Any], ledger: dict[str, Any]) -> dict[str, Any]:
    """Return an operator-attested report for the full denominator and enrolled receipt join."""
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
        raise ValueError("Study export has no enrolled cases")
    enrolled_case_ids = set()
    for case in exported_cases:
        if not isinstance(case, dict):
            raise ValueError("Study export contains an invalid case")
        case_id = _sha256(case.get("case_id"), "Study export case_id")
        if case_id in enrolled_case_ids:
            raise ValueError("Study export contains duplicate enrolled cases")
        enrolled_case_ids.add(case_id)

    source_coverage = _verify_source_coverage(
        export.get("source_coverage"), len(enrolled_case_ids)
    )

    receipts = export.get("finance_outcomes")
    coverage = export.get("finance_outcome_coverage")
    if not isinstance(receipts, list) or not isinstance(coverage, dict):
        raise ValueError("Study export is missing finance outcome coverage")
    expected_coverage = {
        "enrolled_cases": len(enrolled_case_ids),
        "eligible_cases": len(enrolled_case_ids),
        "adjudicated_cases": len(receipts),
        "missing_cases": len(enrolled_case_ids) - len(receipts),
    }
    if coverage != expected_coverage:
        raise ValueError("Finance outcome coverage does not match exported receipt rows")
    if len(receipts) != len(enrolled_case_ids):
        raise ValueError("Every enrolled case needs one active finance outcome receipt")

    receipt_by_case = {}
    for receipt in receipts:
        if not isinstance(receipt, dict):
            raise ValueError("Study export contains an invalid finance outcome receipt")
        case_id = _sha256(receipt.get("case_id"), "Finance receipt case_id")
        receipt_digest = _sha256(receipt.get("digest"), "Finance receipt digest")
        if case_id not in enrolled_case_ids or case_id in receipt_by_case:
            raise ValueError("Finance receipts do not map one-to-one to enrolled cases")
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
    if set(receipt_by_case) != enrolled_case_ids:
        raise ValueError("Finance outcome receipts do not cover the complete enrolled cohort")

    if ledger.get("study_id") != study_id:
        raise ValueError("Economics ledger study_id does not match the export")
    if ledger.get("snapshot_sha256") != snapshot_sha256:
        raise ValueError("Economics ledger snapshot digest does not match the export")
    economics = calculate_report(ledger)
    ledger_cases = ledger["cases"]
    ledger_case_ids = {case["case_ref"] for case in ledger_cases}
    if len(ledger_cases) != source_coverage["eligible_cases"]:
        raise ValueError("Economics ledger must contain one row per source-eligible case")
    if not enrolled_case_ids.issubset(ledger_case_ids):
        raise ValueError("Economics ledger is missing an enrolled case")
    omitted_ledger_ids = ledger_case_ids - enrolled_case_ids
    if len(omitted_ledger_ids) != source_coverage["omitted_cases_after_eligibility"]:
        raise ValueError("Economics ledger rows outside the export do not match the attested omission count")
    for case in ledger_cases:
        receipt = receipt_by_case.get(case["case_ref"])
        if receipt is None:
            if case["outcome"] != "not_verified":
                raise ValueError("Source-eligible cases omitted before enrollment must be labeled not_verified")
            continue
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
        "handoff_status": "matched_source_denominator_and_enrolled_finance_cohort",
        "validation_basis": "local_digest_consistency_and_one_to_one_case_join",
        "source_export_sha256": export_sha256,
        "enrolled_cases": len(enrolled_case_ids),
        "source_denominator_ledger_rows": len(ledger_cases),
        "omitted_case_ledger_rows": len(omitted_ledger_ids),
        "source_eligible_cases": source_coverage["eligible_cases"],
        "source_omitted_cases_after_eligibility": source_coverage[
            "omitted_cases_after_eligibility"
        ],
        "source_denominator_status": (
            "attested_complete"
            if source_coverage["omitted_cases_after_eligibility"] == 0
            else "attested_with_omissions"
        ),
        "source_coverage": source_coverage,
        "finance_receipts_matched": len(receipt_by_case),
        "enrolled_outcome_labels_matched_to_finance_receipts": len(receipt_by_case),
        "economics": economics_summary,
        "limitations": [
            "This command does not authenticate who produced the export or ledger.",
            "Receipt matching does not prove source authority or adjudicator independence.",
            "The ledger row count and omitted count reconcile to the source-owner attestation, but omission row identities are not independently joined to source records by this command.",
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
