import pytest

from scripts.pilot_economics import COST_CATEGORIES, calculate_report


def ledger(*, outcomes=("verified", "unresolved"), complete=True):
    return {
        "study_id": "a" * 32,
        "snapshot_sha256": "b" * 64,
        "protocol_ref": "protocol:freeze-01",
        "adjudicator_ref": "role:finance-reviewer",
        "sampling_complete": complete,
        "cases": [
            {
                "case_ref": f"case-{index}",
                "outcome": outcome,
                "adjudication_ref": f"judgment:{index}",
                "costs": {
                    category: {
                        "amount_usd": "1.25" if index == 0 and category == "inference" else "0.00",
                        "evidence_ref": f"cost:{index}:{category}",
                    }
                    for category in COST_CATEGORIES
                },
            }
            for index, outcome in enumerate(outcomes)
        ],
    }


def test_report_sums_all_eligible_cases_and_uses_only_verified_denominator():
    result = calculate_report(ledger())

    assert result["eligible_cases"] == 2
    assert result["outcomes"] == {
        "verified": 1,
        "unresolved": 1,
        "reversed": 0,
        "not_verified": 0,
    }
    assert result["total_eligible_attempt_cost_usd"] == "1.25"
    assert result["cost_per_verified_resolution_usd"] == "1.25"
    assert len(result["ledger_sha256"]) == 64
    assert len(result["case_evidence"]) == 2


def test_report_returns_undefined_when_no_resolution_is_verified():
    result = calculate_report(ledger(outcomes=("unresolved", "reversed")))

    assert result["independently_verified_resolutions"] == 0
    assert result["cost_per_verified_resolution_usd"] is None
    assert result["report_status"] == "undefined_no_verified_resolutions"


@pytest.mark.parametrize(
    "mutate, message",
    [
        (lambda data: data.update(sampling_complete=False), "sampling_complete"),
        (lambda data: data["cases"][0]["costs"].pop("human_review"), "every required category"),
        (
            lambda data: data["cases"][0]["costs"]["inference"].update(
                amount_usd="-0.01"
            ),
            "nonnegative",
        ),
        (
            lambda data: data["cases"][0]["costs"]["inference"].update(
                amount_usd="1000000000000.01"
            ),
            "at most 1000000000000.00",
        ),
        (
            lambda data: data["cases"][0].update(outcome="probably resolved"),
            "independently adjudicated",
        ),
        (
            lambda data: data["cases"].extend([data["cases"][0]] * 128),
            "more than 128",
        ),
    ],
)
def test_report_fails_closed_for_incomplete_or_invalid_evidence(mutate, message):
    data = ledger(outcomes=("verified",))
    mutate(data)

    with pytest.raises(ValueError, match=message):
        calculate_report(data)
