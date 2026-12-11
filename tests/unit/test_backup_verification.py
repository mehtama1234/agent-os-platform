import hashlib
import json
import subprocess
import sys
from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from scripts import verify_postgres_backup
from scripts.verify_postgres_backup import pg_env
from apps.api.purpose_consent import purpose_intent_sha256


def _grant_record_row(tenant, grant_id, purpose, source_ref, source_sha256, expires_at, withdrawn=False):
    agreement_ref = "synthetic-backup-test"
    granted_by = "synthetic-owner"
    intent = {
        "purpose": purpose,
        "source_ref": source_ref,
        "source_sha256": source_sha256,
        "agreement_ref": agreement_ref,
        "granted_by": granted_by,
        "expires_at": expires_at,
        "tenant_id": tenant,
        "grant_id": grant_id,
    }
    return (
        tenant,
        grant_id,
        purpose,
        source_ref,
        source_sha256,
        expires_at,
        agreement_ref,
        granted_by,
        purpose_intent_sha256(intent),
        withdrawn,
    )


@pytest.mark.parametrize(
    ("enabled", "trigger_type", "event", "timing", "expected"),
    [
        ("O", 11, "delete", "before", True),   # row-level BEFORE DELETE
        ("O", 9, "delete", "after", True),     # row-level AFTER DELETE tombstone
        ("O", 19, "update", "before", True),   # row-level BEFORE UPDATE
        ("O", 9, "delete", "before", False),
        ("D", 11, "delete", "before", False),  # disabled trigger
        ("O", 10, "delete", "before", False),  # statement-level trigger
        ("O", 7, "delete", "before", False),   # row-level BEFORE INSERT
    ],
)
def test_restore_trigger_inventory_requires_expected_row_event_and_timing(
    enabled, trigger_type, event, timing, expected
):
    assert verify_postgres_backup._inventory_trigger_matches(
        enabled, trigger_type, event=event, timing=timing
    ) is expected


def _mock_recovery_dependencies(monkeypatch, *, fingerprint_mismatch=False):
    monkeypatch.setattr(
        verify_postgres_backup, "_tenant_tables",
        lambda: [("run_journal", "tenant", ["tenant", "id"], ["tenant", "id", "revision", "document"])],
    )
    monkeypatch.setattr(verify_postgres_backup, "_migration_heads", lambda: {"head"})
    monkeypatch.setattr(verify_postgres_backup, "_export_snapshot", lambda *_: "snapshot-test")
    monkeypatch.setattr(verify_postgres_backup, "_lock_source_tables", lambda *_: None)
    monkeypatch.setattr(verify_postgres_backup, "_verify_runtime_role", lambda *_: {})
    monkeypatch.setattr(verify_postgres_backup, "_verify_schema", lambda *_: "head")
    monkeypatch.setattr(
        verify_postgres_backup,
        "_verify_restored_source_family_lineage",
        lambda *_args, **_kwargs: {"source_family_lineage_review_count": 0},
    )
    monkeypatch.setattr(
        verify_postgres_backup,
        "_purge_restored_purpose_bound_runs",
        lambda *_args, **_kwargs: {
            "purged": 0,
            "purpose_bound_run_candidate_count": 0,
            "purpose_bound_runs_purged": 0,
            "quarantined_purpose_run_ids": {},
        },
    )
    monkeypatch.setattr(
        verify_postgres_backup,
        "_purge_restored_expired_product_artifacts",
        lambda *_args, **_kwargs: {
            "purged": 0,
            "product_artifact_retention_missing_policy": 0,
            "product_artifact_retention_missing_policy_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
            "product_artifact_retention_invalid_deadlines": 0,
            "product_artifact_retention_invalid_deadline_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
            "quarantined_product_artifact_ids": {},
        },
    )
    monkeypatch.setattr(
        verify_postgres_backup,
        "_verify_recovery_invariants",
        lambda *_: {"intent_count": 2, "recovery_attempt_count": 1},
    )
    monkeypatch.setattr(
        verify_postgres_backup,
        "_purge_restored_tito_payloads",
        lambda *_args, **_kwargs: {"status": "clean"},
    )
    quarantine_events = []
    monkeypatch.setattr(
        verify_postgres_backup,
        "_quarantine_scratch_access",
        lambda _url, _db, _role, *, release: quarantine_events.append(
            "release" if release else "close"
        ),
    )
    monkeypatch.setattr(
        verify_postgres_backup,
        "_purge_restored_training_jobs",
        lambda *_args, **_kwargs: {
            "jobs_checked": 3,
            "jobs_purged": 0,
            "grant_lineage_review_candidates": 0,
            "tito_lineage_review_candidates": 0,
            "tito_orphan_binding_review_candidates": 0,
            "source_manifest_review_candidates": 0,
            "grant_lineage_review_candidate_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
            "tito_lineage_review_candidate_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
            "tito_orphan_binding_review_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
            "source_manifest_review_candidate_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
            "release_tombstone_retry_candidates": 0,
            "release_tombstones_reconciled": 0,
            "candidate_job_ids_sha256": "a" * 64,
            "quarantined_release_ids": {},
            "release_evaluations_purged": 0,
            "release_stack_refs_removed": 0,
            "release_evaluation_candidates": 0,
            "release_stack_ref_candidates": 0,
            "grant_lineage_review_candidates": 0,
            "grant_lineage_review_candidate_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
            "tito_lineage_review_candidates": 0,
            "tito_lineage_review_candidate_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
            "tito_orphan_binding_review_candidates": 0,
            "tito_orphan_binding_review_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
            "source_manifest_review_candidates": 0,
            "source_manifest_review_candidate_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
            "quarantined_job_ids": {},
            "quarantined_invalidation_keys": {},
        },
    )
    monkeypatch.setattr(
        verify_postgres_backup,
        "_verify_restore_purge_target",
        lambda *_args, **_kwargs: "test-head",
    )
    monkeypatch.setattr(
        verify_postgres_backup,
        "_verify_restored_source_family_lineage",
        lambda *_args, **_kwargs: {"source_family_lineage_review_count": 0},
    )
    monkeypatch.setattr(
        verify_postgres_backup,
        "_verify_restored_training_lifecycle",
        lambda *_: {"jobs_checked": 3, "jobs_blocked": 0},
    )
    monkeypatch.setattr(
        verify_postgres_backup,
        "_verify_restored_source_family_split_quarantine",
        lambda *_args, **_kwargs: quarantine_events.append("split-check") or {
                "split_count_checked": 0,
                "withdrawn_family_count": 0,
                "withdrawn_family_split_count": 0,
                "withdrawn_family_split_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
                "trajectory_manifests_purged": 0, "trajectory_manifest_candidates": 0,
                "grouped_splits_purged": 0,
                "integrity_receipts_purged": 0, "integrity_receipt_candidates": 0,
                "citedesk_evidence_purged": 0, "citedesk_evidence_candidates": 0,
                "forgeproof_bundles_purged": 0, "forgeproof_bundle_candidates": 0,
                "scottystudio_runs_purged": 0, "scottystudio_run_candidates": 0,
                "vaultops_studies_purged": 0, "vaultops_study_candidates": 0,
                "vaultops_receipts_purged": 0, "vaultops_receipt_candidates": 0,
                "vaultops_finance_outcome_receipts_purged": 0,
                "vaultops_finance_outcome_candidates": 0,
                "closed_loop_cycles_purged": 0, "closed_loop_retention_purged": 0,
                "closed_loop_retention_candidates": 0,
                "fast_loop_patches_purged": 0, "fast_loop_patch_retention_candidates": 0,
                "product_artifact_retention_missing_policy": 0,
                "product_artifact_retention_missing_policy_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
                "product_artifact_retention_invalid_deadlines": 0,
                "product_artifact_retention_invalid_deadline_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
                "invalidated_on_read": True,
            },
    )
    monkeypatch.setattr(
        verify_postgres_backup,
        "_verify_restored_withdrawal_cleanup_ledger",
        lambda *_args, **_kwargs: {
            "attempt_count": 0,
            "integrity_invalid_count": 0,
            "review_required_count": 0,
            "review_ids_sha256": hashlib.sha256(b"").hexdigest(),
            "status": "clean",
        },
    )
    monkeypatch.setattr(
        verify_postgres_backup,
        "_purge_restored_purpose_use_receipts",
        lambda *_args, **_kwargs: {
            "status": "clean",
            "purged": 0,
            "expired_candidates": 0,
            "quarantined_purpose_use_ids": {},
        },
    )
    monkeypatch.setattr(verify_postgres_backup, "_test_quarantine_events", quarantine_events, raising=False)

    def fingerprint(url, tenants, tables, snapshot_id=None, **_kwargs):
        digest = "a" if not fingerprint_mismatch or "/restore_verify_" not in url else "b"
        return {tenant: {"run_journal": {"rows": 1, "sha256": digest}} for tenant in tenants}

    monkeypatch.setattr(verify_postgres_backup, "_tenant_fingerprint", fingerprint)
    monkeypatch.setitem(sys.modules, "psycopg", SimpleNamespace(connect=lambda *_a, **_k: nullcontext()))

    class FakeAsyncConnection:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def exec_driver_sql(self, *_args):
            return None

    class FakeEngine:
        def connect(self):
            return FakeAsyncConnection()

        async def dispose(self):
            return None

    class FakeJournal:
        def __init__(self, _url):
            self.engine = FakeEngine()

        async def open(self):
            return None

    import packages.core.database

    monkeypatch.setattr(packages.core.database, "Journal", FakeJournal)


