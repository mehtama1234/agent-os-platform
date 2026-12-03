"""Deterministic pure-Python contextual policy learner (multinomial logistic/softmax classifier)."""

from __future__ import annotations

from collections import Counter
import math
import random
from typing import Any


def _softmax(logits: list[float]) -> list[float]:
    max_logit = max(logits)
    exps = [math.exp(z - max_logit) for z in logits]
    total = sum(exps)
    return [e / total for e in exps]


def _compute_mcc(y_true: list[int], y_pred: list[int], num_classes: int) -> float:
    """Compute exact Matthews Correlation Coefficient (binary and Gorodkin multiclass)."""
    if not y_true or len(y_true) != len(y_pred) or num_classes < 2:
        return 0.0
    if num_classes == 2:
        tp = tn = fp = fn = 0
        for actual, pred in zip(y_true, y_pred):
            if actual == 1 and pred == 1:
                tp += 1
            elif actual == 0 and pred == 0:
                tn += 1
            elif actual == 0 and pred == 1:
                fp += 1
            else:
                fn += 1
        denom = math.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
        return (tp * tn - fp * fn) / denom if denom > 0.0 else 0.0

    confusion = [[0] * num_classes for _ in range(num_classes)]
    for actual, pred in zip(y_true, y_pred):
        confusion[actual][pred] += 1

    s = len(y_true)
    c = sum(confusion[k][k] for k in range(num_classes))
    t_k = [sum(confusion[k][j] for j in range(num_classes)) for k in range(num_classes)]
    p_k = [sum(confusion[i][k] for i in range(num_classes)) for k in range(num_classes)]

    num = c * s - sum(p * t for p, t in zip(p_k, t_k))
    den_left = s * s - sum(p * p for p in p_k)
    den_right = s * s - sum(t * t for t in t_k)
    denom = math.sqrt(max(0.0, float(den_left * den_right)))
    return num / denom if denom > 0.0 else 0.0


