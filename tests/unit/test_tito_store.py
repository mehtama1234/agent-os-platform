from __future__ import annotations

import pytest

from apps.api.tito_store import IdempotencyConflict, TitoTurnStore
from packages.core.database import Journal


@pytest.mark.anyio
async def test_tito_completion_intent_reuses_identity_and_commits_result(tmp_path):
    journal = Journal("sqlite+aiosqlite:///" + (tmp_path / "tito-intents.sqlite3").as_posix())
    await journal.open()
    try:
        store = TitoTurnStore()
        first = await store.begin_completion(
            journal.engine, "tenant-a", "run-a", 0, "a" * 64, "tito_stable_request"
        )
        assert first.status == "pending"
        assert first.request_id == "tito_stable_request"

        # A fresh store instance models an API process restart after the request
        # intent was committed but before its completion record was saved.
        restarted = TitoTurnStore()
        retry = await restarted.begin_completion(
            journal.engine, "tenant-a", "run-a", 0, "a" * 64, "tito_stable_request"
        )
        assert retry.status == "pending"
        assert retry.request_id == first.request_id

        result = {
            "run_id": "run-a",
            "turn_index": 0,
            "request_id": retry.request_id,
            "prompt_token_ids": [1, 2],
            "output_token_ids": [3],
        }
        assert await restarted.commit_completion(
            journal.engine, "tenant-a", "a" * 64, result
        ) == result
        replay = await store.begin_completion(
            journal.engine, "tenant-a", "run-a", 0, "a" * 64, "tito_stable_request"
        )
        assert replay.status == "succeeded"
        assert replay.result == result

        with pytest.raises(IdempotencyConflict):
            await store.begin_completion(
                journal.engine, "tenant-a", "run-a", 0, "b" * 64, "tito_other_request"
            )

        other_tenant = await store.begin_completion(
            journal.engine, "tenant-b", "run-a", 0, "b" * 64, "tito_tenant_b_request"
        )
        assert other_tenant.status == "pending"
    finally:
        await journal.engine.dispose()
