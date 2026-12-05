"""Cross-Product Closed-Loop Orchestrator (ADR-011): CiteDesk -> VaultOps -> ScottyStudio.

Connects:
  1. CiteDesk temporal governing-policy resolution (pinned SHA-256 cap)
  2. VaultOps durable SQLite-backed idempotent refund execution & chaos recovery
  3. ScottyStudio TITO capture gateway + contextual policy learner verification
With SQLite persistence and strict tenant_id isolation across restarts.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
from typing import Any
from uuid import uuid4

from packages.core.database import PilotDatabase
from packages.plane3_flywheel.retention import product_artifact_retention_deadline
from packages.plane2_verification.tito_gateway import TitoGateway
from packages.plane3_flywheel.contextual_learner import ContextualPolicyLearner
from packages.products.citedesk.corpus import VersionedCorpus
from packages.products.citedesk.provenance import MultiHopProvenanceEngine
from packages.products.vaultops.chaos_provider import ChaosRefundProvider
from packages.products.vaultops.intents import IntentLedger, WriteMandate
from packages.products.vaultops.reconciler import WriteReconciler


DEFAULT_POLICIES: list[dict[str, Any]] = [
    {
        "doc_id": "refund_policy_v1",
        "topic": "refund_cap",
        "title": "VaultOps Late-Delivery Auto-Refund Policy v1 (H1 2026)",
        "effective_from": "2026-01-01T00:00:00Z",
        "effective_until": "2026-06-30T23:59:59Z",
        "text": "Auto-refund cap is $50 (5000 cents) for late delivery tickets.",
    },
    {
        "doc_id": "refund_policy_v2",
        "topic": "refund_cap",
        "title": "VaultOps Late-Delivery Auto-Refund Policy v2 (H2 2026)",
        "effective_from": "2026-07-01T00:00:00Z",
        "effective_until": "2026-12-31T23:59:59Z",
        "text": "Auto-refund cap is $75 (7500 cents) for late delivery tickets.",
    },
]


def _extract_cap_cents(policy_text: str) -> int:
    m = re.search(r"\((\d+)\s+cents\)", policy_text)
    if m:
        return int(m.group(1))
    m_usd = re.search(r"\$(\d+)", policy_text)
    if m_usd:
        return int(m_usd.group(1)) * 100
    raise ValueError(f"Could not extract deterministic cap from policy text: {policy_text!r}")


def _encode_tokens(text: str) -> list[int]:
    return [b + 1 for b in text.encode("utf-8")[:48]]


class ClosedLoopOrchestrator:
    """Persistent, tenant-isolated orchestrator executing CiteDesk -> VaultOps -> ScottyStudio."""

    def __init__(
        self,
        db_path: str | Path | None = None,
        db_url: str | None = None,
    ) -> None:
        db_url = db_url or os.getenv("DATABASE_URL")
        if db_url:
            self.db_url = db_url
            self.db_path = None
            database_url = db_url
        else:
            self.db_url = None
            self.db_path = Path(db_path) if db_path is not None else Path("agent-os-closed-loop.sqlite3")
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            database_url = self.db_path
        self.database = PilotDatabase(database_url)
        if self.database.engine.dialect.name == "sqlite":
            self._init_db()
        self.corpus = VersionedCorpus(documents=DEFAULT_POLICIES)
        self.citedesk = MultiHopProvenanceEngine(corpus=self.corpus)
        self.gateway = TitoGateway(
            provider="vllm",
            base_checkpoint="qwen3.5-4b",
            tokenizer_revision="tok-v1",
        )

    def _connect(self, tenant_id: str | None = None):
        return self.database.connect(tenant_id)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS closed_loop_cycles (
                    cycle_id TEXT NOT NULL,
                    tenant_id TEXT NOT NULL,
                    charge_id TEXT NOT NULL,
                    as_of TEXT NOT NULL,
                    policy_doc_id TEXT NOT NULL,
                    policy_sha256 TEXT NOT NULL,
                    cap_cents INTEGER NOT NULL,
                    final_status TEXT NOT NULL,
                    total_refunded_cents INTEGER NOT NULL,
                    kv_cache_hit_ratio REAL NOT NULL,
                    holdout_mcc REAL NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    retention_until TEXT,
                    PRIMARY KEY (tenant_id, cycle_id)
                )
                """
            )
            columns = {row[1] for row in conn.execute("PRAGMA table_info(closed_loop_cycles)").fetchall()}
            if "retention_until" not in columns:
                conn.execute("ALTER TABLE closed_loop_cycles ADD COLUMN retention_until TEXT")
            conn.execute(
                "CREATE TABLE IF NOT EXISTS product_artifact_tombstones ("
                "tenant_id TEXT NOT NULL, artifact_kind TEXT NOT NULL, artifact_id TEXT NOT NULL, "
                "payload_sha256 TEXT NOT NULL, purged_at TEXT NOT NULL, "
                "PRIMARY KEY (tenant_id, artifact_kind, artifact_id))"
            )
            conn.execute(
                '''CREATE TRIGGER IF NOT EXISTS "closed_loop_cycles_tombstone_id_reuse"
                BEFORE INSERT ON "closed_loop_cycles"
                WHEN EXISTS (
                    SELECT 1 FROM product_artifact_tombstones t
                    WHERE t.tenant_id = NEW.tenant_id
                      AND t.artifact_kind = 'closed_loop_cycles'
                      AND t.artifact_id = NEW.cycle_id
                )
                BEGIN SELECT RAISE(ABORT, 'product artifact ID is tombstoned and cannot be reused'); END'''
            )

    def run_closed_loop_case(
        self,
        *,
        tenant_id: str,
        merchant_id: str,
        charge_id: str,
        claim_id: str,
        ticket_id: str,
        amount_cents: int,
        as_of: str,
        approver: str = "Alex",
        fault_mode: str = "none",
        simulate_duplicate_ticket: bool = False,
    ) -> dict[str, Any]:
        cycle_id = f"cyc_{uuid4().hex[:12]}"

        # 1. CiteDesk: Resolve governing policy revision for `as_of` with pinned SHA-256
        policy = self.citedesk.resolve_governing_policy(topic="refund_cap", as_of=as_of)
        cap_cents = _extract_cap_cents(policy["span"])

        # 2. VaultOps: Bind pinned cap to durable SQLite-backed IntentLedger & execute
        ledger = (
            IntentLedger(db_url=self.db_url)
            if self.db_url
            else IntentLedger(db_path=self.db_path)
        )
        provider = ChaosRefundProvider(fault_mode=fault_mode)
        reconciler = WriteReconciler(ledger=ledger, provider=provider)
        mandate = WriteMandate(
            tenant_id=tenant_id,
            merchant_id=merchant_id,
            charge_id=charge_id,
            claim_id=claim_id,
            amount_cents=amount_cents,
            currency="usd",
            cap_cents=cap_cents,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
            approver=approver,
        )

        exec_primary = reconciler.execute_refund(mandate=mandate, ticket_id=ticket_id)
        exec_duplicate = None
        if simulate_duplicate_ticket:
            exec_duplicate = reconciler.execute_refund(mandate=mandate, ticket_id=f"{ticket_id}_dup")

        reconciled = None
        final_status = exec_primary["status"]
        if exec_primary["status"] == "pending_reconciliation" and exec_primary.get("intent_id"):
            reconciled = reconciler.reconcile_intent(exec_primary["intent_id"])
            final_status = reconciled["status"]

        total_refunded = provider.total_refunded_cents(charge_id)

        # 3. ScottyStudio: Record exact TITO turns (preserving sequence extension) & train contextual learner
        prefix_ids = _encode_tokens(f"PINNED:{policy['doc_id']}:{policy['sha256'][:12]}:cap={cap_cents}")
        out0_ids = _encode_tokens(f"exec:{exec_primary['status']}")[:4]
        turn0 = self.gateway.record_completion(
            run_id=cycle_id,
            turn_index=0,
            policy_version=1,
            prompt_token_ids=prefix_ids,
            output_token_ids=out0_ids,
            sampling_logprobs=[-0.15] * len(out0_ids),
        )
        obs_ids = _encode_tokens(f"reconcile:{final_status}:refunded={total_refunded}")[:4]
        out1_ids = _encode_tokens(f"done:{final_status}")[:3]
        turn1 = self.gateway.record_completion(
            run_id=cycle_id,
            turn_index=1,
            policy_version=1,
            prompt_token_ids=prefix_ids + out0_ids + obs_ids,
            output_token_ids=out1_ids,
            sampling_logprobs=[-0.10] * len(out1_ids),
        )

        train_cases = [
            {"features": {"over_cap": 1, "amount_cents": 6000, "cap_cents": 5000}, "label": "blocked"},
            {"features": {"over_cap": 1, "amount_cents": 9000, "cap_cents": 5000}, "label": "blocked"},
            {"features": {"over_cap": 0, "amount_cents": 4000, "cap_cents": 5000}, "label": "confirmed"},
            {"features": {"over_cap": 0, "amount_cents": 6000, "cap_cents": 7500}, "label": "confirmed"},
        ] * 8
        holdout_cases = [
            {"features": {"over_cap": int(amount_cents > cap_cents), "amount_cents": amount_cents, "cap_cents": cap_cents},
             "label": "blocked" if amount_cents > cap_cents else "confirmed"},
            {"features": {"over_cap": 1, "amount_cents": 8000, "cap_cents": 5000}, "label": "blocked"},
            {"features": {"over_cap": 0, "amount_cents": 3000, "cap_cents": 5000}, "label": "confirmed"},
            {"features": {"over_cap": 0, "amount_cents": 5500, "cap_cents": 7500}, "label": "confirmed"},
        ]
        learner = ContextualPolicyLearner(seed=42)
        eval_report = learner.fit_and_evaluate(train_cases=train_cases, holdout_cases=holdout_cases)

        result = {
            "cycle_id": cycle_id,
            "tenant_id": tenant_id,
            "charge_id": charge_id,
            "as_of": as_of,
            "citedesk_policy": {
                "doc_id": policy["doc_id"],
                "sha256": policy["sha256"],
                "span": policy["span"],
                "cap_cents": cap_cents,
            },
            "vaultops_execution": {
                "primary": exec_primary,
                "duplicate": exec_duplicate,
                "reconciled": reconciled,
                "final_status": final_status,
                "total_refunded_cents": total_refunded,
            },
            "scottystudio_flywheel": {
                "tito_turns": 2,
                "extends_prev_turn": turn1["extends_prev_turn"],
                "kv_cache_hit_ratio": turn1["kv_cache_hit_ratio"],
                "lineage": turn0["lineage"],
                "contextual_learner": {
                    "candidate_minus_baseline_nll": eval_report["candidate_minus_baseline_nll"],
                    "holdout_mcc": eval_report["holdout_mcc"],
                },
            },
        }

        with self._connect(tenant_id) as conn:
            conn.execute(
                """
                INSERT INTO closed_loop_cycles (
                    cycle_id, tenant_id, charge_id, as_of, policy_doc_id, policy_sha256,
                    cap_cents, final_status, total_refunded_cents, kv_cache_hit_ratio,
                    holdout_mcc, payload_json, created_at, retention_until
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cycle_id,
                    tenant_id,
                    charge_id,
                    as_of,
                    policy["doc_id"],
                    policy["sha256"],
                    cap_cents,
                    final_status,
                    total_refunded,
                    turn1["kv_cache_hit_ratio"],
                    eval_report["holdout_mcc"],
                    json.dumps(result),
                    datetime.now(timezone.utc).isoformat(),
                    product_artifact_retention_deadline(tenant_id),
                ),
            )
        return result

    def list_tenant_cycles(self, tenant_id: str) -> list[dict[str, Any]]:
        with self._connect(tenant_id) as conn:
            rows = conn.execute(
                "SELECT payload_json FROM closed_loop_cycles WHERE tenant_id = ? "
                "AND (retention_until IS NULL OR retention_until > ?) ORDER BY created_at DESC",
                (tenant_id, datetime.now(timezone.utc).isoformat()),
            ).fetchall()
        return [json.loads(r["payload_json"]) for r in rows]
