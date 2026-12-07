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
from packages.products.vaultops.study import (
    DETERMINISTIC_BASELINE_REF,
    DETERMINISTIC_BASELINE_SHA256,
    deterministic_baseline,
    three_track_comparison,
)


MAX_INPUT_BYTES = 16 * 1024 * 1024
ROOT = Path(__file__).resolve().parents[1]
HEX = frozenset("0123456789abcdef")
OUTCOMES = frozenset({"verified", "unresolved", "reversed", "not_verified"})
OMISSION_REASONS = frozenset({
    "source_join_unmatched",
    "required_fields_missing",
    "source_import_failure",
    "other_predeclared",
})
EXPECTED_EVIDENCE_ASSURANCE = {
    "source_authority": "owner_attested_unverified",
    "sampling_completeness": "owner_attested_unverified",
    "finance_outcomes": "adjudicator_attested_unverified",
    "cost_and_reviewer_time": "operator_attested_unverified",
    "independent_external_review": "not_run",
    "external_m5_acceptance": "not_established",
}


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("JSON object contains duplicate keys")
        result[key] = value
    return result


def _reject_constant(value: str):
    raise ValueError(f"JSON constant {value} is unsupported")


def _sha256(value: Any, field: str, length: int = 64) -> str:
    if (
        not isinstance(value, str)
        or len(value) != length
        or any(char not in HEX for char in value)
    ):
        raise ValueError(f"{field} must be a {length}-character lowercase SHA-256 digest")
    return value


def _operator_identity(value: Any, field: str) -> str:
    if (
        not isinstance(value, str)
        or not value
        or len(value) > 160
        or value != value.strip()
    ):
        raise ValueError(f"{field} must be a canonical operator identity of at most 160 characters")
    return value


def _canonical_digest(value: dict[str, Any]) -> str:
    encoded = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _read_json(path: Path, label: str) -> dict[str, Any]:
    resolved = path.expanduser().resolve(strict=True)
    if resolved.is_relative_to(ROOT):
        raise ValueError(f"{label} must be outside the repository")
    try:
        with resolved.open("rb") as source:
            metadata = os.fstat(source.fileno())
            if not stat.S_ISREG(metadata.st_mode):
                raise ValueError(f"{label} must be a regular JSON file")
            if stat.S_IMODE(metadata.st_mode) & 0o077:
                raise ValueError(f"{label} permissions expose it to group or other users")
            raw = source.read(MAX_INPUT_BYTES + 1)
    except OSError as exc:
        raise ValueError(f"Cannot read {label}") from exc
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError(f"{label} must be a regular JSON file no larger than 16 MiB")
    try:
        value = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError, ValueError) as exc:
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