def test_backup_connection_environment_ignores_ambient_libpq_settings(monkeypatch):
    monkeypatch.setenv("PGPASSWORD", "ambient-secret")
    monkeypatch.setenv("PGHOST", "wrong-host")
    monkeypatch.setenv("PGOPTIONS", "-c role=wrong-role")

    env = pg_env(
        "postgresql://backup-user:backup-secret@db.example:5432/pilot"
        "?sslmode=verify-full&sslrootcert=%2Fsecure%2Fca.pem"
    )

    assert env["PGPASSWORD"] == "backup-secret"
    assert env["PGSSLMODE"] == "verify-full"
    assert env["PGSSLROOTCERT"] == "/secure/ca.pem"
    assert "PGHOST" not in env
    assert "PGOPTIONS" not in env


def test_backup_connection_environment_does_not_reuse_ambient_password(monkeypatch):
    monkeypatch.setenv("PGPASSWORD", "ambient-secret")

    env = pg_env("postgresql://backup-user@db.example:5432/pilot")

    assert "PGPASSWORD" not in env


def test_restore_quarantine_rejects_legacy_checkpoint_payload(monkeypatch):
    class Result:
        def __init__(self, rows=(), row=None):
            self.rows = rows
            self.row = row

        def fetchall(self):
            return self.rows

        def fetchone(self):
            return self.row

    class Connection:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def execute(self, statement, *_args):
            statement = str(statement)
            if "FROM run_journal" in statement and "LIKE 'job-%'" in statement:
                return Result([("tenant-a", "job-old", {"job_id": "old", "checkpoint": {"checkpoint_id": "remote"}})])
            if "vaultops-routing-state" in statement:
                return Result(row=None)
            return Result()

    monkeypatch.setattr(verify_postgres_backup, "_connect_pg", lambda *_args: Connection())

    with pytest.raises(RuntimeError, match="restore quarantine blocked 1"):
        verify_postgres_backup._verify_restored_training_lifecycle(
            "postgresql://admin@db.example/source", "restored"
        )


def test_restore_quarantine_rejects_expired_exact_source_grant(monkeypatch):
    class Result:
        def __init__(self, rows=(), row=None):
            self.rows = rows
            self.row = row

        def fetchall(self):
            return self.rows

        def fetchone(self):
            return self.row

    job = {
        "job_id": "job-expired",
        "checkpoint": {"checkpoint_id": "remote"},
        "source_manifest": [{
            "run_id": "source-a",
            "source_sha256": "a" * 64,
            "training_grant_id": "a" * 32,
        }],
    }

    class Connection:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def execute(self, statement, *_args):
            statement = str(statement)
            if "FROM purpose_consent_grants" in statement:
                return Result([_grant_record_row(
                    "tenant-a", "a" * 32, "training", "source-a", "a" * 64,
                    "2000-01-01T00:00:00+00:00",
                )])
            if "FROM run_journal" in statement and "LIKE 'job-%'" in statement:
                return Result([("tenant-a", "job-job-expired", job)])
            if "vaultops-routing-state" in statement:
                return Result(row=None)
            return Result()

    monkeypatch.setattr(verify_postgres_backup, "_connect_pg", lambda *_args: Connection())

    with pytest.raises(RuntimeError, match="restore quarantine blocked 1"):
        verify_postgres_backup._verify_restored_training_lifecycle(
            "postgresql://admin@db.example/source", "restored"
        )


def test_restore_quarantine_scrubs_expired_job_payload_before_release(monkeypatch):
    import json

    class Result:
        def __init__(self, rows=(), row=None, rowcount=0):
            self.rows = rows
            self.row = row
            self.rowcount = rowcount

        def fetchall(self):
            return self.rows

        def fetchone(self):
            return self.row

    job = {
        "job_id": "expired-job",
        "checkpoint": {"checkpoint_id": "remote-checkpoint"},
        "source_manifest": [{
            "run_id": "source-a",
            "source_sha256": "a" * 64,
            "training_grant_id": "a" * 32,
        }],
        "rollouts": [{"private": "derived content"}],
    }
    statements = []
    class Connection:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def commit(self):
            return None

        def execute(self, statement, params=None):
            statement = str(statement)
            statements.append((statement, params))
            if "FROM purpose_consent_grants" in statement:
                return Result([_grant_record_row(
                    "tenant-a", "a" * 32, "training", "source-a", "a" * 64,
                    "2000-01-01T00:00:00+00:00",
                )])
            if "FROM run_journal" in statement and "id LIKE 'job-'" in statement:
                return Result([("tenant-a", "job-expired-job", 4, job)])
            if "vaultops-routing-state" in statement:
                return Result(row=None)
            if statement.startswith("UPDATE run_journal"):
                return Result(rowcount=1)
            return Result()

    monkeypatch.setattr(verify_postgres_backup, "_connect_pg", lambda *_args: Connection())

    dry_report = verify_postgres_backup._purge_restored_training_jobs(
        "postgresql://admin@db.example/source",
        "restored",
        tenant_ids=["tenant-a"],
        apply=False,
    )
    assert dry_report["jobs_checked"] == 1
    assert dry_report["jobs_candidate"] == 1
    assert dry_report["jobs_purged"] == 0
    assert not any(
        statement.startswith(("INSERT INTO", "UPDATE run_journal"))
        for statement, _ in statements
    )
    assert any("tenant = ANY(%s)" in statement for statement, _ in statements)
    statements.clear()

    report = verify_postgres_backup._purge_restored_training_jobs(
        "postgresql://admin@db.example/source",
        "restored",
        tenant_ids=["tenant-a"],
        apply=True,
    )

    assert report["jobs_checked"] == 1
    assert report["jobs_purged"] == 1
    assert report["quarantined_job_ids"] == {"tenant-a": {"job-expired-job"}}
    assert report["quarantined_invalidation_keys"] == {
        "tenant-a": {("expired-job", "source-a")}
    }
    update_params = next(params for statement, params in statements if statement.startswith("UPDATE run_journal"))
    tombstone = json.loads(update_params[0])
    assert tombstone["payload_purged"] is True
    assert tombstone["purge_reason_code"] == "grant_expired"
    assert "source_manifest" not in tombstone and "rollouts" not in tombstone
    assert any("INSERT INTO training_invalidations" in statement for statement, _ in statements)
    assert "derived content" not in json.dumps(tombstone)


