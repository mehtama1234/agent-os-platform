import asyncio
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import insert, select

from apps.api.purpose_consent import PurposeConsentLedger
from apps.api.tito_retention import (
    purge_expired_tito_turns,
    purge_tito_turns_for_inactive_grants,
)
from apps.api.tito_store import IdempotencyConflict, TitoTurnStore
from packages.core.database import (
    Journal,
    set_tenant_context,
    tito_provider_calls,
    tito_requests,
    tito_turns,
)
from scripts.purge_vaultops_retention import run_purge


def test_tito_purge_scrubs_payload_but_preserves_no_resample_identity(tmp_path):
    database_url = "sqlite+aiosqlite:///" + (tmp_path / "tito-retention.db").as_posix()
    now = datetime(2026, 12, 5, tzinfo=timezone.utc)
    old = now - timedelta(days=35)
    journal = Journal(database_url)
    store = TitoTurnStore()

    async def scenario():
        await journal.open()
        await store.begin_completion(
            journal.engine, "tenant-a", "run-expired", 0, "hash-a", "request-a"
        )
        await store.commit_completion(
            journal.engine,
            "tenant-a",
            "hash-a",
            {
                "run_id": "run-expired",
                "turn_index": 0,
                "request_id": "request-a",
                "output_token_ids": [91, 92],
                "sampling_logprobs": [-0.2, -0.3],
                "text": "synthetic confidential output",
            },
        )
        async with journal.engine.begin() as connection:
            await set_tenant_context(connection, "tenant-a")
            await connection.execute(insert(tito_provider_calls).values(
                tenant_id="tenant-a", request_id="request-a", input_hash="a" * 64,
                status="succeeded", response_payload={"output_token_ids": [91, 92]},
                created_at=old.isoformat(), updated_at=old.isoformat(),
            ))
        await store.record(
            journal.engine,
            "tenant-b",
            {"run_id": "run-other-tenant", "turn_index": 0, "text": "keep"},
        )
        async with journal.engine.begin() as connection:
            await set_tenant_context(connection, "tenant-a")
            await connection.execute(
                tito_turns.update()
                .where(
                    tito_turns.c.tenant_id == "tenant-a",
                    tito_turns.c.run_id == "run-expired",
                )
                .values(captured_at=old.isoformat())
            )

        dry_run = await purge_expired_tito_turns(
            journal.engine, "tenant-a", 30, now=now, apply=False
        )
        assert dry_run["status"] == "complete"
        assert dry_run["scanned_expired_candidates"] == 1
        assert dry_run["provider_calls_candidate_count"] == 1
        assert dry_run["purged_payloads"] == 0
        assert dry_run["provider_payloads_scrubbed"] == 0
        assert len(await store.list_turns(journal.engine, "tenant-a")) == 1

        applied = await purge_expired_tito_turns(
            journal.engine, "tenant-a", 30, now=now, apply=True
        )
        assert applied["status"] == "complete"
        assert applied["purged_payloads"] == 1
        assert applied["provider_calls_candidate_count"] == 1
        assert applied["provider_payloads_scrubbed"] == 1
        assert applied["candidate_keys_sha256"] == applied["purged_keys_sha256"]
        assert await store.list_turns(journal.engine, "tenant-a") == []
        assert await store.list_turns(journal.engine, "tenant-b") == [
            {"run_id": "run-other-tenant", "turn_index": 0, "text": "keep"}
        ]

        async with journal.engine.connect() as connection:
            await set_tenant_context(connection, "tenant-a")
            turn = (
                await connection.execute(
                    select(tito_turns).where(
                        tito_turns.c.tenant_id == "tenant-a",
                        tito_turns.c.run_id == "run-expired",
                    )
                )
            ).mappings().one()
            request = (
                await connection.execute(
                    select(tito_requests).where(
                        tito_requests.c.tenant_id == "tenant-a",
                        tito_requests.c.run_id == "run-expired",
                    )
                )
            ).mappings().one()
            provider_call = (
                await connection.execute(
                    select(tito_provider_calls).where(
                        tito_provider_calls.c.tenant_id == "tenant-a",
                        tito_provider_calls.c.request_id == "request-a",
                    )
                )
            ).mappings().one()
        assert turn["payload"] == {}
        assert turn["purged_at"] == now.isoformat()
        assert request["request_hash"] == "hash-a"
        assert request["upstream_request_id"] == "request-a"
        assert request["purged_at"] == now.isoformat()
        assert provider_call["status"] == "expired"
        assert provider_call["response_payload"] is None
        assert provider_call["updated_at"] == now.isoformat()
        expired = await store.begin_completion(
            journal.engine, "tenant-a", "run-expired", 0, "hash-a", "new-request-id"
        )
        assert expired.request_id == "request-a"
        assert expired.status == "payload_expired"
        with pytest.raises(IdempotencyConflict):
            await store.begin_completion(
                journal.engine,
                "tenant-a",
                "run-expired",
                0,
                "different-hash",
                "new-request-id",
            )
        await journal.engine.dispose()

    asyncio.run(scenario())


