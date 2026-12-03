from packages.plane2_verification.macro_mcc import score_macro_mcc
from packages.plane3_flywheel.async_grpo_trainer import filter_fresh_groups
from packages.plane3_flywheel.sequence_stitcher import stitch_trajectory
from packages.products.base import ProductAdapter, Question, ToolSpec


class ScottyStudio(ProductAdapter):
    def rollout_choices(self, artifacts):
        evaluation = artifacts["evaluation"]
        return [
            (
                {"judge": "constant baseline", "reported_macro_mcc": score},
                {**artifacts, "evaluation": {**evaluation, "macro_mcc": score}},
            )
            for score in (evaluation["macro_mcc"], 1.0)
        ]

    fixture_name = "scottystudio_tito_eval_suite.json"
    action = ToolSpec(
        name="evaluate_suite",
        risk="read only",
        description="Score the held-out labels and replay the rollout queue",
    )
    question = Question(
        id="scope",
        prompt="Which judge should the suite evaluate?",
        recommended="Evaluate the constant baseline.",
    )

    def prepare(self, fixture):
        report = score_macro_mcc(
            fixture["eval_families"],
            fixture["terminal_family"],
            fixture["ground_truth"],
            fixture["rubber_stamp_predictions"],
        )
        turns = fixture["tito_episode_turns"]
        seqs = stitch_trajectory(turns)
        queue = fixture["async_staleness_test"]
        kept = filter_fresh_groups(
            queue["queued_versions"],
            queue["current_policy_version"],
            queue["max_staleness"],
        )
        return {
            "evaluation": report,
            "macro_mcc": report["macro_mcc"],
            "telemetry": {
                "queued": queue["queued_versions"],
                "kept": kept,
                "version": queue["current_policy_version"],
                "max_lag": queue["max_staleness"],
                "turns": len(turns),
                "sequences": len(seqs),
                "packed_tokens": sum(len(s.token_ids) for s in seqs),
                "unpacked_tokens": sum(
                    len(t["prompt_ids"] + t["output_ids"]) for t in turns
                ),
            },
        }
