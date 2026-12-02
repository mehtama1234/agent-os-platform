import asyncio
from types import SimpleNamespace

import pytest

from packages.core.schemas import TITOTurn
from packages.plane3_flywheel.heldout import case_loss
from packages.plane3_flywheel.tinker_adapter import TinkerLearner


def test_tinker_scores_exact_input_against_each_checkpoint():
    requests = []

    class Service:
        async def create_sampling_client(self, **selection):
            async def compute_logprobs(ids):
                requests.append((selection, ids))
                return [None, -1, -9] if "base_model" in selection else [None, -2, -8]

            return SimpleNamespace(compute_logprobs=compute_logprobs)

    learner = TinkerLearner.__new__(TinkerLearner)
    learner.service = Service()
    learner.sdk = SimpleNamespace(ModelInput=SimpleNamespace(from_ints=tuple))
    learner.reference_baseline_id = "base@123"
    turn = TITOTurn(
        prompt_token_ids=[11],
        output_token_ids=[12, 13],
        sampling_logprobs=[-5.0, -5.0],
        action_loss_mask=[1, 0],
    )

    async def compare():
        scorers = await learner.reference_scorers({"path": "sampler/step-1"})
        return [await case_loss(scorer, [turn]) for scorer in scorers]

    assert asyncio.run(compare()) == [1, 2]
    assert requests == [
        ({"base_model": "base@123"}, (11, 12, 13)),
        ({"model_path": "sampler/step-1"}, (11, 12, 13)),
    ]


@pytest.mark.parametrize(
    "scores", [[None], [None, None], [None, float("nan")], [None, 1]]
)
def test_missing_or_invalid_action_logprob_fails_scoring(scores):
    async def scorer(ids):
        return scores

    turn = TITOTurn(
        prompt_token_ids=[11],
        output_token_ids=[12],
        sampling_logprobs=[-1.0],
        action_loss_mask=[1],
    )
    with pytest.raises(ValueError):
        asyncio.run(case_loss(scorer, [turn]))
