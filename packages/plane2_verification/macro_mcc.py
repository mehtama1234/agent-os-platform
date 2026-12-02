from math import prod, sqrt
from statistics import mean


def score_macro_mcc(families, terminal_family, ground_truth, predictions):
    if (
        not families
        or len(set(families)) != len(families)
        or terminal_family not in families
    ):
        raise ValueError("Expected unique families including the terminal family")
    if len(ground_truth) != len(predictions) or not ground_truth:
        raise ValueError("Expected paired, nonempty observations")
    if any(set(row).difference(families) for row in [*ground_truth, *predictions]):
        raise ValueError("Unknown error family")
    scores = {}
    for family in families:
        tp = tn = fp = fn = 0
        for truth, prediction in zip(ground_truth, predictions, strict=True):
            if family != terminal_family and terminal_family in truth:
                continue
            actual, predicted = family in truth, family in prediction
            tp += actual and predicted
            tn += not actual and not predicted
            fp += predicted and not actual
            fn += actual and not predicted
        n = tp + tn + fp + fn
        denom = sqrt(prod([tp + fp, tp + fn, tn + fp, tn + fn]))
        scores[family] = dict(
            tp=tp,
            tn=tn,
            fp=fp,
            fn=fn,
            support=n,
            insufficient_support=min(tp + fn, tn + fp) == 0,
            mcc=(tp * tn - fp * fn) / denom if denom else 0.0,
            accuracy=(tp + tn) / n if n else 0.0,
        )
    return {
        "per_family": scores,
        "macro_mcc": mean(s["mcc"] for s in scores.values()),
        "macro_accuracy": mean(s["accuracy"] for s in scores.values()),
        "constant_predictions": all(set(p) == set(predictions[0]) for p in predictions),
    }