def test_tito_purge_does_not_delete_records_with_invalid_timestamp(tmp_path):
    database_url = "sqlite+aiosqlite:///" + (tmp_path / "tito-invalid-time.db").as_posix()
    journal = Journal(database_url)

    async def scenario():
        await journal.open()
        async with journal.engine.begin() as connection:
            await set_tenant_context(connection, "tenant-a")
            await connection.execute(
                insert(tito_turns).values(
                    tenant_id="tenant-a",
                    run_id="malformed-time",
                    turn_index=1,
                    payload={"text": "leave for review"},
                    captured_at="not-a-timestamp",
                )
            )
        report = await purge_expired_tito_turns(
            journal.engine,
            "tenant-a",
            30,
            now=datetime(2026, 12, 5, tzinfo=timezone.utc),
            apply=True,
        )
        assert report["status"] == "review_required"
        assert report["invalid_or_timezone_missing_timestamps"] == 1
        assert report["purged_payloads"] == 0
        assert report["provider_calls_candidate_count"] == 0
        assert (await TitoTurnStore().list_turns(journal.engine, "tenant-a"))[0]["text"] == "leave for review"
        await journal.engine.dispose()

    asyncio.run(scenario())


def test_tito_purpose_withdrawal_purges_payload_and_preserves_no_resample_tombstone(tmp_path):
    database_url = "sqlite+aiosqlite:///" + (tmp_path / "tito-grant-purge.db").as_posix()
    journal = Journal(database_url)
    consents = PurposeConsentLedger(database_url)
    source_ref = "tito-source-family"
    source_sha256 = "a" * 64
    grant_ids = {
        "inference": "1" * 32,
        "provider_processing": "2" * 32,
        "retention": "3" * 32,
    }
    bindings = [
        {
            "purpose": purpose,
            "grant_id": grant_id,
            "source_ref": source_ref,
            "source_sha256": source_sha256,
        }
        for purpose, grant_id in grant_ids.items()
    ]
    async def scenario():
        await journal.open()
        for purpose, grant_id in grant_ids.items():
            consents.create("tenant-a", "owner", {
                "grant_id": grant_id,
                "purpose": purpose,
                "source_ref": source_ref,
                "source_sha256": source_sha256,
                "agreement_ref": "synthetic-only",
                "expires_at": datetime.now(timezone.utc) + timedelta(days=30),
            })
        store = TitoTurnStore()
        await store.begin_completion(
            journal.engine,
            "tenant-a",
            "run-grant-bound",
            0,
            "b" * 64,
            "request-grant-bound",
            source_ref=source_ref,
            source_sha256=source_sha256,
            purpose_grant_bindings=bindings,
        )
        await store.commit_completion(
            journal.engine,
            "tenant-a",
            "b" * 64,
            {
                "run_id": "run-grant-bound",
                "turn_index": 0,
                "request_id": "request-grant-bound",
                "prompt_token_ids": [11, 22],
                "output_token_ids": [33],
                "sampling_logprobs": [-0.2],
                "source_ref": source_ref,
                "source_sha256": source_sha256,
                "purpose_grant_bindings": bindings,
            },
        )
        async with journal.engine.begin() as connection:
            await set_tenant_context(connection, "tenant-a")
            await connection.execute(insert(tito_provider_calls).values(
                tenant_id="tenant-a",
                request_id="request-grant-bound",
                input_hash="c" * 64,
                status="succeeded",
                response_payload={"output_token_ids": [33]},
                created_at=datetime.now(timezone.utc).isoformat(),
                updated_at=datetime.now(timezone.utc).isoformat(),
            ))

        consents.withdraw(
            "tenant-a", "owner", grant_ids["inference"], "synthetic withdrawal"
        )
        dry_run = await purge_tito_turns_for_inactive_grants(
            journal.engine, "tenant-a", consents, apply=False
        )
        assert dry_run["status"] == "complete"
        assert dry_run["candidate_payloads"] == 1
        assert dry_run["provider_calls_candidate_count"] == 1
        assert dry_run["purged_payloads"] == 0

        applied = await purge_tito_turns_for_inactive_grants(
            journal.engine, "tenant-a", consents, apply=True
        )
        assert applied["status"] == "complete"
        assert applied["purged_payloads"] == 1
        assert applied["provider_payloads_scrubbed"] == 1
        assert applied["candidate_keys_sha256"] == applied["purged_keys_sha256"]
        assert await store.list_turns(journal.engine, "tenant-a") == []
        replay = await store.begin_completion(
            journal.engine,
            "tenant-a",
            "run-grant-bound",
            0,
            "b" * 64,
            "different-request-id",
        )
        assert replay.status == "payload_expired"
        assert replay.request_id == "request-grant-bound"
        await journal.engine.dispose()

    asyncio.run(scenario())


