import pytest

from apps.api.runtime_config import validate_slo_thresholds
from apps.api.service_telemetry import evaluate_slo


def test_slo_threshold_evaluation_reports_only_configured_violations():
    snapshot = {
        "server_error_rate": 0.1,
        "mean_duration_ms": 1500,
        "last_observed_minute": None,
    }
    evaluation = evaluate_slo(
        snapshot,
        {
            "max_server_error_rate": 0.05,
            "max_mean_duration_ms": 1000,
            "max_metric_age_minutes": 2,
        },
    )
    assert evaluation["state"] == "firing"
    assert {item["metric"] for item in evaluation["violations"]} == {
        "server_error_rate",
        "mean_duration_ms",
        "telemetry_age_minutes",
    }
    assert evaluate_slo(snapshot, {}) == {"state": "unconfigured", "violations": []}


def test_slo_threshold_configuration_is_tenant_bound_and_validated():
    validate_slo_thresholds(
        {"alpha": {"max_server_error_rate": 0.02}}, {"alpha", "beta"}
    )
    validate_slo_thresholds({"alpha": {"max_server_error_rate": 0}}, {"alpha"})
    with pytest.raises(ValueError, match="unknown tenant"):
        validate_slo_thresholds({"other": {"max_server_error_rate": 0.02}}, {"alpha"})
    with pytest.raises(ValueError, match="invalid value"):
        validate_slo_thresholds({"alpha": {"max_server_error_rate": 2}}, {"alpha"})
