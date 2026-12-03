"""Sample one native token per sibling, then grade the selected artifact with its product cage."""

import asyncio
import json
import random
from functools import partial

from packages.core.schemas import AgentRun, Skill, TITOTurn
from packages.plane1_execution.prompt_compiler import PromptCompiler
from packages.plane1_execution.skill_registry import discover, invoke_skill
from packages.plane1_execution.tool_dispatch import digest
from packages.products.base import ROOT
from packages.products.registry import PRODUCTS
from .async_grpo_trainer import Group
from .sequence_stitcher import stitch_trajectory


def public_trace(trace):
    """Identify intermediate hosted weights without handing out their sampler paths."""
    lineage = trace["lineage"]
    if lineage["provider"] != "tinker":
        return trace
    result = trace.copy()
    if trace["policy_version"] > 0:
        result["lineage"] = {
            **lineage,
            "behavior_checkpoint": "sha256:" + digest(lineage["behavior_checkpoint"]),
        }
    if "published_to_learner" in trace:
        result["published_to_learner"] = "sha256:" + digest(
            trace["published_to_learner"]
        )
    return result


def freeze_task(doc):
    run = AgentRun.model_validate(doc["run"])
    adapter, cage = PRODUCTS[run.product]
    options = []
    for display, artifact in adapter.rollout_choices(doc["artifacts"]):
        verdict = cage.verify(run, artifact)
        options.append(
            dict(
                display=display,
                verified=verdict.verified,
                artifact_sha256=digest(artifact),
                verifier_sha256=digest(verdict.model_dump()),
            )
        )
    req = doc["request"]
    catalog = (
        {k: Skill.model_validate(v) for k, v in doc["skill_snapshot"].items()}
        if "skill_snapshot" in doc
        else discover(ROOT / "skills")
    )
    skills = [catalog[k] for k in req["skill_slugs"]]
    compiler = PromptCompiler(
        "Choose the artifact that satisfies the scoped task and product checks. Reply with A or B.",
        req["pinned_rules"],
        skills,
    )
    messages = compiler.compile(
        req["task"]
        + "\nConfirmed scope: "
        + json.dumps(doc["answers"], ensure_ascii=False),
        [invoke_skill(catalog, s.slug) for s in skills],
    )
    return run.run_id, messages, options


async def fresh_producers(learner, docs, config, size, origin, traces):
    tasks = [await asyncio.to_thread(freeze_task, doc) for doc in docs]
    encode = await learner.text_encoder()

    async def produce(index, version, checkpoint):
        source, messages, options = tasks[index % len(tasks)]
        choices = options.copy()
        random.Random(f"menu/{config.seed}/{index}").shuffle(choices)
        menu = dict(zip(("A", "B"), choices, strict=True))
        prompt = (
            json.dumps(messages, ensure_ascii=False)
            + "\n"
            + json.dumps(
                {key: option["display"] for key, option in menu.items()},
                ensure_ascii=False,
            )
            + "\nAnswer:"
        )
        prompt_ids = encode(prompt)
        identity = (
            checkpoint["checkpoint_id"] if checkpoint else learner.reference_baseline_id
        )
        lineage = origin.model_copy(
            update={
                "provider": learner.sampler_provider,
                "base_checkpoint": learner.reference_baseline_id,
                "behavior_checkpoint": identity,
            }
        )
        samples = await learner.sample_group(
            checkpoint, prompt_ids, size, config.seed + index
        )
        if len(samples) != size:
            raise ValueError("Sampler returned an incomplete sibling group")
        episodes, rewards, actions = [], [], []
        for token, logprob, decoded in samples:
            turn = TITOTurn(
                prompt_token_ids=prompt_ids,
                output_token_ids=[token],
                sampling_logprobs=[logprob],
                action_loss_mask=[1],
                policy_version=version,
                lineage=lineage,
            )
            option = menu.get(decoded.strip())
            reward = float(bool(option and option["verified"]))
            episodes.append(stitch_trajectory([turn]))
            rewards.append(reward)
            actions.append(
                dict(
                    output_token_ids=[token],
                    sampling_logprobs=[logprob],
                    action_loss_mask=[1],
                    choice=decoded.strip() if option else None,
                    reward=reward,
                )
            )
        trace = dict(
            index=index,
            source_run_id=source,
            prompt_token_ids=prompt_ids,
            policy_version=version,
            lineage=lineage.model_dump(),
            choices=menu,
            samples=actions,
        )
        traces.append(trace)
        return Group(
            version, episodes, rewards, identity, (source,) * size, trace=trace
        )

    return [partial(produce, index) for index in range(config.groups)]


def recorded_producers(groups, size):
    producers = []
    for key, episodes in groups.items():
        version, checkpoint = key[-2:]
        for start in range(0, len(episodes) - size + 1, size):
            seqs, rewards, sources = zip(*episodes[start : start + size])
            recorded = Group(version, list(seqs), list(rewards), checkpoint, sources)

            async def replay(_version, _weights, group=recorded):
                return group

            producers.append(replay)
    return producers