def test_restore_quarantine_scrubs_family_withdrawn_training_jobs(monkeypatch):
    import json

    job = {
        "job_id": "family-job",
        "checkpoint": {"checkpoint_id": "provider-checkpoint"},
        "source_run_ids": ["product-record", "trajectory-a"],
        "source_manifest": [
            {
                "run_id": "product-record",
                "source_sha256": "a" * 64,
                "training_grant_id": "a" * 32,
                "used_for_update": True,
            }
        ],
        "rollouts": [{"private": "source-family-derived payload"}],
    }
    statements = []

    class Result:
        def __init__(self, rows=(), row=None, rowcount=0):
            self.rows = rows
            self.row = row
            self.rowcount = rowcount

        def fetchall(self):
            return self.rows

        def fetchone(self):
            return self.row

    class Connection:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def commit(self):
            return None

        def execute(self, statement, params=None):
            statement = str(statement)
            statements.append((statement, params))
            if "FROM purpose_consent_grants" in statement:
                return Result([])
            if "FROM trajectory_revocations" in statement:
                return Result([])
            if "FROM source_family_withdrawals" in statement:
                return Result([("tenant-a", "family-a")])
            if "FROM source_family_members" in statement:
                return Result([("tenant-a", "family-a", "product-record")])
            if "FROM trajectory_manifests" in statement:
                return Result([("tenant-a", "trajectory-a", {"source_family_id": "family-a"}, None)])
            if "FROM training_invalidations" in statement:
                return Result([])
            if "id LIKE 'job-'" in statement:
                return Result([("tenant-a", "job-family-job", 2, job)])
            if "vaultops-routing-state" in statement:
                return Result(row=None)
            if statement.startswith("UPDATE run_journal"):
                return Result(rowcount=1)
            return Result()

    monkeypatch.setattr(verify_postgres_backup, "_connect_pg", lambda *_args: Connection())
    dry_run = verify_postgres_backup._purge_restored_training_jobs(
        "postgresql://admin@db.example/source", "restored", tenant_ids=["tenant-a"], apply=False
    )
    assert dry_run["family_withdrawal_job_candidates"] == 1
    assert dry_run["family_withdrawal_jobs_purged"] == 0
    assert not any(statement.startswith("UPDATE run_journal") for statement, _ in statements)

    statements.clear()
    applied = verify_postgres_backup._purge_restored_training_jobs(
        "postgresql://admin@db.example/source", "restored", tenant_ids=["tenant-a"], apply=True
    )
    assert applied["family_withdrawal_jobs_purged"] == 1
    job_update = next(
        params for statement, params in statements
        if statement.startswith("UPDATE run_journal")
    )
    tombstone = json.loads(job_update[0])
    assert tombstone["purge_reason_code"] == "source_family_withdrawn"
    assert tombstone["external_checkpoint_deletion"] == "not_verified"
    assert "source-family-derived payload" not in json.dumps(tombstone)


def test_restore_release_scrub_tombstones_evaluation_and_active_reference():
    import json

    release_ref = {
        "job_id": "job-expired",
        "checkpoint_id": "provider-checkpoint-secret",
        "sources": ["source-secret"],
        "evaluation_id": "e" * 32,
    }
    evaluation = {
        "evaluation_id": "e" * 32,
        "reference": release_ref,
        "incumbent": None,
        "suite": {"private_case": "sensitive"},
        "decisions": {"case": "sensitive"},
    }
    state = {
        "revision": 7,
        "stack": [release_ref],
        "revoked_checkpoints": [],
        "revoked_sources": [],
        "history": [{
            "target_id": "e" * 32,
            "reason": "sensitive operator detail",
        }],
        "invalidations": [],
        "history_tombstones": [],
    }
    persisted = {
        "release-" + "e" * 32: [4, evaluation],
        "vaultops-routing-state": [7, state],
    }

    class Result:
        def __init__(self, rows=(), row=None, rowcount=0):
            self.rows = rows
            self.row = row
            self.rowcount = rowcount

        def fetchall(self):
            return self.rows

        def fetchone(self):
            return self.row

    class Connection:
        def execute(self, statement, params=None):
            statement = str(statement)
            if statement.startswith("SELECT id, revision, document"):
                return Result([(key, revision, document) for key, (revision, document) in persisted.items() if key.startswith("release-")])
            if statement.startswith("SELECT revision, document"):
                revision, document = persisted["vaultops-routing-state"]
                return Result(row=(revision, document))
            if statement.startswith("UPDATE run_journal"):
                document_text = params[0]
                key = "vaultops-routing-state" if "vaultops-routing-state" in statement else params[-2]
                expected = params[-1]
                current_revision, _current_document = persisted[key]
                if current_revision != expected:
                    return Result(rowcount=0)
                persisted[key] = [expected + 1, json.loads(document_text)]
                return Result(rowcount=1)
            raise AssertionError(f"unexpected query: {statement}")

    preview = verify_postgres_backup._scrub_restored_release_artifacts(
        Connection(), "tenant-a", "job-expired", "grant_withdrawn", "2026-12-05T00:00:00+00:00", apply=False
    )
    assert preview == (1, 1, set())
    assert persisted["release-" + "e" * 32][1]["decisions"] == {"case": "sensitive"}

    counts = verify_postgres_backup._scrub_restored_release_artifacts(
        Connection(), "tenant-a", "job-expired", "grant_withdrawn", "2026-12-05T00:00:00+00:00"
    )
    assert counts == (1, 1, {"release-" + "e" * 32, "vaultops-routing-state"})
    scrubbed_eval = persisted["release-" + "e" * 32][1]
    scrubbed_state = persisted["vaultops-routing-state"][1]
    assert scrubbed_eval["payload_purged"] is True
    assert "decisions" not in scrubbed_eval
    assert scrubbed_eval["external_checkpoint_deletion"] == "not_verified"
    assert scrubbed_state["stack"] == []
    assert scrubbed_state["invalidations"][0]["evaluation_id"] == "e" * 32
    assert scrubbed_state["history"][0]["target_redacted"] is True
    assert "source-secret" not in json.dumps(scrubbed_state)
