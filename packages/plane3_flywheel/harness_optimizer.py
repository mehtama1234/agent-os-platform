from packages.plane2_verification.macro_mcc import score_macro_mcc
import re


def ablate(families, terminal_family, ground_truth, baseline, candidate):
    reports = [
        score_macro_mcc(families, terminal_family, ground_truth, pred)
        for pred in (baseline, candidate)
    ]
    old, new = reports
    delta = new["macro_mcc"] - old["macro_mcc"]
    regressions = [
        f for f in families if new["per_family"][f]["mcc"] < old["per_family"][f]["mcc"]
    ]
    insufficient = any(s["insufficient_support"] for s in new["per_family"].values())
    return {
        "delta_mcc": delta,
        "regressions": regressions,
        "promote": delta > 0 and not regressions and not insufficient,
        "baseline": old,
        "candidate": new,
    }


def trigger_checks(skill):
    def terms(text):
        return set(re.findall(r"[a-z]{4,}", text.lower()))

    metadata = terms(skill.name + " " + skill.description)
    return [
        {"text": text, "expected": expected, "matched": bool(terms(text) & metadata)}
        for expected, examples in [
            (True, skill.positive_triggers),
            (False, skill.near_miss_triggers),
        ]
        for text in examples
    ]


async def optimize(skill, propose, evaluate):
    """The evaluator owns the frozen held-out suite. The proposer sees only the active skill."""
    candidate = await propose(skill.model_copy(deep=True))
    if candidate.slug != skill.slug:
        raise ValueError("Harness proposal changed the skill identity")
    report = ablate(**await evaluate(skill, candidate))
    triggers = trigger_checks(candidate)
    report["triggers"] = triggers
    report["promote"] &= all(case["matched"] == case["expected"] for case in triggers)
    return (candidate if report["promote"] else skill), report