def test_owner_retention_report_includes_exact_provider_response_scope(tmp_path):
    database_url = "sqlite+aiosqlite:///" + (tmp_path / "tito-retention-report.db").as_posix()
    journal = Journal(database_url)

    async def scenario():
        await journal.open()
        async with journal.engine.begin() as connection:
            await set_tenant_context(connection, "tenant-a")
            await connection.execute(insert(tito_turns).values(
                tenant_id="tenant-a", run_id="run-expired", turn_index=0,
                payload={"output_token_ids": [7, 8]},
                captured_at="2000-01-01T00:00:00+00:00", purged_at=None,
            ))
            await connection.execute(insert(tito_requests).values(
                tenant_id="tenant-a", run_id="run-expired", turn_index=0,
                request_hash="a" * 64, upstream_request_id="request-expired",
                status="succeeded", created_at="2000-01-01T00:00:00+00:00",
                updated_at="2000-01-01T00:00:00+00:00", purged_at=None,
            ))
            await connection.execute(insert(tito_provider_calls).values(
                tenant_id="tenant-a", request_id="request-expired",
                input_hash="b" * 64, status="succeeded",
                response_payload={"output_token_ids": [7, 8]},
                created_at="2000-01-01T00:00:00+00:00",
                updated_at="2000-01-01T00:00:00+00:00",
            ))

        report = await run_purge(
            database_url,
            ["tenant-a"],
            apply=False,
            review_event_retention_days={"tenant-a": 30},
            tito_turn_retention_days={"tenant-a": 30},
        )
        assert report["status"] == "review_required"
        tenant_report = report["tenants"][0]
        assert tenant_report["tito_turn_payloads"]["provider_calls_candidate_count"] == 1
        assert tenant_report["tito_inactive_grant_payloads"]["unbound_payloads"] == 1
        assert any(
            "local provider-call response payloads" in scope
            for scope in report["scope"]
        )
        assert "upstream provider systems, backups, logs, and operator exports" in report[
            "excluded_scope"
        ]
        async with journal.engine.connect() as connection:
            await set_tenant_context(connection, "tenant-a")
            call = (await connection.execute(select(tito_provider_calls))).mappings().one()
        assert call["status"] == "succeeded"
        assert call["response_payload"] == {"output_token_ids": [7, 8]}
        await journal.engine.dispose()

    asyncio.run(scenario())