def test_owner_restore_purge_leaves_runtime_access_revoked(monkeypatch):
    steps = []
    monkeypatch.setattr(
        verify_postgres_backup,
        "_verify_restore_purge_target",
        lambda *_args, **_kwargs: "test-head",
    )
    monkeypatch.setattr(
        verify_postgres_backup,
        "_quarantine_scratch_access",
        lambda *_args, **_kwargs: steps.append("closed") or 2,
    )
    monkeypatch.setattr(
        verify_postgres_backup,
        "_purge_restored_tito_payloads",
        lambda *_args, **_kwargs: {"status": "clean"},
    )
    monkeypatch.setattr(
        verify_postgres_backup,
        "_purge_restored_training_jobs",
        lambda *_args, **_kwargs: steps.append("purged") or {
            "jobs_checked": 2,
            "jobs_candidate": 1,
            "jobs_purged": 1,
            "grant_lineage_review_candidates": 0,
            "tito_lineage_review_candidates": 0,
            "tito_orphan_binding_review_candidates": 0,
            "source_manifest_review_candidates": 0,
            "quarantined_release_ids": {"tenant-a": set()},
            "release_evaluations_purged": 1,
            "release_stack_refs_removed": 1,
            "release_evaluation_candidates": 1,
            "release_stack_ref_candidates": 1,
            "grant_lineage_review_candidate_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
            "tito_lineage_review_candidate_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
            "tito_orphan_binding_review_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
            "source_manifest_review_candidate_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
            "release_tombstone_retry_candidates": 0,
            "release_tombstones_reconciled": 0,
            "candidate_job_ids_sha256": "a" * 64,
        },
    )
    monkeypatch.setattr(
        verify_postgres_backup,
        "_verify_restored_training_lifecycle",
        lambda *_args, **_kwargs: steps.append("verified") or {
            "jobs_checked": 2,
            "jobs_blocked": 0,
        },
    )
    monkeypatch.setattr(
        verify_postgres_backup,
        "_verify_restored_source_family_split_quarantine",
        lambda *_args, **_kwargs: steps.append("split-verified") or {
            "split_count_checked": 2,
            "withdrawn_family_count": 1,
            "withdrawn_family_split_count": 1,
            "withdrawn_family_split_ids_sha256": "d" * 64,
            "invalidated_on_read": True,
        },
    )
    monkeypatch.setattr(
        verify_postgres_backup,
        "_purge_restored_closed_loop_outcome_evidence",
        lambda *_args, **_kwargs: [],
    )
    monkeypatch.setattr(
        verify_postgres_backup,
        "_verify_restored_withdrawal_cleanup_ledger",
        lambda *_args, **_kwargs: {
            "attempt_count": 1,
            "integrity_invalid_count": 1,
            "review_required_count": 1,
            "review_ids_sha256": "e" * 64,
            "status": "review_required",
        },
    )
    monkeypatch.setattr(
        verify_postgres_backup,
        "_purge_restored_purpose_use_receipts",
        lambda *_args, **_kwargs: steps.append("purpose-use-verified") or {
            "status": "clean",
            "purged": 0,
            "quarantined_purpose_use_ids": {},
        },
    )

    report = verify_postgres_backup.run_restored_training_job_purge(
        "postgresql://admin@db.example/source",
        "restored",
        ["tenant-a"],
        apply=True,
        runtime_role="agent_app",
    )

    assert steps == [
        "closed", "purged", "purpose-use-verified", "split-verified", "verified"
    ]
    assert report["purged_jobs"] == 1
    assert report["terminated_database_sessions"] == 2
    assert report["runtime_connect_revoked"] is True
    assert report["runtime_access_released"] is False
    assert report["status"] == "review_required"
    assert report["withdrawal_cleanup_ledger"]["integrity_invalid_count"] == 1
    assert report["source_family_split_quarantine"]["withdrawn_family_split_count"] == 1


