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
                "CREATE TABLE IF NOT EXISTS closed_loop_execution_intents ("
                "tenant_id TEXT NOT NULL, cycle_id TEXT NOT NULL, "
                "request_sha256 TEXT NOT NULL, source_family_id TEXT, "
                "source_bindings_json TEXT NOT NULL, grant_bindings_json TEXT NOT NULL, "
                "vaultops_idempotency_key TEXT, "
                "status TEXT NOT NULL CHECK (status IN "
                "('dispatching','completed','review_required','grant_revoked')), "
                "created_at TEXT NOT NULL, updated_at TEXT NOT NULL, "
                "PRIMARY KEY (tenant_id, cycle_id), UNIQUE (tenant_id, request_sha256))"
            )
            conn.execute(
                "CREATE TABLE IF NOT EXISTS closed_loop_intent_outcome_events ("
                "tenant_id TEXT NOT NULL, event_id TEXT NOT NULL, event_type TEXT NOT NULL "
                "CHECK (event_type IN ('submitted','review_accepted','review_rejected')), "
                "cycle_id TEXT, submission_id TEXT, outcome TEXT, evidence_sha256 TEXT, "
                "actor_id TEXT NOT NULL, reason_code TEXT NOT NULL, recorded_at TEXT NOT NULL, "
                "CHECK ((event_type = 'submitted' AND cycle_id IS NOT NULL "
                "AND submission_id IS NULL AND outcome IS NOT NULL AND outcome IN "
                "('provider_succeeded','provider_absent','provider_failed','indeterminate') "
                "AND evidence_sha256 IS NOT NULL AND length(evidence_sha256) = 64) OR "
                "(event_type IN ('review_accepted','review_rejected') AND cycle_id IS NULL "
                "AND submission_id IS NOT NULL AND outcome IS NULL AND evidence_sha256 IS NULL)), "
                "PRIMARY KEY (tenant_id, event_id), "
                "FOREIGN KEY (tenant_id, submission_id) REFERENCES "
                "closed_loop_intent_outcome_events (tenant_id, event_id), "
                "FOREIGN KEY (tenant_id, cycle_id) REFERENCES "
                "closed_loop_execution_intents (tenant_id, cycle_id), "
                "UNIQUE (tenant_id, submission_id))"
            )
            conn.execute(
                "CREATE TABLE IF NOT EXISTS closed_loop_intent_outcome_event_tombstones ("
                "tenant_id TEXT NOT NULL, event_id TEXT NOT NULL, payload_sha256 TEXT NOT NULL, "
                "purge_reason TEXT NOT NULL CHECK (purge_reason IN "
                "('retention_expired','grant_revoked')), retention_days INTEGER, "
                "purged_at TEXT NOT NULL, CHECK (length(payload_sha256) = 64 AND "
                "((purge_reason = 'retention_expired' AND retention_days BETWEEN 1 AND 36500) OR "
                "(purge_reason = 'grant_revoked' AND retention_days IS NULL))), "
                "PRIMARY KEY (tenant_id, event_id))"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS ix_closed_loop_outcome_events_tenant_cycle "
                "ON closed_loop_intent_outcome_events (tenant_id, cycle_id)"
            )
            conn.execute(
                "DROP TRIGGER IF EXISTS closed_loop_outcome_events_immutable_update"
            )
            conn.execute(
                "DROP TRIGGER IF EXISTS closed_loop_outcome_events_immutable_delete"
            )
            conn.execute(
                "DROP TRIGGER IF EXISTS closed_loop_intent_outcome_events_immutable_delete"
            )
            conn.execute(
                '''CREATE TRIGGER IF NOT EXISTS "closed_loop_intent_outcome_events_immutable_update"
                BEFORE UPDATE ON "closed_loop_intent_outcome_events"
                BEGIN SELECT RAISE(ABORT, 'Closed-Loop outcome evidence is immutable'); END'''
            )
            conn.execute(
                '''CREATE TRIGGER IF NOT EXISTS "closed_loop_intent_outcome_events_no_reuse"
                BEFORE INSERT ON "closed_loop_intent_outcome_events"
                WHEN EXISTS (SELECT 1 FROM closed_loop_intent_outcome_event_tombstones t
                             WHERE t.tenant_id = NEW.tenant_id AND t.event_id = NEW.event_id)
                BEGIN SELECT RAISE(ABORT, 'Closed-Loop outcome event ID is tombstoned'); END'''
            )
            conn.execute(
                '''CREATE TRIGGER IF NOT EXISTS "closed_loop_intent_outcome_events_retention_delete"
                BEFORE DELETE ON "closed_loop_intent_outcome_events"
                WHEN NOT EXISTS (
                    SELECT 1 FROM closed_loop_intent_outcome_event_tombstones t
                    WHERE t.tenant_id = OLD.tenant_id AND t.event_id = OLD.event_id
                      AND ((t.purge_reason = 'retention_expired' AND t.retention_days BETWEEN 1 AND 36500
                            AND julianday(OLD.recorded_at) <= julianday(t.purged_at) - t.retention_days)
                        OR t.purge_reason = 'grant_revoked')
                )
                BEGIN SELECT RAISE(ABORT, 'Closed-Loop outcome event tombstone or eligibility is required'); END'''
            )
            for action in ("UPDATE", "DELETE"):
                conn.execute(
                    f'''CREATE TRIGGER IF NOT EXISTS "closed_loop_intent_outcome_event_tombstones_immutable_{action.lower()}"
                    BEFORE {action} ON "closed_loop_intent_outcome_event_tombstones"
                    BEGIN SELECT RAISE(ABORT, 'Closed-Loop outcome tombstones are immutable'); END'''
                )
            intent_columns = {
                row[1] for row in conn.execute(
                    "PRAGMA table_info(closed_loop_execution_intents)"
                ).fetchall()
            }
            if "vaultops_idempotency_key" not in intent_columns:
                conn.execute(
                    "ALTER TABLE closed_loop_execution_intents "
                    "ADD COLUMN vaultops_idempotency_key TEXT"
                )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS ix_closed_loop_execution_intents_tenant_status "
                "ON closed_loop_execution_intents (tenant_id, status)"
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
            conn.execute(
                '''CREATE TRIGGER IF NOT EXISTS "closed_loop_cycles_retention_delete"
                BEFORE DELETE ON "closed_loop_cycles"
                WHEN OLD.retention_until IS NULL OR
                  julianday(OLD.retention_until) IS NULL OR
                  julianday(OLD.retention_until) > julianday('now') OR NOT EXISTS (
                    SELECT 1 FROM product_artifact_tombstones t
                    WHERE t.tenant_id = OLD.tenant_id
                      AND t.artifact_kind = 'closed_loop_cycles'
                      AND t.artifact_id = OLD.cycle_id
                  )
                BEGIN SELECT RAISE(ABORT, 'Closed-Loop cycle requires expiry and tombstone'); END'''
            )
            for action in ("UPDATE", "DELETE"):
                conn.execute(
                    f'''CREATE TRIGGER IF NOT EXISTS "product_artifact_tombstones_immutable_{action.lower()}"
                    BEFORE {action} ON "product_artifact_tombstones"
                    BEGIN SELECT RAISE(ABORT, 'product artifact tombstones are immutable'); END'''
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
        source_bindings: list[dict[str, str]] | None = None,
        grant_bindings: list[dict[str, Any]] | None = None,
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
            source_bindings = self._normalize_source_bindings(source_bindings)
            grant_bindings = self._normalize_grant_bindings(source_bindings, grant_bindings)
        elif source_bindings or grant_bindings:
            raise ValueError("Closed-Loop purpose bindings require a source family")
        source_bindings = source_bindings or []
        grant_bindings = grant_bindings or []
        request_snapshot = {
            "tenant_id": tenant_id,
            "merchant_id": merchant_id,
            "charge_id": charge_id,
            "claim_id": claim_id,
            "ticket_id": ticket_id,
            "amount_cents": amount_cents,
            "as_of": as_of,
            "source_family_id": source_family_id,
            "source_bindings": source_bindings,
            "approver": approver,
            "fault_mode": fault_mode,
            "simulate_duplicate_ticket": simulate_duplicate_ticket,
        }
        request_sha256 = sha256(
            json.dumps(request_snapshot, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        cycle_id = f"cyc_{request_sha256[:32]}"
        # Resolve policy and construct the exact VaultOps mandate before persisting
        # the dispatch intent, so the durable intent can point to the ledger record
        # even if the process exits during the provider call.
        policy = self.citedesk.resolve_governing_policy(topic="refund_cap", as_of=as_of)
        cap_cents = _extract_cap_cents(policy["span"])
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
        existing = self._begin_execution_intent(
            tenant_id,
            cycle_id,
            request_sha256,
            source_family_id,
            source_bindings,
            grant_bindings,
            mandate.idempotency_key(),
        )
        if existing is not None:
            return existing

        # 2. VaultOps: Bind pinned cap to durable SQLite-backed IntentLedger & execute
        ledger = (
            IntentLedger(db_url=self.db_url)
            if self.db_url
            else IntentLedger(db_path=self.db_path)
        )
        provider = ChaosRefundProvider(fault_mode=fault_mode)
        reconciler = WriteReconciler(ledger=ledger, provider=provider)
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
            "request_sha256": request_sha256,
            "source_bindings": source_bindings,
            "grant_bindings": grant_bindings,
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
            authorization_valid = True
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
                    authorization_valid = False
                if not self._grant_bindings_active(
                    conn, tenant_id, source_bindings, grant_bindings
                ):
                    authorization_valid = False
            if not authorization_valid:
                conn.execute(
                    "UPDATE closed_loop_execution_intents SET status = 'review_required', "
                    "updated_at = ? WHERE tenant_id = ? AND cycle_id = ? "
                    "AND status = 'dispatching'",
                    (datetime.now(timezone.utc).isoformat(), tenant_id, cycle_id),
                )
                result["authorization_status"] = "review_required"
                result["outcome_requires_review"] = True
                return result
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
            updated = conn.execute(
                "UPDATE closed_loop_execution_intents SET status = 'completed', updated_at = ? "
                "WHERE tenant_id = ? AND cycle_id = ? AND request_sha256 = ? "
                "AND status = 'dispatching'",
                (
                    datetime.now(timezone.utc).isoformat(),
                    tenant_id,
                    cycle_id,
                    request_sha256,
                ),
            )
            if updated.rowcount != 1:
                raise RuntimeError("Closed-Loop execution intent changed before completion")
        return result

    @staticmethod
    def _normalize_source_bindings(bindings):
        if not isinstance(bindings, list) or len(bindings) != 2:
            raise ValueError("Closed-Loop requires exact support and billing source bindings")
        normalized = []
        for binding in bindings:
            if (
                not isinstance(binding, dict)
                or set(binding) != {"source_ref", "source_sha256"}
                or not isinstance(binding.get("source_ref"), str)
                or not binding["source_ref"]
                or len(binding["source_ref"]) > 256
                or not isinstance(binding.get("source_sha256"), str)
                or len(binding["source_sha256"]) != 64
                or any(char not in "0123456789abcdef" for char in binding["source_sha256"])
            ):
                raise ValueError("Closed-Loop source binding is malformed")
            normalized.append(dict(binding))
        normalized.sort(key=lambda item: (item["source_ref"], item["source_sha256"]))
        if len({(item["source_ref"], item["source_sha256"]) for item in normalized}) != 2:
            raise ValueError("Closed-Loop source bindings must be distinct")
        return normalized

    @staticmethod
    def _normalize_grant_bindings(source_bindings, bindings):
        expected = {
            (purpose, source["source_ref"], source["source_sha256"])
            for purpose in ("evaluation", "retention")
            for source in source_bindings
        }
        if not isinstance(bindings, list) or len(bindings) != len(expected):
            raise ValueError("Closed-Loop requires evaluation and retention grants for both sources")
        normalized = []
        observed = set()
        all_ids = []
        for binding in bindings:
            if (
                not isinstance(binding, dict)
                or set(binding) != {"purpose", "source_ref", "source_sha256", "grant_ids"}
                or binding.get("purpose") not in {"evaluation", "retention"}
                or not isinstance(binding.get("source_ref"), str)
                or not isinstance(binding.get("source_sha256"), str)
                or not isinstance(binding.get("grant_ids"), list)
                or not binding["grant_ids"]
                or any(
                    not isinstance(grant_id, str)
                    or len(grant_id) != 32
                    or any(char not in "0123456789abcdef" for char in grant_id)
                    for grant_id in binding["grant_ids"]
                )
                or binding["grant_ids"] != sorted(set(binding["grant_ids"]))
            ):
                raise ValueError("Closed-Loop purpose grant binding is malformed")
            key = (binding["purpose"], binding["source_ref"], binding["source_sha256"])
            if key in observed:
                raise ValueError("Closed-Loop purpose grant binding is duplicated")
            observed.add(key)
            all_ids.extend(binding["grant_ids"])
            normalized.append(dict(binding))
        if observed != expected or len(all_ids) != len(set(all_ids)):
            raise ValueError("Closed-Loop grants do not cover the exact source snapshots")
        return sorted(
            normalized,
            key=lambda item: (item["purpose"], item["source_ref"], item["source_sha256"]),
        )

    def _begin_execution_intent(
        self, tenant_id, cycle_id, request_sha256, source_family_id,
        source_bindings, grant_bindings, vaultops_idempotency_key,
    ):
        now = datetime.now(timezone.utc).isoformat()
        sources_json = json.dumps(source_bindings, sort_keys=True, separators=(",", ":"))
        grants_json = json.dumps(grant_bindings, sort_keys=True, separators=(",", ":"))
        with self._connect(tenant_id) as conn:
            lock = " FOR UPDATE" if self.database.engine.dialect.name == "postgresql" else ""
            if source_family_id is not None:
                registration = conn.execute(
                    "SELECT 1 FROM source_family_registrations "
                    "WHERE tenant_id = ? AND source_family_id = ?" + lock,
                    (tenant_id, source_family_id),
                ).fetchone()
                withdrawal = conn.execute(
                    "SELECT 1 FROM source_family_withdrawals "
                    "WHERE tenant_id = ? AND source_family_id = ?",
                    (tenant_id, source_family_id),
                ).fetchone()
                members = conn.execute(
                    "SELECT source_ref, source_sha256 FROM source_family_members "
                    "WHERE tenant_id = ? AND source_family_id = ? AND product = 'vaultops' "
                    "AND source_ref IS NOT NULL AND source_sha256 IS NOT NULL",
                    (tenant_id, source_family_id),
                ).fetchall()
                registered_bindings = {
                    (row["source_ref"], row["source_sha256"]) for row in members
                }
                if registration is None or withdrawal is not None:
                    raise ValueError("Closed-Loop source family is unavailable")
                if registered_bindings != {
                    (binding["source_ref"], binding["source_sha256"])
                    for binding in source_bindings
                }:
                    raise ValueError("Closed-Loop sources do not match the registered VaultOps family")
                for binding in grant_bindings:
                    for grant_id in binding["grant_ids"]:
                        grant = conn.execute(
                            "SELECT tenant_id, grant_id, purpose, source_ref, source_sha256, expires_at, agreement_ref, granted_by, intent_sha256 "
                            "FROM purpose_consent_grants WHERE tenant_id = ? AND grant_id = ?" + lock,
                            (tenant_id, grant_id),
                        ).fetchone()
                        withdrawal = conn.execute(
                            "SELECT 1 FROM purpose_consent_withdrawals "
                            "WHERE tenant_id = ? AND grant_id = ?",
                            (tenant_id, grant_id),
                        ).fetchone()
                        try:
                            expires_at = datetime.fromisoformat(grant["expires_at"]) if grant else None
                        except (TypeError, ValueError, KeyError):
                            expires_at = None
                        from packages.plane3_flywheel.purpose_consent import purpose_grant_intent_matches
                        if (
                            grant is None
                            or not purpose_grant_intent_matches(grant)
                            or withdrawal is not None
                            or expires_at is None
                            or expires_at.tzinfo is None
                            or expires_at.utcoffset() is None
                            or expires_at.astimezone(timezone.utc) <= datetime.now(timezone.utc)
                            or (grant["purpose"], grant["source_ref"], grant["source_sha256"])
                            != (binding["purpose"], binding["source_ref"], binding["source_sha256"])
                        ):
                            raise ValueError("Closed-Loop exact-purpose grant is unavailable")
            existing = conn.execute(
                "SELECT cycle_id, grant_bindings_json, status FROM closed_loop_execution_intents "
                "WHERE tenant_id = ? AND request_sha256 = ?",
                (tenant_id, request_sha256),
            ).fetchone()
            if existing is not None:
                if existing["grant_bindings_json"] != grants_json:
                    raise ValueError("Closed-Loop request intent is bound to different grants")
                if existing["status"] == "completed":
                    prior = conn.execute(
                        "SELECT payload_json FROM closed_loop_cycles "
                        "WHERE tenant_id = ? AND cycle_id = ?",
                        (tenant_id, existing["cycle_id"]),
                    ).fetchone()
                    if prior is not None:
                        return json.loads(prior["payload_json"])
                raise ValueError("Closed-Loop request is already in flight or requires review")
            conn.execute(
                "INSERT INTO closed_loop_execution_intents "
                "(tenant_id, cycle_id, request_sha256, source_family_id, source_bindings_json, "
                "grant_bindings_json, vaultops_idempotency_key, status, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, 'dispatching', ?, ?)",
                (
                    tenant_id,
                    cycle_id,
                    request_sha256,
                    source_family_id,
                    sources_json,
                    grants_json,
                    vaultops_idempotency_key,
                    now,
                    now,
                ),
            )
        return None

    def list_tenant_cycles(self, tenant_id: str) -> list[dict[str, Any]]:
        with self._connect(tenant_id) as conn:
            rows = conn.execute(
                "SELECT source_family_id, payload_json FROM closed_loop_cycles WHERE tenant_id = ? "
                "AND (retention_until IS NULL OR retention_until > ?) ORDER BY created_at DESC",
                (tenant_id, datetime.now(timezone.utc).isoformat()),
            ).fetchall()
            results = []
            for row in rows:
                try:
                    payload = json.loads(row["payload_json"])
                except (TypeError, json.JSONDecodeError):
                    continue
                if not isinstance(payload, dict):
                    continue
                bindings = payload.get("grant_bindings", [])
                sources = payload.get("source_bindings", [])
                family_id = payload.get("source_family_id")
                if row["source_family_id"] != family_id:
                    continue
                if family_id is not None:
                    lock = " FOR SHARE" if self.database.engine.dialect.name == "postgresql" else ""
                    registered = conn.execute(
                        "SELECT 1 FROM source_family_registrations "
                        "WHERE tenant_id = ? AND source_family_id = ?" + lock,
                        (tenant_id, family_id),
                    ).fetchone()
                    withdrawn = conn.execute(
                        "SELECT 1 FROM source_family_withdrawals "
                        "WHERE tenant_id = ? AND source_family_id = ?",
                        (tenant_id, family_id),
                    ).fetchone()
                    try:
                        normalized_sources = self._normalize_source_bindings(sources)
                        members = conn.execute(
                            "SELECT source_ref, source_sha256 FROM source_family_members "
                            "WHERE tenant_id = ? AND source_family_id = ? AND product = 'vaultops' "
                            "AND source_ref IS NOT NULL AND source_sha256 IS NOT NULL",
                            (tenant_id, family_id),
                        ).fetchall()
                        registered_sources = {
                            (member["source_ref"], member["source_sha256"])
                            for member in members
                        }
                    except (TypeError, ValueError):
                        continue
                    if (
                        registered is None
                        or withdrawn is not None
                        or registered_sources
                        != {
                            (source["source_ref"], source["source_sha256"])
                            for source in normalized_sources
                        }
                    ):
                        continue
                elif bindings or sources:
                    continue
                if bindings and not self._grant_bindings_active(
                    conn, tenant_id, sources, bindings
                ):
                    continue
                if payload.get("source_family_id") and not bindings:
                    continue
                results.append(payload)
            return results

    def list_review_required_intents(self, tenant_id: str) -> list[dict[str, Any]]:
        """Return a minimized operator inventory; ledger presence is not provider proof."""
        with self._connect(tenant_id) as conn:
            rows = conn.execute(
                "SELECT cycle_id, vaultops_idempotency_key, created_at, updated_at "
                "FROM closed_loop_execution_intents "
                "WHERE tenant_id = ? AND status = 'review_required' ORDER BY created_at",
                (tenant_id,),
            ).fetchall()

        ledger = (
            IntentLedger(db_url=self.db_url)
            if self.db_url
            else IntentLedger(db_path=self.db_path)
        )
        results = []
        for row in rows:
            record = (
                ledger.get_by_idempotency_key(
                    row["vaultops_idempotency_key"], tenant_id=tenant_id
                )
                if row["vaultops_idempotency_key"]
                else None
            )
            results.append(
                {
                    "cycle_id": row["cycle_id"],
                    "created_at": row["created_at"],
                    "updated_at": row["updated_at"],
                    "vaultops_ledger_lookup": "found" if record else "not_found",
                    "vaultops_ledger_status": record.status if record else None,
                    "vaultops_intent_id": record.intent_id if record else None,
                    "provider_outcome": "unverified",
                    "replay_allowed": False,
                    "operator_review_status": self._outcome_review_status(
                        tenant_id, row["cycle_id"]
                    ),
                }
            )
        return results

    @staticmethod
    def _validate_outcome_evidence(actor_id, outcome, evidence_sha256, reason_code):
        if not isinstance(actor_id, str) or not actor_id.strip() or len(actor_id) > 256:
            raise ValueError("a bounded named operator is required")
        if outcome not in {
            "provider_succeeded", "provider_absent", "provider_failed", "indeterminate"
        }:
            raise ValueError("unsupported provider outcome attestation")
        if not isinstance(evidence_sha256, str) or re.fullmatch(r"[0-9a-f]{64}", evidence_sha256) is None:
            raise ValueError("evidence_sha256 must be a lowercase SHA-256 digest")
        if not isinstance(reason_code, str) or re.fullmatch(r"[a-z0-9_]{1,64}", reason_code) is None:
            raise ValueError("reason_code must be a bounded lowercase code")

    def submit_outcome_attestation(
        self, tenant_id: str, *, cycle_id: str, event_id: str, actor_id: str,
        outcome: str, evidence_sha256: str, reason_code: str,
    ) -> dict[str, Any]:
        self._validate_outcome_evidence(actor_id, outcome, evidence_sha256, reason_code)
        now = datetime.now(timezone.utc).isoformat()
        with self._connect(tenant_id) as conn:
            lock = " FOR UPDATE" if self.database.engine.dialect.name == "postgresql" else ""
            intent = conn.execute(
                "SELECT status FROM closed_loop_execution_intents "
                "WHERE tenant_id = ? AND cycle_id = ?" + lock,
                (tenant_id, cycle_id),
            ).fetchone()
            if intent is None or intent["status"] != "review_required":
                raise ValueError("only a review-required Closed-Loop intent accepts evidence")
            reviews = conn.execute(
                "SELECT submission.event_id, review.event_type AS review_type "
                "FROM closed_loop_intent_outcome_events AS submission "
                "LEFT JOIN closed_loop_intent_outcome_events AS review "
                "ON review.tenant_id = submission.tenant_id "
                "AND review.submission_id = submission.event_id "
                "WHERE submission.tenant_id = ? AND submission.cycle_id = ? "
                "AND submission.event_type = 'submitted' ORDER BY submission.recorded_at DESC",
                (tenant_id, cycle_id),
            ).fetchall()
            if any(row["review_type"] is None for row in reviews):
                raise ValueError("an outcome attestation is already awaiting review")
            if any(row["review_type"] == "review_accepted" for row in reviews):
                raise ValueError("an outcome attestation was already accepted")
            conn.execute(
                "INSERT INTO closed_loop_intent_outcome_events "
                "(tenant_id, event_id, event_type, cycle_id, submission_id, outcome, "
                "evidence_sha256, actor_id, reason_code, recorded_at) "
                "VALUES (?, ?, 'submitted', ?, NULL, ?, ?, ?, ?, ?)",
                (tenant_id, event_id, cycle_id, outcome, evidence_sha256, actor_id, reason_code, now),
            )
        return {
            "submission_id": event_id,
            "status": "evidence_submitted",
            "external_outcome_verified": False,
            "intent_status": "review_required",
            "replay_allowed": False,
        }

    def review_outcome_attestation(
        self, tenant_id: str, *, submission_id: str, event_id: str,
        actor_id: str, accepted: bool, reason_code: str,
    ) -> dict[str, Any]:
        if not isinstance(actor_id, str) or not actor_id.strip() or len(actor_id) > 256:
            raise ValueError("a bounded named reviewer is required")
        if not isinstance(reason_code, str) or re.fullmatch(r"[a-z0-9_]{1,64}", reason_code) is None:
            raise ValueError("reason_code must be a bounded lowercase code")
        with self._connect(tenant_id) as conn:
            submission = conn.execute(
                "SELECT actor_id, cycle_id FROM closed_loop_intent_outcome_events "
                "WHERE tenant_id = ? AND event_id = ? AND event_type = 'submitted'",
                (tenant_id, submission_id),
            ).fetchone()
            if submission is None:
                raise ValueError("outcome submission was not found in this tenant")
            if submission["actor_id"] == actor_id:
                raise ValueError("outcome evidence requires a distinct reviewer")
            intent = conn.execute(
                "SELECT status FROM closed_loop_execution_intents "
                "WHERE tenant_id = ? AND cycle_id = ?",
                (tenant_id, submission["cycle_id"]),
            ).fetchone()
            if intent is None or intent["status"] != "review_required":
                raise ValueError("execution intent is no longer eligible for local review")
            exists = conn.execute(
                "SELECT 1 FROM closed_loop_intent_outcome_events "
                "WHERE tenant_id = ? AND submission_id = ?",
                (tenant_id, submission_id),
            ).fetchone()
            if exists:
                raise ValueError("outcome submission has already been reviewed")
            conn.execute(
                "INSERT INTO closed_loop_intent_outcome_events "
                "(tenant_id, event_id, event_type, cycle_id, submission_id, outcome, "
                "evidence_sha256, actor_id, reason_code, recorded_at) "
                "VALUES (?, ?, ?, NULL, ?, NULL, NULL, ?, ?, ?)",
                (
                    tenant_id,
                    event_id,
                    "review_accepted" if accepted else "review_rejected",
                    submission_id,
                    actor_id,
                    reason_code,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
        return {
            "event_id": event_id,
            "status": "evidence_review_accepted" if accepted else "evidence_review_rejected",
            "external_outcome_verified": False,
            "intent_status": "review_required",
            "replay_allowed": False,
        }

    def get_outcome_attestation(self, tenant_id: str, submission_id: str) -> dict[str, Any] | None:
        with self._connect(tenant_id) as conn:
            row = conn.execute(
                "SELECT event_id, cycle_id, outcome, evidence_sha256, actor_id, reason_code, recorded_at "
                "FROM closed_loop_intent_outcome_events WHERE tenant_id = ? AND event_id = ? "
                "AND event_type = 'submitted'",
                (tenant_id, submission_id),
            ).fetchone()
            if row is None:
                return None
            review = conn.execute(
                "SELECT event_type, actor_id, reason_code, recorded_at "
                "FROM closed_loop_intent_outcome_events WHERE tenant_id = ? AND submission_id = ?",
                (tenant_id, submission_id),
            ).fetchone()
        return {
            **dict(row._mapping),
            "review": dict(review._mapping) if review else None,
            "external_outcome_verified": False,
            "intent_status": "review_required",
            "replay_allowed": False,
        }

    def _outcome_review_status(self, tenant_id: str, cycle_id: str) -> str:
        with self._connect(tenant_id) as conn:
            rows = conn.execute(
                "SELECT review.event_type FROM closed_loop_intent_outcome_events AS submission "
                "LEFT JOIN closed_loop_intent_outcome_events AS review "
                "ON review.tenant_id = submission.tenant_id "
                "AND review.submission_id = submission.event_id "
                "WHERE submission.tenant_id = ? AND submission.cycle_id = ? "
                "AND submission.event_type = 'submitted' ORDER BY submission.recorded_at DESC",
                (tenant_id, cycle_id),
            ).fetchall()
        if not rows:
            return "none"
        latest = rows[0]["event_type"]
        return {
            None: "awaiting_review",
            "review_accepted": "accepted_attestation",
            "review_rejected": "rejected_attestation",
        }[latest]

    def _grant_bindings_active(self, conn, tenant_id, source_bindings, bindings) -> bool:
        try:
            normalized = self._normalize_grant_bindings(source_bindings, bindings)
        except (TypeError, ValueError):
            return False
        lock = " FOR SHARE" if self.database.engine.dialect.name == "postgresql" else ""
        for binding in normalized:
            for grant_id in binding["grant_ids"]:
                grant = conn.execute(
                    "SELECT tenant_id, grant_id, purpose, source_ref, source_sha256, expires_at, agreement_ref, granted_by, intent_sha256 "
                    "FROM purpose_consent_grants WHERE tenant_id = ? AND grant_id = ?" + lock,
                    (tenant_id, grant_id),
                ).fetchone()
                withdrawn = conn.execute(
                    "SELECT 1 FROM purpose_consent_withdrawals "
                    "WHERE tenant_id = ? AND grant_id = ?",
                    (tenant_id, grant_id),
                ).fetchone()
                try:
                    expires_at = datetime.fromisoformat(grant["expires_at"]) if grant else None
                except (TypeError, ValueError, KeyError):
                    return False
                from packages.plane3_flywheel.purpose_consent import purpose_grant_intent_matches
                if (
                    grant is None
                    or not purpose_grant_intent_matches(grant)
                    or withdrawn is not None
                    or expires_at is None
                    or expires_at.tzinfo is None
                    or expires_at.utcoffset() is None
                    or expires_at.astimezone(timezone.utc) <= datetime.now(timezone.utc)
                    or (grant["purpose"], grant["source_ref"], grant["source_sha256"])
                    != (binding["purpose"], binding["source_ref"], binding["source_sha256"])
                ):
                    return False
        return True

    def purge_for_source_family(
        self, tenant_id: str, source_family_id: str
    ) -> dict[str, Any]:
        """Purge withdrawn-family cycles and quarantine ambiguous execution intents."""
        if not isinstance(source_family_id, str) or not source_family_id.strip():
            raise ValueError("source_family_id is required")
        now = datetime.now(timezone.utc).isoformat()
        purged_ids = []
        review_ids = []
        in_flight_review_ids = []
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

            intents = conn.execute(
                "SELECT cycle_id, status FROM closed_loop_execution_intents "
                "WHERE tenant_id = ? AND source_family_id = ?",
                (tenant_id, source_family_id),
            ).fetchall()
            for intent in intents:
                if intent["status"] == "dispatching":
                    changed = conn.execute(
                        "UPDATE closed_loop_execution_intents SET status = 'review_required', "
                        "updated_at = ? WHERE tenant_id = ? AND cycle_id = ? "
                        "AND status = 'dispatching'",
                        (now, tenant_id, intent["cycle_id"]),
                    )
                    if changed.rowcount != 1:
                        raise RuntimeError(
                            "Closed-Loop family withdrawal lost an execution intent race"
                        )
                    in_flight_review_ids.append(intent["cycle_id"])
                elif intent["status"] == "completed":
                    conn.execute(
                        "UPDATE closed_loop_execution_intents SET status = 'grant_revoked', "
                        "updated_at = ? WHERE tenant_id = ? AND cycle_id = ? "
                        "AND status = 'completed'",
                        (now, tenant_id, intent["cycle_id"]),
                    )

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
            "in_flight_intents_review_count": len(in_flight_review_ids),
            "in_flight_intents_review_ids_sha256": sha256(
                json.dumps(sorted(in_flight_review_ids), separators=(",", ":")).encode()
            ).hexdigest(),
        }

    def purge_for_grant(self, tenant_id: str, grant_id: str) -> dict[str, Any]:
        """Tombstone and purge every cycle whose exact-purpose lineage used a grant."""
        if not isinstance(grant_id, str) or len(grant_id) != 32:
            raise ValueError("grant_id is required")
        now = datetime.now(timezone.utc).isoformat()
        purged_ids: list[str] = []
        review_ids: list[str] = []
        with self._connect(tenant_id) as conn:
            intents = conn.execute(
                "SELECT cycle_id, grant_bindings_json, status FROM closed_loop_execution_intents "
                "WHERE tenant_id = ? AND status = 'dispatching'",
                (tenant_id,),
            ).fetchall()
            for intent in intents:
                try:
                    bindings = json.loads(intent["grant_bindings_json"])
                    affected = any(
                        grant_id in binding.get("grant_ids", [])
                        for binding in bindings if isinstance(binding, dict)
                    )
                except (TypeError, json.JSONDecodeError):
                    affected = True
                if affected:
                    conn.execute(
                        "UPDATE closed_loop_execution_intents SET status = 'review_required', "
                        "updated_at = ? WHERE tenant_id = ? AND cycle_id = ? "
                        "AND status = 'dispatching'",
                        (now, tenant_id, intent["cycle_id"]),
                    )
                    review_ids.append(intent["cycle_id"])

            rows = conn.execute(
                "SELECT cycle_id, payload_json FROM closed_loop_cycles WHERE tenant_id = ?",
                (tenant_id,),
            ).fetchall()
            for row in rows:
                try:
                    payload = json.loads(row["payload_json"])
                    bindings = payload.get("grant_bindings", [])
                    affected = any(
                        grant_id in binding.get("grant_ids", [])
                        for binding in bindings if isinstance(binding, dict)
                    )
                except (TypeError, json.JSONDecodeError, AttributeError):
                    review_ids.append(row["cycle_id"])
                    continue
                if not affected:
                    continue
                digest = sha256(row["payload_json"].encode("utf-8")).hexdigest()
                conn.execute(
                    "INSERT INTO product_artifact_tombstones "
                    "(tenant_id, artifact_kind, artifact_id, payload_sha256, purged_at) "
                    "VALUES (?, 'closed_loop_cycles', ?, ?, ?)",
                    (tenant_id, row["cycle_id"], digest, now),
                )
                deleted = conn.execute(
                    "DELETE FROM closed_loop_cycles WHERE tenant_id = ? AND cycle_id = ? "
                    "AND payload_json = ?",
                    (tenant_id, row["cycle_id"], row["payload_json"]),
                )
                if deleted.rowcount != 1:
                    raise RuntimeError("Closed-Loop grant purge lost an artifact race")
                conn.execute(
                    "UPDATE closed_loop_execution_intents SET status = 'grant_revoked', "
                    "updated_at = ? WHERE tenant_id = ? AND cycle_id = ?",
                    (now, tenant_id, row["cycle_id"]),
                )
                purged_ids.append(row["cycle_id"])
        return {
            "purged_count": len(purged_ids),
            "purged_ids_sha256": sha256(
                json.dumps(sorted(purged_ids), separators=(",", ":")).encode()
            ).hexdigest(),
            "review_required_count": len(review_ids),
            "review_required_ids_sha256": sha256(
                json.dumps(sorted(review_ids), separators=(",", ":")).encode()
            ).hexdigest(),
        }
