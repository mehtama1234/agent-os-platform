import asyncio
from copy import deepcopy

import pytest

from packages.core import TITOTurn
from packages.plane1_execution.prompt_compiler import PromptCompiler
from packages.plane1_execution.security_proxy import select_only
from packages.plane1_execution.skill_registry import discover, invoke_skill
from packages.plane1_execution.tool_dispatch import simulate_refund
from packages.plane2_verification.distillation import (
    parallel_distill_refine,
    pass_at_k,
    tournament,
)
from packages.plane2_verification.macro_mcc import score_macro_mcc
from packages.plane2_verification.tito_store import append_turn
from packages.plane3_flywheel.async_grpo_trainer import (
    AsyncGRPOTrainer,
    Group,
    OfflineLearner,
)
from packages.plane3_flywheel.sequence_stitcher import stitch_trajectory
from packages.products.base import ROOT
from packages.products.registry import PRODUCTS


def test_prefix_survives_compaction_and_disclosure():
    catalog = discover(ROOT / "skills")
    body = invoke_skill(catalog, "scoped-review")
    compiler = PromptCompiler("system", ["never delete"], catalog.values())
    headers = []
    for i in range(20):
        history = [
            {"role": "tool", "content": "x" * 6001},
            {"role": "user", "content": str(i)},
        ]
        head, task, summary, latest = compiler.compile("pinned task", history)
        assert (
            head["content"].count("never delete") == 1
            and task["content"] == "pinned task"
        )
        assert latest == history[-1] and body["content"] not in head["content"]
        headers.append(head["content"].encode())
    assert len(set(headers)) == 1 and compiler.compaction_count == 20
    assert compiler.prefix_reuse_ratio >= 0.80
    assert all(
        body["content"] not in message["content"]
        for message in compiler.compile("pinned task", [])
    )
    assert compiler.compile("pinned task", [body])[-1] == body


def test_read_only_ast_and_ledger_retries():
    assert select_only("SELECT account FROM reports LIMIT 3")
    for sql in [
        "SELECT do_work()",
        "select 1; update ledger set amount=1",
        "SELECT * INTO temp x FROM t",
        "SELECT * FROM t FOR UPDATE",
    ]:
        assert not select_only(sql)
    ledger = {"receipts": {}, "refunded_cents": 0}
    preview = deepcopy(ledger)
    assert simulate_refund(preview, "r", {"amount_cents": 42}) == simulate_refund(
        preview, "r", {"amount_cents": 42}
    )
    assert ledger["refunded_cents"] == 0 and preview["refunded_cents"] == 42
    with pytest.raises(ValueError):
        simulate_refund(preview, "r", {"amount_cents": 43})


def test_tito_alignment_extension_split_and_observation_masks():
    journal = []
    prompt = [1]
    for i in range(10):
        turn = TITOTurn(
            prompt_token_ids=prompt,
            output_token_ids=[i],
            sampling_logprobs=[-0.25],
            action_loss_mask=[1],
        )
        append_turn(journal, turn)
        prompt = prompt + [i, 2]
    assert all(t["extends_prev_turn"] for t in journal[1:])
    (seq,) = stitch_trajectory(journal)
    assert seq.token_ids == prompt[:-1] and seq.action_loss_mask == [0, 1] * 10
    assert len(stitch_trajectory(journal + [journal[0]])) == 2
    for boundary in ({"extends_prev_turn": False}, {"policy_version": 1}):
        pair = [journal[0]]
        second = journal[1] | boundary
        assert not append_turn(pair, second)["extends_prev_turn"]
        separated = stitch_trajectory([journal[0], second])
        assert len(separated) == 2
        assert separated[1].action_loss_mask == [0] * len(
            second["prompt_token_ids"]
        ) + [1]
    with pytest.raises(ValueError):
        TITOTurn.model_validate(journal[0] | {"sampling_logprobs": []})


def test_terminal_exclusion_and_support():
    report = score_macro_mcc(
        ["terminal", "data", "other"],
        "terminal",
        [["terminal"], ["data"], []],
        [["data"], ["data"], []],
    )
    assert report["per_family"]["data"]["support"] == 2
    assert report["per_family"]["data"]["mcc"] == 1
    assert report["per_family"]["other"]["insufficient_support"]


def test_search_and_bounded_learner():
    assert pass_at_k(4, 2, 2) == pytest.approx(5 / 6)
    assert tournament([1, 2, 3], max) == 3
    assert parallel_distill_refine(
        [1, 2], lambda x: x > 1, lambda xs: max(x for x, v in xs if v), lambda x: x + 1
    ) == (3, True)

    async def learn():
        trainer = AsyncGRPOTrainer(OfflineLearner(), 8, 8)
        fx = PRODUCTS["scottystudio"][0].fixture()
        a, b = [stitch_trajectory([t]) for t in fx["tito_episode_turns"]]
        for version, rewards in [(3, [1, 0]), (9, [1, 0]), (4, [0, 0]), (8, [1, 0])]:
            await trainer.queue.put(Group(version, [a, b], rewards))
        checkpoint = await trainer.step()
        assert checkpoint and any(checkpoint["logits"])
        assert (trainer.version, trainer.dropped, trainer.zero_variance) == (9, 2, 1)

    asyncio.run(learn())


def test_replay_requires_the_checkpoint_that_owned_the_behavior_version():
    async def train():
        trainer = AsyncGRPOTrainer(OfflineLearner(), base_checkpoint="base")
        fixture = PRODUCTS["scottystudio"][0].fixture()
        episodes = [stitch_trajectory([t]) for t in fixture["tito_episode_turns"]]
        wrong = Group(0, episodes, [1, 0], "different", ("other-a", "other-b"))
        assert await trainer.step(first=[wrong]) is None
        accepted = Group(0, episodes, [1, 0], "base", ("a", "b"))
        checkpoint = await trainer.step(first=[accepted])
        assert trainer.used_sources == {"a", "b"} and trainer.dropped == 1
        accepted_next = Group(
            1, episodes, [1, 0], checkpoint["checkpoint_id"], ("c", "d")
        )
        assert await trainer.step(first=[accepted_next])
        assert trainer.used_sources == {"a", "b", "c", "d"}

    asyncio.run(train())


def test_matching_token_ids_from_different_tokenizers_start_new_sequences():
    from packages.core.policy import MockPolicy

    first = dict(
        prompt_token_ids=[1],
        output_token_ids=[2],
        sampling_logprobs=[0.0],
        action_loss_mask=[1],
        lineage=MockPolicy.lineage.model_dump(),
        policy_version=0,
    )
    next_capture = first | {
        "prompt_token_ids": [1, 2, 3],
        "extends_prev_turn": True,
        "lineage": first["lineage"] | {"tokenizer_revision": "other"},
    }
    journal = []
    append_turn(journal, first)
    assert not append_turn(journal, next_capture)["extends_prev_turn"]
    assert len(stitch_trajectory([first, next_capture])) == 2


def test_cages_reject_modified_artifacts():
    adapter, cage = PRODUCTS["citedesk"]
    draft = adapter.prepare(adapter.fixture())
    draft["pinned_citations"][0]["sha256"] = "wrong"
    assert not cage.verify(None, draft).verified
    adapter, cage = PRODUCTS["forgeproof"]
    assert not cage.verify(None, {"candidate": "pass"}).verified
