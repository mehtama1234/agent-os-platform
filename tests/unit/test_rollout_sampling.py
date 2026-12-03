import asyncio
from types import SimpleNamespace

import pytest

from packages.plane3_flywheel.tinker_adapter import TinkerLearner
from packages.plane3_flywheel.product_rollouts import public_trace
from packages.plane3_flywheel.async_grpo_trainer import (
    AsyncGRPOTrainer,
    Group,
    OfflineLearner,
)
from packages.plane3_flywheel.sequence_stitcher import TokenSequence


def test_tinker_rollouts_select_exact_snapshot_and_keep_native_probabilities():
    selections = []
    seq = SimpleNamespace(tokens=[12], logprobs=[-3.25])

    class Sampler:
        def get_base_model(self):
            return "base"

        def get_tokenizer(self):
            return SimpleNamespace(decode=lambda tokens: " B")

        async def sample(self, prompt, num_samples, sampling_params):
            assert prompt == (3, 7) and num_samples == 2
            assert (
                sampling_params["max_tokens"] == 1
                and sampling_params["temperature"] == 1
            )
            return SimpleNamespace(sequences=[seq, seq])

    class Service:
        async def create_sampling_client(self, **selection):
            selections.append(selection)
            return Sampler()

    learner = TinkerLearner.__new__(TinkerLearner)
    learner.reference_baseline_id = "base"
    learner.service = Service()
    learner.sdk = SimpleNamespace(
        ModelInput=SimpleNamespace(from_ints=tuple), SamplingParams=dict
    )
    for checkpoint in (None, {"path": "saved-step"}):
        result = asyncio.run(learner.sample_group(checkpoint, [3, 7], 2, 4))
        assert result == [(12, -3.25, " B")] * 2
    assert selections == [{"base_model": "base"}, {"model_path": "saved-step"}]
    seq.logprobs = None
    with pytest.raises(ValueError, match="behavior probability"):
        asyncio.run(learner.sample_group(None, [3, 7], 2, 4))


def test_hosted_trace_identifies_weights_without_exposing_the_sampler_paths():
    trace = dict(
        policy_version=1,
        lineage={"provider": "tinker", "behavior_checkpoint": "tinker://private/one"},
        published_to_learner="tinker://private/two",
    )
    public = public_trace(trace)
    assert "tinker://" not in str(public)
    later = public_trace(
        {
            **trace,
            "lineage": {
                "provider": "tinker",
                "behavior_checkpoint": trace["published_to_learner"],
            },
        }
    )
    assert public["published_to_learner"] == later["lineage"]["behavior_checkpoint"]
    assert trace["lineage"]["behavior_checkpoint"] == "tinker://private/one"


def test_straggling_producer_is_dropped_after_other_workers_advance():
    async def run():
        trainer = AsyncGRPOTrainer(OfflineLearner(), base_checkpoint="initial")
        release_slow = asyncio.Event()
        groups = []

        def producer(slow):
            async def sample(version, weights):
                if slow:
                    await release_slow.wait()
                checkpoint = weights["checkpoint_id"] if weights else "initial"
                group = Group(
                    version,
                    [
                        [TokenSequence([1], [-5.5], [1])],
                        [TokenSequence([2], [-5.5], [1])],
                    ],
                    [0, 1],
                    checkpoint,
                )
                groups.append(group)
                return group

            return sample

        async def consumed(_):
            if trainer.version >= 5:
                release_slow.set()

        await asyncio.wait_for(
            trainer.fit(
                [producer(True)] + [producer(False) for _ in range(6)],
                concurrency=2,
                on_group=consumed,
            ),
            timeout=10,
        )
        assert trainer.version == 6 and trainer.dropped == 1
        stale = next(g for g in groups if g.disposition == "dropped")
        assert stale.version == 0 and stale.consumed_at_version >= 5

    asyncio.run(run())
