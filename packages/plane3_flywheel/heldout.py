"""Compare fixed checkpoints on tenant-selected, verified reference actions."""

import math

from packages.core.schemas import TITOTurn
from packages.plane1_execution.tool_dispatch import digest
from .lineage import episode_origin


def freeze_case(run_id, doc, model, training_products, target):
    run = doc.get("run", {})
    if run.get("model_id") != model or not (doc.get("proof") or {}).get("verified"):
        raise ValueError("Holdout requires a verified run from the requested model")
    # Each current adapter has one golden task family, even if the user rewords the task.
    if run["product"] in training_products:
        raise ValueError(
            "Holdout fixture family also appears in the training selection"
        )
    turns = [TITOTurn.model_validate(turn) for turn in doc["turns"]]
    lineage, version = episode_origin(turns)
    if target is not None and target != lineage.training_target:
        raise ValueError(
            "Holdout checkpoint or tokenizer differs from the training target"
        )
    count = sum(sum(turn.action_loss_mask) for turn in turns)
    if not count:
        raise ValueError("Holdout case contains no reference action tokens")
    manifest = dict(
        run_id=run_id,
        product=run["product"],
        model_id=model,
        turns_sha256=digest(doc["turns"]),
        proof_sha256=digest(doc["proof"]),
        lineage=lineage.model_dump(),
        policy_version=version,
        action_tokens=count,
    )
    return manifest, turns


async def case_loss(scorer, turns):
    losses = []
    for turn in turns:
        ids = turn.prompt_token_ids + turn.output_token_ids
        scores = await scorer(ids)
        if len(scores) != len(ids):
            raise ValueError("Scorer returned misaligned token log probabilities")
        for score, mask in zip(
            scores[len(turn.prompt_token_ids) :], turn.action_loss_mask, strict=True
        ):
            if mask:
                if score is None or not math.isfinite(score) or score > 0:
                    raise ValueError(
                        "Scorer returned an invalid action log probability"
                    )
                losses.append(-score)
    return math.fsum(losses)


async def evaluate(learner, checkpoint, cases):
    baseline, candidate = await learner.reference_scorers(checkpoint)
    rows = []
    before, after = [], []
    for entry, turns in cases:
        before.append(await case_loss(baseline, turns))
        after.append(await case_loss(candidate, turns))
        count = entry["action_tokens"]
        rows.append(
            dict(
                run_id=entry["run_id"],
                action_tokens=count,
                baseline_nll=before[-1] / count,
                candidate_nll=after[-1] / count,
            )
        )
    total = sum(row["action_tokens"] for row in rows)
    base_nll, candidate_nll = math.fsum(before) / total, math.fsum(after) / total
    return dict(
        status="scored",
        cases=rows,
        action_tokens=total,
        baseline_nll=base_nll,
        candidate_nll=candidate_nll,
        candidate_minus_baseline_nll=candidate_nll - base_nll,
    )