def _verify_source_coverage(
    value: Any, enrolled_case_ids: set[str], snapshot_sha256: str
) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError("Study export is missing partner source coverage attestation")
    expected_fields = {
        "source_query_sha256",
        "evidence_manifest_sha256",
        "source_window_start",
        "source_window_end",
        "source_cutoff",
        "snapshot_sha256",
        "eligible_cases",
        "eligible_case_ids",
        "selection_method",
        "omitted_cases_by_reason",
        "enrolled_cases",
        "enrolled_case_ids",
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
    attested_snapshot_sha256 = _sha256(
        value.get("snapshot_sha256"), "Source coverage snapshot digest"
    )
    if attested_snapshot_sha256 != snapshot_sha256:
        raise ValueError("Source coverage attestation belongs to a different study snapshot")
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
    eligible_ids = value.get("eligible_case_ids")
    if (
        not isinstance(eligible_ids, list)
        or len(eligible_ids) != eligible_cases
        or any(
            not isinstance(item, str) or not SHA256.fullmatch(item)
            for item in eligible_ids
        )
        or len(set(eligible_ids)) != len(eligible_ids)
    ):
        raise ValueError("Source coverage eligible case identities are malformed")
    enrolled_cases = len(enrolled_case_ids)
    if (
        type(value.get("enrolled_cases")) is not int
        or value["enrolled_cases"] != enrolled_cases
    ):
        raise ValueError("Source coverage enrolled count does not match the exported cases")
    if value.get("enrolled_case_ids") != sorted(enrolled_case_ids):
        raise ValueError("Source coverage enrolled identities do not match the exported cases")
    eligible_id_set = set(eligible_ids)
    if not enrolled_case_ids.issubset(eligible_id_set):
        raise ValueError("Source coverage enrolled cases are absent from the eligible population")
    positions = sorted(eligible_ids.index(case_id) for case_id in enrolled_case_ids)
    if positions != list(range(len(positions))):
        raise ValueError("Exported cases are not the prefix of the eligible source order")
    omitted = value.get("omitted_cases_after_eligibility")
    if type(omitted) is not int or omitted != eligible_cases - enrolled_cases or omitted < 0:
        raise ValueError("Source coverage omitted count does not reconcile eligible and enrolled cases")
    omissions = value.get("omitted_cases_by_reason")
    if not isinstance(omissions, list) or len(omissions) > 16:
        raise ValueError("Source coverage omitted_cases_by_reason must be a bounded list")
    reasons: set[str] = set()
    omitted_ids: list[str] = []
    omission_counts: dict[str, int] = {}
    for item in omissions:
        if not isinstance(item, dict) or set(item) != {"reason", "case_ids"}:
            raise ValueError("Source coverage contains an invalid omission identity group")
        reason, case_ids = item.get("reason"), item.get("case_ids")
        if not isinstance(reason, str) or reason not in OMISSION_REASONS or reason in reasons:
            raise ValueError("Source coverage omission reasons must be unique and predeclared")
        if (
            not isinstance(case_ids, list)
            or not case_ids
            or any(
                not isinstance(case_id, str) or not SHA256.fullmatch(case_id)
                for case_id in case_ids
            )
            or len(set(case_ids)) != len(case_ids)
        ):
            raise ValueError("Source coverage omission case identities are malformed")
        reasons.add(reason)
        omitted_ids.extend(case_ids)
        omission_counts[reason] = len(case_ids)
    if (
        len(omitted_ids) != len(set(omitted_ids))
        or set(omitted_ids) != eligible_id_set - enrolled_case_ids
    ):
        raise ValueError("Source coverage omission identities do not match the eligible population")

    submitted_details = {
        key: value[key]
        for key in (
            "source_query_sha256",
            "evidence_manifest_sha256",
            "source_window_start",
            "source_window_end",
            "source_cutoff",
            "snapshot_sha256",
            "eligible_cases",
            "eligible_case_ids",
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
        "eligible_case_ids_sha256": _canonical_digest(eligible_ids),
        "enrolled_case_ids_sha256": _canonical_digest(sorted(enrolled_case_ids)),
        "omitted_case_ids_sha256": _canonical_digest(sorted(omitted_ids)),
        "omitted_cases_by_reason": [
            {"reason": reason, "count": count}
            for reason, count in sorted(omission_counts.items())
        ],
        "_eligible_case_ids": eligible_ids,
        "_omitted_case_ids": sorted(omitted_ids),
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
    if export.get("evidence_assurance") != EXPECTED_EVIDENCE_ASSURANCE:
        raise ValueError("Study export is missing or misstates evidence assurance")
    protocol = export.get("protocol")
    if not isinstance(protocol, dict):
        raise ValueError("Study export is missing its frozen protocol")
    source_family_id = protocol.get("cohort_ref")
    if not isinstance(source_family_id, str) or not source_family_id.strip():
        raise ValueError("Study export protocol is missing its source-family reference")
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
        if case.get("judgment") not in (None, "review", "matched", "uncertain"):
            raise ValueError("Study export contains an unsupported routing judgment")
        for field in ("incumbent", "deterministic_baseline", "vaultops"):
            if case.get(field) not in (None, "review", "matched"):
                raise ValueError(f"Study export contains an unsupported {field} routing")

    source_coverage = _verify_source_coverage(
        export.get("source_coverage"), enrolled_case_ids, snapshot_sha256
    )
    attested_eligible_case_ids = set(source_coverage.pop("_eligible_case_ids"))
    attested_omitted_case_ids = set(source_coverage.pop("_omitted_case_ids"))
    enrollment_actor = export.get("enrolled_by")
    seal_actor = export.get("sealed_by")
    enrollment_actor = _operator_identity(enrollment_actor, "Study export enrolled_by")
    seal_actor = _operator_identity(seal_actor, "Study export sealed_by")
    coverage_attesters = export.get("source_coverage_attesters")
    if (
        not isinstance(coverage_attesters, list)
        or not coverage_attesters
        or any(
            not isinstance(actor, str)
            or not actor
            or len(actor) > 160
            or actor != actor.strip()
            for actor in coverage_attesters
        )
        or len(set(coverage_attesters)) != len(coverage_attesters)
    ):
        raise ValueError("Study export has invalid source-coverage attester identities")
    current_coverage_owner = export["source_coverage"].get("attested_by")
    if current_coverage_owner not in coverage_attesters:
        raise ValueError("Study export omits its current source-coverage owner from attester history")
    routing_reviewers = set()
    for case in exported_cases:
        history = case.get("history")
        if not isinstance(history, list):
            raise ValueError("Study export case is missing its routing-review history")
        for entry in history:
            if (
                not isinstance(entry, dict)
                or not isinstance(entry.get("actor"), str)
                or not entry["actor"]
                or len(entry["actor"]) > 160
                or entry["actor"] != entry["actor"].strip()
            ):
                raise ValueError("Study export contains an invalid routing-review actor")
            routing_reviewers.add(entry["actor"])
    if enrollment_actor in routing_reviewers or seal_actor in routing_reviewers:
        raise ValueError("Coordinator or sealer identity overlaps a routing reviewer")
    if any(
        owner in {enrollment_actor, seal_actor} or owner in routing_reviewers
        for owner in coverage_attesters
    ):
        raise ValueError("Source-coverage owner identity overlaps another study role")
    restricted_adjudicator_identities = (
        {enrollment_actor, seal_actor}
        | set(coverage_attesters)
        | routing_reviewers
    )
    three_track_report = {"status": "not_available_in_legacy_export"}
    overall = export.get("overall")
    if not isinstance(overall, dict):
        raise ValueError("Study export is missing its overall result summary")
    if isinstance(overall, dict) and "three_track" in overall:
        try:
            recomputed_three_track = three_track_comparison(exported_cases)
        except (KeyError, TypeError) as exc:
            raise ValueError("Study export lacks per-case fields for three-track comparison") from exc
        if overall["three_track"] != recomputed_three_track:
            raise ValueError("Study aggregate three-track result does not match its per-case rows")
        denominator = recomputed_three_track["denominator"]
        baseline_ref = protocol.get("deterministic_baseline_ref")
        baseline_sha256 = protocol.get("deterministic_baseline_sha256")
        if baseline_ref != DETERMINISTIC_BASELINE_REF:
            raise ValueError("Study export names an unsupported deterministic baseline rule")
        _sha256(baseline_sha256, "deterministic_baseline_sha256")
        if baseline_sha256 != DETERMINISTIC_BASELINE_SHA256:
            raise ValueError("Frozen review-all baseline rule digest is invalid")
        # Verify the protocol and every enrolled case, including cases excluded
        # from scoring. An empty common denominator must not bypass lineage checks.
        for case in exported_cases:
            decision, reference = deterministic_baseline(
                case_id=case.get("case_id"), snapshot_sha256=snapshot_sha256
            )
            if (
                case.get("deterministic_baseline") != decision
                or case.get("baseline_reference") != reference
            ):
                raise ValueError("Per-case review-all baseline receipt is invalid")
        baseline_execution = "review_all_recomputed_from_export"
        three_track_report = {
            "status": (
                "complete_on_attested_source_eligible_denominator"
                if denominator == source_coverage["eligible_cases"]
                else "incomplete_attested_source_eligible_coverage"
            ),
            "enrolled_case_count": len(enrolled_case_ids),
            "source_eligible_case_count": source_coverage["eligible_cases"],
            "common_track_denominator": denominator,
            "enrolled_coverage": recomputed_three_track["coverage"],
            "source_eligible_coverage": (
                denominator / source_coverage["eligible_cases"]
                if source_coverage["eligible_cases"]
                else None
            ),
            "frozen_baseline_rule_ref": baseline_ref,
            "frozen_baseline_rule_sha256": baseline_sha256,
            "baseline_execution": baseline_execution,
            "scores_vs_routing_judgment": recomputed_three_track,
            "limitations": [
                "The routing judgment is not the independent finance outcome.",
                "The built-in review-all rule and per-case references are recomputed locally; this does not authenticate the source export or service that issued it.",
                "Source eligibility and consecutive selection remain operator-attested and are not independently verified here.",
            ],
        }

    receipts = export.get("finance_outcomes")
    coverage = export.get("finance_outcome_coverage")
    if not isinstance(receipts, list) or not isinstance(coverage, dict):
        raise ValueError("Study export is missing finance outcome coverage")
    coverage_fields = {
        "enrolled_cases",
        "eligible_cases",
        "adjudicated_cases",
        "missing_cases",
    }
    if set(coverage) != coverage_fields or any(
        type(coverage.get(field)) is not int for field in coverage_fields
    ):
        raise ValueError("Finance outcome coverage must contain strict integer counts")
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
    finance_adjudicators = set()
    for receipt in receipts:
        if not isinstance(receipt, dict):
            raise ValueError("Study export contains an invalid finance outcome receipt")
        case_id = _sha256(receipt.get("case_id"), "Finance receipt case_id")
        receipt_digest = _sha256(receipt.get("digest"), "Finance receipt digest")
        if case_id not in enrolled_case_ids or case_id in receipt_by_case:
            raise ValueError("Finance receipts do not map one-to-one to enrolled cases")
        if receipt.get("version") != "vaultops-finance-outcome.v1":
            raise ValueError("Finance receipt version is unsupported")
        adjudicator = receipt.get("adjudicator")
        adjudicator = _operator_identity(adjudicator, "Finance receipt adjudicator")
        if adjudicator in restricted_adjudicator_identities:
            raise ValueError("Finance adjudicator identity overlaps another study role")
        finance_adjudicators.add(adjudicator)
        _sha256(
            receipt.get("authoritative_source_ref_sha256"),
            "Finance receipt authoritative_source_ref_sha256",
        )
        _sha256(
            receipt.get("authoritative_evidence_sha256"),
            "Finance receipt authoritative_evidence_sha256",
        )
        _aware_timestamp(receipt.get("adjudicated_at"), "finance receipt adjudicated_at")
        if receipt.get("source_family_id") != source_family_id:
            raise ValueError("Finance receipt source family does not match the study protocol")
        outcome = receipt.get("outcome")
        if not isinstance(outcome, str) or outcome not in OUTCOMES:
            raise ValueError("Finance receipt has an unsupported outcome")
        if receipt.get("record_id") != f"{study_id}/{case_id}":
            raise ValueError("Finance receipt identity does not match its study and case")
        receipt_by_case[case_id] = {
            "digest": receipt_digest,
            "outcome": outcome,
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
    if ledger_case_ids != attested_eligible_case_ids:
        raise ValueError(
            "Economics ledger case identities do not match the attested eligible population"
        )
    if (ledger_case_ids & enrolled_case_ids) != enrolled_case_ids:
        raise ValueError("Economics ledger is missing an enrolled case")
    omitted_ledger_ids = ledger_case_ids - enrolled_case_ids
    if omitted_ledger_ids != attested_omitted_case_ids:
        raise ValueError(
            "Economics ledger omitted identities do not match the source attestation"
        )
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
        "format": "vaultops-finance-receipt-economics-handoff.v2",
        "handoff_status": "matched_source_denominator_and_enrolled_finance_cohort",
        "validation_basis": "local_digest_consistency_and_one_to_one_case_join",
        "external_m5_acceptance": "not_established",
        "evidence_assurance": EXPECTED_EVIDENCE_ASSURANCE,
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
        "three_track_routing_comparison": three_track_report,
        "finance_receipts_matched": len(receipt_by_case),
        "finance_adjudicator_identity_count": len(finance_adjudicators),
        "enrolled_outcome_labels_matched_to_finance_receipts": len(receipt_by_case),
        "economics": economics_summary,
        "limitations": [
            "This command does not authenticate who produced the export or ledger.",
            "Receipt matching does not prove source authority or adjudicator independence.",
            "Role separation checks compare exported operator identity strings; they do not prove distinct people, organizations, or blinding.",
            "The ledger row count and omitted count reconcile to the source-owner attestation, but omission row identities are not independently joined to source records by this command.",
            "Sampling completeness, cost evidence, and reviewer-time evidence remain operator-attested.",
            "The economics report is not independent M5 outcome verification.",
        ],
    }


def _write_output(result: dict[str, Any], path: Path) -> str:
    target = path.expanduser().resolve()
    if target.is_relative_to(ROOT):
        raise ValueError("handoff report must be outside the repository")
    if not target.parent.is_dir():
        raise ValueError("handoff report parent must exist")
    rendered = (json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode(
        "utf-8"
    )
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    descriptor = os.open(target, flags, 0o600)
    try:
        os.fchmod(descriptor, stat.S_IRUSR | stat.S_IWUSR)
        with os.fdopen(descriptor, "wb") as output:
            output.write(rendered)
            output.flush()
            os.fsync(output.fileno())
    except Exception:
        try:
            os.close(descriptor)
        except OSError:
            pass
        try:
            target.unlink()
        except OSError:
            pass
        raise
    return hashlib.sha256(rendered).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study-export", required=True, type=Path)
    parser.add_argument("--ledger", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path, help="New mode-0600 report file")
    args = parser.parse_args()
    try:
        export = _read_json(args.study_export, "Study export")
        ledger = _read_json(args.ledger, "Economics ledger")
        result = verify_handoff(export, ledger)
        report_sha256 = _write_output(result, args.output)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")
    print(
        f"handoff_status={result['handoff_status']}"
        " external_m5_acceptance=not_established"
        f" report_sha256={report_sha256}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
