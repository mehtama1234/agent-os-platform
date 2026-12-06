"""FastAPI router for VaultOps Live Write-Recovery & Chaos Runtime (ADR-008)."""
from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
import logging
from typing import Any, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

from packages.products.vaultops.chaos_provider import ChaosRefundProvider, VALID_FAULT_MODES
from packages.products.vaultops.intents import IntentLedger, IntentPurgedError, WriteMandate
from packages.products.vaultops.reconciler import WriteReconciler

NO_STORE_CONTROL_RESPONSE = {
    "headers": {
        "Cache-Control": {
            "description": "Prevents caching tenant-scoped write-control state.",
            "schema": {"type": "string", "example": "no-store"},
        }
    }
}


def _default_tenant() -> str:
    return "demo"


def _is_auth_enforced(request: Request) -> bool:
    return bool(getattr(request.app.state, "auth_enforced", False))


def _require_tenant_match(request: Request, tenant_id: str, owner: str) -> None:
    if _is_auth_enforced(request) and tenant_id != owner:
        raise HTTPException(status_code=403, detail="Cross-tenant access denied")

FaultMode = Literal[
    "none",
    "timeout_after_commit",
    "stale_readback",
    "out_of_order_webhook",
    "duplicate_ticket_race",
]

ChaosScenario = Literal[
    "timeout_and_duplicate_ticket",
    "cumulative_cap_guard",
    "stale_readback_contradiction",
    "out_of_order_webhook",
    "expired_mandate",
]


_database_url: str | None = None


