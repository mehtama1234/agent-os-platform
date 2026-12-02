from packages.core import TITOTurn


def append_turn(journal, raw):
    turn = TITOTurn.model_validate(raw)
    previous = journal[-1] if journal else None
    extends = False
    if previous and turn.permits_extension(TITOTurn.model_validate(previous)):
        prior = previous["prompt_token_ids"] + previous["output_token_ids"]
        extends = turn.prompt_token_ids[: len(prior)] == prior
    record = turn.model_copy(update={"extends_prev_turn": extends}).model_dump()
    journal.append(record)
    return record
