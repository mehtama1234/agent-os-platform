from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor

from packages.products.vaultops.chaos_provider import ChaosRefundProvider
from packages.products.vaultops.intents import IntentLedger, WriteMandate
from packages.products.vaultops.reconciler import WriteReconciler


def _mandate(*, claim: str) -> WriteMandate:
    return WriteMandate(
        tenant_id="tenant-outbox",
        merchant_id="merchant-outbox",
        charge_id="charge-outbox",
        claim_id=claim,
        amount_cents=1200,
        currency="usd",
        cap_cents=5000,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        approver="operator",
    )


def test_outbox_dispatches_a_committed_intent_after_restart(tmp_path):
    database = str(tmp_path / "outbox.sqlite3")
    mandate = _mandate(claim="before-dispatch")
    first_process = IntentLedger(db_path=database)
    intent, created = first_process.commit_intent(
        mandate, "ticket-before-dispatch", status="committed_intent"
    )
    assert created

    provider = ChaosRefundProvider()
    restarted = IntentLedger(db_path=database)
    recovered = WriteReconciler(restarted, provider).recover_committed_intents(
        mandate.tenant_id
    )

    assert recovered[0]["intent_id"] == intent.intent_id
    assert recovered[0]["status"] == "confirmed"
    assert provider.total_refunded_cents(mandate.charge_id) == mandate.amount_cents
    assert restarted.get_by_intent_id(intent.intent_id, mandate.tenant_id).status == "confirmed"
    telemetry = restarted.get_recovery_telemetry(mandate.tenant_id, intent.intent_id)
    assert telemetry["attempt_count"] == 1
    assert telemetry["last_outcome"] == "confirmed"


def test_outbox_honors_write_kill_switch_after_provider_readback(tmp_path):
    database = str(tmp_path / "outbox-killed.sqlite3")
    mandate = _mandate(claim="dispatch-held")
    ledger = IntentLedger(db_path=database)
    intent, created = ledger.commit_intent(
        mandate, "ticket-dispatch-held", status="committed_intent"
    )
    assert created

    provider = ChaosRefundProvider()
    recovered = WriteReconciler(ledger, provider).recover_committed_intents(
        mandate.tenant_id, write_enabled=lambda: False
    )

    assert recovered[0]["status"] == "pending_reconciliation"
    assert recovered[0]["provider_status"] == "write_dispatch_disabled"
    assert provider.total_refunded_cents(mandate.charge_id) == 0
    assert ledger.get_by_intent_id(intent.intent_id, mandate.tenant_id).status == "pending_reconciliation"


def test_outbox_reconciles_provider_commit_before_process_crash(tmp_path):
    database = str(tmp_path / "uncertain.sqlite3")
    mandate = _mandate(claim="provider-committed")
    ledger = IntentLedger(db_path=database)
    intent, created = ledger.commit_intent(
        mandate, "ticket-provider-committed", status="committed_intent"
    )
    assert created

    provider = ChaosRefundProvider()
    provider.create_refund(
        idempotency_key=intent.idempotency_key,
        charge_id=mandate.charge_id,
        amount_cents=mandate.amount_cents,
        currency=mandate.currency,
        merchant_id=mandate.merchant_id,
    )
    restarted = IntentLedger(db_path=database)
    recovered = WriteReconciler(restarted, provider).recover_committed_intents(
        mandate.tenant_id
    )

    assert recovered[0]["status"] == "confirmed"
    assert provider.total_refunded_cents(mandate.charge_id) == mandate.amount_cents


def test_concurrent_refunds_cannot_exceed_a_charge_cap(tmp_path):
    database = str(tmp_path / "charge-cap.sqlite3")
    provider = ChaosRefundProvider()
    charge_id = "charge-concurrent-cap"

    def refund(claim_id: str) -> dict:
        mandate = WriteMandate(
            tenant_id="tenant-outbox",
            merchant_id="merchant-outbox",
            charge_id=charge_id,
            claim_id=claim_id,
            amount_cents=3000,
            currency="usd",
            cap_cents=5000,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
            approver="operator",
        )
        return WriteReconciler(
            IntentLedger(db_path=database), provider
        ).execute_refund(mandate, f"ticket-{claim_id}")

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(refund, ("claim-a", "claim-b")))

    statuses = [result["status"] for result in results]
    assert statuses.count("confirmed") == 1
    assert statuses.count("blocked_cap_exceeded") == 1
    assert provider.total_refunded_cents(charge_id) == 3000


