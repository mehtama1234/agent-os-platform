from dataclasses import dataclass, field

from packages.core import TITOTurn


@dataclass
class TokenSequence:
    token_ids: list[int] = field(default_factory=list)
    sampling_logprobs: list[float] = field(default_factory=list)
    action_loss_mask: list[int] = field(default_factory=list)


def extension_suffix(accumulated, prompt):
    return (
        prompt[len(accumulated) :]
        if prompt[: len(accumulated)] == accumulated
        else None
    )


def stitch_trajectory(turns, preserve_thinking=True):
    sequences = []
    previous_turn = None
    for raw in turns:
        if isinstance(raw, dict) and "prompt_ids" in raw:
            raw = raw | dict(
                prompt_token_ids=raw["prompt_ids"],
                output_token_ids=raw["output_ids"],
                sampling_logprobs=raw["logprobs"],
                action_loss_mask=raw.get(
                    "action_loss_mask", [1] * len(raw["output_ids"])
                ),
            )
        turn = TITOTurn.model_validate(raw)
        seq = sequences[-1] if sequences else None
        suffix = (
            extension_suffix(seq.token_ids, turn.prompt_token_ids)
            if previous_turn is not None
            and preserve_thinking
            and turn.permits_extension(previous_turn)
            else None
        )
        previous_turn = turn
        if suffix is None:
            seq = TokenSequence()
            sequences.append(seq)
            suffix = turn.prompt_token_ids
        seq.token_ids.extend(suffix + turn.output_token_ids)
        seq.sampling_logprobs.extend([0.0] * len(suffix) + turn.sampling_logprobs)
        seq.action_loss_mask.extend([0] * len(suffix) + turn.action_loss_mask)
    return sequences
