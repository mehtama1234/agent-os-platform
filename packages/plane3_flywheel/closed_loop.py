"""Cross-Product Closed-Loop Orchestrator (ADR-011): CiteDesk -> VaultOps -> ScottyStudio.

Connects:
  1. CiteDesk temporal governing-policy resolution (pinned SHA-256 cap)
  2. VaultOps durable SQLite-backed idempotent refund execution & chaos recovery
  3. ScottyStudio TITO capture gateway + contextual policy learner verification
With SQLite persistence and strict tenant_id isolation across restarts.
"""
from __future__ import annotations

import json
from hashlib import sha256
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
                    source_family_id TEXT,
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
            if "source_family_id" not in columns:
                conn.execute("ALTER TABLE closed_loop_cycles ADD COLUMN source_family_id TEXT")
            conn.execute(
                "CREATE INDEX IF NOT EXISTS ix_closed_loop_cycles_tenant_source_family "
                "ON closed_loop_cycles (tenant_id, source_family_id)"
            )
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
        source_family_id: str | None = None,
        approver: str = "Alex",
        fault_mode: str = "none",
        simulate_duplicate_ticket: bool = False,
    ) -> dict[str, Any]:
        if source_family_id is not None:
            valid_family_id = (
                isinstance(source_family_id, str)
                and bool(source_family_id.strip())
                and len(source_family_id) <= 256
            )
            if not valid_family_id:
                raise ValueError(
                    "source_family_id must be a non-empty opaque ID of at most 256 characters"
                )
            with self._connect(tenant_id) as conn:
                registered = conn.execute(
                    "SELECT 1 FROM source_family_registrations "
                    "WHERE tenant_id = ? AND source_family_id = ?",
                    (tenant_id, source_family_id),
                ).fetchone()
                withdrawn = conn.execute(
                    "SELECT 1 FROM source_family_withdrawals "
                    "WHERE tenant_id = ? AND source_family_id = ?",
                    (tenant_id, source_family_id),
                ).fetchone()
            if registered is None:
                raise ValueError("Closed-Loop source family is not registered")
            if withdrawn is not None:
                raise ValueError("Closed-Loop source family has been withdrawn")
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
            "source_family_id": source_family_id,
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
            if source_family_id is not None:
                lock = " FOR UPDATE" if self.database.engine.dialect.name == "postgresql" else ""
                registered = conn.execute(
                    "SELECT 1 FROM source_family_registrations "
                    "WHERE tenant_id = ? AND source_family_id = ?" + lock,
                    (tenant_id, source_family_id),
                ).fetchone()
                withdrawn = conn.execute(
                    "SELECT 1 FROM source_family_withdrawals "
                    "WHERE tenant_id = ? AND source_family_id = ?",
                    (tenant_id, source_family_id),
                ).fetchone()
                if registered is None or withdrawn is not None:
                    raise ValueError(
                        "Closed-Loop source family became unavailable before cycle persistence"
                    )
            conn.execute(
                """
                INSERT INTO closed_loop_cycles (
                    cycle_id, tenant_id, source_family_id, charge_id, as_of, policy_doc_id, policy_sha256,
                    cap_cents, final_status, total_refunded_cents, kv_cache_hit_ratio,
                    holdout_mcc, payload_json, created_at, retention_until
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cycle_id,
                    tenant_id,
                    source_family_id,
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

    def purge_for_source_family(
        self, tenant_id: str, source_family_id: str
    ) -> dict[str, Any]:
        """Purge bound cycles after withdrawal and report unbound cycles for review."""
        if not isinstance(source_family_id, str) or not source_family_id.strip():
            raise ValueError("source_family_id is required")
        now = datetime.now(timezone.utc).isoformat()
        purged_ids = []
        review_ids = []
        with self._connect(tenant_id) as conn:
            lock = " FOR UPDATE" if self.database.engine.dialect.name == "postgresql" else ""
            registered = conn.execute(
                "SELECT 1 FROM source_family_registrations "
                "WHERE tenant_id = ? AND source_family_id = ?" + lock,
                (tenant_id, source_family_id),
            ).fetchone()
            withdrawn = conn.execute(
                "SELECT 1 FROM source_family_withdrawals "
                "WHERE tenant_id = ? AND source_family_id = ?",
                (tenant_id, source_family_id),
            ).fetchone()
            if registered is None or withdrawn is None:
                raise ValueError("Closed-Loop family purge requires a registered withdrawn family")

            unbound = conn.execute(
                "SELECT cycle_id FROM closed_loop_cycles "
                "WHERE tenant_id = ? AND source_family_id IS NULL",
                (tenant_id,),
            ).fetchall()
            review_ids.extend(row["cycle_id"] for row in unbound)
            rows = conn.execute(
                "SELECT cycle_id, source_family_id, payload_json FROM closed_loop_cycles "
                "WHERE tenant_id = ? AND source_family_id = ?",
                (tenant_id, source_family_id),
            ).fetchall()
            for row in rows:
                try:
                    payload = json.loads(row["payload_json"])
                except (TypeError, json.JSONDecodeError):
                    review_ids.append(row["cycle_id"])
                    continue
                if (
                    not isinstance(payload, dict)
                    or payload.get("source_family_id") != source_family_id
                ):
                    review_ids.append(row["cycle_id"])
                    continue
                payload_digest = sha256(row["payload_json"].encode("utf-8")).hexdigest()
                conn.execute(
                    "INSERT INTO product_artifact_tombstones "
                    "(tenant_id, artifact_kind, artifact_id, payload_sha256, purged_at) "
                    "VALUES (?, 'closed_loop_cycles', ?, ?, ?)",
                    (tenant_id, row["cycle_id"], payload_digest, now),
                )
                deleted = conn.execute(
                    "DELETE FROM closed_loop_cycles WHERE tenant_id = ? AND cycle_id = ? "
                    "AND source_family_id = ? AND payload_json = ?",
                    (
                        tenant_id,
                        row["cycle_id"],
                        source_family_id,
                        row["payload_json"],
                    ),
                )
                if deleted.rowcount != 1:
                    raise RuntimeError("Closed-Loop family purge lost an artifact race")
                purged_ids.append(row["cycle_id"])

        return {
            "purged_count": len(purged_ids),
            "purged_ids_sha256": sha256(
                json.dumps(sorted(purged_ids), separators=(",", ":")).encode()
            ).hexdigest(),
            "lineage_review_candidate_count": len(review_ids),
            "lineage_review_candidate_ids_sha256": sha256(
                json.dumps(sorted(review_ids), separators=(",", ":")).encode()
            ).hexdigest(),
        }