def test_failed_intent_releases_its_reserved_capacity(tmp_path):
    ledger = IntentLedger(db_path=str(tmp_path / "release-cap.sqlite3"))
    first = _mandate(claim="released-capacity")
    first, created = ledger.reserve_and_commit_intent(
        first, "ticket-released", cap_cents=3000
    )
    assert created and first.status == "committed_intent"

    ledger.update_status(
        first.intent_id, "failed", tenant_id=first.mandate.tenant_id
    )
    second = WriteMandate(
        tenant_id=first.mandate.tenant_id,
        merchant_id=first.mandate.merchant_id,
        charge_id=first.mandate.charge_id,
        claim_id="replacement-claim",
        amount_cents=3000,
        currency="usd",
        cap_cents=3000,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        approver="operator",
    )
    replacement, created = ledger.reserve_and_commit_intent(
        second, "ticket-replacement", cap_cents=3000
    )
    assert created and replacement.status == "committed_intent"


def test_recovery_leases_exclude_parallel_workers_and_record_attempts(tmp_path):
    database = str(tmp_path / "recovery-leases.sqlite3")
    mandate = _mandate(claim="leased-claim")
    first_ledger = IntentLedger(db_path=database)
    intent, created = first_ledger.commit_intent(
        mandate, "ticket-leased", status="committed_intent"
    )
    assert created
    start = datetime(2026, 12, 3, tzinfo=timezone.utc)
    assert first_ledger.claim_recovery_attempt(
        mandate.tenant_id, intent.intent_id, "worker-a", now=start
    ) is True

    other_worker = IntentLedger(db_path=database)
    assert other_worker.claim_recovery_attempt(
        mandate.tenant_id, intent.intent_id, "worker-b", now=start
    ) is False

    after_expiry = start + timedelta(seconds=121)
    assert other_worker.claim_recovery_attempt(
        mandate.tenant_id, intent.intent_id, "worker-b", now=after_expiry
    ) is True
    assert first_ledger.finish_recovery_attempt(
        mandate.tenant_id, intent.intent_id, "worker-a", outcome="stale_owner"
    ) is False
    assert other_worker.finish_recovery_attempt(
        mandate.tenant_id,
        intent.intent_id,
        "worker-b",
        outcome="confirmed",
        error_class="",
        now=after_expiry + timedelta(seconds=1),
    ) is True
    telemetry = other_worker.get_recovery_telemetry(mandate.tenant_id, intent.intent_id)
    assert telemetry["attempt_count"] == 1
    assert telemetry["last_outcome"] == "confirmed"
    assert telemetry["last_error_class"] == ""


def test_parallel_recovery_calls_do_not_dispatch_the_same_committed_intent_twice(tmp_path):
    database = str(tmp_path / "parallel-recovery.sqlite3")
    mandate = _mandate(claim="parallel-recovery")
    initial = IntentLedger(db_path=database)
    intent, created = initial.commit_intent(
        mandate, "ticket-parallel", status="committed_intent"
    )
    assert created
    provider = ChaosRefundProvider()

    def recover(worker_id: str):
        ledger = IntentLedger(db_path=database)
        return WriteReconciler(ledger, provider).recover_committed_intents(
            mandate.tenant_id, worker_id=worker_id
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(recover, ("parallel-a", "parallel-b")))
    assert sum(len(result) for result in results) == 1
    assert provider.total_refunded_cents(mandate.charge_id) == mandate.amount_cents
    telemetry = IntentLedger(db_path=database).get_recovery_telemetry(
        mandate.tenant_id, intent.intent_id
    )
    assert telemetry["attempt_count"] == 1
    assert telemetry["last_outcome"] == "confirmed"
