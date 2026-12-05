import asyncio
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import delete, insert, select

from packages.core.database import (
    Journal,
    closed_loop_cycles,
    fast_loop_patches,
    product_artifact_tombstones,
    set_tenant_context,
    tito_requests,
    tito_provider_calls,
    tito_turns,
)
from packages.plane3_flywheel.retention import purge_expired_product_artifacts


def test_product_artifact_retention_is_tenant_scoped_and_tombstoned(tmp_path):
    url = "sqlite+aiosqlite:///" + str(tmp_path / "product-retention.sqlite3")
    now = datetime.now(timezone.utc)
    expired = (now - timedelta(days=1)).isoformat()
    created = (now - timedelta(days=3)).isoformat()
    journal = Journal(url)

    async def run():
      try:
        await journal.open()
        async with journal.engine.begin() as conn:
            await set_tenant_context(conn, "tenant-a")
            await conn.execute(insert(closed_loop_cycles).values(
                cycle_id="cycle-expired", tenant_id="tenant-a", charge_id="charge-x",
                as_of=created, policy_doc_id="policy", policy_sha256="a" * 64,
                cap_cents=5000, final_status="reconciled", total_refunded_cents=0,
                kv_cache_hit_ratio=0.5, holdout_mcc=0.4, payload_json='{"synthetic":true}',
                created_at=created, retention_until=expired,
            ))
            await conn.execute(insert(tito_turns).values(
                tenant_id="tenant-a", run_id="cycle-expired", turn_index=0,
                payload={"prompt_token_ids": [17, 23], "synthetic": True},
                captured_at=created, purged_at=None,
            ))
            await conn.execute(insert(tito_requests).values(
                tenant_id="tenant-a", run_id="cycle-expired", turn_index=0,
                request_hash="a" * 64, upstream_request_id="request-expired",
                status="succeeded", created_at=created, updated_at=created,
                purged_at=None,
            ))
            await conn.execute(insert(tito_provider_calls).values(
                tenant_id="tenant-a", request_id="request-expired",
                input_hash="b" * 64, status="succeeded",
                response_payload={"synthetic_response": "token-bearing"},
                resolution_operator=None, resolution_reason=None, resolved_at=None,
                created_at=created, updated_at=created,
            ))
            await conn.execute(insert(fast_loop_patches).values(
                tenant_id="tenant-a", patch_id="patch-expired", proposal_id="proposal",
                product="ForgeProof", failure_family="synthetic", base_model="model-v1",
                skill_rule="synthetic rule", baseline_pass_rate=0.5, candidate_pass_rate=0.6,
                baseline_mcc=0.4, candidate_mcc=0.5, regressions=0, status="active",
                pruned_on_model=None, last_marginal_lift=0.1, created_at=created,
                updated_at=created, retention_until=expired,
            ))
            await conn.execute(insert(closed_loop_cycles).values(
                cycle_id="cycle-other-tenant", tenant_id="tenant-b", charge_id="charge-y",
                as_of=created, policy_doc_id="policy", policy_sha256="b" * 64,
                cap_cents=5000, final_status="reconciled", total_refunded_cents=0,
                kv_cache_hit_ratio=0.5, holdout_mcc=0.4, payload_json='{"synthetic":true}',
                created_at=created, retention_until=expired,
            ))

        dry_run = await purge_expired_product_artifacts(
            journal.engine, "tenant-a", now=now, apply=False,
        )
        assert dry_run["candidate_count"] == 2
        assert dry_run["purged_count"] == 0

        applied = await purge_expired_product_artifacts(
            journal.engine, "tenant-a", now=now, apply=True,
        )
        assert applied["purged_count"] == 2
        assert applied["tito_turns_scrubbed"] == 1
        assert applied["tito_requests_tombstoned"] == 1
        assert applied["tito_provider_payloads_scrubbed"] == 1
        with pytest.raises(Exception, match="cannot be reused"):
            async with journal.engine.begin() as conn:
                await set_tenant_context(conn, "tenant-a")
                await conn.execute(insert(closed_loop_cycles).values(
                    cycle_id="cycle-expired", tenant_id="tenant-a", charge_id="charge-x",
                    as_of=created, policy_doc_id="policy", policy_sha256="a" * 64,
                    cap_cents=5000, final_status="reconciled", total_refunded_cents=0,
                    kv_cache_hit_ratio=0.5, holdout_mcc=0.4,
                    payload_json='{"synthetic":true}', created_at=created,
                    retention_until=expired,
                ))
        with pytest.raises(Exception, match="cannot be reused"):
            async with journal.engine.begin() as conn:
                await set_tenant_context(conn, "tenant-a")
                await conn.execute(insert(fast_loop_patches).values(
                    tenant_id="tenant-a", patch_id="patch-expired", proposal_id="proposal",
                    product="ForgeProof", failure_family="synthetic", base_model="model-v1",
                    skill_rule="synthetic rule", baseline_pass_rate=0.5,
                    candidate_pass_rate=0.6, baseline_mcc=0.4, candidate_mcc=0.5,
                    regressions=0, status="active", pruned_on_model=None,
                    last_marginal_lift=0.1, created_at=created, updated_at=created,
                    retention_until=expired,
                ))
        async with journal.engine.connect() as conn:
            await set_tenant_context(conn, "tenant-a")
            assert (await conn.execute(select(product_artifact_tombstones.c.artifact_id).order_by(
                product_artifact_tombstones.c.artifact_id
            ))).all() == [
                ("cycle-expired",), ("patch-expired",)
            ]
            assert (await conn.execute(select(closed_loop_cycles.c.cycle_id).where(
                closed_loop_cycles.c.tenant_id == "tenant-b"
            ))).all() == [("cycle-other-tenant",)]
            turn = (await conn.execute(select(tito_turns).where(
                tito_turns.c.tenant_id == "tenant-a",
                tito_turns.c.run_id == "cycle-expired",
            ))).mappings().one()
            assert turn["payload"] == {}
            assert turn["purged_at"] == now.isoformat()
            request = (await conn.execute(select(tito_requests).where(
                tito_requests.c.tenant_id == "tenant-a",
                tito_requests.c.run_id == "cycle-expired",
            ))).mappings().one()
            assert request["purged_at"] == now.isoformat()
            provider_call = (await conn.execute(select(tito_provider_calls).where(
                tito_provider_calls.c.tenant_id == "tenant-a",
                tito_provider_calls.c.request_id == "request-expired",
            ))).mappings().one()
            assert provider_call["status"] == "expired"
            assert provider_call["response_payload"] is None
            assert provider_call["updated_at"] == now.isoformat()
        with pytest.raises(Exception, match="tombstone"):
            async with journal.engine.begin() as delete_conn:
                await set_tenant_context(delete_conn, "tenant-b")
                await delete_conn.execute(delete(closed_loop_cycles).where(
                    closed_loop_cycles.c.tenant_id == "tenant-b"
                ))
      finally:
        await journal.engine.dispose()

    asyncio.run(run())
