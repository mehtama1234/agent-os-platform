import asyncio
from types import SimpleNamespace

import pytest

from packages.core.schemas import TITOTurn
from packages.plane3_flywheel.heldout import case_loss
from packages.plane3_flywheel.tinker_adapter import TinkerLearner
from packages.products.vaultops.routing_eval import routing_choice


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


def test_routing_runs_both_actions_on_identical_context_and_fails_closed():
    inputs = []

    async def scorer(ids):
        inputs.append(ids)
        preferred = ord("A") if ids[0] == ord("x") else ord("B")
        return [None] * (len(ids) - 1) + [-0.1 if ids[-1] == preferred else -3.0]

    encode = lambda text: list(text.encode())
    first = asyncio.run(routing_choice(encode, scorer, "x"))
    second = asyncio.run(routing_choice(encode, scorer, "y"))
    assert [first["disposition"], second["disposition"]] == ["review", "matched"]
    assert inputs == [encode(text) for text in ("xA", "xB", "yA", "yB")]
    assert first["choice_logprobs"] == [-0.1, -3.0]
    assert second["sampling_logprobs"] == [0.0] and second["action_loss_mask"] == [1]
    with pytest.raises(ValueError, match="distinct token"):
        asyncio.run(routing_choice(lambda _: [1], scorer, "x"))

    async def incomplete(ids):
        return [None] * len(ids)

    with pytest.raises(ValueError, match="conditional probability"):
        asyncio.run(routing_choice(encode, incomplete, "x"))


def test_hosted_routing_uses_the_training_tokenizer_and_saved_sampler():
    calls = []

    class Tokenizer:
        def encode(self, text, *, add_special_tokens):
            assert not add_special_tokens
            return {"case features": [37, 42], "A": [11], "B": [18]}[text]

    class Service:
        async def create_sampling_client(self, *, model_path):
            assert model_path == "candidate-v1"

            async def compute_logprobs(ids):
                calls.append(ids)
                return [None, -1.0, -0.2 if ids[-1] == 18 else -2.0]

            return SimpleNamespace(compute_logprobs=compute_logprobs)

    learner = TinkerLearner.__new__(TinkerLearner)
    learner.client = SimpleNamespace(get_tokenizer=Tokenizer)
    learner.service = Service()
    learner.sdk = SimpleNamespace(ModelInput=SimpleNamespace(from_ints=tuple))

    async def decide():
        encode = await learner.text_encoder()
        scorer = await learner.candidate_scorer({"path": "candidate-v1"})
        return await routing_choice(encode, scorer, "case features")

    assert asyncio.run(decide())["disposition"] == "matched"
    assert calls == [(37, 42, 11), (37, 42, 18)]