def test_restore_quarantines_expired_purpose_use_receipts(monkeypatch):
    from datetime import datetime, timedelta, timezone
    import apps.api.purpose_consent as purpose_consent

    use_id = "a" * 32
    expired_at = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()

    class Result:
        def __init__(self, rows):
            self.rows = rows

        def fetchall(self):
            return self.rows

    class Connection:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def execute(self, statement, _params):
            if "FROM purpose_consent_uses u LEFT JOIN" in statement:
                from datetime import timedelta

                grant = _grant_record_row(
                    "tenant-a", "c" * 32, "evaluation", "synthetic-source",
                    "d" * 64,
                    (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(),
                )
                row = {
                    "tenant_id": "tenant-a", "use_id": use_id, "grant_id": grant[1],
                    "source_family_id": None, "operation": "citedesk.query",
                    "snapshot_sha256": "e" * 64,
                    "authorized_at": (datetime.now(timezone.utc) - timedelta(days=2)).isoformat(),
                    "retention_until": expired_at, "purpose": grant[2],
                    "source_ref": grant[3], "source_sha256": grant[4],
                    "agreement_ref": grant[6], "granted_by": grant[7],
                    "granted_at": (datetime.now(timezone.utc) - timedelta(days=3)).isoformat(),
                    "expires_at": grant[5], "intent_sha256": grant[8],
                    "withdrawn_at": None, "family_withdrawn_at": None,
                    "family_binding_valid": True,
                }
                return Result([row])
            if "SELECT use_id, retention_until" in statement:
                return Result([{"use_id": use_id, "retention_until": expired_at}])
            if "SELECT use_id FROM purpose_consent_use_tombstones" in statement:
                return Result([{"use_id": use_id}])
            raise AssertionError(statement)

    class FakeLedger:
        def __init__(self, _url):
            self.database = SimpleNamespace(connect=lambda _tenant: Connection())

        def purge_expired_uses(self, _tenant, *, now, apply):
            assert apply is True
            assert now.tzinfo is not None
            return {
                "status": "complete",
                "purged": 1,
                "invalid_or_missing_deadline": 0,
                "missing_tombstones": 0,
                "candidate_use_ids_sha256": hashlib.sha256(
                    json.dumps([use_id]).encode()
                ).hexdigest(),
            }

    monkeypatch.setattr(purpose_consent, "PurposeConsentLedger", FakeLedger)
    report = verify_postgres_backup._purge_restored_purpose_use_receipts(
        "postgresql://admin@db.example/source",
        "restored",
        tenant_ids=["tenant-a"],
        apply=True,
    )
    assert report["status"] == "purged"
    assert report["expired_candidates"] == 1
    assert report["quarantined_purpose_use_ids"] == {"tenant-a": {use_id}}


def test_restore_quarantine_checks_withdrawn_source_families_in_grouped_splits(monkeypatch):
    class Result:
        def __init__(self, rows):
            self.rows = rows

        def fetchall(self):
            return self.rows

    class Connection:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def execute(self, statement, *_args):
            statement = str(statement)
            if "FROM source_family_withdrawals" in statement:
                return Result([("tenant-a", "family-withdrawn")])
            if "FROM source_family_registrations" in statement:
                return Result([])
            if "FROM trajectory_splits" in statement:
                return Result([
                    (
                        "tenant-a", "split-affected", "a" * 64,
                        {
                            "schema_version": "grouped-split.v1",
                            "tenant_id": "tenant-a",
                            "split_id": "split-affected",
                            "train_trajectory_ids": ["train-a"],
                            "holdout_trajectory_ids": ["holdout-a"],
                            "manifest_sha256": "a" * 64,
                            "train_source_families": ["family-train"],
                            "holdout_source_families": ["family-withdrawn"],
                        },
                        None,
                    ),
                    (
                        "tenant-a", "split-clean", "b" * 64,
                        {
                            "schema_version": "grouped-split.v1",
                            "tenant_id": "tenant-a",
                            "split_id": "split-clean",
                            "train_trajectory_ids": ["train-b"],
                            "holdout_trajectory_ids": ["holdout-b"],
                            "manifest_sha256": "b" * 64,
                            "train_source_families": ["family-train"],
                            "holdout_source_families": ["family-clean"],
                        },
                        None,
                    ),
                    (
                        "tenant-a", "split-purged", "c" * 64,
                        {},
                        "2026-12-05T00:00:00+00:00",
                    ),
                ])
            return Result([])

    monkeypatch.setattr(
        verify_postgres_backup, "_connect_pg", lambda *_args: Connection()
    )
    monkeypatch.setattr(
        verify_postgres_backup, "_purge_restored_closed_loop_outcome_evidence",
        lambda *_args, **_kwargs: [],
    )
    report = verify_postgres_backup._verify_restored_source_family_split_quarantine(
        "postgresql://admin@db.example/source",
        "restored",
        tenant_ids=["tenant-a"],
    )
    assert report["split_count_checked"] == 2
    assert report["withdrawn_family_count"] == 1
    assert report["withdrawn_family_split_count"] == 1
    assert report["withdrawn_family_split_ids_sha256"] == hashlib.sha256(
        json.dumps([("tenant-a", "split-affected")], separators=(",", ":")).encode()
    ).hexdigest()


def test_restore_family_quarantine_scrubs_manifest_split_and_receipt_payloads(monkeypatch):
    class Result:
        def __init__(self, rows=(), rowcount=0):
            self.rows = rows
            self.rowcount = rowcount

        def fetchall(self):
            return self.rows

        def fetchone(self):
            return self.rows[0] if self.rows else None

    statements = []
    citedesk_purge_parameters = []
    citedesk_purged = False
    forgeproof_purged = False
    vaultops_receipt_deleted = False
    vaultops_study_deleted = False
    vaultops_receipt_family = "family-withdrawn"
    retention_deadline = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    study_snapshot = "9" * 64
    source_bindings = [
        {"source_ref": "study-support", "source_sha256": "a" * 64},
        {"source_ref": "study-billing", "source_sha256": "b" * 64},
    ]
    grant_bindings = [
        {
            "purpose": purpose,
            "source_ref": source["source_ref"],
            "source_sha256": source["source_sha256"],
            "grant_ids": [("e" if purpose == "evaluation" else "a") * 31 + str(index)],
        }
        for index, source in enumerate(source_bindings)
        for purpose in ("evaluation", "retention")
    ]
    vaultops_receipt_payload = {
        "tenant_id": "tenant-a",
        "study_id": "study-1",
        "case_id": "case-1",
        "source_family_id": "family-withdrawn",
        "receipt_version": "vaultops-adjudication.v1",
        "study_revision": 4,
        "snapshot_sha256": study_snapshot,
        "retention_until": retention_deadline,
        "evidence_hash": "c" * 64,
        "grant_bindings": grant_bindings,
    }

    def vaultops_receipt_record():
        payload = {
            **vaultops_receipt_payload,
            "source_family_id": vaultops_receipt_family,
        }
        receipt_digest = hashlib.sha256(
            json.dumps(
                payload,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
            ).encode("utf-8")
        ).hexdigest()
        return payload, receipt_digest
    split = {
        "schema_version": "grouped-split.v1",
        "tenant_id": "tenant-a",
        "split_id": "split-a",
        "train_trajectory_ids": ["train-a"],
        "holdout_trajectory_ids": ["trajectory-a"],
        "manifest_sha256": "b" * 64,
        "train_source_families": ["family-clean"],
        "holdout_source_families": ["family-withdrawn"],
    }

    class Connection:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def commit(self):
            return None

        def execute(self, statement, *_args):
            nonlocal citedesk_purged
            nonlocal forgeproof_purged
            nonlocal vaultops_receipt_deleted, vaultops_study_deleted
            nonlocal vaultops_receipt_family
            statement = str(statement)
            statements.append(statement)
            if statement.startswith("UPDATE citedesk_evidence") and _args:
                citedesk_purge_parameters.append(_args[0])
            if statement.startswith("SELECT") and "FROM forgeproof_bundles" in statement and "payload_json" in statement:
                if forgeproof_purged:
                    return Result([])
                return Result([(
                    "tenant-a", "bundle-a", "e" * 64,
                    json.dumps({
                        "proof_schema_version": "forgeproof-proof.v2",
                        "source_family_id": "family-withdrawn",
                        "source_ref": "synthetic-source",
                        "source_sha256": "f" * 64,
                        "purpose_grant_bindings": [],
                    }),
                )])
            if "FROM source_family_members WHERE product = 'forgeproof'" in statement:
                return Result([(
                    "tenant-a", "family-withdrawn", "synthetic-source", "f" * 64
                )])
            if "FROM forgeproof_bundle_tombstones" in statement:
                return Result([("bundle-a", "e" * 64, "family-withdrawn", "source_family_withdrawn")])
            if "WHERE id LIKE 'blind-study-'" in statement:
                if vaultops_study_deleted:
                    return Result([])
                return Result([
                    ("tenant-a", "blind-study-study-1", 4,
                     {
                         "study_id": "study-1",
                         "protocol": {"cohort_ref": "family-withdrawn"},
                         "source_bindings": source_bindings,
                         "retention_until": retention_deadline,
                         "sealed_revision": 4,
                         "snapshot_sha256": study_snapshot,
                         "cases": {"case-1": {"evidence_hash": "c" * 64}},
                     })
                ])
            if "FROM purpose_consent_grants" in statement:
                grant_rows = []
                for binding in grant_bindings:
                    grant_id = binding["grant_ids"][0]
                    grant = _grant_record_row(
                        "tenant-a", grant_id, binding["purpose"],
                        binding["source_ref"], binding["source_sha256"],
                        retention_deadline,
                    )
                    grant_rows.append(grant[:9])
                for grant_id, purpose in (("1" * 32, "evaluation"), ("2" * 32, "retention")):
                    grant = _grant_record_row(
                        "tenant-a", grant_id, purpose, "synthetic-source", "a" * 64,
                        retention_deadline,
                    )
                    grant_rows.append(grant[:9])
                return Result(grant_rows)
            if statement.startswith("INSERT INTO vaultops_adjudication_tombstones"):
                return Result(rowcount=1)
            if statement.startswith("DELETE FROM vaultops_adjudication_receipts"):
                vaultops_receipt_deleted = True
                return Result(rowcount=1)
            if statement.startswith("SELECT receipt_sha256, source_family_id, receipt_version"):
                payload, receipt_digest = vaultops_receipt_record()
                return Result([(
                    receipt_digest, payload["source_family_id"],
                    payload["receipt_version"], "source_family_withdrawn",
                )])
            if "FROM vaultops_adjudication_receipts" in statement:
                if vaultops_receipt_deleted:
                    return Result([])
                payload, receipt_digest = vaultops_receipt_record()
                return Result([
                    ("tenant-a", "study-1", "case-1", receipt_digest, payload)
                ])
            if statement.startswith("DELETE FROM run_journal"):
                vaultops_study_deleted = True
                return Result(rowcount=1)
            if statement.startswith("SELECT id FROM run_journal"):
                return Result([])
            if statement.startswith("DELETE FROM forgeproof_bundles"):
                forgeproof_purged = True
                return Result(rowcount=1)
            if statement.startswith("SELECT tenant_id, source_family_id FROM source_family_withdrawals"):
                return Result([("tenant-a", "family-withdrawn")])
            if "FROM source_family_registrations" in statement:
                return Result([("tenant-a", "family-withdrawn")])
            if "FROM trajectory_manifests" in statement:
                return Result([("tenant-a", "trajectory-a", "a" * 64, {"source_family_id": "family-withdrawn"}, None)])
            if "FROM trajectory_splits" in statement:
                return Result([("tenant-a", "split-a", "b" * 64, split, None)])
            if statement.startswith("UPDATE trajectory_manifests"):
                return Result(rowcount=1)
            if statement.startswith("UPDATE trajectory_splits"):
                return Result(rowcount=1)
            if statement.startswith("DELETE FROM trajectory_integrity_receipts"):
                return Result(rowcount=1)
            if statement.startswith("UPDATE citedesk_evidence"):
                citedesk_purged = True
                return Result(rowcount=1)
            if "FROM citedesk_evidence" in statement:
                if "ANY(%s)" in statement and citedesk_purged:
                    return Result([])
                return Result([
                    ("tenant-a", "evidence-a", "synthetic-source", "d" * 64,
                     "family-withdrawn", "e" * 64, "encrypted-payload", None,
                     "a" * 64, "citedesk-evidence.v2", "1" * 32, "2" * 32,
                     "2099-12-31T00:00:00+00:00"),
                    ("tenant-a", "evidence-legacy", "synthetic-source", "e" * 64,
                     "family-clean", "f" * 64, "encrypted-legacy", None, None,
                     "citedesk-evidence.v1", None, None, None),
                ])
            if "FROM trajectory_integrity_receipts" in statement:
                return Result([("tenant-a", "trajectory-a", "r" * 32, "c" * 64, {"source_family_id": "family-withdrawn"})])
            if "FROM trajectory_integrity_receipt_tombstones" in statement:
                return Result([("r" * 32,)])
            return Result()

    monkeypatch.setattr(verify_postgres_backup, "_connect_pg", lambda *_args: Connection())
    dry_run = verify_postgres_backup._verify_restored_source_family_split_quarantine(
        "postgresql://admin@db.example/source", "restored", apply=False
    )
    assert dry_run["trajectory_manifest_candidates"] == 1
    assert dry_run["grouped_splits_purged"] == 0
    assert dry_run["integrity_receipt_candidates"] == 1
    assert dry_run["citedesk_evidence_candidates"] == 2
    assert dry_run["citedesk_evidence_legacy_unbound_candidates"] == 1
    assert dry_run["citedesk_evidence_legacy_unbound_candidate_ids_sha256"] == hashlib.sha256(
        json.dumps([("tenant-a", "evidence-legacy")], separators=(",", ":")).encode()
    ).hexdigest()
    assert dry_run["citedesk_evidence_purged"] == 0
    assert dry_run["forgeproof_bundle_candidates"] == 1
    assert dry_run["forgeproof_bundles_purged"] == 0
    assert dry_run["vaultops_study_candidates"] == 1
    assert dry_run["vaultops_receipt_candidates"] == 1
    assert not any(statement.startswith(("UPDATE", "DELETE")) for statement in statements)

    vaultops_receipt_family = "family-other"
    statements.clear()
    mismatch = verify_postgres_backup._verify_restored_source_family_split_quarantine(
        "postgresql://admin@db.example/source", "restored", apply=False
    )
    assert mismatch["lineage_review_candidate_count"] >= 1
    with pytest.raises(RuntimeError, match="unresolved source-family lineage"):
        verify_postgres_backup._verify_restored_source_family_split_quarantine(
            "postgresql://admin@db.example/source", "restored", apply=True
        )
    assert not any(statement.startswith(("UPDATE", "DELETE", "INSERT")) for statement in statements)

    statements.clear()
    citedesk_purged = False
    forgeproof_purged = False
    vaultops_receipt_deleted = False
    vaultops_study_deleted = False
    vaultops_receipt_family = "family-withdrawn"
    applied = verify_postgres_backup._verify_restored_source_family_split_quarantine(
        "postgresql://admin@db.example/source", "restored", apply=True
    )
    assert applied["trajectory_manifests_purged"] == 1
    assert applied["grouped_splits_purged"] == 1
    assert applied["integrity_receipts_purged"] == 1
    assert applied["citedesk_evidence_purged"] == 2
    assert applied["forgeproof_bundles_purged"] == 1
    assert applied["vaultops_studies_purged"] == 1
    assert applied["vaultops_receipts_purged"] == 1
    assert applied["citedesk_evidence_candidate_ids_sha256"] == hashlib.sha256(
        json.dumps(
            [("tenant-a", "evidence-a"), ("tenant-a", "evidence-legacy")],
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    assert applied["quarantined_trajectory_ids"] == {"tenant-a": {"trajectory-a"}}
    assert applied["quarantined_split_ids"] == {"tenant-a": {"split-a"}}
    assert applied["quarantined_integrity_receipt_ids"] == {"tenant-a": {"r" * 32}}
    assert applied["quarantined_citedesk_ids"] == {
        "tenant-a": {"evidence-a", "evidence-legacy"}
    }
    assert [params[1] for params in citedesk_purge_parameters] == [
        "source_family_withdrawn", "legacy_snapshot_unbound"
    ]
    assert applied["quarantined_forgeproof_ids"] == {"tenant-a": {"bundle-a"}}
    assert applied["quarantined_vaultops_study_keys"] == {
        "tenant-a": {"blind-study-study-1"}
    }
    assert applied["quarantined_vaultops_receipt_keys"] == {
        "tenant-a": {("study-1", "case-1")}
    }


def test_restore_quarantine_blocks_malformed_citedesk_operation_binding(monkeypatch):
    class Result:
        def __init__(self, rows=(), rowcount=0):
            self.rows = rows
            self.rowcount = rowcount

        def fetchall(self):
            return self.rows

    statements = []

    class Connection:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def execute(self, statement, *_args):
            statement = str(statement)
            statements.append(statement)
            if "FROM citedesk_evidence" in statement:
                return Result([(
                    "tenant-a", "evidence-malformed", "synthetic-source", "d" * 64,
                    "family-clean", "e" * 64, "encrypted-payload", None,
                    "not-a-sha256", "citedesk-evidence.v2", "1" * 32, "2" * 32,
                    "2026-12-08T00:00:00+00:00",
                )])
            return Result([])

    monkeypatch.setattr(verify_postgres_backup, "_connect_pg", lambda *_args: Connection())
    dry_run = verify_postgres_backup._verify_restored_source_family_split_quarantine(
        "postgresql://admin@db.example/source", "restored", apply=False
    )
    assert dry_run["status"] == "review_required"
    assert dry_run["lineage_review_candidate_count"] == 1
    assert dry_run["citedesk_evidence_candidates"] == 0
    assert dry_run["citedesk_evidence_legacy_unbound_candidates"] == 0
    with pytest.raises(RuntimeError, match="unresolved source-family lineage"):
        verify_postgres_backup._verify_restored_source_family_split_quarantine(
            "postgresql://admin@db.example/source", "restored", apply=True
        )
    assert not any(statement.startswith(("UPDATE", "DELETE", "INSERT")) for statement in statements)
def test_restore_fingerprint_excludes_quarantined_product_rows(monkeypatch):
    rows_by_table = {
        "citedesk_evidence": [
            ("tenant-a", "evidence-a", "ciphertext-a"),
            ("tenant-a", "evidence-other", "ciphertext-other"),
        ],
        "forgeproof_bundles": [("tenant-a", "bundle-a", "proof", "payload")],
        "forgeproof_bundle_tombstones": [
            ("tenant-a", "bundle-a", "proof", "family-withdrawn")
        ],
        "source_family_withdrawals": [("tenant-a", "family-withdrawn")],
        "run_journal": [
            ("tenant-a", "blind-study-study-1", 4, {"protocol": {"cohort_ref": "family-withdrawn"}}),
            ("tenant-a", "blind-study-clean", 1, {"protocol": {"cohort_ref": "family-clean"}}),
        ],
        "vaultops_adjudication_receipts": [
            ("tenant-a", "study-1", "case-1", "receipt-digest"),
            ("tenant-a", "study-2", "case-2", "other-digest"),
        ],
        "vaultops_adjudication_tombstones": [
            ("tenant-a", "study-1", "case-1", "receipt-digest"),
        ],
    }
    tables = [
        ("citedesk_evidence", "tenant_id", ["tenant_id", "evidence_id"], ["tenant_id", "evidence_id", "payload_ciphertext"]),
        ("forgeproof_bundles", "tenant_id", ["tenant_id", "bundle_id"], ["tenant_id", "bundle_id", "proof_sha256", "payload_json"]),
        ("forgeproof_bundle_tombstones", "tenant_id", ["tenant_id", "bundle_id"], ["tenant_id", "bundle_id", "proof_sha256", "source_family_id"]),
        ("source_family_withdrawals", "tenant_id", ["tenant_id", "source_family_id"], ["tenant_id", "source_family_id"]),
        ("run_journal", "tenant", ["tenant", "id"], ["tenant", "id", "revision", "document"]),
        ("vaultops_adjudication_receipts", "tenant_id", ["tenant_id", "study_id", "case_id"], ["tenant_id", "study_id", "case_id", "receipt_sha256"]),
        ("vaultops_adjudication_tombstones", "tenant_id", ["tenant_id", "study_id", "case_id"], ["tenant_id", "study_id", "case_id", "receipt_sha256"]),
    ]

    class Result:
        def __init__(self, row=None):
            self.row = row

        def fetchone(self):
            return self.row

    class Cursor:
        def __init__(self, rows):
            self.rows = rows

        def execute(self, *_args):
            return None

        def __iter__(self):
            return iter(self.rows)

        def close(self):
            return None

    class Connection:
        def __init__(self):
            self.table_index = 0

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def commit(self):
            return None

        def transaction(self):
            from contextlib import nullcontext

            return nullcontext(self)

        def execute(self, statement, *_args):
            if "SELECT current_user" in str(statement):
                return Result(("app_role", "restored", 1))
            if "SELECT count(*) FROM public.run_journal" in str(statement):
                return Result((0,))
            return Result()

        def cursor(self, name=None):
            table_name = tables[self.table_index][0]
            self.table_index += 1
            return Cursor(rows_by_table[table_name])

    monkeypatch.setattr(
        verify_postgres_backup, "_connect_pg", lambda *_args: Connection()
    )
    result = verify_postgres_backup._tenant_fingerprint(
        "postgresql://app_role@db.example/restored",
        ["tenant-a"],
        tables,
        quarantined_citedesk_ids={"tenant-a": {"evidence-a"}},
        quarantined_forgeproof_ids={"tenant-a": {"bundle-a"}},
        quarantined_vaultops_study_keys={"tenant-a": {"blind-study-study-1"}},
        quarantined_vaultops_receipt_keys={"tenant-a": {("study-1", "case-1")}},
    )
    counts = {name: report["rows"] for name, report in result["tenant-a"].items()}
    assert counts == {
        "citedesk_evidence": 1,
        "forgeproof_bundles": 0,
        "forgeproof_bundle_tombstones": 0,
        "source_family_withdrawals": 1,
        "run_journal": 1,
        "vaultops_adjudication_receipts": 1,
        "vaultops_adjudication_tombstones": 0,
    }


def test_restore_quarantine_blocks_malformed_grouped_splits(monkeypatch):
    class Result:
        def __init__(self, rows):
            self.rows = rows

        def fetchall(self):
            return self.rows

    class Connection:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def execute(self, statement, *_args):
            statement = str(statement)
            if "FROM forgeproof_bundles" in statement:
                return Result([])
            if "WHERE id LIKE 'blind-study-'" in statement:
                return Result([])
            if "FROM vaultops_adjudication_receipts" in statement:
                return Result([])
            if "FROM source_family_withdrawals" in statement:
                return Result([])
            if "FROM source_family_registrations" in statement:
                return Result([])
            if "FROM trajectory_manifests" in statement or "FROM trajectory_integrity_receipts" in statement:
                return Result([])
            if "FROM citedesk_evidence" in statement:
                return Result([])
            if "FROM source_family_members" in statement:
                return Result([])
            if "FROM purpose_consent_withdrawals" in statement:
                return Result([])
            if "FROM purpose_consent_grants" in statement:
                return Result([])
            return Result([("tenant-a", "split-bad", "a" * 64, {}, None)])

    monkeypatch.setattr(
        verify_postgres_backup, "_connect_pg", lambda *_args: Connection()
    )
    monkeypatch.setattr(
        verify_postgres_backup, "_purge_restored_closed_loop_outcome_evidence",
        lambda *_args, **_kwargs: [],
    )
    report = verify_postgres_backup._verify_restored_source_family_split_quarantine(
        "postgresql://admin@db.example/source", "restored"
    )
    assert report["status"] == "review_required"
    assert report["lineage_review_candidate_count"] >= 1
    with pytest.raises(RuntimeError, match="unresolved source-family lineage"):
        verify_postgres_backup._verify_restored_source_family_split_quarantine(
            "postgresql://admin@db.example/source", "restored", apply=True
        )


def test_backup_script_restores_and_requires_scratch_database_cleanup(
    monkeypatch, tmp_path
):
    archive = tmp_path / "backup.dump"
    manifest_path = tmp_path / "backup-manifest.json"
    calls = []
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "verify_postgres_backup.py",
            "--source-url", "postgresql://source:secret@db.example/pilot",
            "--admin-url", "postgresql://admin:secret@db.example/pilot",
            "--application-url", "postgresql+asyncpg://app:secret@db.example/pilot",
            "--tenant", "tenant-a", "--tenant", "tenant-b",
            "--output", str(archive),
            "--manifest-out", str(manifest_path),
        ],
    )
    monkeypatch.setattr(verify_postgres_backup.shutil, "which", lambda _: "/bin/pg-tool")
    _mock_recovery_dependencies(monkeypatch)

    def fake_run(args, *, env, stdout=None, check):
        calls.append((args[0], args, check))
        if args[0] == "pg_dump":
            stdout.write(b"PGDMP")
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr(verify_postgres_backup.subprocess, "run", fake_run)

    assert verify_postgres_backup.main() == 0
    assert [tool for tool, _, _ in calls] == [
        "pg_dump", "createdb", "pg_restore", "pg_restore", "dropdb"
    ]
    assert calls[-1][2] is True
    assert calls[-1][1][1] == "--if-exists"
    assert "--no-acl" not in calls[0][1] and "--no-acl" in calls[2][1]
    assert "--snapshot" in calls[0][1] and "snapshot-test" in calls[0][1]
    assert verify_postgres_backup._test_quarantine_events == [
        "close", "close", "split-check", "release"
    ]
    assert archive.stat().st_mode & 0o777 == 0o600
    assert archive.read_bytes() == b"PGDMP"
    assert manifest_path.stat().st_mode & 0o777 == 0o600
    manifest = json.loads(manifest_path.read_text())
    assert manifest["format"] == "agent-os-postgres-recovery-manifest/v7"
    assert manifest["archive"]["sha256"] == hashlib.sha256(b"PGDMP").hexdigest()
    assert manifest["verification"]["sanitized_tenant_fingerprints_matched"] is True
    assert len(manifest["verification"]["tenant_fingerprints"]) == 2
    assert manifest["restore_quarantine"]["source_family_splits_checked"] == 0
    assert manifest["restore_quarantine"]["withdrawn_families_checked"] == 0
    assert manifest["restore_quarantine"]["withdrawn_family_splits_invalidated"] == 0
    assert manifest["external_checkpoint_deletion"] == "not_verified"
    assert "secret" not in json.dumps(manifest)


def test_backup_script_rejects_repository_artifact_paths(monkeypatch, tmp_path):
    repository_root = verify_postgres_backup.Path(__file__).resolve().parents[2]
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "verify_postgres_backup.py",
            "--source-url", "postgresql://source:secret@db.example/pilot",
            "--admin-url", "postgresql://admin:secret@db.example/pilot",
            "--application-url", "postgresql+asyncpg://app:secret@db.example/pilot",
            "--tenant", "tenant-a", "--tenant", "tenant-b",
            "--output", str(repository_root / "unsafe-backup.dump"),
        ],
    )
    with pytest.raises(SystemExit):
        verify_postgres_backup.main()

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "verify_postgres_backup.py",
            "--source-url", "postgresql://source:secret@db.example/pilot",
            "--admin-url", "postgresql://admin:secret@db.example/pilot",
            "--application-url", "postgresql+asyncpg://app:secret@db.example/pilot",
            "--tenant", "tenant-a", "--tenant", "tenant-b",
            "--output", str(tmp_path / "backup.dump"),
            "--manifest-out", str(repository_root / "unsafe-manifest.json"),
        ],
    )
    with pytest.raises(SystemExit):
        verify_postgres_backup.main()


