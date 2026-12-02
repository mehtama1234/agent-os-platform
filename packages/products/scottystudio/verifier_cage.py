from packages.plane2_verification.verifier_cages.base import VerifierReport
from .adapter import ScottyStudio


class Cage:
    def verify(self, run, artifacts):
        fx = ScottyStudio().fixture()
        telemetry = artifacts["telemetry"]
        evaluation = artifacts["evaluation"]
        passed = (
            evaluation["macro_mcc"] == fx["expected_rubber_stamp_macro_mcc"]
            and evaluation["constant_predictions"]
            and telemetry["sequences"] == fx["expected_stitched_sequences"]
            and telemetry["kept"]
            == fx["async_staleness_test"]["expected_kept_versions"]
        )
        return VerifierReport(
            verified=passed,
            evidence=artifacts,
            findings=[
                "Scored four families with terminal exclusion.",
                "Replayed the versioned rollout queue.",
            ],
            limits="Fixture calibration and replay do not measure production judge quality or GPU utilization.",
        )
