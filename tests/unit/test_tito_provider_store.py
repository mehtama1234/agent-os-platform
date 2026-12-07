from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from sqlalchemy import select, update

import pytest
from sqlalchemy.ext.asyncio import create_async_engine

from apps.api.tito_provider_store import ProviderCallAmbiguous, ProviderCallConflict, TitoProviderCallStore
from packages.core.database import tito_provider_calls


@pytest.mark.anyio
async def test_provider_result_is_replayed_without_a_second_dispatch(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'provider-calls.db'}")
    async with engine.begin() as connection:
        await connection.run_sync(tito_provider_calls.create)
    store = TitoProviderCallStore()
    calls = 0

    async def invoke():
        nonlocal calls
        calls += 1
        return {"id": "tito_request_123", "output_token_ids": [7]}

    first = await store.run_once(engine, "tenant-a", "tito_request_123", "hash-a", invoke)
    replay = await store.run_once(engine, "tenant-a", "tito_request_123", "hash-a", invoke)
    assert first == replay
    assert calls == 1
    with pytest.raises(ProviderCallConflict):
        await store.run_once(engine, "tenant-a", "tito_request_123", "hash-b", invoke)
    async with engine.begin() as connection:
        await connection.execute(
            update(tito_provider_calls)
            .where(tito_provider_calls.c.tenant_id == "tenant-a")
            .values(created_at="2000-01-01T00:00:00+00:00")
        )
    assert await store.expire_results(engine, "tenant-a", 30) == 1
    async with engine.connect() as connection:
        row = (await connection.execute(select(tito_provider_calls))).mappings().one()
        assert row["status"] == "expired"
        assert row["response_payload"] is None
    with pytest.raises(ProviderCallAmbiguous):
        await store.run_once(engine, "tenant-a", "tito_request_123", "hash-a", invoke)
    assert calls == 1
    await engine.dispose()


@pytest.mark.anyio
async def test_ambiguous_provider_call_is_never_dispatched_twice(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'provider-ambiguous.db'}")
    async with engine.begin() as connection:
        await connection.run_sync(tito_provider_calls.create)
    store = TitoProviderCallStore()
    calls = 0

    async def lost_response():
        nonlocal calls
        calls += 1
        raise TimeoutError("response lost after dispatch")

    with pytest.raises(TimeoutError):
        await store.run_once(engine, "tenant-a", "tito_request_456", "hash-a", lost_response)

    async def must_not_run():
        nonlocal calls
        calls += 1
        return {"output_token_ids": [8]}

    with pytest.raises(ProviderCallAmbiguous):
        await store.run_once(engine, "tenant-a", "tito_request_456", "hash-a", must_not_run)
    assert calls == 1
    await engine.dispose()


@pytest.mark.anyio
async def test_concurrent_provider_call_with_same_identity_is_not_redispatched(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'provider-race.db'}")
    async with engine.begin() as connection:
        await connection.run_sync(tito_provider_calls.create)
    store = TitoProviderCallStore()
    started = asyncio.Event()
    finish = asyncio.Event()
    calls = 0

    async def blocked():
        nonlocal calls
        calls += 1
        started.set()
        await finish.wait()
        return {"output_token_ids": [9]}

    first = asyncio.create_task(store.run_once(engine, "tenant-a", "tito_request_789", "hash-a", blocked))
    await started.wait()
    with pytest.raises(ProviderCallAmbiguous):
        await store.run_once(engine, "tenant-a", "tito_request_789", "hash-a", blocked)
    finish.set()
    await first
    assert calls == 1
    await engine.dispose()


@pytest.mark.anyio
async def test_operator_abandon_requires_ambiguous_or_stale_dispatch(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'provider-abandon.db'}")
    async with engine.begin() as connection:
        await connection.run_sync(tito_provider_calls.create)
        await connection.execute(tito_provider_calls.insert().values(
            tenant_id="tenant-a", request_id="tito_fresh_123", input_hash="a" * 64,
            status="dispatching", response_payload=None,
            created_at=datetime.now(timezone.utc).isoformat(),
            updated_at=datetime.now(timezone.utc).isoformat(),
        ))
        await connection.execute(tito_provider_calls.insert().values(
            tenant_id="tenant-a", request_id="tito_stale_123", input_hash="b" * 64,
            status="dispatching", response_payload=None,
            created_at="2000-01-01T00:00:00+00:00", updated_at="2000-01-01T00:00:00+00:00",
        ))
        await connection.execute(tito_provider_calls.insert().values(
            tenant_id="tenant-a", request_id="tito_done_123", input_hash="c" * 64,
            status="succeeded", response_payload={"output_token_ids": [1]},
            created_at="2000-01-01T00:00:00+00:00", updated_at="2000-01-01T00:00:00+00:00",
        ))
    store = TitoProviderCallStore()
    assert not await store.abandon_call(engine, "tenant-a", "tito_fresh_123", "oncall", "too early")
    assert await store.abandon_call(engine, "tenant-a", "tito_stale_123", "oncall", "stale provider call")
    assert not await store.abandon_call(engine, "tenant-a", "tito_done_123", "oncall", "already complete")
    stale = await store.inspect_call(engine, "tenant-a", "tito_stale_123")
    assert stale["status"] == "abandoned"
    assert stale["resolution_operator"] == "oncall"
    await engine.dispose()


@pytest.mark.anyio
async def test_tenant_erasure_removes_only_that_tenants_provider_cache(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'provider-delete.db'}")
    async with engine.begin() as connection:
        await connection.run_sync(tito_provider_calls.create)
    store = TitoProviderCallStore()

    async def response():
        return {"output_token_ids": [5]}

    await store.run_once(engine, "tenant-a", "tito_tenant_a_123", "hash-a", response)
    await store.run_once(engine, "tenant-b", "tito_tenant_b_123", "hash-b", response)
    assert await store.delete_tenant(engine, "tenant-a") == 1
    async with engine.connect() as connection:
        rows = (await connection.execute(select(tito_provider_calls.c.tenant_id))).scalars().all()
    assert rows == ["tenant-b"]
    await engine.dispose()