def test_backup_script_surfaces_cleanup_failure(monkeypatch, tmp_path):
    archive = tmp_path / "backup.dump"
    manifest_path = tmp_path / "backup-manifest.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "verify_postgres_backup.py",
            "--source-url", "postgresql://source:secret@db.example/pilot",
            "--admin-url", "postgresql://admin:secret@db.example/pilot",
            "--application-url", "postgresql+asyncpg://app:secret@db.example/pilot",
            "--tenant", "tenant-a", "--tenant", "tenant-b",
            "--output", str(archive),
            "--manifest-out", str(manifest_path),
        ],
    )
    monkeypatch.setattr(verify_postgres_backup.shutil, "which", lambda _: "/bin/pg-tool")
    _mock_recovery_dependencies(monkeypatch)

    def fake_run(args, *, env, stdout=None, check):
        if args[0] == "pg_dump":
            stdout.write(b"PGDMP")
        if args[0] == "dropdb":
            assert "--force" in args
            raise subprocess.CalledProcessError(1, args)
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr(verify_postgres_backup.subprocess, "run", fake_run)
    with pytest.raises(RuntimeError, match="scratch database restore_verify_"):
        verify_postgres_backup.main()
    assert archive.exists()
    assert not manifest_path.exists()


def test_backup_script_cleans_scratch_after_restore_failure(monkeypatch, tmp_path):
    archive = tmp_path / "backup.dump"
    calls = []
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "verify_postgres_backup.py",
            "--source-url", "postgresql://source:secret@db.example/pilot",
            "--admin-url", "postgresql://admin:secret@db.example/pilot",
            "--application-url", "postgresql+asyncpg://app:secret@db.example/pilot",
            "--tenant", "tenant-a", "--tenant", "tenant-b",
            "--output", str(archive),
        ],
    )
    monkeypatch.setattr(verify_postgres_backup.shutil, "which", lambda _: "/bin/pg-tool")
    _mock_recovery_dependencies(monkeypatch)

    def fake_run(args, *, env, stdout=None, check):
        calls.append(args[0])
        if args[0] == "pg_dump":
            stdout.write(b"PGDMP")
        elif args[0] == "pg_restore" and "--exit-on-error" in args:
            raise subprocess.CalledProcessError(1, args)
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr(verify_postgres_backup.subprocess, "run", fake_run)
    with pytest.raises(subprocess.CalledProcessError):
        verify_postgres_backup.main()
    assert calls == ["pg_dump", "createdb", "pg_restore", "dropdb"]


def test_backup_script_rejects_state_mismatch_and_drops_scratch(monkeypatch, tmp_path):
    archive = tmp_path / "backup.dump"
    calls = []
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "verify_postgres_backup.py",
            "--source-url", "postgresql://source:secret@db.example/pilot",
            "--admin-url", "postgresql://admin:secret@db.example/pilot",
            "--application-url", "postgresql+asyncpg://app:secret@db.example/pilot",
            "--tenant", "tenant-a", "--tenant", "tenant-b",
            "--output", str(archive),
        ],
    )
    monkeypatch.setattr(verify_postgres_backup.shutil, "which", lambda _: "/bin/pg-tool")
    _mock_recovery_dependencies(monkeypatch, fingerprint_mismatch=True)

    def fake_run(args, *, env, stdout=None, check):
        calls.append(args[0])
        if args[0] == "pg_dump":
            stdout.write(b"PGDMP")
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr(verify_postgres_backup.subprocess, "run", fake_run)
    with pytest.raises(RuntimeError, match="digests differ"):
        verify_postgres_backup.main()
    assert calls[-1] == "dropdb"
    assert archive.exists()