class ContextualPolicyLearner:
    """Deterministic feature-conditioned softmax policy learner with zero third-party deps."""

    def __init__(
        self,
        seed: int = 42,
        learning_rate: float = 0.5,
        l2_reg: float = 1e-3,
        epochs: int = 300,
    ) -> None:
        self.seed = int(seed)
        self.learning_rate = float(learning_rate)
        self.l2_reg = float(l2_reg)
        self.epochs = int(epochs)

        self.classes_: list[str] = []
        self.class_to_idx_: dict[str, int] = {}
        self.numeric_features_: list[str] = []
        self.categorical_features_: list[tuple[str, str]] = []
        self.feature_means_: list[float] = []
        self.feature_stds_: list[float] = []
        self.weights_: list[list[float]] = []
        self.biases_: list[float] = []
        self.baseline_probs_: list[float] = []

    def _fit_feature_schema(self, train_cases: list[dict[str, Any]]) -> None:
        numeric_keys: set[str] = set()
        categorical_pairs: set[tuple[str, str]] = set()
        for case in train_cases:
            features = case.get("features", {})
            if not isinstance(features, dict):
                raise ValueError("Each case must provide a 'features' dict")
            for key, value in features.items():
                if isinstance(value, bool):
                    numeric_keys.add(str(key))
                elif isinstance(value, (int, float)):
                    numeric_keys.add(str(key))
                elif value is not None:
                    categorical_pairs.add((str(key), str(value)))

        self.numeric_features_ = sorted(numeric_keys)
        self.categorical_features_ = sorted(categorical_pairs)

        means: list[float] = []
        stds: list[float] = []
        n = len(train_cases)
        for key in self.numeric_features_:
            vals = [self._extract_numeric(case.get("features", {}), key) for case in train_cases]
            mean_val = sum(vals) / n
            var_val = sum((v - mean_val) ** 2 for v in vals) / n
            std_val = math.sqrt(var_val)
            means.append(mean_val)
            stds.append(std_val if std_val > 1e-12 else 1.0)
        self.feature_means_ = means
        self.feature_stds_ = stds

    @staticmethod
    def _extract_numeric(features: dict[str, Any], key: str) -> float:
        value = features.get(key, 0.0)
        if isinstance(value, bool):
            return 1.0 if value else 0.0
        if isinstance(value, (int, float)) and math.isfinite(float(value)):
            return float(value)
        return 0.0

    def _featurize(self, features: dict[str, Any]) -> list[float]:
        vec: list[float] = []
        for idx, key in enumerate(self.numeric_features_):
            raw = self._extract_numeric(features, key)
            vec.append((raw - self.feature_means_[idx]) / self.feature_stds_[idx])
        for key, cat_val in self.categorical_features_:
            raw = features.get(key)
            vec.append(1.0 if raw is not None and str(raw) == cat_val else 0.0)
        return vec

    def fit(self, train_cases: list[dict[str, Any]]) -> "ContextualPolicyLearner":
        """Fit a deterministic L2-regularized multinomial logistic classifier on train_cases."""
        if not train_cases:
            raise ValueError("train_cases must be non-empty")

        labels = [str(case["label"]) for case in train_cases]
        self.classes_ = sorted(set(labels))
        if len(self.classes_) < 2:
            raise ValueError("train_cases must contain at least two distinct labels")
        self.class_to_idx_ = {label: idx for idx, label in enumerate(self.classes_)}

        counts = Counter(labels)
        total = len(train_cases)
        eps = 1e-6
        denom = total + eps * len(self.classes_)
        self.baseline_probs_ = [(counts[c] + eps) / denom for c in self.classes_]

        self._fit_feature_schema(train_cases)
        x_train = [self._featurize(case.get("features", {})) for case in train_cases]
        y_train = [self.class_to_idx_[str(case["label"])] for case in train_cases]

        num_classes = len(self.classes_)
        num_features = len(self.numeric_features_) + len(self.categorical_features_)
        rng = random.Random(self.seed)

        self.weights_ = [
            [rng.uniform(-0.01, 0.01) for _ in range(num_features)]
            for _ in range(num_classes)
        ]
        self.biases_ = [0.0 for _ in range(num_classes)]

        inv_n = 1.0 / len(x_train)
        for _ in range(self.epochs):
            grad_w = [[0.0] * num_features for _ in range(num_classes)]
            grad_b = [0.0] * num_classes

            for x_vec, target in zip(x_train, y_train):
                logits = [
                    self.biases_[c] + sum(w * xv for w, xv in zip(self.weights_[c], x_vec))
                    for c in range(num_classes)
                ]
                probs = _softmax(logits)
                for c in range(num_classes):
                    err = probs[c] - (1.0 if c == target else 0.0)
                    grad_b[c] += err
                    row_grad = grad_w[c]
                    for j, xv in enumerate(x_vec):
                        row_grad[j] += err * xv

            for c in range(num_classes):
                self.biases_[c] -= self.learning_rate * (grad_b[c] * inv_n)
                row_w = self.weights_[c]
                row_grad = grad_w[c]
                for j in range(num_features):
                    reg_term = self.l2_reg * row_w[j]
                    row_w[j] -= self.learning_rate * (row_grad[j] * inv_n + reg_term)

        return self

    def predict_proba(self, features: dict[str, Any]) -> dict[str, float]:
        """Predict class probabilities for a single feature dictionary."""
        if not self.classes_:
            raise RuntimeError("Learner must be fitted before calling predict_proba")
        x_vec = self._featurize(features)
        logits = [
            self.biases_[c] + sum(w * xv for w, xv in zip(self.weights_[c], x_vec))
            for c in range(len(self.classes_))
        ]
        probs = _softmax(logits)
        return {label: probs[idx] for idx, label in enumerate(self.classes_)}

    def predict(self, features: dict[str, Any]) -> str:
        """Predict the highest-probability class label for a single feature dictionary."""
        probs = self.predict_proba(features)
        return max(self.classes_, key=lambda label: probs[label])

    def fit_and_evaluate(
        self,
        train_cases: list[dict[str, Any]],
        holdout_cases: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Fit on train_cases and evaluate NLL uplift and MCC on holdout_cases."""
        if not holdout_cases:
            raise ValueError("holdout_cases must be non-empty")

        self.fit(train_cases)

        y_true: list[int] = []
        y_pred: list[int] = []
        candidate_nlls: list[float] = []
        baseline_nlls: list[float] = []
        predictions: list[dict[str, Any]] = []

        prob_floor = 1e-12
        for idx, case in enumerate(holdout_cases):
            true_label = str(case["label"])
            if true_label not in self.class_to_idx_:
                raise ValueError(f"Holdout label {true_label!r} not seen in train_cases")
            true_idx = self.class_to_idx_[true_label]
            probs_dict = self.predict_proba(case.get("features", {}))
            pred_label = max(self.classes_, key=lambda label: probs_dict[label])
            pred_idx = self.class_to_idx_[pred_label]

            cand_p = max(prob_floor, probs_dict[true_label])
            base_p = max(prob_floor, self.baseline_probs_[true_idx])
            cand_nll = -math.log(cand_p)
            base_nll = -math.log(base_p)

            y_true.append(true_idx)
            y_pred.append(pred_idx)
            candidate_nlls.append(cand_nll)
            baseline_nlls.append(base_nll)
            predictions.append(
                {
                    "index": idx,
                    "label": true_label,
                    "predicted_label": pred_label,
                    "probabilities": probs_dict,
                    "candidate_nll": cand_nll,
                    "baseline_nll": base_nll,
                    "correct": pred_idx == true_idx,
                }
            )

        mean_candidate_nll = sum(candidate_nlls) / len(candidate_nlls)
        mean_baseline_nll = sum(baseline_nlls) / len(baseline_nlls)
        holdout_mcc = _compute_mcc(y_true, y_pred, len(self.classes_))
        holdout_accuracy = sum(1 for a, b in zip(y_true, y_pred) if a == b) / len(y_true)

        feature_names = list(self.numeric_features_) + [
            f"{k}={v}" for k, v in self.categorical_features_
        ]
        return {
            "seed": self.seed,
            "classes": list(self.classes_),
            "feature_names": feature_names,
            "train_size": len(train_cases),
            "holdout_size": len(holdout_cases),
            "baseline_nll": mean_baseline_nll,
            "candidate_nll": mean_candidate_nll,
            "candidate_minus_baseline_nll": mean_candidate_nll - mean_baseline_nll,
            "holdout_mcc": holdout_mcc,
            "holdout_accuracy": holdout_accuracy,
            "predictions": predictions,
        }
