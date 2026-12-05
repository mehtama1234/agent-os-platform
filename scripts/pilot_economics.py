"""Calculate a fail-closed, evidence-referenced pilot cost report.

This command validates operator-supplied ledger references and totals; it does
not verify source evidence, adjudicator independence, or cohort completeness.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Any


COST_CATEGORIES = (
    "inference",
    "sandbox",
    "storage",
    "connector_upkeep",
    "human_review",
    "integration_support",
)
REVIEW_TIME_CATEGORIES = (
    "support_seconds",
    "finance_operating_seconds",
    "finance_adjudication_seconds",
)
OUTCOMES = ("verified", "unresolved", "reversed", "not_verified")
CENT = Decimal("0.01")
MAX_CASES = 128
MAX_AMOUNT_USD = Decimal("1000000000000.00")


def _reference(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 256:
        raise ValueError(f"{field} must be a nonempty opaque reference of at most 256 characters")
    return value.strip()


def _usd_amount(value: Any) -> Decimal:
    if not isinstance(value, str):
        raise ValueError("Cost amounts must be decimal strings in USD")
    try:
        amount = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError("Cost amounts must be valid decimal strings in USD") from exc
    if (
        not amount.is_finite()
        or amount < 0
        or amount > MAX_AMOUNT_USD
        or amount.as_tuple().exponent < -2
    ):
        raise ValueError(
            "Cost amounts must be finite, nonnegative, at most "
            "1000000000000.00 USD, and have at most two decimals"
        )
    return amount


def _money(value: Decimal) -> str:
    return format(value.quantize(CENT, rounding=ROUND_HALF_UP), ".2f")


def calculate_report(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate an operator ledger and calculate cost per verified resolution."""
    if not isinstance(payload, dict):
        raise ValueError("Input must be a JSON object")
    expected_fields = {
        "study_id", "snapshot_sha256", "protocol_ref", "adjudicator_ref",
        "sampling_complete", "cases",
    }
    if set(payload) != expected_fields:
        raise ValueError("Input must contain only the documented pilot ledger fields")
    study_id = payload.get("study_id")
    if not isinstance(study_id, str) or len(study_id) != 32 or any(
        char not in "0123456789abcdef" for char in study_id
    ):
        raise ValueError("study_id must be a 32-character lowercase hexadecimal ID")
    snapshot_sha256 = payload.get("snapshot_sha256")
    if not isinstance(snapshot_sha256, str) or len(snapshot_sha256) != 64 or any(
        char not in "0123456789abcdef" for char in snapshot_sha256
    ):
        raise ValueError("snapshot_sha256 must be a 64-character lowercase hexadecimal digest")
    protocol_ref = _reference(payload.get("protocol_ref"), "protocol_ref")
    adjudicator_ref = _reference(payload.get("adjudicator_ref"), "adjudicator_ref")
    if payload.get("sampling_complete") is not True:
        raise ValueError("sampling_complete must be true before reporting pilot economics")

    cases = payload.get("cases")
    if not isinstance(cases, list) or not cases:
        raise ValueError("cases must contain every eligible case in the frozen cohort")
    if len(cases) > MAX_CASES:
        raise ValueError(f"A study cannot contain more than {MAX_CASES} eligible cases")
    seen: set[str] = set()
    counts = {outcome: 0 for outcome in OUTCOMES}
    category_totals = {category: Decimal("0") for category in COST_CATEGORIES}
    review_time_totals = {category: 0 for category in REVIEW_TIME_CATEGORIES}
    review_time_presence: set[bool] = set()
    evidence = []

    for case in cases:
        if not isinstance(case, dict):
            raise ValueError("Each case must be a JSON object")
        if set(case) not in (
            {"case_ref", "outcome", "adjudication_ref", "costs"},
            {"case_ref", "outcome", "adjudication_ref", "costs", "reviewer_time"},
        ):
            raise ValueError("Each case must contain only the documented ledger fields")
        case_ref = _reference(case.get("case_ref"), "case_ref")
        if case_ref in seen:
            raise ValueError("case_ref values must be unique")
        seen.add(case_ref)
        outcome = case.get("outcome")
        if outcome not in OUTCOMES:
            raise ValueError("Each case outcome must be independently adjudicated")
        adjudication_ref = _reference(case.get("adjudication_ref"), "adjudication_ref")
        costs = case.get("costs")
        if not isinstance(costs, dict) or set(costs) != set(COST_CATEGORIES):
            raise ValueError(
                "Each case must include evidence-backed costs for every required category"
            )
        cost_evidence = {}
        for category in COST_CATEGORIES:
            item = costs[category]
            if not isinstance(item, dict) or set(item) != {"amount_usd", "evidence_ref"}:
                raise ValueError("Each cost category requires an amount and evidence reference")
            amount = _usd_amount(item.get("amount_usd"))
            evidence_ref = _reference(item.get("evidence_ref"), f"{category}.evidence_ref")
            category_totals[category] += amount
            cost_evidence[category] = evidence_ref
        has_review_time = "reviewer_time" in case
        review_time_presence.add(has_review_time)
        reviewer_time = None
        if has_review_time:
            raw_reviewer_time = case["reviewer_time"]
            expected_time_fields = {
                name
                for category in REVIEW_TIME_CATEGORIES
                for name in (category, f"{category.removesuffix('_seconds')}_evidence_ref")
            }
            if (
                not isinstance(raw_reviewer_time, dict)
                or set(raw_reviewer_time) != expected_time_fields
            ):
                raise ValueError(
                    "reviewer_time must include seconds and evidence references for "
                    "support, finance operating, and finance adjudication time"
                )
            reviewer_time = {}
            for category in REVIEW_TIME_CATEGORIES:
                seconds = raw_reviewer_time[category]
                if type(seconds) is not int or seconds < 0:
                    raise ValueError("Reviewer time must be nonnegative integer seconds")
                evidence_key = f"{category.removesuffix('_seconds')}_evidence_ref"
                reviewer_time[category] = seconds
                reviewer_time[evidence_key] = _reference(
                    raw_reviewer_time[evidence_key],
                    f"{category}.evidence_ref",
                )
                review_time_totals[category] += seconds
        counts[outcome] += 1
        row = {
            "case_ref": case_ref,
            "outcome": outcome,
            "adjudication_ref": adjudication_ref,
            "cost_evidence": cost_evidence,
        }
        if reviewer_time is not None:
            row["reviewer_time"] = reviewer_time
        evidence.append(row)

    if len(review_time_presence) > 1:
        raise ValueError("Reviewer time must be reported for every case or none")

    total_cost = sum(category_totals.values(), Decimal("0"))
    ledger_sha256 = hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    verified = counts["verified"]
    ratio = (
        (total_cost / verified).quantize(CENT, rounding=ROUND_HALF_UP)
        if verified
        else None
    )
    return {
        "format": "vaultops-cost-per-verified-resolution/v2",
        "study_id": study_id,
        "snapshot_sha256": snapshot_sha256,
        "ledger_sha256": ledger_sha256,
        "protocol_ref": protocol_ref,
        "adjudicator_ref": adjudicator_ref,
        "operator_attested_complete_consecutive_cohort": True,
        "outcome_verification_basis": "operator_attested_not_independently_verified",
        "eligible_cases": len(cases),
        "outcomes": counts,
        "currency": "USD",
        "costs_by_category_usd": {
            category: _money(category_totals[category])
            for category in COST_CATEGORIES
        },
        "reviewer_time_status": "reported" if True in review_time_presence else "not_reported",
        "operator_attested_m5_accounting_status": (
            "complete_with_reviewer_time"
            if True in review_time_presence
            else "incomplete_missing_reviewer_time"
        ),
        "reviewer_time_seconds_by_category": (
            review_time_totals if True in review_time_presence else None
        ),
        "total_eligible_attempt_cost_usd": _money(total_cost),
        "operator_attested_verified_resolutions": verified,
        "cost_per_operator_attested_verified_resolution_usd": (
            _money(ratio) if ratio is not None else None
        ),
        "operator_attested_report_status": (
            "reported"
            if ratio is not None
            else "undefined_no_operator_attested_verified_resolutions"
        ),
        # Compatibility fields retained for consumers of the v1 report shape.
        "independently_verified_resolutions": verified,
        "cost_per_verified_resolution_usd": _money(ratio) if ratio is not None else None,
        "report_status": "reported" if ratio is not None else "undefined_no_verified_resolutions",
        "case_evidence": evidence,
        "limitations": [
            "Evidence references and operator cohort attestation are not "
            "independently verified by this tool.",
            "Outcome counts and cost ratios use operator-supplied labels; the "
            "compatibility fields named independently_verified_resolutions and "
            "cost_per_verified_resolution_usd do not establish independent verification.",
            "Include costs for unresolved, reversed, failed, and not-verified eligible attempts.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Protected JSON cost ledger")
    args = parser.parse_args()
    try:
        payload = json.loads(args.input.read_text(encoding="utf-8"))
        report = calculate_report(payload)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
