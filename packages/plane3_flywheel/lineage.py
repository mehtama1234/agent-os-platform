"""Determine which sampler produced a journaled episode before training on it."""

from packages.core.schemas import TITOTurn


def episode_origin(turns: list[TITOTurn]):
    if not turns or any(t.lineage is None or t.policy_version is None for t in turns):
        raise ValueError(
            "Training requires a captured tokenizer, checkpoints and sampling version on every turn"
        )
    first = turns[0]
    if any(
        (t.lineage, t.policy_version) != (first.lineage, first.policy_version)
        for t in turns[1:]
    ):
        raise ValueError("Episode spans multiple tokenizers or behavior policies")
    return first.lineage, first.policy_version
