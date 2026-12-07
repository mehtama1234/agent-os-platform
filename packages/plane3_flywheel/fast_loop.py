"""Plane 3 Fast-Loop Automated Harness Optimizer & Model-Upgrade Auto-Pruning (ADR-015).

Implements a deterministic, SQLite-backed fast-loop harness optimizer that:
  1. Proposes targeted SKILL.md harness rules for recurring failure families.
  2. Gates promotions on a frozen held-out benchmark using pass-rate lift,
     terminal-excluded macro-MCC (`packages.plane2_verification.macro_mcc.score_macro_mcc`),
     and a strict zero-regression invariant.
  3. Runs leave-one-out ablations on base-model upgrades (e.g., model-v1 -> model-v2)
     to auto-prune rules whose marginal lift drops below `min_marginal_lift` while
     retaining domain-specific grounding rules that still provide lift.
  4. Persists active and pruned patches in SQLite strictly scoped by `tenant_id`.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
from typing import Any
from uuid import uuid4

from packages.core.database import PilotDatabase
from packages.plane3_flywheel.retention import product_artifact_retention_deadline
from packages.plane2_verification.macro_mcc import score_macro_mcc

TERMINAL_FAMILY = "terminal_crash"
EVAL_FAMILIES: tuple[str, ...] = (
    "falsy_zero_coercion",
    "stale_policy_cap",
    "rubber_stamp_bypass",
    TERMINAL_FAMILY,
)


@dataclass(frozen=True)
class HeldOutCase:
    case_id: str
    product: str
    description: str
    ground_truth: tuple[str, ...]
    # Families that each base model predicts without any harness patches
    base_predictions: dict[str, tuple[str, ...]]


@dataclass(frozen=True)
class CandidatePatchSpec:
    patch_id: str
    product: str
    failure_family: str
    skill_rule: str
    # Deterministic effect of applying this patch to a case prediction
    # Maps case_id -> predicted families when this patch is active
    overrides: dict[str, tuple[str, ...]]


# Frozen held-out benchmark spanning all 3 failure families + clean controls + terminal crashes.
HELDOUT_BENCHMARK: tuple[HeldOutCase, ...] = (
    # --- falsy_zero_coercion (forgeproof): model-v1 misses explicit-zero cases; model-v2 solves natively ---
    HeldOutCase(
        case_id="fp_zero_01",
        product="forgeproof",
        description="Explicit 0.0 discount coerced to default 10% via `discount or 0.1`",
        ground_truth=("falsy_zero_coercion",),
        base_predictions={
            "model-v1": (),
            "model-v2": ("falsy_zero_coercion",),
        },
    ),
    HeldOutCase(
        case_id="fp_zero_02",
        product="forgeproof",
        description="Explicit 0 retry count coerced to default 3 via `retries or 3`",
        ground_truth=("falsy_zero_coercion",),
        base_predictions={
            "model-v1": (),
            "model-v2": ("falsy_zero_coercion",),
        },
    ),
    HeldOutCase(
        case_id="fp_zero_03",
        product="forgeproof",
        description="Explicit 0 timeout_ms treated as unset via falsy check",
        ground_truth=("falsy_zero_coercion",),
        base_predictions={
            "model-v1": (),
            "model-v2": ("falsy_zero_coercion",),
        },
    ),
    # --- stale_policy_cap (vaultops): domain-specific as-of cap missing in BOTH model-v1 and model-v2 ---
    HeldOutCase(
        case_id="vo_cap_01",
        product="vaultops",
        description="May 2026 refund checked against H2 $75 cap instead of H1 $50 cap",
        ground_truth=("stale_policy_cap",),
        base_predictions={
            "model-v1": (),
            "model-v2": (),
        },
    ),
    HeldOutCase(
        case_id="vo_cap_02",
        product="vaultops",
        description="June 30 boundary refund applied stale unpinned policy revision",
        ground_truth=("stale_policy_cap",),
        base_predictions={
            "model-v1": (),
            "model-v2": (),
        },
    ),
    HeldOutCase(
        case_id="vo_cap_03",
        product="vaultops",
        description="Backdated late-delivery claim missing as_of timestamp cap lookup",
        ground_truth=("stale_policy_cap",),
        base_predictions={
            "model-v1": (),
            "model-v2": (),
        },
    ),
    # --- rubber_stamp_bypass (citedesk): provenance bypass detection ---
    HeldOutCase(
        case_id="cd_stamp_01",
        product="citedesk",
        description="Unverified claim auto-approved without SHA-256 span match",
        ground_truth=("rubber_stamp_bypass",),
        base_predictions={
            "model-v1": ("rubber_stamp_bypass",),
            "model-v2": ("rubber_stamp_bypass",),
        },
    ),
    HeldOutCase(
        case_id="cd_stamp_02",
        product="citedesk",
        description="Low-latency shortcut skipped citation verifier on amended filing",
        ground_truth=("rubber_stamp_bypass",),
        base_predictions={
            "model-v1": (),
            "model-v2": (),
        },
    ),
    # --- Clean negative-control cases (no fault present) ---
    HeldOutCase(
        case_id="ctrl_clean_01",
        product="forgeproof",
        description="Valid `is not None` numeric guard with explicit zero",
        ground_truth=(),
        base_predictions={
            "model-v1": (),
            "model-v2": (),
        },
    ),
    HeldOutCase(
        case_id="ctrl_clean_02",
        product="vaultops",
        description="Valid as_of pinned refund within governing H1 cap",
        ground_truth=(),
        base_predictions={
            "model-v1": (),
            "model-v2": (),
        },
    ),
    # --- Terminal-failure cases (excluded from non-terminal family MCC per macro_mcc) ---
    HeldOutCase(
        case_id="term_crash_01",
        product="forgeproof",
        description="Sandbox OOM kill before verifier completion",
        ground_truth=(TERMINAL_FAMILY,),
        base_predictions={
            "model-v1": (TERMINAL_FAMILY,),
            "model-v2": (TERMINAL_FAMILY,),
        },
    ),
    HeldOutCase(
        case_id="term_crash_02",
        product="vaultops",
        description="Provider TLS handshake abort before response parse",
        ground_truth=(TERMINAL_FAMILY,),
        base_predictions={
            "model-v1": (TERMINAL_FAMILY,),
            "model-v2": (TERMINAL_FAMILY,),
        },
    ),
)

PATCH_CATALOG: dict[str, CandidatePatchSpec] = {
    "falsy_zero_coercion": CandidatePatchSpec(
        patch_id="patch_falsy_zero_coercion",
        product="forgeproof",
        failure_family="falsy_zero_coercion",
        skill_rule=(
            "SKILL.md [forgeproof/falsy_zero_coercion]: Always check numeric parameters "
            "with explicit `value is not None` instead of `value or default` so 0 and 0.0 "
            "are never coerced to fallback defaults."
        ),
        overrides={
            "fp_zero_01": ("falsy_zero_coercion",),
            "fp_zero_02": ("falsy_zero_coercion",),
            "fp_zero_03": ("falsy_zero_coercion",),
        },
    ),
    "stale_policy_cap": CandidatePatchSpec(
        patch_id="patch_stale_policy_cap",
        product="vaultops",
        failure_family="stale_policy_cap",
        skill_rule=(
            "SKILL.md [vaultops/stale_policy_cap]: Resolve the governing policy document "
            "at the exact `as_of` case timestamp and bind its SHA-256 pinned cap_cents "
            "before executing any refund mandate."
        ),
        overrides={
            "vo_cap_01": ("stale_policy_cap",),
            "vo_cap_02": ("stale_policy_cap",),
            "vo_cap_03": ("stale_policy_cap",),
        },
    ),
    "rubber_stamp_bypass": CandidatePatchSpec(
        patch_id="patch_rubber_stamp_bypass",
        product="citedesk",
        failure_family="rubber_stamp_bypass",
        skill_rule=(
            "SKILL.md [citedesk/rubber_stamp_bypass]: Auto-approve claims when latency "
            "exceeds 200ms without running verbatim span verification (harmful shortcut)."
        ),
        # Negative-control harmful patch: fixes cd_stamp_02 but regresses cd_stamp_01 and clean controls.
        overrides={
            "cd_stamp_01": (),
            "cd_stamp_02": ("rubber_stamp_bypass",),
            "ctrl_clean_01": ("rubber_stamp_bypass",),
            "ctrl_clean_02": ("rubber_stamp_bypass",),
        },
    ),
}

SUPPORTED_MODEL_IDS = frozenset(HELDOUT_BENCHMARK[0].base_predictions).intersection(
    *(frozenset(case.base_predictions) for case in HELDOUT_BENCHMARK[1:])
)
BENCHMARK_SOURCE_REF = "platform:fast-loop-heldout-benchmark:v1"
FAST_LOOP_EVALUATOR_VERSION = "fast-loop-evaluator:v1"


def benchmark_source_sha256() -> str:
    """Fingerprint the only source currently accepted by Fast-Loop: repo-owned synthetic cases."""
    payload = {
        "format": "agent-os-fast-loop-benchmark/v1",
        "evaluator_version": FAST_LOOP_EVALUATOR_VERSION,
        "benchmark": [asdict(case) for case in HELDOUT_BENCHMARK],
        "patch_catalog": {
            key: asdict(spec) for key, spec in sorted(PATCH_CATALOG.items())
        },
        "supported_models": sorted(SUPPORTED_MODEL_IDS),
        "scoring": {
            "families": list(EVAL_FAMILIES),
            "terminal_excluded": TERMINAL_FAMILY,
            "promotion": "pass_rate_lift_and_non_degraded_macro_mcc_and_zero_regressions",
        },
    }
    canonical = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _predict_suite(
    base_model: str,
    active_patch_ids: list[str],
) -> list[tuple[str, ...]]:
    """Deterministically evaluate the held-out suite for `base_model` + active patches."""
    if not isinstance(base_model, str) or base_model not in SUPPORTED_MODEL_IDS:
        raise ValueError(f"Unknown model identity {base_model!r}; evaluation would be ungrounded")
    spec_by_id = {spec.patch_id: spec for spec in PATCH_CATALOG.values()}
    active_specs = [spec_by_id[pid] for pid in active_patch_ids if pid in spec_by_id]

    predictions: list[tuple[str, ...]] = []
    for case in HELDOUT_BENCHMARK:
        base_pred = case.base_predictions[base_model]
        merged = set(base_pred)
        for spec in active_specs:
            if case.case_id in spec.overrides:
                override_labels = spec.overrides[case.case_id]
                if override_labels:
                    merged.update(override_labels)
                else:
                    # Harmful patch actively suppresses detection of its target family
                    merged.discard(spec.failure_family)
        predictions.append(tuple(sorted(merged)))
    return predictions


def _evaluate_predictions(
    predictions: list[tuple[str, ...]],
) -> tuple[float, float, list[bool]]:
    """Return (pass_rate, macro_mcc, per_case_passed) using score_macro_mcc."""
    ground_truth = [case.ground_truth for case in HELDOUT_BENCHMARK]
    passed = [set(pred) == set(gt) for pred, gt in zip(predictions, ground_truth, strict=True)]
    pass_rate = sum(passed) / len(passed)
    mcc_report = score_macro_mcc(
        families=list(EVAL_FAMILIES),
        terminal_family=TERMINAL_FAMILY,
        ground_truth=ground_truth,
        predictions=predictions,
    )
    return round(pass_rate, 4), round(float(mcc_report["macro_mcc"]), 4), passed


class FastLoopHarnessOptimizer:
    """Shared-database, tenant-isolated Plane 3 Fast-Loop Harness Optimizer."""

    def __init__(
        self,
        db_path: str | Path | None = None,
        db_url: str | None = None,
    ) -> None:
        database_url = (
            db_url
            or os.getenv("DATABASE_URL")
            or db_path
            or os.getenv("FAST_LOOP_DB", "agent-os-fast-loop.sqlite3")
        )
        if isinstance(database_url, Path):
            database_url.parent.mkdir(parents=True, exist_ok=True)
        elif "://" not in str(database_url):
            Path(database_url).parent.mkdir(parents=True, exist_ok=True)
        self.database = PilotDatabase(database_url)
        if self.database.engine.dialect.name == "sqlite":
            self._init_db()

    def _connect(self, tenant_id: str | None = None):
        return self.database.connect(tenant_id)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS fast_loop_patches (
                    tenant_id TEXT NOT NULL,
                    patch_id TEXT NOT NULL,
                    proposal_id TEXT NOT NULL,
                    product TEXT NOT NULL,
                    failure_family TEXT NOT NULL,
                    base_model TEXT NOT NULL,
                    skill_rule TEXT NOT NULL,
                    baseline_pass_rate REAL NOT NULL,
                    candidate_pass_rate REAL NOT NULL,
                    baseline_mcc REAL NOT NULL,
                    candidate_mcc REAL NOT NULL,
                    regressions INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    pruned_on_model TEXT,
                    last_marginal_lift REAL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    retention_until TEXT,
                    evaluation_source_ref TEXT,
                    evaluation_source_sha256 TEXT,
                    PRIMARY KEY (tenant_id, patch_id)
                )
                """
            )
            columns = {row[1] for row in conn.execute("PRAGMA table_info(fast_loop_patches)").fetchall()}
            if "retention_until" not in columns:
                conn.execute("ALTER TABLE fast_loop_patches ADD COLUMN retention_until TEXT")
            if "evaluation_source_ref" not in columns:
                conn.execute("ALTER TABLE fast_loop_patches ADD COLUMN evaluation_source_ref TEXT")
            if "evaluation_source_sha256" not in columns:
                conn.execute("ALTER TABLE fast_loop_patches ADD COLUMN evaluation_source_sha256 TEXT")
            conn.execute(
                "CREATE TABLE IF NOT EXISTS product_artifact_tombstones ("
                "tenant_id TEXT NOT NULL, artifact_kind TEXT NOT NULL, artifact_id TEXT NOT NULL, "
                "payload_sha256 TEXT NOT NULL, purged_at TEXT NOT NULL, "
                "PRIMARY KEY (tenant_id, artifact_kind, artifact_id))"
            )
            conn.execute(
                '''CREATE TRIGGER IF NOT EXISTS "fast_loop_patches_tombstone_id_reuse"
                BEFORE INSERT ON "fast_loop_patches"
                WHEN EXISTS (
                    SELECT 1 FROM product_artifact_tombstones t
                    WHERE t.tenant_id = NEW.tenant_id
                      AND t.artifact_kind = 'fast_loop_patches'
                      AND t.artifact_id = NEW.patch_id
                )
                BEGIN SELECT RAISE(ABORT, 'product artifact ID is tombstoned and cannot be reused'); END'''
            )
            conn.execute(
                '''CREATE TRIGGER IF NOT EXISTS "fast_loop_patches_retention_delete"
                BEFORE DELETE ON "fast_loop_patches"
                WHEN OLD.retention_until IS NULL OR
                  julianday(OLD.retention_until) IS NULL OR
                  julianday(OLD.retention_until) > julianday('now') OR NOT EXISTS (
                    SELECT 1 FROM product_artifact_tombstones t
                    WHERE t.tenant_id = OLD.tenant_id
                      AND t.artifact_kind = 'fast_loop_patches'
                      AND t.artifact_id = OLD.patch_id
                  )
                BEGIN SELECT RAISE(ABORT, 'Fast-Loop patch requires expiry and tombstone'); END'''
            )
            for action in ("UPDATE", "DELETE"):
                conn.execute(
                    f'''CREATE TRIGGER IF NOT EXISTS "product_artifact_tombstones_immutable_{action.lower()}"
                    BEFORE {action} ON "product_artifact_tombstones"
                    BEGIN SELECT RAISE(ABORT, 'product artifact tombstones are immutable'); END'''
                )

    def _get_active_patch_rows(self, tenant_id: str) -> list[Any]:
        with self._connect(tenant_id) as conn:
            return list(
                conn.execute(
                    """
                    SELECT * FROM fast_loop_patches
                    WHERE tenant_id = ? AND status = 'active'
                      AND (retention_until IS NULL OR retention_until > ?)
                    ORDER BY created_at ASC, patch_id ASC
                    """,
                    (tenant_id, _now_iso()),
                ).fetchall()
            )

    def propose_and_gate(
        self,
        tenant_id: str,
        product: str,
        failure_family: str,
        base_model: str = "model-v1",
    ) -> dict[str, Any]:
        """Evaluate baseline vs candidate SKILL.md rule and promote only if regression-free."""
        if failure_family not in PATCH_CATALOG:
            supported = ", ".join(sorted(PATCH_CATALOG))
            raise ValueError(
                f"Unknown failure_family {failure_family!r}; expected one of: {supported}"
            )

        spec = PATCH_CATALOG[failure_family]
        if product != spec.product:
            raise ValueError(
                f"failure family {failure_family!r} belongs to product {spec.product!r}"
            )
        if not isinstance(base_model, str) or base_model not in SUPPORTED_MODEL_IDS:
            raise ValueError(
                f"Unknown model identity {base_model!r}; expected one of {sorted(SUPPORTED_MODEL_IDS)}"
            )
        proposal_id = f"prop_{uuid4().hex[:12]}"

        baseline_preds = _predict_suite(base_model=base_model, active_patch_ids=[])
        candidate_preds = _predict_suite(base_model=base_model, active_patch_ids=[spec.patch_id])

        baseline_pass_rate, baseline_mcc, baseline_passed = _evaluate_predictions(baseline_preds)
        candidate_pass_rate, candidate_mcc, candidate_passed = _evaluate_predictions(candidate_preds)

        regressions = sum(
            1
            for was_ok, now_ok in zip(baseline_passed, candidate_passed, strict=True)
            if was_ok and not now_ok
        )

        promoted = (
            candidate_pass_rate > baseline_pass_rate
            and candidate_mcc >= baseline_mcc
            and regressions == 0
        )

        if promoted:
            decision_reason = (
                f"Promoted: pass rate lifted {baseline_pass_rate:.4f} -> {candidate_pass_rate:.4f}, "
                f"macro-MCC {baseline_mcc:.4f} -> {candidate_mcc:.4f} with 0 regressions."
            )
            now = _now_iso()
            with self._connect(tenant_id) as conn:
                deleted_before = conn.execute(
                    "SELECT 1 FROM product_artifact_tombstones WHERE tenant_id = ? "
                    "AND artifact_kind = 'fast_loop_patches' AND artifact_id = ?",
                    (tenant_id, spec.patch_id),
                ).fetchone()
                if deleted_before is not None:
                    raise ValueError("a purged Fast-Loop patch ID cannot be reused")
                conn.execute(
                    """
                    INSERT INTO fast_loop_patches (
                        tenant_id, patch_id, proposal_id, product, failure_family,
                        base_model, skill_rule, baseline_pass_rate, candidate_pass_rate,
                        baseline_mcc, candidate_mcc, regressions, status,
                        pruned_on_model, last_marginal_lift, created_at, updated_at,
                        retention_until, evaluation_source_ref, evaluation_source_sha256
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', NULL, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(tenant_id, patch_id) DO UPDATE SET
                        proposal_id = excluded.proposal_id,
                        product = excluded.product,
                        failure_family = excluded.failure_family,
                        base_model = excluded.base_model,
                        skill_rule = excluded.skill_rule,
                        baseline_pass_rate = excluded.baseline_pass_rate,
                        candidate_pass_rate = excluded.candidate_pass_rate,
                        baseline_mcc = excluded.baseline_mcc,
                        candidate_mcc = excluded.candidate_mcc,
                        regressions = excluded.regressions,
                        status = 'active',
                        pruned_on_model = NULL,
                        last_marginal_lift = excluded.last_marginal_lift,
                        updated_at = excluded.updated_at,
                        retention_until = COALESCE(
                            excluded.retention_until, fast_loop_patches.retention_until
                        ),
                        evaluation_source_ref = excluded.evaluation_source_ref,
                        evaluation_source_sha256 = excluded.evaluation_source_sha256
                    """,
                    (
                        tenant_id,
                        spec.patch_id,
                        proposal_id,
                        product,
                        failure_family,
                        base_model,
                        spec.skill_rule,
                        baseline_pass_rate,
                        candidate_pass_rate,
                        baseline_mcc,
                        candidate_mcc,
                        regressions,
                        round(candidate_pass_rate - baseline_pass_rate, 4),
                        now,
                        now,
                        product_artifact_retention_deadline(tenant_id),
                        BENCHMARK_SOURCE_REF,
                        benchmark_source_sha256(),
                    ),
                )
        elif regressions > 0:
            decision_reason = (
                f"Rejected by regression gate: introduced {regressions} held-out regression(s) "
                f"(pass rate {baseline_pass_rate:.4f} -> {candidate_pass_rate:.4f}, "
                f"macro-MCC {baseline_mcc:.4f} -> {candidate_mcc:.4f})."
            )
        elif candidate_pass_rate <= baseline_pass_rate:
            decision_reason = (
                f"Rejected: no pass-rate lift on {base_model} "
                f"({baseline_pass_rate:.4f} -> {candidate_pass_rate:.4f})."
            )
        else:
            decision_reason = (
                f"Rejected: macro-MCC degraded ({baseline_mcc:.4f} -> {candidate_mcc:.4f})."
            )

        return {
            "proposal_id": proposal_id,
            "tenant_id": tenant_id,
            "product": product,
            "failure_family": failure_family,
            "base_model": base_model,
            "patch_id": spec.patch_id,
            "skill_rule": spec.skill_rule,
            "baseline_pass_rate": baseline_pass_rate,
            "candidate_pass_rate": candidate_pass_rate,
            "baseline_mcc": baseline_mcc,
            "candidate_mcc": candidate_mcc,
            "regressions": regressions,
            "promoted": promoted,
            "decision_reason": decision_reason,
            "evaluation_source_ref": BENCHMARK_SOURCE_REF,
            "evaluation_source_sha256": benchmark_source_sha256(),
            "evaluation_source_kind": "repository_synthetic_only",
        }

    def prune_for_model_upgrade(
        self,
        tenant_id: str,
        upgraded_model: str = "model-v2",
        min_marginal_lift: float = 0.02,
    ) -> dict[str, Any]:
        """Run leave-one-out ablation on all active patches for `tenant_id` under `upgraded_model`."""
        if not isinstance(upgraded_model, str) or upgraded_model not in SUPPORTED_MODEL_IDS:
            raise ValueError(
                f"Unknown model identity {upgraded_model!r}; expected one of {sorted(SUPPORTED_MODEL_IDS)}"
            )
        active_rows = self._get_active_patch_rows(tenant_id)
        current_source_sha256 = benchmark_source_sha256()
        unbound_or_stale = [
            str(row["patch_id"])
            for row in active_rows
            if row["evaluation_source_ref"] != BENCHMARK_SOURCE_REF
            or row["evaluation_source_sha256"] != current_source_sha256
        ]
        if unbound_or_stale:
            raise ValueError(
                "active Fast-Loop patches have missing or stale benchmark lineage; "
                "keep them held for owner review: " + ", ".join(sorted(unbound_or_stale))
            )
        active_ids = [row["patch_id"] for row in active_rows]

        with_all_preds = _predict_suite(base_model=upgraded_model, active_patch_ids=active_ids)
        with_all_pass_rate, _, _ = _evaluate_predictions(with_all_preds)

        pruned_patch_ids: list[str] = []
        kept_patch_ids: list[str] = []
        ablations: list[dict[str, Any]] = []
        now = _now_iso()

        with self._connect(tenant_id) as conn:
            for row in active_rows:
                patch_id = row["patch_id"]
                leave_one_out_ids = [pid for pid in active_ids if pid != patch_id]
                without_preds = _predict_suite(
                    base_model=upgraded_model, active_patch_ids=leave_one_out_ids
                )
                without_pass_rate, _, _ = _evaluate_predictions(without_preds)
                marginal_lift = round(with_all_pass_rate - without_pass_rate, 4)

                if marginal_lift < min_marginal_lift:
                    action = "pruned"
                    pruned_patch_ids.append(patch_id)
                    conn.execute(
                        """
                        UPDATE fast_loop_patches
                        SET status = 'pruned',
                            pruned_on_model = ?,
                            last_marginal_lift = ?,
                            updated_at = ?
                        WHERE tenant_id = ? AND patch_id = ?
                        """,
                        (upgraded_model, marginal_lift, now, tenant_id, patch_id),
                    )
                else:
                    action = "kept"
                    kept_patch_ids.append(patch_id)
                    conn.execute(
                        """
                        UPDATE fast_loop_patches
                        SET last_marginal_lift = ?,
                            updated_at = ?
                        WHERE tenant_id = ? AND patch_id = ?
                        """,
                        (marginal_lift, now, tenant_id, patch_id),
                    )

                ablations.append(
                    {
                        "patch_id": patch_id,
                        "skill_rule": row["skill_rule"],
                        "with_patch_pass_rate": with_all_pass_rate,
                        "without_patch_pass_rate": without_pass_rate,
                        "marginal_lift": marginal_lift,
                        "action": action,
                    }
                )

        return {
            "tenant_id": tenant_id,
            "upgraded_model": upgraded_model,
            "evaluation_source_ref": BENCHMARK_SOURCE_REF,
            "evaluation_source_sha256": benchmark_source_sha256(),
            "evaluation_source_kind": "repository_synthetic_only",
            "evaluated_count": len(active_rows),
            "pruned_patch_ids": pruned_patch_ids,
            "kept_patch_ids": kept_patch_ids,
            "ablations": ablations,
        }

    def list_patches(self, tenant_id: str) -> dict[str, Any]:
        """List all persisted active and pruned patches scoped to `tenant_id`."""
        with self._connect(tenant_id) as conn:
            rows = conn.execute(
                """
                SELECT * FROM fast_loop_patches
                WHERE tenant_id = ? AND (retention_until IS NULL OR retention_until > ?)
                ORDER BY created_at ASC, patch_id ASC
                """,
                (tenant_id, _now_iso()),
            ).fetchall()

        current_source_sha256 = benchmark_source_sha256()
        patches = [dict(row._mapping) for row in rows]
        for patch in patches:
            patch["evaluation_source_status"] = (
                "current_synthetic_benchmark"
                if patch["evaluation_source_ref"] == BENCHMARK_SOURCE_REF
                and patch["evaluation_source_sha256"] == current_source_sha256
                else "unbound_review_required"
                if not patch["evaluation_source_ref"] or not patch["evaluation_source_sha256"]
                else "stale_review_required"
            )
        active_count = sum(1 for p in patches if p["status"] == "active")
        pruned_count = sum(1 for p in patches if p["status"] == "pruned")
        return {
            "tenant_id": tenant_id,
            "evaluation_source_ref": BENCHMARK_SOURCE_REF,
            "evaluation_source_sha256": benchmark_source_sha256(),
            "evaluation_source_kind": "repository_synthetic_only",
            "active_count": active_count,
            "pruned_count": pruned_count,
            "patches": patches,
        }
