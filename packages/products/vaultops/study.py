"""Paired observational results from a frozen cohort and independent adjudications."""

from collections import defaultdict
from math import sqrt

from packages.plane2_verification.macro_mcc import score_macro_mcc


def rate(successes, denominator):
    if not denominator:
        return None
    p = successes / denominator
    z = 1.959963984540054
    scale = 1 + z * z / denominator
    center = (p + z * z / (2 * denominator)) / scale
    half = z * sqrt(p * (1 - p) / denominator + z * z / (4 * denominator**2)) / scale
    return dict(
        value=p, lower=max(0, center - half), upper=min(1, center + half), n=denominator
    )


def routing_score(rows, field):
    if not rows:
        return None

    def label(value):
        return ["review"] if value == "review" else []

    scores = score_macro_mcc(
        ["review"],
        "review",
        [label(r["judgment"]) for r in rows],
        [label(r[field]) for r in rows],
    )
    counts = scores["per_family"]["review"]
    tp, fp, fn = (counts[k] for k in ("tp", "fp", "fn"))
    return dict(**counts, precision=rate(tp, tp + fp), recall=rate(tp, tp + fn))


def summarize(rows):
    paired = [
        r
        for r in rows
        if r["judgment"] in ("review", "matched") and r["incumbent"] is not None
    ]
    timed = [
        r
        for r in paired
        if r["judgment"] == "review"
        and r["incumbent_time"] is not None
        and r["vaultops_time"] is not None
    ]
    paired_exceptions = sum(r["judgment"] == "review" for r in paired)
    time = None
    if timed:

        def totals(key):
            support = sum(r[key]["support_seconds"] for r in timed)
            finance = sum(r[key]["finance_seconds"] for r in timed)
            return dict(
                support_seconds=support,
                finance_seconds=finance,
                total_seconds=support + finance,
            )

        old, new = totals("incumbent_time"), totals("vaultops_time")
        saved = old["total_seconds"] - new["total_seconds"]
        time = dict(
            incumbent=old,
            vaultops=new,
            saved_seconds=saved,
            reduction=saved / old["total_seconds"] if old["total_seconds"] else None,
        )
    return dict(
        enrolled=len(rows),
        pending=sum(r["judgment"] is None for r in rows),
        uncertain=sum(r["judgment"] == "uncertain" for r in rows),
        missing_incumbent=sum(r["incumbent"] is None for r in rows),
        paired=len(paired),
        score_denominator=len(paired),
        unscored_cases=len(rows) - len(paired),
        score_coverage=len(paired) / len(rows) if rows else None,
        incumbent=routing_score(paired, "incumbent"),
        vaultops=routing_score(paired, "vaultops"),
        paired_exceptions=paired_exceptions,
        timed_exceptions=len(timed),
        untimed_exceptions=paired_exceptions - len(timed),
        exception_time_coverage=(
            len(timed) / paired_exceptions if paired_exceptions else None
        ),
        time=time,
    )


def results(study, adjudication_receipts=None):
    rows, merchants = [], defaultdict(list)
    adjudication_receipts = adjudication_receipts or {}
    for key, case in study["cases"].items():
        history = case["history"]
        observed = case["observation"] or {}
        row = dict(
            case_id=key,
            merchant_id=case["merchant_id"],
            reference=case["reference"],
            charge_id=case["charge_id"],
            vaultops=case["routing"],
            incumbent=observed.get("routing"),
            incumbent_time=observed.get("incumbent_time"),
            vaultops_time=observed.get("vaultops_time"),
            observation_reference=observed.get("record_ref"),
            adjudication_receipt=adjudication_receipts.get(key),
            judgment=history[-1]["routing"] if history else None,
            history=history,
        )
        rows.append(row)
        merchants[row["merchant_id"]].append(row)
    return dict(
        study_id=study["study_id"],
        protocol=study["protocol"],
        enrolled_by=study["enrolled_by"],
        enrolled_at=study["enrolled_at"],
        sealed_by=study["sealed_by"],
        sealed_at=study["sealed_at"],
        snapshot_sha256=study["snapshot_sha256"],
        overall=summarize(rows),
        merchants={k: summarize(v) for k, v in merchants.items()},
        cases=rows,
    )