class _WriteRuntime:
    """Process-local runtime state for supervised write execution and chaos recovery."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.ledger = IntentLedger()
        self.provider = ChaosRefundProvider(fault_mode="none")
        self.reconciler = WriteReconciler(ledger=self.ledger, provider=self.provider)
        self.chaos_runs = 0


_runtime = _WriteRuntime()
_logger = logging.getLogger(__name__)


def live_recovery_provider_ready() -> bool:
    """Require an explicitly qualified adapter, never just a non-simulator object."""
    provider = _runtime.provider
    return (
        not isinstance(provider, ChaosRefundProvider)
        and getattr(provider, "hosted_write_qualified", False) is True
        and getattr(provider, "authoritative_readback", False) is True
        and callable(getattr(provider, "create_refund", None))
        and callable(getattr(provider, "get_refund", None))
    )


def _provider_total_refunded_cents(charge_id: str) -> int | None:
    """Avoid provider calls until a live adapter has independent qualification."""
    if isinstance(_runtime.provider, ChaosRefundProvider) or live_recovery_provider_ready():
        return _runtime.provider.total_refunded_cents(charge_id)
    return None


def reset_write_runtime(db_url: str | None = None, *, provider=None) -> None:
    """Reset runtime state (used by tests and operator reset endpoint)."""
    global _database_url
    if db_url is not None:
        _database_url = db_url
    _runtime.ledger = IntentLedger(db_url=_database_url)
    _runtime.provider = (
        provider if provider is not None else ChaosRefundProvider(fault_mode="none")
    )
    _runtime.reconciler = WriteReconciler(ledger=_runtime.ledger, provider=_runtime.provider)
    _runtime.chaos_runs = 0


async def run_outbox_worker(tenant_ids, controls=None, *, poll_seconds: float = 5.0) -> None:
    """Recover committed and ambiguous write intents for configured tenants."""
    tenants = tuple(sorted(set(tenant_ids)))
    worker_id = f"worker_{uuid4().hex}"
    while True:
        for tenant_id in tenants:
            try:
                write_enabled = (
                    (lambda: not controls.is_disabled(tenant_id))
                    if controls is not None
                    else None
                )
                await asyncio.to_thread(
                    _runtime.reconciler.recover_committed_intents,
                    tenant_id,
                    worker_id=worker_id,
                    write_enabled=write_enabled,
                )
            except Exception:
                _logger.exception("VaultOps outbox recovery failed for tenant %s", tenant_id)
        await asyncio.sleep(poll_seconds)


class ExecuteRefundRequest(BaseModel):
    tenant_id: str = Field(default="acme", min_length=1, max_length=160)
    merchant_id: str = Field(default="m_1", min_length=1, max_length=160)
    charge_id: str = Field(min_length=1, max_length=160)
    claim_id: str = Field(min_length=1, max_length=160)
    ticket_id: str = Field(min_length=1, max_length=160)
    amount_cents: int = Field(gt=0, le=10**9)
    currency: str = Field(default="usd", min_length=3, max_length=8)
    cap_cents: int = Field(default=5000, gt=0, le=10**9)
    expires_in_seconds: int = Field(default=3600, ge=-86400, le=86400 * 30)
    approver: str = Field(default="Alex", min_length=1, max_length=160)
    cumulative_prior_refunds_cents: int = Field(default=0, ge=0, le=10**9)
    charge_amount_cents: int | None = Field(default=None, gt=0, le=10**9)
    fault_mode: FaultMode = "none"


class ReconcileIntentRequest(BaseModel):
    webhook_status: Literal["succeeded", "failed", "pending"] | None = None
    fault_mode: FaultMode | None = None


class WriteKillSwitchRequest(BaseModel):
    disabled: bool
    reason: str = Field(min_length=1, max_length=512, pattern=r"\S")


class ChaosSimulationRequest(BaseModel):
    scenario: ChaosScenario = "timeout_and_duplicate_ticket"
    tenant_id: str = Field(default="acme", min_length=1, max_length=160)
    merchant_id: str = Field(default="m_1", min_length=1, max_length=160)
    approver: str = Field(default="Alex", min_length=1, max_length=160)


def _summary_counts(tenant_id: str | None = None) -> dict[str, Any]:
    intents = _runtime.ledger.list_intents(tenant_id=tenant_id)
    by_status: dict[str, int] = {}
    charges: dict[str, int | None] = {}
    for rec in intents:
        by_status[rec.status] = by_status.get(rec.status, 0) + 1
        charges[rec.mandate.charge_id] = _provider_total_refunded_cents(rec.mandate.charge_id)
    return {
        "total": len(intents),
        "confirmed": by_status.get("confirmed", 0),
        "pending_reconciliation": by_status.get("pending_reconciliation", 0),
        "needs_operator_reconciliation": by_status.get("needs_operator_reconciliation", 0),
        "blocked": by_status.get("blocked_cap_exceeded", 0) + by_status.get("blocked_expired", 0),
        "failed": by_status.get("failed", 0),
        "provider_totals_by_charge": charges,
        "fault_mode": _runtime.provider.fault_mode,
    }


def make_router(
    tenant_dep: Callable[..., Any] | None = None,
    controls=None,
    release_operators: dict[str, list[str]] | None = None,
) -> APIRouter:
    """Create the VaultOps Writes router wired with an optional tenant auth dependency."""
    api = APIRouter(prefix="/v1/vaultops/writes", tags=["vaultops-writes"])
    dep = tenant_dep or _default_tenant
    release_operators = release_operators or {}

    def require_write_enabled(request: Request, tenant_id: str) -> None:
        environment = getattr(
            getattr(request.app.state, "runtime", None), "environment", "development"
        )
        if controls is None and environment in {"staging", "production"}:
            raise HTTPException(503, "Durable VaultOps controls are unavailable")
        if controls is not None and controls.is_disabled(tenant_id):
            raise HTTPException(
                status_code=423,
                detail="VaultOps refund dispatch is disabled by the tenant kill switch.",
            )

    def require_live_provider(request: Request) -> None:
        environment = getattr(
            getattr(request.app.state, "runtime", None), "environment", "development"
        )
        if environment in {"staging", "production"} and not live_recovery_provider_ready():
            raise HTTPException(
                status_code=503,
                detail="Supervised refund writes are disabled until a live provider adapter is configured.",
            )

    def require_simulation_runtime(request: Request) -> None:
        environment = getattr(
            getattr(request.app.state, "runtime", None), "environment", "development"
        )
        if environment in {"staging", "production"}:
            raise HTTPException(
                status_code=503,
                detail="VaultOps simulation controls are disabled in staging and production.",
            )

    @api.get(
        "/intents",
        responses={503: {"description": "Hosted purpose-specific consent required"}},
    )
    def list_intents(
        request: Request,
        tenant_id: str | None = Query(default=None),
        status: str | None = Query(default=None),
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        enforced = _is_auth_enforced(request)
        if enforced:
            if tenant_id is not None:
                _require_tenant_match(request, tenant_id, owner)
            effective_tenant: str | None = owner
        else:
            effective_tenant = tenant_id
        items = [
            rec.to_dict()
            for rec in _runtime.ledger.list_intents(tenant_id=effective_tenant, status=status)
        ]
        return {
            "intents": items,
            "summary": _summary_counts(tenant_id=effective_tenant if enforced else None),
        }

    @api.get(
        "/intents/{intent_id}",
        responses={503: {"description": "Hosted purpose-specific consent required"}},
    )
    def get_intent(
        intent_id: str,
        request: Request,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        record = _runtime.ledger.get_by_intent_id(
            intent_id, tenant_id=owner if _is_auth_enforced(request) else None
        )
        if record is None:
            raise HTTPException(status_code=404, detail=f"Intent {intent_id} not found")
        _require_tenant_match(request, record.mandate.tenant_id, owner)
        return {
            "intent": record.to_dict(),
            "recovery": _runtime.ledger.get_recovery_telemetry(
                record.mandate.tenant_id, record.intent_id
            ),
            "provider_total_refunded_cents": _provider_total_refunded_cents(
                record.mandate.charge_id
            ),
        }

    @api.get(
        "/kill-switch",
        responses={
            200: NO_STORE_CONTROL_RESPONSE,
            503: {"description": "Durable controls unavailable"},
        },
    )
    def get_kill_switch(owner: str = Depends(dep)) -> dict[str, Any]:
        if controls is None:
            raise HTTPException(503, "Durable VaultOps controls are unavailable")
        return controls.get(owner)

    @api.put(
        "/kill-switch",
        responses={
            200: NO_STORE_CONTROL_RESPONSE,
            403: {"description": "Operator lacks control authority"},
            503: {"description": "Durable controls unavailable"},
        },
    )
    def set_kill_switch(
        body: WriteKillSwitchRequest,
        request: Request,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        if controls is None:
            raise HTTPException(503, "Durable VaultOps controls are unavailable")
        actor = getattr(request.state, "operator", None)
        if not actor:
            raise HTTPException(403, "A named operator credential is required")
        if not body.disabled and actor not in release_operators.get(owner, []):
            raise HTTPException(
                403, "Only a configured VaultOps release operator can re-enable writes"
            )
        return controls.set(owner, disabled=body.disabled, actor=actor, reason=body.reason)

    @api.post(
        "/execute",
        responses={
            423: {"description": "Refund dispatch is disabled by tenant control"},
            503: {"description": "Hosted purpose-specific consent required"},
        },
    )
    def execute_refund(
        body: ExecuteRefundRequest,
        request: Request,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        require_live_provider(request)
        _require_tenant_match(request, body.tenant_id, owner)
        require_write_enabled(request, owner)
        if body.fault_mode not in VALID_FAULT_MODES:
            raise HTTPException(status_code=400, detail=f"Unsupported fault_mode: {body.fault_mode}")
        now = datetime.now(timezone.utc)
        mandate = WriteMandate(
            tenant_id=body.tenant_id,
            merchant_id=body.merchant_id,
            charge_id=body.charge_id,
            claim_id=body.claim_id,
            amount_cents=body.amount_cents,
            currency=body.currency,
            cap_cents=body.cap_cents,
            expires_at=now + timedelta(seconds=body.expires_in_seconds),
            approver=body.approver,
            cumulative_prior_refunds_cents=body.cumulative_prior_refunds_cents,
            charge_amount_cents=body.charge_amount_cents,
        )
        _runtime.provider.set_fault_mode(body.fault_mode)
        try:
            result = _runtime.reconciler.execute_refund(
                mandate=mandate, ticket_id=body.ticket_id, now=now
            )
        except IntentPurgedError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        enforced = _is_auth_enforced(request)
        return {
            "intent": result,
            "provider_total_refunded_cents": _provider_total_refunded_cents(body.charge_id),
            "summary": _summary_counts(tenant_id=owner if enforced else None),
        }

    @api.post(
        "/intents/{intent_id}/reconcile",
        responses={503: {"description": "Hosted purpose-specific consent required"}},
    )
    def reconcile_intent(
        intent_id: str,
        body: ReconcileIntentRequest,
        request: Request,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        require_live_provider(request)
        record = _runtime.ledger.get_by_intent_id(
            intent_id, tenant_id=owner if _is_auth_enforced(request) else None
        )
        if record is None:
            raise HTTPException(status_code=404, detail=f"Intent {intent_id} not found")
        _require_tenant_match(request, record.mandate.tenant_id, owner)
        if body.fault_mode is not None:
            _runtime.provider.set_fault_mode(body.fault_mode)
        try:
            result = _runtime.reconciler.reconcile_intent(
                intent_id,
                webhook_status=body.webhook_status,
                tenant_id=record.mandate.tenant_id,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        enforced = _is_auth_enforced(request)
        return {
            "intent": result,
            "provider_total_refunded_cents": _provider_total_refunded_cents(
                record.mandate.charge_id
            ),
            "summary": _summary_counts(tenant_id=owner if enforced else None),
        }

    @api.post(
        "/chaos",
        responses={
            423: {"description": "Refund dispatch is disabled by tenant control"},
            503: {"description": "Hosted purpose-specific consent required"},
        },
    )
    def run_chaos_simulation(
        body: ChaosSimulationRequest,
        request: Request,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        """Run a deterministic chaos fault-injection scenario and verify zero double-refunds."""
        require_live_provider(request)
        _require_tenant_match(request, body.tenant_id, owner)
        require_write_enabled(request, owner)
        _runtime.chaos_runs += 1
        run_tag = f"sim{_runtime.chaos_runs}"
        now = datetime.now(timezone.utc)
        intents: list[dict[str, Any]] = []

        if body.scenario == "timeout_and_duplicate_ticket":
            charge_id = f"ch_dup_{run_tag}"
            mandate = WriteMandate(
                tenant_id=body.tenant_id,
                merchant_id=body.merchant_id,
                charge_id=charge_id,
                claim_id=f"claim_dup_{run_tag}",
                amount_cents=4000,
                currency="usd",
                cap_cents=5000,
                expires_at=now + timedelta(hours=1),
                approver=body.approver,
            )
            _runtime.provider.set_fault_mode("timeout_after_commit")
            r1 = _runtime.reconciler.execute_refund(mandate=mandate, ticket_id=f"t_1_{run_tag}", now=now)
            r2 = _runtime.reconciler.execute_refund(mandate=mandate, ticket_id=f"t_2_{run_tag}", now=now)
            intents = [r1, r2]
            total_refunded = _runtime.provider.total_refunded_cents(charge_id)
            invariant_ok = (
                r1["status"] == "pending_reconciliation"
                and r2["idempotency_key"] == r1["idempotency_key"]
                and total_refunded == 4000
            )

        elif body.scenario == "cumulative_cap_guard":
            charge_id = f"ch_cap_{run_tag}"
            _runtime.provider.set_fault_mode("none")
            m1 = WriteMandate(
                tenant_id=body.tenant_id,
                merchant_id=body.merchant_id,
                charge_id=charge_id,
                claim_id=f"claim_a_{run_tag}",
                amount_cents=3500,
                currency="usd",
                cap_cents=5000,
                expires_at=now + timedelta(hours=1),
                approver=body.approver,
            )
            m2 = WriteMandate(
                tenant_id=body.tenant_id,
                merchant_id=body.merchant_id,
                charge_id=charge_id,
                claim_id=f"claim_b_{run_tag}",
                amount_cents=2500,
                currency="usd",
                cap_cents=5000,
                expires_at=now + timedelta(hours=1),
                approver=body.approver,
            )
            r1 = _runtime.reconciler.execute_refund(mandate=m1, ticket_id=f"t_a_{run_tag}", now=now)
            r2 = _runtime.reconciler.execute_refund(mandate=m2, ticket_id=f"t_b_{run_tag}", now=now)
            intents = [r1, r2]
            total_refunded = _runtime.provider.total_refunded_cents(charge_id)
            invariant_ok = (
                r1["status"] == "confirmed"
                and r2["status"] == "blocked_cap_exceeded"
                and total_refunded == 3500
            )

        elif body.scenario == "stale_readback_contradiction":
            charge_id = f"ch_stale_{run_tag}"
            _runtime.provider.set_fault_mode("stale_readback")
            mandate = WriteMandate(
                tenant_id=body.tenant_id,
                merchant_id=body.merchant_id,
                charge_id=charge_id,
                claim_id=f"claim_stale_{run_tag}",
                amount_cents=2000,
                currency="usd",
                cap_cents=5000,
                expires_at=now + timedelta(hours=1),
                approver=body.approver,
            )
            r1 = _runtime.reconciler.execute_refund(mandate=mandate, ticket_id=f"t_stale_{run_tag}", now=now)
            rec = _runtime.reconciler.reconcile_intent(
                r1["intent_id"], webhook_status="succeeded", tenant_id=body.tenant_id
            )
            intents = [rec]
            total_refunded = _runtime.provider.total_refunded_cents(charge_id)
            invariant_ok = rec["status"] == "needs_operator_reconciliation" and total_refunded == 2000

        elif body.scenario == "out_of_order_webhook":
            charge_id = f"ch_ooo_{run_tag}"
            _runtime.provider.set_fault_mode("out_of_order_webhook")
            mandate = WriteMandate(
                tenant_id=body.tenant_id,
                merchant_id=body.merchant_id,
                charge_id=charge_id,
                claim_id=f"claim_ooo_{run_tag}",
                amount_cents=1800,
                currency="usd",
                cap_cents=5000,
                expires_at=now + timedelta(hours=1),
                approver=body.approver,
            )
            r1 = _runtime.reconciler.execute_refund(mandate=mandate, ticket_id=f"t_ooo_{run_tag}", now=now)
            rec = _runtime.reconciler.reconcile_intent(
                r1["intent_id"], webhook_status="failed", tenant_id=body.tenant_id
            )
            intents = [rec]
            total_refunded = _runtime.provider.total_refunded_cents(charge_id)
            invariant_ok = rec["status"] == "needs_operator_reconciliation" and total_refunded == 1800

        else:  # expired_mandate
            charge_id = f"ch_exp_{run_tag}"
            _runtime.provider.set_fault_mode("none")
            mandate = WriteMandate(
                tenant_id=body.tenant_id,
                merchant_id=body.merchant_id,
                charge_id=charge_id,
                claim_id=f"claim_exp_{run_tag}",
                amount_cents=1500,
                currency="usd",
                cap_cents=5000,
                expires_at=now - timedelta(minutes=5),
                approver=body.approver,
            )
            r1 = _runtime.reconciler.execute_refund(mandate=mandate, ticket_id=f"t_exp_{run_tag}", now=now)
            intents = [r1]
            total_refunded = _runtime.provider.total_refunded_cents(charge_id)
            invariant_ok = r1["status"] == "blocked_expired" and total_refunded == 0

        enforced = _is_auth_enforced(request)
        return {
            "scenario": body.scenario,
            "charge_id": charge_id,
            "total_refunded_cents": total_refunded,
            "zero_double_refund_verified": invariant_ok,
            "intents": intents,
            "summary": _summary_counts(tenant_id=owner if enforced else None),
        }

    @api.post(
        "/reset",
        responses={503: {"description": "Hosted purpose-specific consent required"}},
    )
    def reset_runtime(
        request: Request,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        require_simulation_runtime(request)
        reset_write_runtime()
        enforced = _is_auth_enforced(request)
        return {"status": "reset", "summary": _summary_counts(tenant_id=owner if enforced else None)}

    return api


router = make_router(None)
