"""PostgreSQL tenant isolation and migration smoke (enabled by TEST_POSTGRES_ADMIN_URL)."""
import os
import asyncio
import base64
import hashlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
import psycopg
from sqlalchemy.engine import make_url
from scripts import db_migrate

from packages.core.database import (
    Journal,
    PilotDatabase,
    forgeproof_bundles,
    forgeproof_bundle_tombstones,
    closed_loop_cycles,
    fast_loop_patches,
    product_artifact_tombstones,
    set_tenant_context,
    tito_provider_calls,
    tito_requests,
    tito_turns,
    trajectory_integrity_receipts,
    trajectory_integrity_receipt_tombstones,
    source_family_registrations,
)
from apps.api.telemetry import PilotTelemetry, study_telemetry, study_telemetry_legacy
from apps.api.service_telemetry import (
    ServiceTelemetry,
    service_request_telemetry,
    vaultops_operational_health,
)
from apps.api.service_slo_alerts import slo_alert_outbox, slo_alert_state
from apps.api.vaultops_studies import purge_expired_studies
from apps.api.shadow_reviews import events, purge_review_events
from packages.plane3_flywheel.retention import (
    purge_expired_forgeproof_bundles,
    purge_expired_trajectory_artifacts,
)
from apps.api.learning_controls import (
    LearningControls,
    learning_control_events,
    learning_controls,
)
from apps.api.purpose_consent import (
    PurposeConsentLedger,
    purpose_intent_sha256,
    purpose_consent_grants,
    purpose_consent_withdrawals,
)
from apps.api.vaultops_controls import (
    VaultOpsWriteControls,
    write_control_events,
    write_controls,
)
from apps.api.tito_store import TitoTurnStore
from apps.api.tito_provider_store import ProviderCallAmbiguous, TitoProviderCallStore
from packages.plane3_flywheel.trajectory_store import (
    TrajectoryStore,
    trajectory_manifests,
    trajectory_revocations,
)
from packages.plane3_flywheel.split_registry import freeze_grouped_split
from packages.plane3_flywheel.split_store import SplitStore, trajectory_splits
from packages.plane3_flywheel.vaultops_receipts import (
    VaultOpsReceiptStore,
    receipt_digest,
    vaultops_adjudication_tombstones,
)
from packages.plane3_flywheel.training_consent import TrainingInvalidationStore
from packages.plane3_flywheel.source_family_registry import SourceFamilyRegistry
from sqlalchemy import insert, select, update
from packages.plane3_flywheel.closed_loop import ClosedLoopOrchestrator
from packages.plane3_flywheel.fast_loop import FastLoopHarnessOptimizer
from packages.products.forgeproof.pilot_cage import ForgeProofPilotCage
from packages.products.vaultops.intents import IntentLedger, WriteMandate
from datetime import datetime, timedelta, timezone


def test_postgres_migrations_and_transaction_local_tenant_rls(monkeypatch, tmp_path):
    admin_url = os.getenv("TEST_POSTGRES_ADMIN_URL")
    if not admin_url:
        pytest.skip("TEST_POSTGRES_ADMIN_URL is not configured")

    role = "agent_os_test_" + uuid4().hex[:12]
    password = uuid4().hex
    admin_dsn = make_url(admin_url).set(drivername="postgresql").render_as_string(
        hide_password=False
    )
    monkeypatch.setenv("MIGRATION_DATABASE_URL", admin_url)
    monkeypatch.setenv("APP_DATABASE_ROLE", role)
    monkeypatch.setenv("APP_DATABASE_PASSWORD", password)
    db_migrate.main()

    with psycopg.connect(admin_dsn) as admin:
        result = admin.execute(
            "SELECT rolsuper, rolcreatedb, rolcreaterole, rolinherit, rolbypassrls, "
            "has_schema_privilege(rolname, 'public', 'CREATE'), "
            "has_table_privilege(rolname, 'alembic_version', 'INSERT'), "
            "has_table_privilege(rolname, 'alembic_version', 'UPDATE'), "
            "has_table_privilege(rolname, 'alembic_version', 'DELETE'), "
            "EXISTS (SELECT 1 FROM pg_database d WHERE d.datname = current_database() "
            "AND d.datdba = pg_roles.oid) OR EXISTS (SELECT 1 FROM pg_namespace n "
            "WHERE n.nspowner = pg_roles.oid) OR EXISTS (SELECT 1 FROM pg_class c "
            "WHERE c.relowner = pg_roles.oid) OR EXISTS (SELECT 1 FROM pg_proc p "
            "WHERE p.proowner = pg_roles.oid), "
            "EXISTS (SELECT 1 FROM pg_auth_members m "
            "JOIN pg_roles member ON member.oid = m.member "
            "WHERE member.rolname = pg_roles.rolname) "
            "FROM pg_roles WHERE rolname = %s",
            (role,),
        ).fetchone()
        assert result == (
            False, False, False, False, False, False, False, False, False, False, False
        )

    app_url = make_url(admin_url).set(
        drivername="postgresql+asyncpg", username=role, password=password
    ).render_as_string(hide_password=False)
    journal = Journal(app_url)
    pilot = PilotDatabase(app_url)
    tito_run_id = "pg-tito-" + uuid4().hex
    provider_request_id = "tito-pg-provider-" + uuid4().hex[:12]
    try:
        async def verify_journal():
            await journal.open()
            key = "rls-journal-" + uuid4().hex
            await journal.create("tenant-a", key, {"ready": True})
            assert (await journal.load("tenant-a", key)).document == {
                "ready": True
            }
            assert await journal.load("tenant-b", key) is None
            assert await journal.delete("tenant-a", key, revision=1) is False
            assert await journal.delete("tenant-b", key, revision=0) is False
            assert await journal.delete("tenant-a", key, revision=0) is True
            assert await journal.load("tenant-a", key) is None

            # Keep a separate tenant's journal row as an offboarding isolation
            # sentinel. The assertion after tenant-a is removed must prove that
            # unrelated tenant data remains present.
            await journal.create(
                "tenant-b", "offboarding-isolation-" + uuid4().hex,
                {"preserved": True},
            )

            receipt_store = VaultOpsReceiptStore(
                journal.engine, require_source_family_registration=False
            )
            study_id = uuid4().hex
            case_id = uuid4().hex
            source_family_id = "synthetic-cohort"
            source_bindings = [
                {"source_ref": "postgres-receipt-source-a", "source_sha256": "a" * 64},
                {"source_ref": "postgres-receipt-source-b", "source_sha256": "b" * 64},
            ]
            retention_until = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
            study_snapshot = "c" * 64
            evidence_hash = "d" * 64
            sealed_at = datetime.now(timezone.utc).isoformat()
            judgment_at = datetime.now(timezone.utc).isoformat()
            judgment_reason = "Synthetic PostgreSQL fixture judgment"
            judgment = {
                "actor": "independent-reviewer",
                "routing": "matched",
                "revision": 1,
                "at": judgment_at,
                "reason": judgment_reason,
            }
            study_document = {
                "status": "sealed",
                "sealed_revision": 0,
                "snapshot_sha256": study_snapshot,
                "retention_until": retention_until,
                "protocol": {"cohort_ref": source_family_id},
                "source_bindings": source_bindings,
                "enrolled_by": "study-coordinator",
                "sealed_by": "study-owner",
                "sealed_at": sealed_at,
                "source_coverage_history": [],
                "cases": {
                    case_id: {"evidence_hash": evidence_hash, "history": [judgment]}
                },
            }
            await journal.create(
                "tenant-a",
                "blind-study-" + study_id,
                study_document,
            )
            receipt_grant_ledger = PurposeConsentLedger(app_url)
            grant_bindings = []
            for source in source_bindings:
                for purpose in ("evaluation", "retention"):
                    grant_id = uuid4().hex
                    receipt_grant_ledger.create("tenant-a", "study-coordinator", {
                        "grant_id": grant_id,
                        "purpose": purpose,
                        "source_ref": source["source_ref"],
                        "source_sha256": source["source_sha256"],
                        "agreement_ref": "synthetic-study-authority",
                        "expires_at": datetime.now(timezone.utc) + timedelta(days=3),
                    })
                    grant_bindings.append({
                        "purpose": purpose,
                        "source_ref": source["source_ref"],
                        "source_sha256": source["source_sha256"],
                        "grant_ids": [grant_id],
                    })
            adjudication = {
                "actor": judgment["actor"],
                "routing": judgment["routing"],
                "revision": judgment["revision"],
                "at": judgment["at"],
                "reason_sha256": receipt_digest({"reason": judgment_reason}),
            }
            receipt_payload = {
                "tenant_id": "tenant-a",
                "study_id": study_id,
                "case_id": case_id,
                "receipt_version": "vaultops-adjudication.v1",
                "source_family_id": source_family_id,
                "study_revision": 0,
                "snapshot_sha256": study_snapshot,
                "evidence_hash": evidence_hash,
                "case_evidence_sha256": evidence_hash,
                "retention_until": retention_until,
                "grant_bindings": grant_bindings,
                "reviewer": judgment["actor"],
                "judgment": judgment["routing"],
                "adjudication_sha256": receipt_digest(adjudication),
                "enrolled_by": study_document["enrolled_by"],
                "sealed_by": study_document["sealed_by"],
                "sealed_at": sealed_at,
            }
            reference = await receipt_store.issue(
                "tenant-a", study_id, case_id, receipt_payload
            )
            assert len(reference["digest"]) == 64
            assert await receipt_store.get("tenant-a", study_id, case_id) is not None
            assert await receipt_store.get("tenant-b", study_id, case_id) is None
            assert await receipt_store.purge_study_and_delete(
                "tenant-a", study_id, 0, reason="consent_invalid"
            ) is True
            assert await receipt_store.get("tenant-a", study_id, case_id) is None
            assert await journal.load("tenant-a", "blind-study-" + study_id) is None
            async with journal.engine.connect() as connection:
                await set_tenant_context(connection, "tenant-a")
                expired_receipt = (
                    await connection.execute(
                        select(vaultops_adjudication_tombstones).where(
                            vaultops_adjudication_tombstones.c.tenant_id == "tenant-a",
                            vaultops_adjudication_tombstones.c.study_id == study_id,
                            vaultops_adjudication_tombstones.c.case_id == case_id,
                        )
                    )
                ).mappings().one()
                await set_tenant_context(connection, "tenant-b")
                hidden_tombstone = (
                    await connection.execute(
                        select(vaultops_adjudication_tombstones.c.case_id).where(
                            vaultops_adjudication_tombstones.c.tenant_id == "tenant-a",
                            vaultops_adjudication_tombstones.c.study_id == study_id,
                        )
                    )
                ).scalar_one_or_none()
            assert expired_receipt["source_family_id"] == source_family_id
            assert expired_receipt["receipt_version"] == "vaultops-adjudication.v1"
            assert expired_receipt["purge_reason"] == "consent_invalid"
            assert hidden_tombstone is None
            receipt_grant_ledger.database.engine.dispose()

            invalidations = TrainingInvalidationStore(app_url)
            job_id = uuid4().hex
            training_source = {
                "run_id": "training-source-" + uuid4().hex,
                "training_grant_id": uuid4().hex,
                "source_sha256": "a" * 64,
            }
            invalidations.record(
                "tenant-a",
                {"job_id": job_id, "checkpoint": {"checkpoint_id": "sha256:test"}},
                training_source,
                "grant_withdrawn",
            )
            assert len(invalidations.list_for_job("tenant-a", job_id)) == 1
            assert invalidations.list_for_job("tenant-b", job_id) == []
            with pytest.raises(Exception, match="row-level security"):
                with invalidations.database.connect("tenant-b") as connection:
                    connection.execute(
                        "INSERT INTO training_invalidations "
                        "(tenant_id, job_id, source_run_id, checkpoint_id, "
                        "training_grant_id, source_sha256, invalidated_at, reason) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        (
                            "tenant-a",
                            uuid4().hex,
                            "forged-source-" + uuid4().hex,
                            "checkpoint-forged",
                            uuid4().hex,
                            "b" * 64,
                            "now",
                            "grant_withdrawn",
                        ),
                    )
            with pytest.raises(Exception):
                with invalidations.database.connect("tenant-a") as connection:
                    connection.execute(
                        "UPDATE training_invalidations SET reason = ? "
                        "WHERE tenant_id = ? AND job_id = ?",
                        ("rewritten", "tenant-a", job_id),
                    )

            from packages.plane3_flywheel.training_consent import ProviderDeletionEvidenceStore

            provider_evidence = ProviderDeletionEvidenceStore(app_url)
            submission_id, review_id = uuid4().hex, uuid4().hex
            provider_worklist = invalidations.provider_checkpoint_deletion_worklist("tenant-a")
            with pytest.raises(ValueError, match="current tenant invalidation worklist"):
                provider_evidence.report(
                    "tenant-a", event_id=uuid4().hex, actor_id="owner-a",
                    checkpoint_id_sha256=hashlib.sha256(b"sha256:test").hexdigest(),
                    worklist_sha256="e" * 64, provider_code="provider_alpha",
                    outcome="deleted_reported", evidence_sha256="f" * 64,
                )
            provider_evidence.report(
                "tenant-a", event_id=submission_id, actor_id="owner-a",
                checkpoint_id_sha256=hashlib.sha256(b"sha256:test").hexdigest(),
                worklist_sha256=provider_worklist["worklist_sha256"],
                provider_code="provider_alpha", outcome="deleted_reported",
                evidence_sha256="f" * 64,
            )
            assert provider_evidence.review(
                "tenant-a", event_id=review_id, submission_id=submission_id,
                actor_id="reviewer-a", accepted=True, reason_code="digest_checked",
            )["external_deletion_status"] == "not_verified"
            with pytest.raises(ValueError, match="submission in this tenant"):
                provider_evidence.review(
                    "tenant-b", event_id=uuid4().hex, submission_id=submission_id,
                    actor_id="reviewer-b", accepted=True, reason_code="cross_tenant_probe",
                )
            with pytest.raises(Exception, match="row-level security"):
                with provider_evidence.database.connect("tenant-b") as connection:
                    connection.execute(
                        "INSERT INTO provider_deletion_evidence "
                        "(tenant_id,event_id,event_type,actor_id,reason_code,recorded_at) "
                        "VALUES (?,?,?,?,?,?)",
                        ("tenant-a", uuid4().hex, "reported", "forged", "probe", "now"),
                    )
            with pytest.raises(Exception):
                with provider_evidence.database.connect("tenant-a") as connection:
                    connection.execute(
                        "UPDATE provider_deletion_evidence SET reason_code = ? "
                        "WHERE tenant_id = ? AND event_id = ?",
                        ("rewritten", "tenant-a", submission_id),
                    )

            expired_key = "blind-study-purge-" + uuid4().hex
            expired_doc = {"retention_until": "2000-01-01T00:00:00+00:00"}
            await journal.create("tenant-a", expired_key, expired_doc)
            await journal.create("tenant-b", expired_key, expired_doc)
            preview = await purge_expired_studies(
                journal, "tenant-a", apply=False
            )
            assert preview["expired_candidates"] == 1
            assert preview["deleted"] == 0
            purged = await purge_expired_studies(
                journal, "tenant-a", apply=True
            )
            assert purged["deleted"] == 1
            assert await journal.load("tenant-a", expired_key) is None
            assert await journal.load("tenant-b", expired_key) is not None
            tenant_b_purged = await purge_expired_studies(
                journal, "tenant-b", apply=True
            )
            assert tenant_b_purged["deleted"] == 1
            assert await journal.load("tenant-b", expired_key) is None

            now = datetime.now(timezone.utc)
            async with journal.engine.begin() as conn:
                for tenant_id, case_id, recorded_at in (
                    ("tenant-a", "pg-expired-review-" + uuid4().hex, now - timedelta(days=90)),
                    ("tenant-b", "pg-other-review-" + uuid4().hex, now - timedelta(days=90)),
                ):
                    await set_tenant_context(conn, tenant_id)
                    await conn.execute(
                        insert(events).values(
                            tenant=tenant_id,
                            case_id=case_id,
                            revision=1,
                            event={"recorded_at": recorded_at.isoformat()},
                        )
                    )
            cutoff = now - timedelta(days=30)
            review_preview = await purge_review_events(
                journal.engine, "tenant-a", before=cutoff, apply=False
            )
            assert review_preview["candidate_count"] == 1
            assert review_preview["deleted"] == 0
            review_purged = await purge_review_events(
                journal.engine, "tenant-a", before=cutoff, apply=True
            )
            assert review_purged["deleted"] == 1
            async with journal.engine.connect() as conn:
                await set_tenant_context(conn, "tenant-a")
                tenant_a_reviews = await conn.execute(
                    select(events.c.case_id).where(events.c.tenant == "tenant-a")
                )
                assert not any(
                    case_id.startswith("pg-expired-review-")
                    for case_id in tenant_a_reviews.scalars().all()
                )
                await set_tenant_context(conn, "tenant-b")
                tenant_b_reviews = await conn.execute(
                    select(events.c.case_id).where(events.c.tenant == "tenant-b")
                )
                assert any(
                    case_id.startswith("pg-other-review-")
                    for case_id in tenant_b_reviews.scalars().all()
                )

            turns = TitoTurnStore()
            turn = {
                "run_id": tito_run_id,
                "turn_index": 0,
                "prompt_token_ids": [1, 2],
                "output_token_ids": [3],
                "sampling_logprobs": [-0.2],
            }
            await turns.record(journal.engine, "tenant-a", turn)
            assert await turns.list_turns(journal.engine, "tenant-a", turn["run_id"]) == [turn]
            assert await turns.list_turns(journal.engine, "tenant-b", turn["run_id"]) == []
            request = await turns.begin_completion(
                journal.engine, "tenant-a", turn["run_id"], 1, "f" * 64, "tito-pg-request"
            )
            assert request.status == "pending"
            provider_calls = TitoProviderCallStore()
            upstream_count = 0

            async def upstream_response():
                nonlocal upstream_count
                upstream_count += 1
                return {"request_id": provider_request_id, "output_token_ids": [17]}

            cached = await provider_calls.run_once(
                journal.engine, "tenant-a", provider_request_id, "a" * 64, upstream_response
            )
            replayed = await provider_calls.run_once(
                journal.engine, "tenant-a", provider_request_id, "a" * 64, upstream_response
            )
            assert cached == replayed and upstream_count == 1

            async def other_tenant_response():
                return {"request_id": provider_request_id, "output_token_ids": [18]}

            other_tenant = await provider_calls.run_once(
                journal.engine, "tenant-b", provider_request_id, "b" * 64, other_tenant_response
            )
            assert other_tenant["output_token_ids"] == [18]

            async def third_tenant_response():
                return {"request_id": provider_request_id, "output_token_ids": [19]}

            third_tenant = await provider_calls.run_once(
                journal.engine, "tenant-c", provider_request_id, "a" * 64, third_tenant_response
            )
            assert third_tenant["output_token_ids"] == [19]
            with pytest.raises(Exception, match="row-level security"):
                async with journal.engine.begin() as connection:
                    await set_tenant_context(connection, "tenant-b")
                    await connection.execute(
                        insert(tito_provider_calls).values(
                            tenant_id="tenant-a",
                            request_id="tito-forged-" + uuid4().hex[:12],
                            input_hash="c" * 64,
                            status="succeeded",
                            response_payload={"private": True},
                            created_at="now",
                            updated_at="now",
                        )
                    )
            telemetry = PilotTelemetry(journal.engine)
            telemetry_grant_ledger = PurposeConsentLedger(app_url)
            for study_id in ("study-a", "study-b"):
                source_bindings = [
                    {
                        "source_ref": f"{study_id}-source-{index}",
                        "source_sha256": str(index) * 64,
                    }
                    for index in (1, 2)
                ]
                await journal.create("tenant-a", "blind-study-" + study_id, {
                    "study_id": study_id,
                    "status": "sealed",
                    "protocol": {"cohort_ref": "pg-telemetry-family"},
                    "source_bindings": source_bindings,
                    "retention_until": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(),
                })
                for source in source_bindings:
                    for purpose in ("evaluation", "retention"):
                        telemetry_grant_ledger.create("tenant-a", "operator-a", {
                            "grant_id": uuid4().hex,
                            "purpose": purpose,
                            "source_ref": source["source_ref"],
                            "source_sha256": source["source_sha256"],
                            "agreement_ref": "synthetic-telemetry-study-fixture",
                            "expires_at": datetime.now(timezone.utc) + timedelta(days=30),
                        })
            telemetry_grant_ledger.database.engine.dispose()
            enrollment_count = (await telemetry.snapshot("tenant-a", "study-a"))["enrollments"]
            await telemetry.increment("enrollment", "tenant-a", "study-a")
            assert (
                await telemetry.snapshot("tenant-a", "study-a")
            )["enrollments"] == enrollment_count + 1
            assert (await telemetry.snapshot("tenant-a", "study-b"))["enrollments"] == 0
            assert (await telemetry.snapshot("tenant-b", "study-a"))["enrollments"] == 0
            service_metrics = ServiceTelemetry(journal.engine)
            metrics_before = await service_metrics.snapshot("tenant-a")
            await service_metrics.record("tenant-a", "/v1/runs", 200, 23)
            await service_metrics.record("tenant-a", "/v1/runs", 503, 47)
            metrics_after = await service_metrics.snapshot("tenant-a")
            assert metrics_after["request_count"] == metrics_before["request_count"] + 2
            assert metrics_after["server_error_count"] == metrics_before["server_error_count"] + 1
            assert (await service_metrics.snapshot("tenant-b"))["request_count"] == 0
            now = datetime.now(timezone.utc)
            import_snapshot = type("Snapshot", (), {
                "tickets": type("Source", (), {"exported_at": now})(),
                "billing": type("Source", (), {"exported_at": now})(),
            })()
            import_case = {
                "queue_state": "review",
                "tickets": [type("Record", (), {"updated_at": now})()],
                "refunds": [],
            }
            await service_metrics.record_import_queue_snapshot(
                "tenant-a", import_snapshot, [import_case]
            )
            assert (await service_metrics.snapshot("tenant-a"))["review_queue_depth"] == 1
            assert (await service_metrics.snapshot("tenant-b"))["review_queue_depth"] is None
            current_minute = int(datetime.now(timezone.utc).timestamp() // 60)
            async with journal.engine.begin() as connection:
                await set_tenant_context(connection, "tenant-a")
                await connection.execute(
                    insert(service_request_telemetry).values(
                        tenant_id="tenant-a",
                        route="/expired",
                        minute_bucket=current_minute - 31 * 1440,
                        request_count=1,
                        error_count=0,
                        duration_ms_total=1,
                        duration_ms_max=1,
                    )
                )
            assert await service_metrics.purge_expired(
                "tenant-a", now_minute=current_minute
            ) >= 1
            write_controls_store = VaultOpsWriteControls(app_url)
            prior_control_events = len(write_controls_store.get("tenant-a")["events"])
            control_state = write_controls_store.set(
                "tenant-a",
                disabled=True,
                actor="operator-a",
                reason="postgres RLS regression fixture",
            )
            assert control_state["disabled"] is True
            assert len(control_state["events"]) == prior_control_events + 1
            assert write_controls_store.get("tenant-b")["events"] == []
            learning_store = LearningControls(app_url)
            state = learning_store.set(
                "tenant-a", True, "operator-a", "postgres learning stop fixture"
            )
            assert state["disabled"] is True
            assert learning_store.get("tenant-b")["events"] == []
            consent_store = PurposeConsentLedger(app_url)
            consent_grant = {
                "grant_id": uuid4().hex,
                "purpose": "evaluation",
                "source_ref": "postgres-consent-fixture",
                "source_sha256": "a" * 64,
                "agreement_ref": "agreement-fixture",
                "expires_at": datetime.now(timezone.utc) + timedelta(days=1),
            }
            consent = consent_store.create("tenant-a", "operator-a", consent_grant)
            assert consent["status"] == "active"
            assert consent_store.get("tenant-b", consent_grant["grant_id"]) is None
            assert consent_store.has_active_grant(
                "tenant-a", "evaluation", "postgres-consent-fixture", "a" * 64
            )
            withdrawn = consent_store.withdraw(
                "tenant-a", "operator-a", consent_grant["grant_id"], "withdrawn fixture"
            )
            assert withdrawn["status"] == "withdrawn"
            assert not consent_store.has_active_grant(
                "tenant-a", "evaluation", "postgres-consent-fixture", "a" * 64
            )
            assert consent_store.create(
                "tenant-a", "operator-a", consent_grant
            )["status"] == "withdrawn"
            family_registry = SourceFamilyRegistry(journal.engine)
            family_members = [
                {
                    "product": product,
                    "record_id": f"postgres-{product}",
                    "record_digest": str(index) * 64,
                    "record_version": "synthetic-v1",
                    "source_ref": f"postgres-source-{product}",
                    "source_sha256": str(index + 4) * 64,
                }
                for index, product in enumerate(
                    ("forgeproof", "vaultops", "citedesk", "scottystudio"), start=1
                )
            ]
            registered_family = await family_registry.register(
                "tenant-c",
                "postgres-family-fixture",
                authority_ref="synthetic-owner-record",
                authority_sha256="d" * 64,
                registered_by="operator-a",
                members=family_members,
            )
            assert registered_family["status"] == "active"
            assert registered_family["member_records_resolved"] is False
            assert await family_registry.get("tenant-b", "postgres-family-fixture") is None
            with pytest.raises(Exception, match="append-only"):
                async with journal.engine.begin() as connection:
                    await set_tenant_context(connection, "tenant-c")
                    await connection.execute(
                        update(source_family_registrations)
                        .where(
                            source_family_registrations.c.tenant_id == "tenant-c",
                            source_family_registrations.c.source_family_id
                            == "postgres-family-fixture",
                        )
                        .values(authority_ref="tampered")
                    )
            withdrawn_family = await family_registry.withdraw(
                "tenant-c",
                "postgres-family-fixture",
                withdrawn_by="operator-a",
                reason="synthetic RLS and immutability fixture",
            )
            assert withdrawn_family["status"] == "withdrawn"
            with pytest.raises(Exception, match="purpose consent records are immutable"):
                with pilot.connect("tenant-a") as connection:
                    connection.execute(
                        "UPDATE purpose_consent_grants SET agreement_ref = ? "
                        "WHERE tenant_id = ? AND grant_id = ?",
                        ("rewritten", "tenant-a", consent_grant["grant_id"]),
                    )
            with pytest.raises(Exception, match="purpose consent records are immutable"):
                with pilot.connect("tenant-a") as connection:
                    connection.execute(
                        "DELETE FROM purpose_consent_withdrawals "
                        "WHERE tenant_id = ? AND grant_id = ?",
                        ("tenant-a", consent_grant["grant_id"]),
                    )
            with pytest.raises(Exception, match="row-level security"):
                async with journal.engine.begin() as connection:
                    await set_tenant_context(connection, "tenant-b")
                    await connection.execute(
                        insert(purpose_consent_grants).values(
                            tenant_id="tenant-a",
                            grant_id=uuid4().hex,
                            purpose="training",
                            source_ref="forged",
                            source_sha256="f" * 64,
                            agreement_ref="forged",
                            granted_by="tenant-b",
                            granted_at="now",
                            expires_at="2999-01-01T00:00:00+00:00",
                            intent_sha256="e" * 64,
                        )
                    )
            with pytest.raises(Exception, match="row-level security"):
                async with journal.engine.begin() as connection:
                    await set_tenant_context(connection, "tenant-b")
                    await connection.execute(
                        insert(purpose_consent_withdrawals).values(
                            tenant_id="tenant-a",
                            grant_id=consent_grant["grant_id"],
                            withdrawn_at="now",
                            withdrawn_by="tenant-b",
                            reason="forged",
                        )
                    )
            with pytest.raises(Exception, match="row-level security"):
                async with journal.engine.begin() as connection:
                    await set_tenant_context(connection, "tenant-b")
                    await connection.execute(
                        insert(study_telemetry).values(
                            tenant_id="tenant-a", study_key="blind-study-forged", event="export", count=1
                        )
                    )
            with pytest.raises(Exception, match="row-level security"):
                async with journal.engine.begin() as connection:
                    await set_tenant_context(connection, "tenant-b")
                    await connection.execute(
                        insert(study_telemetry_legacy).values(
                            tenant_id="tenant-a",
                            event="migration-rls-check",
                            count=1,
                            migrated_at="2999-01-01T00:00:00+00:00",
                        )
                    )
            with pytest.raises(Exception, match="row-level security"):
                async with journal.engine.begin() as connection:
                    await set_tenant_context(connection, "tenant-b")
                    await connection.execute(
                        insert(write_controls).values(
                            tenant_id="tenant-a",
                            disabled=1,
                            updated_at="now",
                            updated_by="tenant-b",
                            reason="forged",
                        )
                    )
            with pytest.raises(Exception, match="row-level security"):
                async with journal.engine.begin() as connection:
                    await set_tenant_context(connection, "tenant-b")
                    await connection.execute(
                        insert(write_control_events).values(
                            tenant_id="tenant-a",
                            event_id="forged-event",
                            disabled=1,
                            created_at="now",
                            actor="tenant-b",
                            reason="forged",
                        )
                    )
            with pytest.raises(Exception, match="row-level security"):
                async with journal.engine.begin() as connection:
                    await set_tenant_context(connection, "tenant-b")
                    await connection.execute(
                        insert(learning_controls).values(
                            tenant_id="tenant-a",
                            disabled=1,
                            updated_at="now",
                            updated_by="tenant-b",
                            reason="forged",
                        )
                    )
            with pytest.raises(Exception, match="row-level security"):
                async with journal.engine.begin() as connection:
                    await set_tenant_context(connection, "tenant-b")
                    await connection.execute(
                        insert(learning_control_events).values(
                            tenant_id="tenant-a",
                            event_id="forged-learning-event",
                            disabled=1,
                            created_at="now",
                            actor="tenant-b",
                            reason="forged",
                        )
                    )
            with pytest.raises(Exception, match="row-level security"):
                async with journal.engine.begin() as connection:
                    await set_tenant_context(connection, "tenant-b")
                    await connection.execute(
                        insert(vaultops_operational_health).values(
                            tenant_id="tenant-a",
                            tickets_exported_at="now",
                            billing_exported_at="now",
                            pending_review_count=0,
                            oldest_review_updated_at=None,
                            recorded_at="now",
                        )
                    )
            with pytest.raises(Exception, match="row-level security"):
                async with journal.engine.begin() as connection:
                    await set_tenant_context(connection, "tenant-b")
                    await connection.execute(
                        insert(service_request_telemetry).values(
                            tenant_id="tenant-a",
                            route="/v1/runs",
                            minute_bucket=1,
                            request_count=1,
                            error_count=0,
                            duration_ms_total=1,
                            duration_ms_max=1,
                        )
                    )
            with pytest.raises(Exception, match="row-level security"):
                async with journal.engine.begin() as connection:
                    await set_tenant_context(connection, "tenant-b")
                    await connection.execute(
                        insert(slo_alert_state).values(
                            tenant_id="tenant-a", state="firing", updated_at="now"
                        )
                    )
            with pytest.raises(Exception, match="row-level security"):
                async with journal.engine.begin() as connection:
                    await set_tenant_context(connection, "tenant-b")
                    await connection.execute(
                        insert(slo_alert_outbox).values(
                            event_id=uuid4().hex,
                            tenant_id="tenant-a",
                            state="firing",
                            payload={"schema": "service-slo-alert/v1"},
                            created_at="now",
                            next_attempt_at="now",
                        )
                    )
            from tests.unit.test_trajectory_manifest import make_manifest
            from tests.support.source_families import register_synthetic_source_family

            for family_id in (
                "support-case-family-1",
                "pg-train-family",
                "pg-holdout-family",
                "pg-other-tenant-family",
            ):
                await register_synthetic_source_family(
                    family_registry,
                    "tenant-b" if family_id == "pg-other-tenant-family" else "tenant-a",
                    family_id,
                )

            trajectory = make_manifest(
                "pg-trajectory-" + uuid4().hex, tenant_id="tenant-a"
            )
            trajectory_store = TrajectoryStore(journal.engine)
            await trajectory_store.put("tenant-a", trajectory)
            assert await trajectory_store.get("tenant-a", trajectory.trajectory_id)
            assert await trajectory_store.get("tenant-b", trajectory.trajectory_id) is None
            receipt_id = uuid4().hex
            async with journal.engine.begin() as connection:
                await set_tenant_context(connection, "tenant-c")
                await connection.execute(
                    insert(trajectory_integrity_receipts).values(
                        tenant_id="tenant-c",
                        trajectory_id=trajectory.trajectory_id,
                        receipt_id=receipt_id,
                        manifest_sha256="a" * 64,
                        receipt_sha256="b" * 64,
                        schema_version="trajectory-integrity-receipt.v1",
                        verifier_version="trajectory-evidence-verifier.v1",
                        checked_at="now",
                        retention_until="2999-01-01T00:00:00+00:00",
                        receipt_json={"synthetic": True},
                    )
                )
            async with journal.engine.connect() as connection:
                await set_tenant_context(connection, "tenant-d")
                hidden = await connection.execute(
                    select(trajectory_integrity_receipts.c.receipt_id).where(
                        trajectory_integrity_receipts.c.trajectory_id
                        == trajectory.trajectory_id
                    )
                )
                assert hidden.scalar_one_or_none() is None
            with pytest.raises(Exception, match="immutable"):
                async with journal.engine.begin() as connection:
                    await set_tenant_context(connection, "tenant-c")
                    await connection.execute(
                        trajectory_integrity_receipts.update()
                        .where(trajectory_integrity_receipts.c.receipt_id == receipt_id)
                        .values(receipt_sha256="c" * 64)
                    )
            tombstone_id = uuid4().hex
            async with journal.engine.begin() as connection:
                await set_tenant_context(connection, "tenant-c")
                await connection.execute(
                    insert(trajectory_integrity_receipt_tombstones).values(
                        tenant_id="tenant-c",
                        receipt_id=tombstone_id,
                        receipt_sha256="d" * 64,
                        purged_at="now",
                    )
                )
            with pytest.raises(Exception, match="immutable"):
                async with journal.engine.begin() as connection:
                    await set_tenant_context(connection, "tenant-c")
                    await connection.execute(
                        trajectory_integrity_receipt_tombstones.delete().where(
                            trajectory_integrity_receipt_tombstones.c.receipt_id
                            == tombstone_id
                        )
                    )
            with pytest.raises(Exception, match="row-level security"):
                async with journal.engine.begin() as connection:
                    await set_tenant_context(connection, "tenant-d")
                    await connection.execute(
                        insert(trajectory_integrity_receipt_tombstones).values(
                            tenant_id="tenant-c",
                            receipt_id=uuid4().hex,
                            receipt_sha256="e" * 64,
                            purged_at="now",
                        )
                    )
            with pytest.raises(Exception, match="row-level security"):
                async with journal.engine.begin() as connection:
                    await set_tenant_context(connection, "tenant-b")
                    await connection.execute(
                        insert(trajectory_manifests).values(
                            tenant_id="tenant-a",
                            trajectory_id="forged-" + uuid4().hex,
                            manifest_sha256="f" * 64,
                            manifest_json=trajectory.model_dump(mode="json"),
                            created_at="now",
                        )
                    )
            train_manifest = make_manifest(
                "pg-train-" + uuid4().hex,
                tenant_id="tenant-a",
                source_family="pg-train-family",
            )
            holdout_manifest = make_manifest(
                "pg-holdout-" + uuid4().hex,
                tenant_id="tenant-a",
                source_family="pg-holdout-family",
            )
            await trajectory_store.put("tenant-a", train_manifest)
            await trajectory_store.put("tenant-a", holdout_manifest)
            split = freeze_grouped_split(
                tenant_id="tenant-a",
                split_id="pg-split-" + uuid4().hex,
                manifests=[train_manifest, holdout_manifest],
                holdout_source_families={"pg-holdout-family"},
            )
            split_store = SplitStore(journal.engine)
            await split_store.put("tenant-a", split)
            assert await split_store.get("tenant-a", split.split_id)
            assert await split_store.get("tenant-b", split.split_id) is None
            revocation = await trajectory_store.revoke(
                "tenant-a", train_manifest.trajectory_id, "withdrawn", "operator-a"
            )
            assert revocation and revocation["reason"] == "withdrawn"
            assert await trajectory_store.get_revocation(
                "tenant-b", train_manifest.trajectory_id
            ) is None
            expired = make_manifest(
                "pg-expired-" + uuid4().hex,
                tenant_id="tenant-a",
                retention_expired=True,
            )
            await trajectory_store.put("tenant-a", expired)
            await trajectory_store.put(
                "tenant-b",
                make_manifest(
                    expired.trajectory_id,
                    tenant_id="tenant-b",
                    source_family="pg-other-tenant-family",
                ),
            )
            expired_revocation = await trajectory_store.revoke(
                "tenant-a", expired.trajectory_id, "consent withdrawn", "operator-a"
            )
            expired_split = freeze_grouped_split(
                tenant_id="tenant-a",
                split_id="pg-expired-split-" + uuid4().hex,
                manifests=[expired, holdout_manifest],
                holdout_source_families={holdout_manifest.source_family_id},
            )
            # Model a legacy persisted split that predates admission-time
            # revocation checks; current application writes must reject it.
            async with journal.engine.begin() as connection:
                await set_tenant_context(connection, "tenant-a")
                await connection.execute(insert(trajectory_splits).values(
                    tenant_id="tenant-a",
                    split_id=expired_split.split_id,
                    manifest_sha256=expired_split.manifest_sha256,
                    split_json=expired_split.model_dump(mode="json"),
                    created_at=datetime.now(timezone.utc).isoformat(),
                ))
            trajectory_purge = await purge_expired_trajectory_artifacts(
                journal.engine, "tenant-a", apply=True
            )
            assert trajectory_purge["purged_trajectories"] == 1
            assert trajectory_purge["purged_splits"] == 1
            assert await trajectory_store.get("tenant-a", expired.trajectory_id) is None
            assert await trajectory_store.get("tenant-b", expired.trajectory_id) is not None
            assert await trajectory_store.get_revocation(
                "tenant-a", expired.trajectory_id
            ) == expired_revocation
            assert await split_store.get("tenant-a", expired_split.split_id) is None
            with pytest.raises(Exception, match="row-level security"):
                async with journal.engine.begin() as connection:
                    await set_tenant_context(connection, "tenant-b")
                    await connection.execute(
                        insert(trajectory_splits).values(
                            tenant_id="tenant-a",
                            split_id="forged-" + uuid4().hex,
                            manifest_sha256="e" * 64,
                            split_json=split.model_dump(mode="json"),
                            created_at="now",
                        )
                    )
            with pytest.raises(Exception, match="row-level security"):
                async with journal.engine.begin() as connection:
                    await set_tenant_context(connection, "tenant-b")
                    await connection.execute(
                        insert(trajectory_revocations).values(
                            tenant_id="tenant-a",
                            trajectory_id=holdout_manifest.trajectory_id,
                            revoked_at="now",
                            reason="forged",
                            revoked_by="tenant-b",
                        )
                    )
            with pytest.raises(Exception, match="row-level security"):
                async with journal.engine.begin() as connection:
                    await set_tenant_context(connection, "tenant-b")
                    await connection.execute(
                        insert(tito_turns).values(
                            tenant_id="tenant-a",
                            run_id="forged-tito-" + uuid4().hex,
                            turn_index=0,
                            payload=turn,
                            captured_at="now",
                        )
                    )
            with pytest.raises(Exception, match="row-level security"):
                async with journal.engine.begin() as connection:
                    await set_tenant_context(connection, "tenant-b")
                    await connection.execute(
                        insert(tito_requests).values(
                            tenant_id="tenant-a",
                            run_id="forged-request-" + uuid4().hex,
                            turn_index=0,
                            request_hash="e" * 64,
                            upstream_request_id="tito-forged-request",
                            status="pending",
                            created_at="now",
                            updated_at="now",
                        )
                    )
            await journal.engine.dispose()

        asyncio.run(verify_journal())

        # The RLS fixtures intentionally have no TITO purpose lineage. Scrub
        # them after the isolation assertions so the backup rehearsal exercises
        # only governed TITO payloads.
        fixture_scrubbed_at = datetime.now(timezone.utc).isoformat()
        with psycopg.connect(admin_dsn) as admin_connection:
            admin_connection.execute(
                "UPDATE tito_turns SET payload = '{}'::json, purged_at = %s "
                "WHERE tenant_id = 'tenant-a' AND run_id = %s",
                (fixture_scrubbed_at, tito_run_id),
            )
            admin_connection.execute(
                "UPDATE tito_completion_requests SET status = 'failed', purged_at = %s, "
                "purpose_grant_bindings = NULL WHERE tenant_id = 'tenant-a' AND run_id = %s",
                (fixture_scrubbed_at, tito_run_id),
            )
            admin_connection.execute(
                "UPDATE tito_provider_calls SET status = 'expired', response_payload = NULL, "
                "updated_at = %s WHERE tenant_id IN ('tenant-a', 'tenant-b') AND request_id = %s",
                (fixture_scrubbed_at, provider_request_id),
            )

        values = (
            "rls-test-" + uuid4().hex,
            "tenant-c",
            "charge",
            "2026-01-01",
            "policy",
            "a" * 64,
            100,
            "confirmed",
            100,
            0.5,
            0.2,
            "{}",
            "now",
        )
        insert_sql = (
            "INSERT INTO closed_loop_cycles "
            "(cycle_id, tenant_id, charge_id, as_of, policy_doc_id, policy_sha256, "
            "cap_cents, final_status, total_refunded_cents, kv_cache_hit_ratio, "
            "holdout_mcc, payload_json, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
        )
        with pilot.connect("tenant-c") as conn:
            conn.execute(insert_sql, values)
        tenant_d_values = (values[0], "tenant-d", *values[2:])
        with pilot.connect("tenant-d") as conn:
            conn.execute(insert_sql, tenant_d_values)
            assert conn.execute(
                "SELECT tenant_id FROM closed_loop_cycles WHERE cycle_id = ?", (values[0],)
            ).fetchone()[0] == "tenant-d"
        with pilot.connect("tenant-c") as conn:
            assert conn.execute(
                "SELECT tenant_id FROM closed_loop_cycles WHERE cycle_id = ?", (values[0],)
            ).fetchone()[0] == "tenant-c"
        forged = (values[0] + "-forged", *values[1:])
        with pytest.raises(Exception, match="row-level security"):
            with pilot.connect("tenant-d") as conn:
                conn.execute(insert_sql, forged)
        # SET LOCAL state is cleared when the transaction ends and the connection is reused.
        with pilot.connect("tenant-c") as conn:
            assert conn.execute(
                "SELECT cycle_id FROM closed_loop_cycles WHERE cycle_id = ?",
                (values[0],),
            ).fetchone()[0] == values[0]
        with pilot.connect() as conn:
            assert conn.execute(
                "SELECT * FROM closed_loop_cycles WHERE cycle_id = ?", (values[0],)
            ).fetchone() is None

        mandate = WriteMandate(
            tenant_id="tenant-a", merchant_id="pg-merchant",
            charge_id="pg-charge-" + uuid4().hex, claim_id="pg-claim-" + uuid4().hex,
            amount_cents=100, currency="usd", cap_cents=200,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1), approver="test",
        )
        ledger = IntentLedger(db_url=app_url)
        intent, created = ledger.commit_intent(mandate, "pg-ticket")
        assert created
        recovery_claims = list(
            ThreadPoolExecutor(max_workers=2).map(
                lambda worker: IntentLedger(db_url=app_url).claim_recovery_attempt(
                    "tenant-a", intent.intent_id, worker
                ),
                ("pg-recovery-a", "pg-recovery-b"),
            )
        )
        assert sorted(recovery_claims) == [False, True]
        recovery_ledger = IntentLedger(db_url=app_url)
        winning_worker = next(
            worker
            for worker, claimed in zip(
                ("pg-recovery-a", "pg-recovery-b"), recovery_claims
            )
            if claimed
        )
        assert recovery_ledger.finish_recovery_attempt(
            "tenant-a", intent.intent_id, winning_worker, outcome="confirmed"
        )
        assert recovery_ledger.get_recovery_telemetry("tenant-a", intent.intent_id)["attempt_count"] == 1
        assert recovery_ledger.get_recovery_telemetry("tenant-b", intent.intent_id) is None
        with pilot.connect() as conn:
            assert conn.execute(
                "SELECT intent_id FROM vaultops_recovery_attempts WHERE tenant_id = ?",
                ("tenant-a",),
            ).fetchone() is None
        reloaded = IntentLedger(db_url=app_url)
        assert reloaded.get_by_claim(
            "tenant-a", mandate.merchant_id, mandate.charge_id, mandate.claim_id
        ).intent_id == intent.intent_id
        assert reloaded.get_by_claim(
            "tenant-b", mandate.merchant_id, mandate.charge_id, mandate.claim_id
        ) is None
        other_tenant = WriteMandate(
            tenant_id="tenant-b", merchant_id=mandate.merchant_id,
            charge_id=mandate.charge_id, claim_id=mandate.claim_id,
            amount_cents=100, currency="usd", cap_cents=200,
            expires_at=mandate.expires_at, approver="test",
        )
        second_tenant_intent, second_created = IntentLedger(db_url=app_url).commit_intent(
            other_tenant, "other-tenant-ticket"
        )
        assert second_created and second_tenant_intent.intent_id != intent.intent_id
        assert second_tenant_intent.idempotency_key != intent.idempotency_key

        race_mandate = WriteMandate(
            tenant_id="tenant-a", merchant_id="race-merchant",
            charge_id="race-charge-" + uuid4().hex, claim_id="race-claim-" + uuid4().hex,
            amount_cents=100, currency="usd", cap_cents=200,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1), approver="test",
        )
        def commit_race(ticket):
            return IntentLedger(db_url=app_url).commit_intent(race_mandate, ticket)
        with ThreadPoolExecutor(max_workers=2) as pool:
            raced = list(pool.map(commit_race, ("race-ticket-a", "race-ticket-b")))
        assert len({record.intent_id for record, _ in raced}) == 1
        assert sum(created for _, created in raced) == 1
        shared = IntentLedger(db_url=app_url).get_by_claim(
            "tenant-a", race_mandate.merchant_id, race_mandate.charge_id, race_mandate.claim_id
        )
        assert set(shared.ticket_ids) == {"race-ticket-a", "race-ticket-b"}

        capped_charge = "cap-race-" + uuid4().hex
        def reserve_refund(claim):
            capped = WriteMandate(
                tenant_id="tenant-a", merchant_id="cap-merchant",
                charge_id=capped_charge, claim_id=claim,
                amount_cents=3000, currency="usd", cap_cents=5000,
                expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
                approver="test",
            )
            return IntentLedger(db_url=app_url).reserve_and_commit_intent(
                capped, "ticket-" + claim, cap_cents=5000
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            capped_results = list(pool.map(reserve_refund, ("cap-a", "cap-b")))
        assert sorted(record.status for record, _ in capped_results) == [
            "blocked_cap_exceeded", "committed_intent"
        ]
        assert sum(
            record.mandate.amount_cents
            for record, _ in capped_results
            if record.status in {"committed_intent", "confirmed", "pending_reconciliation"}
        ) == 3000

        cycle = ClosedLoopOrchestrator(db_url=app_url).run_closed_loop_case(
            tenant_id="tenant-c", merchant_id="pg-loop",
            charge_id="pg-loop-charge-" + uuid4().hex,
            claim_id="pg-loop-claim-" + uuid4().hex, ticket_id="pg-loop-ticket",
            amount_cents=4000, as_of="2026-08-15T12:00:00Z",
        )
        assert cycle["vaultops_execution"]["final_status"] == "confirmed"
        assert all(
            record.get("cycle_id") != cycle["cycle_id"]
            for record in ClosedLoopOrchestrator(db_url=app_url).list_tenant_cycles("tenant-b")
        )

        optimizer = FastLoopHarnessOptimizer(db_url=app_url)
        proposal = optimizer.propose_and_gate(
            "tenant-a", "forgeproof", "falsy_zero_coercion", "model-v1"
        )
        assert proposal["promoted"] is True
        assert FastLoopHarnessOptimizer(db_url=app_url).list_patches("tenant-b")["patches"] == []

        cage = ForgeProofPilotCage(
            db_url=app_url, retention_days_by_tenant={"tenant-a": 365}
        )
        task = cage.list_tasks()[0]
        forgeproof_consent_ledger = PurposeConsentLedger(app_url)
        forgeproof_source_ref = "pg-forgeproof-source"
        forgeproof_source_sha256 = "b" * 64
        from apps.api.citedesk_evidence import source_snapshot_digest

        citedesk_docs = [{
            "doc_id": "pg-policy-v1",
            "text": "Synthetic policy states a $40 cap.",
            "effective_from": "2026-01-01T00:00:00Z",
            "effective_until": "2027-01-01T00:00:00Z",
        }]
        citedesk_family_digest = source_snapshot_digest(citedesk_docs)
        async def register_pg_source_family():
            registration_journal = Journal(app_url)
            try:
                return await SourceFamilyRegistry(registration_journal.engine).register(
                    "tenant-a",
                    "family-a",
                    authority_ref="synthetic-forgeproof-family",
                    authority_sha256="e" * 64,
                    registered_by="operator-a",
                    members=[
                        {
                            "product": "forgeproof",
                            "record_id": "pg-forgeproof-record",
                            "record_digest": forgeproof_source_sha256,
                            "record_version": "synthetic-v1",
                            "source_ref": forgeproof_source_ref,
                            "source_sha256": forgeproof_source_sha256,
                        },
                        {
                            "product": "vaultops",
                            "record_id": "pg-vaultops-record",
                            "record_digest": "c" * 64,
                            "record_version": "synthetic-v1",
                            "source_ref": None,
                            "source_sha256": None,
                        },
                        {
                            "product": "citedesk",
                            "record_id": "pg-citedesk-record",
                            "record_digest": "d" * 64,
                            "record_version": "citedesk-evidence.v2",
                            "source_ref": "pg-citedesk-source",
                            "source_sha256": citedesk_family_digest,
                        },
                        {
                            "product": "scottystudio",
                            "record_id": "pg-scottystudio-record",
                            "record_digest": "f" * 64,
                            "record_version": "run_journal:1",
                            "source_ref": None,
                            "source_sha256": None,
                        },
                    ],
                )
            finally:
                await registration_journal.engine.dispose()

        asyncio.run(register_pg_source_family())
        forgeproof_grants = {}
        for purpose in ("evaluation", "retention"):
            grant_id = uuid4().hex
            forgeproof_consent_ledger.create("tenant-a", "operator-a", {
                "grant_id": grant_id,
                "purpose": purpose,
                "source_ref": forgeproof_source_ref,
                "source_sha256": forgeproof_source_sha256,
                "agreement_ref": "synthetic-postgres-forgeproof",
                "expires_at": datetime.now(timezone.utc) + timedelta(days=30),
            })
            forgeproof_grants[purpose] = grant_id
        forgeproof_bindings = [
            {
                "grant_id": forgeproof_grants[purpose],
                "purpose": purpose,
                "source_ref": forgeproof_source_ref,
                "source_sha256": forgeproof_source_sha256,
            }
            for purpose in ("evaluation", "retention")
        ]
        linked_proof = cage.verify_patch(
            "tenant-a",
            task["task_id"],
            task["clean_fix_code"],
            source_family_id="family-a",
            source_ref=forgeproof_source_ref,
            source_sha256=forgeproof_source_sha256,
            purpose_grant_bindings=forgeproof_bindings,
        )
        forgeproof_consent_ledger.withdraw(
            "tenant-a", "operator-a", forgeproof_grants["evaluation"],
            "synthetic postgres forgeproof withdrawal",
        )
        assert cage.purge_for_grant(
            "tenant-a", forgeproof_grants["evaluation"], forgeproof_consent_ledger
        ) == 1
        with pilot.connect("tenant-a") as connection:
            forgeproof_withdrawal_tombstone = connection.execute(
                "SELECT proof_sha256, purge_reason FROM forgeproof_bundle_tombstones "
                "WHERE tenant_id = ? AND bundle_id = ?",
                ("tenant-a", linked_proof["bundle_id"]),
            ).fetchone()
        with pilot.connect("tenant-b") as connection:
            hidden_forgeproof_tombstone = connection.execute(
                "SELECT bundle_id FROM forgeproof_bundle_tombstones "
                "WHERE tenant_id = ? AND bundle_id = ?",
                ("tenant-a", linked_proof["bundle_id"]),
            ).fetchone()
        assert forgeproof_withdrawal_tombstone["proof_sha256"] == linked_proof["proof_sha256"]
        assert forgeproof_withdrawal_tombstone["purge_reason"] == "purpose_grant_withdrawn"
        assert hidden_forgeproof_tombstone is None
        replacement_bindings = []
        for purpose in ("evaluation", "retention"):
            grant_id = uuid4().hex
            forgeproof_consent_ledger.create("tenant-a", "operator-a", {
                "grant_id": grant_id,
                "purpose": purpose,
                "source_ref": forgeproof_source_ref,
                "source_sha256": forgeproof_source_sha256,
                "agreement_ref": "synthetic-postgres-forgeproof-replacement",
                "expires_at": datetime.now(timezone.utc) + timedelta(days=30),
            })
            replacement_bindings.append({
                "grant_id": grant_id,
                "purpose": purpose,
                "source_ref": forgeproof_source_ref,
                "source_sha256": forgeproof_source_sha256,
            })
        proof = cage.verify_patch(
            "tenant-a", task["task_id"], task["clean_fix_code"],
            source_family_id="family-a",
            source_ref=forgeproof_source_ref,
            source_sha256=forgeproof_source_sha256,
            purpose_grant_bindings=replacement_bindings,
        )
        assert proof["verified"] is True
        expired_bundle_id = "fpb_expired-" + uuid4().hex

        async def exercise_forgeproof_retention():
            fixture_journal = Journal(app_url)
            try:
                await fixture_journal.open()
                async with fixture_journal.engine.begin() as connection:
                    await set_tenant_context(connection, "tenant-a")
                    await connection.execute(insert(forgeproof_bundles).values(
                        bundle_id=expired_bundle_id,
                        tenant_id="tenant-a",
                        task_id=task["task_id"],
                        verified=0,
                        proof_sha256="f" * 64,
                        created_at=datetime.now(timezone.utc).isoformat(),
                        retention_until="2000-01-01T00:00:00+00:00",
                        payload_json=json.dumps({"source_family_id": "family-a"}),
                    ))
                report = await purge_expired_forgeproof_bundles(
                    fixture_journal.engine, "tenant-a", apply=True
                )
                async with fixture_journal.engine.connect() as connection:
                    await set_tenant_context(connection, "tenant-a")
                    visible_a = (
                        await connection.execute(
                            select(
                                forgeproof_bundle_tombstones.c.bundle_id,
                                forgeproof_bundle_tombstones.c.source_family_id,
                            ).where(
                                forgeproof_bundle_tombstones.c.bundle_id == expired_bundle_id
                            )
                        )
                    ).mappings().one_or_none()
                    await set_tenant_context(connection, "tenant-b")
                    visible_b = (
                        await connection.execute(
                            select(forgeproof_bundle_tombstones.c.bundle_id).where(
                                forgeproof_bundle_tombstones.c.bundle_id == expired_bundle_id
                            )
                        )
                    ).scalar_one_or_none()
                return report, visible_a, visible_b
            finally:
                await fixture_journal.engine.dispose()

        retention_report, visible_tombstone_a, visible_tombstone_b = asyncio.run(
            exercise_forgeproof_retention()
        )
        assert retention_report["purged"] == 1
        assert visible_tombstone_a["bundle_id"] == expired_bundle_id
        assert visible_tombstone_a["source_family_id"] == "family-a"
        assert visible_tombstone_b is None
        from packages.plane3_flywheel.evidence_verifier import TrajectoryEvidenceVerifier
        from packages.plane3_flywheel.trajectory_manifest import (
            ProductEvidenceReference,
            TrajectoryCosts,
            TrajectoryManifest,
        )

        proof_references = [
            ProductEvidenceReference(
                product=product,
                record_id=proof["bundle_id"] if product == "forgeproof" else "synthetic-" + product,
                digest=proof["proof_sha256"] if product == "forgeproof" else "a" * 64,
                version=proof["proof_schema_version"] if product == "forgeproof" else "v1",
                source_family_id="family-a",
                independently_verified=True,
            )
            for product in ("forgeproof", "vaultops", "citedesk", "scottystudio")
        ]
        proof_manifest = TrajectoryManifest(
            tenant_id="tenant-a",
            trajectory_id="forgeproof-evidence-" + uuid4().hex,
            task_family="synthetic-postgres-verification",
            source_family_id="family-a",
            evidence=proof_references,
            authority_grant_ref="synthetic-grant",
            policy_ref="synthetic-policy",
            model_checkpoint="synthetic-model",
            tokenizer_revision="synthetic-tokenizer",
            tito_qualified=False,
            sandbox_image_digest="sha256:" + "b" * 64,
            verifier_version="synthetic-verifier",
            proposed_action_ref="synthetic-action",
            disposition="pending",
            independently_adjudicated=False,
            retention_until="2030-01-01T00:00:00+00:00",
            costs=TrajectoryCosts(
                inference_usd=0, sandbox_usd=0, storage_usd=0,
                connector_usd=0, human_review_usd=0,
            ),
        )
        async def verify_forgeproof_evidence():
            # This test has already exercised journal.engine in earlier asyncio.run
            # calls. Give the evidence verifier a fresh engine whose pool is bound
            # to this coroutine's loop.
            verifier_journal = Journal(app_url)
            try:
                verifier = TrajectoryEvidenceVerifier(verifier_journal.engine)
                report = await verifier.verify("tenant-a", proof_manifest)
                hidden = await verifier.verify("tenant-b", proof_manifest.model_copy(
                    update={"tenant_id": "tenant-b"}
                ))
                return report, hidden
            finally:
                await verifier_journal.engine.dispose()

        evidence_report, hidden_report = asyncio.run(verify_forgeproof_evidence())
        forgeproof_check = next(
            item for item in evidence_report["record_integrity_checks"]
            if item["product"] == "forgeproof"
        )
        assert forgeproof_check["record_integrity_status"] == "matched"
        assert forgeproof_check["sandbox_outcome_status"] == "verified"
        assert evidence_report["forgeproof_bundle_integrity_verified"] is True
        assert evidence_report["evaluation_eligible"] is False
        assert evidence_report["training_eligible"] is False
        hidden_check = next(
            item for item in hidden_report["record_integrity_checks"]
            if item["product"] == "forgeproof"
        )
        assert hidden_check["record_integrity_status"] == "unavailable"
        assert hidden_check["reason"] == "forgeproof_bundle_not_found"
        assert all(
            bundle.get("bundle_id") != proof["bundle_id"]
            for bundle in cage.list_bundles("tenant-b")
        )

        from apps.api.citedesk_evidence import CiteDeskEvidenceStore, evidence_authorization_digest
        from packages.products.citedesk.corpus import compute_sha256

        citedesk_claims = [{
            "claim": "Synthetic policy states a $40 cap.",
            "citations": [{
                "doc_id": "pg-policy-v1",
                "sha256": compute_sha256(citedesk_docs[0]["text"]),
                "span": citedesk_docs[0]["text"],
            }],
        }]
        citedesk_retention_until = (datetime.now(timezone.utc) + timedelta(days=10)).isoformat()
        citedesk_source_digest = evidence_authorization_digest(
            source_ref="pg-citedesk-source", source_family_id="family-a",
            as_of="2026-06-01T00:00:00Z", documents=citedesk_docs,
            claims=citedesk_claims, retention_until=citedesk_retention_until,
        )
        citedesk_ledger = PurposeConsentLedger(app_url, retention_days={"tenant-a": 365})
        citedesk_grants = []
        for purpose in ("evaluation", "retention"):
            citedesk_grant_id = uuid4().hex
            citedesk_ledger.create("tenant-a", "operator-a", {
                "grant_id": citedesk_grant_id,
                "purpose": purpose,
                "source_ref": "pg-citedesk-source",
                "source_sha256": citedesk_source_digest,
                "agreement_ref": "synthetic-postgres-fixture",
                "expires_at": datetime.now(timezone.utc) + timedelta(days=30),
            })
            citedesk_grants.append(citedesk_grant_id)
        citedesk_store = CiteDeskEvidenceStore(
            app_url, base64.urlsafe_b64encode(b"p" * 32).decode(), citedesk_ledger
        )
        citedesk_receipt = citedesk_store.put(
            "tenant-a",
            source_ref="pg-citedesk-source",
            source_family_id="family-a",
            documents=citedesk_docs,
            claims=citedesk_claims,
            as_of="2026-06-01T00:00:00Z",
            evaluation_grant_id=citedesk_grants[0],
            retention_grant_id=citedesk_grants[1],
            retention_until=citedesk_retention_until,
            authorization_sha256=citedesk_source_digest,
        )
        assert citedesk_store.load("tenant-a", citedesk_receipt["evidence_id"])["payload"]["verification"]["verified"]
        assert citedesk_store.load("tenant-b", citedesk_receipt["evidence_id"]) is None
        with pilot.connect("tenant-b") as connection:
            visible = connection.execute(
                "SELECT count(*) AS record_count FROM citedesk_evidence WHERE evidence_id = ?",
                (citedesk_receipt["evidence_id"],),
            ).fetchone()
            assert visible["record_count"] == 0
        citedesk_manifest = proof_manifest.model_copy(update={
            "evidence": [
                reference.model_copy(update={
                    "record_id": citedesk_receipt["evidence_id"],
                    "digest": citedesk_receipt["receipt_sha256"],
                    "version": citedesk_receipt["schema_version"],
                    "source_family_id": "family-a",
                }) if reference.product == "citedesk" else reference
                for reference in proof_manifest.evidence
            ]
        })

        async def verify_citedesk_evidence():
            verifier_journal = Journal(app_url)
            try:
                from packages.plane3_flywheel.evidence_verifier import TrajectoryEvidenceVerifier
                return await TrajectoryEvidenceVerifier(
                    verifier_journal.engine,
                    purpose_consents=citedesk_ledger,
                    citedesk_store=citedesk_store,
                ).verify("tenant-a", citedesk_manifest)
            finally:
                await verifier_journal.engine.dispose()

        citedesk_report = asyncio.run(verify_citedesk_evidence())
        citedesk_check = next(
            item for item in citedesk_report["record_integrity_checks"]
            if item["product"] == "citedesk"
        )
        assert citedesk_check["record_integrity_status"] == "matched"
        assert citedesk_check["claim_verification_status"] == "verified"
        assert citedesk_report["evaluation_eligible"] is False
        assert citedesk_report["training_eligible"] is False
        shared_bundle_id = "fpb_shared-" + uuid4().hex
        shared_bundle = {
            "bundle_id": shared_bundle_id,
            "task_id": task["task_id"],
            "verified": 1,
            "proof_sha256": "d" * 64,
            "created_at": "now",
            "payload_json": "{}",
        }
        bundle_insert = (
            "INSERT INTO forgeproof_bundles "
            "(bundle_id, tenant_id, task_id, verified, proof_sha256, created_at, payload_json) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)"
        )
        bundle_values = tuple(shared_bundle[key] for key in (
            "bundle_id", "task_id", "verified", "proof_sha256", "created_at", "payload_json"
        ))
        with pilot.connect("tenant-a") as conn:
            conn.execute(bundle_insert, (bundle_values[0], "tenant-a", *bundle_values[1:]))
        with pilot.connect("tenant-b") as conn:
            conn.execute(bundle_insert, (
                bundle_values[0], "tenant-b", bundle_values[1], bundle_values[2],
                "e" * 64, *bundle_values[4:]
            ))
        with pilot.connect("tenant-a") as conn:
            assert conn.execute(
                "SELECT proof_sha256 FROM forgeproof_bundles WHERE bundle_id = ?",
                (shared_bundle_id,),
            ).fetchone()[0] == "d" * 64
        with pilot.connect("tenant-b") as conn:
            assert conn.execute(
                "SELECT proof_sha256 FROM forgeproof_bundles WHERE bundle_id = ?",
                (shared_bundle_id,),
            ).fetchone()[0] == "e" * 64

        expired_grant_id = uuid4().hex
        expired_source_sha = "f" * 64
        with psycopg.connect(admin_dsn) as admin_connection:
            admin_connection.execute(
                "INSERT INTO purpose_consent_grants "
                "(tenant_id, grant_id, purpose, source_ref, source_sha256, agreement_ref, "
                "granted_by, granted_at, expires_at, intent_sha256) "
                "VALUES (%s, %s, 'training', %s, %s, 'synthetic-restore-fixture', "
                "'operator-a', %s, '2000-01-01T00:00:00+00:00', %s)",
                (
                    "tenant-a", expired_grant_id, "restore-source-expired",
                    expired_source_sha, datetime.now(timezone.utc).isoformat(), "e" * 64,
                ),
            )
        expired_job = {
            "job_id": "restorejob",
            "tenant_id": "tenant-a",
            "status": "completed",
            "checkpoint": {"checkpoint_id": "remote-checkpoint-fixture"},
            "source_manifest": [{
                "run_id": "restore-source-expired",
                "source_sha256": expired_source_sha,
                "training_grant_id": expired_grant_id,
                "used_for_update": True,
            }],
            "rollouts": [{"private_synthetic_rollout": True}],
        }
        async def persist_expired_job_fixture():
            fixture_journal = Journal(app_url)
            try:
                await fixture_journal.open()
                await fixture_journal.create(
                    "tenant-a", "job-restorejob", expired_job
                )
                evaluation_id = uuid4().hex
                release_ref = {
                    "job_id": "restorejob",
                    "checkpoint_id": "remote-checkpoint-fixture",
                    "sources": ["restore-source-expired"],
                    "evaluation_id": evaluation_id,
                }
                await fixture_journal.create(
                    "tenant-a",
                    "vaultops-routing-state",
                    {
                        "revision": 0,
                        "stack": [release_ref],
                        "revoked_checkpoints": [],
                        "revoked_sources": [],
                        "history": [{
                            "target_id": evaluation_id,
                            "reason": "synthetic restore fixture",
                        }],
                        "invalidations": [],
                    },
                )
                await fixture_journal.create(
                    "tenant-a",
                    "release-" + evaluation_id,
                    {
                        "evaluation_id": evaluation_id,
                        "reference": release_ref,
                        "incumbent": None,
                        "suite": {"synthetic_case": "private derived data"},
                        "decisions": {"synthetic_case": "private"},
                    },
                )
            finally:
                await fixture_journal.engine.dispose()

        asyncio.run(persist_expired_job_fixture())
        expired_use_id = uuid4().hex
        expired_query_grant_id = uuid4().hex
        expired_use_at = "2024-06-01T00:00:00+00:00"
        expired_use_until = "2024-06-02T00:00:00+00:00"
        expired_query_source = "expired-query-source"
        expired_query_expiry = "2025-01-01T00:00:00+00:00"
        expired_query_intent = {
            "tenant_id": "tenant-a",
            "grant_id": expired_query_grant_id,
            "purpose": "evaluation",
            "source_ref": expired_query_source,
            "source_sha256": "9" * 64,
            "agreement_ref": "synthetic-expired-query-fixture",
            "granted_by": "operator-a",
            "expires_at": expired_query_expiry,
        }
        with psycopg.connect(admin_dsn) as admin_connection:
            admin_connection.execute(
                "INSERT INTO purpose_consent_grants "
                "(tenant_id, grant_id, purpose, source_ref, source_sha256, agreement_ref, "
                "granted_by, granted_at, expires_at, intent_sha256) "
                "VALUES (%s, %s, 'evaluation', %s, %s, %s, 'operator-a', "
                "'2024-01-01T00:00:00+00:00', %s, %s)",
                (
                    "tenant-a", expired_query_grant_id, expired_query_source,
                    "9" * 64, expired_query_intent["agreement_ref"],
                    expired_query_expiry, purpose_intent_sha256(expired_query_intent),
                ),
            )
        with pilot.connect("tenant-a") as connection:
            connection.execute(
                "INSERT INTO purpose_consent_uses "
                "(tenant_id, use_id, grant_id, operation, snapshot_sha256, "
                "authorized_at, retention_until) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    "tenant-a", expired_use_id, expired_query_grant_id, "citedesk.query",
                    "9" * 64, expired_use_at, expired_use_until,
                ),
            )
        from scripts.verify_postgres_backup import run_restored_training_job_purge

        owner_dry_run = run_restored_training_job_purge(
            admin_dsn,
            make_url(admin_dsn).database,
            ["tenant-a"],
            apply=False,
        )
        assert owner_dry_run["mode"] == "dry_run"
        assert owner_dry_run["candidate_jobs"] == 1
        assert owner_dry_run["purged_jobs"] == 0
        assert owner_dry_run["candidate_release_evaluations"] == 1
        assert owner_dry_run["candidate_release_stack_refs"] == 1
        assert owner_dry_run["runtime_connect_revoked"] is False
        assert owner_dry_run["purpose_use_receipt_quarantine"]["expired_candidates"] == 1

        archive = tmp_path / "application-recovery.dump"
        recovery_manifest = tmp_path / "application-recovery.manifest.json"
        recovery_result = subprocess.run(
            [
                sys.executable,
                "scripts/verify_postgres_backup.py",
                "--source-url", admin_dsn,
                "--admin-url", admin_dsn,
                "--application-url", app_url,
                "--tenant", "tenant-a",
                "--tenant", "tenant-b",
                "--output", str(archive),
                "--manifest-out", str(recovery_manifest),
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        assert recovery_result.returncode == 0, recovery_result.stderr
        assert "1 ineligible job payloads scrubbed" in recovery_result.stdout
        assert "1 release evaluations purged" in recovery_result.stdout
        assert "1 active stack references removed" in recovery_result.stdout
        assert "1 expired query-use receipts purged" in recovery_result.stdout
        assert archive.stat().st_size > 0
        assert recovery_manifest.stat().st_mode & 0o777 == 0o600
        manifest = json.loads(recovery_manifest.read_text())
        assert manifest["format"] == "agent-os-postgres-recovery-manifest/v7"
        assert manifest["archive"]["sha256"] == hashlib.sha256(archive.read_bytes()).hexdigest()
        assert manifest["verification"]["sanitized_tenant_fingerprints_matched"] is True
        assert len(manifest["verification"]["tenant_fingerprints"]) == 2
        assert manifest["restore_quarantine"]["release_evaluations_purged"] == 1
        assert manifest["restore_quarantine"]["purpose_use_receipts_purged"] == 1
        assert manifest["restore_quarantine"]["purpose_use_receipt_candidates"] == 1
        assert manifest["restore_quarantine"]["purpose_use_receipt_candidate_ids_sha256"]
        assert expired_use_id not in json.dumps(manifest)
        assert manifest["external_checkpoint_deletion"] == "not_verified"
        assert manifest["external_copies_verified"] is False

        from packages.plane3_flywheel.retention import purge_expired_product_artifacts

        expired_at = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
        product_journal = Journal(app_url)

        async def product_artifact_scenario():
            try:
                await product_journal.open()
                async with product_journal.engine.begin() as connection:
                    await set_tenant_context(connection, "tenant-a")
                    await connection.execute(insert(closed_loop_cycles).values(
                        cycle_id="pg-cycle-expired", tenant_id="tenant-a", charge_id="charge",
                        as_of=expired_at, policy_doc_id="policy", policy_sha256="a" * 64,
                        cap_cents=1000, final_status="reconciled", total_refunded_cents=0,
                        kv_cache_hit_ratio=0.5, holdout_mcc=0.4,
                        payload_json='{"synthetic":true}', created_at=expired_at,
                        retention_until=expired_at,
                    ))
                    await connection.execute(insert(fast_loop_patches).values(
                        tenant_id="tenant-a", patch_id="pg-patch-expired", proposal_id="proposal",
                        product="ForgeProof", failure_family="synthetic", base_model="model-v1",
                        skill_rule="synthetic rule", baseline_pass_rate=0.5,
                        candidate_pass_rate=0.6, baseline_mcc=0.4, candidate_mcc=0.5,
                        regressions=0, status="active", pruned_on_model=None,
                        last_marginal_lift=0.1, created_at=expired_at, updated_at=expired_at,
                        retention_until=expired_at,
                    ))

                product_purge = await purge_expired_product_artifacts(
                    product_journal.engine, "tenant-a", apply=True,
                )
                assert product_purge["purged_count"] == 2
                async with product_journal.engine.connect() as connection:
                    await set_tenant_context(connection, "tenant-a")
                    rows = (await connection.execute(
                        select(product_artifact_tombstones.c.artifact_kind)
                        .where(product_artifact_tombstones.c.tenant_id == "tenant-a")
                    )).scalars().all()
                    assert set(rows) == {"closed_loop_cycles", "fast_loop_patches"}
                with pytest.raises(Exception, match="cannot be reused"):
                    async with product_journal.engine.begin() as connection:
                        await set_tenant_context(connection, "tenant-a")
                        await connection.execute(insert(closed_loop_cycles).values(
                            cycle_id="pg-cycle-expired", tenant_id="tenant-a", charge_id="charge",
                            as_of=expired_at, policy_doc_id="policy", policy_sha256="a" * 64,
                            cap_cents=1000, final_status="reconciled", total_refunded_cents=0,
                            kv_cache_hit_ratio=0.5, holdout_mcc=0.4,
                            payload_json='{"synthetic":true}', created_at=expired_at,
                            retention_until=expired_at,
                        ))
                with pytest.raises(Exception, match="cannot be reused"):
                    async with product_journal.engine.begin() as connection:
                        await set_tenant_context(connection, "tenant-a")
                        await connection.execute(insert(fast_loop_patches).values(
                            tenant_id="tenant-a", patch_id="pg-patch-expired", proposal_id="proposal",
                            product="ForgeProof", failure_family="synthetic", base_model="model-v1",
                            skill_rule="synthetic rule", baseline_pass_rate=0.5,
                            candidate_pass_rate=0.6, baseline_mcc=0.4, candidate_mcc=0.5,
                            regressions=0, status="active", pruned_on_model=None,
                            last_marginal_lift=0.1, created_at=expired_at, updated_at=expired_at,
                            retention_until=expired_at,
                        ))
            finally:
                await product_journal.engine.dispose()

        asyncio.run(product_artifact_scenario())

        with pilot.connect("tenant-a") as connection:
            connection.execute(
                "INSERT INTO purpose_consent_use_tombstones "
                "(tenant_id,use_id,snapshot_sha256,purged_at) VALUES (?,?,?,?)",
                (
                    "tenant-a", uuid4().hex, "8" * 64,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )

        from scripts.offboard_tenant import run_tenant_database_offboarding

        offboard_dry_run = run_tenant_database_offboarding(
            admin_dsn, make_url(admin_dsn).database, "tenant-a"
        )
        assert offboard_dry_run["mode"] == "dry_run"
        assert offboard_dry_run["candidate_rows"] > 0
        assert offboard_dry_run["external_cleanup_verified"] is False
        assert offboard_dry_run["deleted_rows"] == 0
        offboard_apply = run_tenant_database_offboarding(
            admin_dsn,
            make_url(admin_dsn).database,
            "tenant-a",
            apply=True,
            confirm_tenant="tenant-a",
            writers_stopped=True,
            recovery_backup_verified=True,
        )
        assert offboard_apply["deleted_rows"] == offboard_dry_run["candidate_rows"]
        with psycopg.connect(admin_dsn) as admin_connection:
            tenant_a_rows = admin_connection.execute(
                "SELECT count(*) FROM run_journal WHERE tenant = %s", ("tenant-a",)
            ).fetchone()[0]
            tenant_b_rows = admin_connection.execute(
                "SELECT count(*) FROM run_journal WHERE tenant = %s", ("tenant-b",)
            ).fetchone()[0]
        assert tenant_a_rows == 0
        assert tenant_b_rows > 0
        with psycopg.connect(admin_dsn) as admin_connection:
            assert admin_connection.execute(
                "SELECT count(*) FROM purpose_consent_uses WHERE tenant_id = %s",
                ("tenant-a",),
            ).fetchone()[0] == 0
            assert admin_connection.execute(
                "SELECT count(*) FROM purpose_consent_use_tombstones WHERE tenant_id = %s",
                ("tenant-a",),
            ).fetchone()[0] == 0
    finally:
        asyncio.run(journal.engine.dispose())
        pilot.engine.dispose()
        with psycopg.connect(admin_dsn, autocommit=True) as admin:
            admin.execute(f'DROP OWNED BY "{role}"')
            admin.execute(f'DROP ROLE IF EXISTS "{role}"')


def test_postgres_withdrawal_cleanup_attempt_ledger_rls_and_immutability(monkeypatch):
    admin_url = os.getenv("TEST_POSTGRES_ADMIN_URL")
    if not admin_url:
        pytest.skip("TEST_POSTGRES_ADMIN_URL is not configured")

    role = "agent_os_cleanup_test_" + uuid4().hex[:12]
    password = uuid4().hex
    admin_dsn = make_url(admin_url).set(drivername="postgresql").render_as_string(
        hide_password=False
    )
    monkeypatch.setenv("MIGRATION_DATABASE_URL", admin_url)
    monkeypatch.setenv("APP_DATABASE_ROLE", role)
    monkeypatch.setenv("APP_DATABASE_PASSWORD", password)
    db_migrate.main()

    app_url = make_url(admin_url).set(
        drivername="postgresql+asyncpg", username=role, password=password
    ).render_as_string(hide_password=False)
    ledger = PurposeConsentLedger(app_url)
    try:
        grant_id = uuid4().hex
        ledger.create("ledger-tenant-a", "operator-a", {
            "grant_id": grant_id,
            "purpose": "evaluation",
            "source_ref": "synthetic-pg-cleanup-source",
            "source_sha256": "a" * 64,
            "agreement_ref": "synthetic-owner-record",
            "expires_at": datetime.now(timezone.utc) + timedelta(days=1),
        })
        withdrawal = ledger.withdraw(
            "ledger-tenant-a", "operator-a", grant_id, "synthetic PostgreSQL fixture",
            start_cleanup_attempt=True,
        )
        start = withdrawal.pop("_cleanup_attempt_start")
        ledger.record_cleanup_attempt(
            "ledger-tenant-a",
            attempt_id=start["attempt_id"],
            target_type="purpose_grant",
            target_id=grant_id,
            status="complete",
            started_at=start["started_at"],
            completed_components=["synthetic_pg_cleanup"],
            failed_components=[],
        )
        history = ledger.list_cleanup_attempts(
            "ledger-tenant-a", target_type="purpose_grant", target_id=grant_id
        )
        assert len(history) == 1 and history[0]["status"] == "complete"
        assert ledger.list_cleanup_attempts(
            "ledger-tenant-b", target_type="purpose_grant", target_id=grant_id
        ) == []
        with ledger.database.connect("ledger-tenant-b") as connection:
            assert connection.execute(
                "SELECT attempt_id FROM purpose_withdrawal_cleanup_attempts "
                "WHERE tenant_id = ? AND attempt_id = ?",
                ("ledger-tenant-a", start["attempt_id"]),
            ).fetchall() == []
        with pytest.raises(Exception, match="requires a matching start event"):
            with ledger.database.connect("ledger-tenant-a") as connection:
                connection.execute(
                    "INSERT INTO purpose_withdrawal_cleanup_attempts "
                    "(tenant_id,attempt_id,event_type,target_type,target_id,schema_revision,status,"
                    "started_at,completed_at,completed_components_json,failed_components_json,result_sha256) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        "ledger-tenant-a", uuid4().hex, "finished", "purpose_grant", grant_id,
                        "b8c5d7a2e641", "complete", datetime.now(timezone.utc).isoformat(),
                        datetime.now(timezone.utc).isoformat(), '["synthetic_pg_cleanup"]',
                        "[]", "c" * 64,
                    ),
                )
        with pytest.raises(Exception, match="matching purpose-grant withdrawal"):
            with ledger.database.connect("ledger-tenant-a") as connection:
                connection.execute(
                    "INSERT INTO purpose_withdrawal_cleanup_attempts "
                    "(tenant_id,attempt_id,event_type,target_type,target_id,schema_revision,status,"
                    "started_at,completed_at,completed_components_json,failed_components_json,result_sha256) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        "ledger-tenant-a", uuid4().hex, "started", "purpose_grant",
                        uuid4().hex, "b8c5d7a2e641", "running",
                        datetime.now(timezone.utc).isoformat(), None, "[]", "[]", "d" * 64,
                    ),
                )
        with pytest.raises(Exception, match="matching source-family withdrawal"):
            with ledger.database.connect("ledger-tenant-a") as connection:
                connection.execute(
                    "INSERT INTO purpose_withdrawal_cleanup_attempts "
                    "(tenant_id,attempt_id,event_type,target_type,target_id,schema_revision,status,"
                    "started_at,completed_at,completed_components_json,failed_components_json,result_sha256) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        "ledger-tenant-a", uuid4().hex, "started", "source_family",
                        "unwithdrawn-family", "b8c5d7a2e641", "running",
                        datetime.now(timezone.utc).isoformat(), None, "[]", "[]", "e" * 64,
                    ),
                )

        with pytest.raises(Exception, match="matching purpose-grant withdrawal"):
            with ledger.database.connect("ledger-tenant-b") as connection:
                connection.execute(
                    "INSERT INTO purpose_withdrawal_cleanup_attempts "
                    "(tenant_id,attempt_id,event_type,target_type,target_id,schema_revision,status,"
                    "started_at,completed_at,completed_components_json,failed_components_json,result_sha256) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        "ledger-tenant-a", uuid4().hex, "started", "purpose_grant", grant_id,
                        "a7c3e91b5d20", "running", datetime.now(timezone.utc).isoformat(),
                        None, "[]", "[]", "b" * 64,
                    ),
                )
        mutations = (
            (
                "UPDATE purpose_withdrawal_cleanup_attempts SET status = ? "
                "WHERE tenant_id = ? AND attempt_id = ? AND event_type = 'finished'",
                ("review_required", "ledger-tenant-a", start["attempt_id"]),
            ),
            (
                "DELETE FROM purpose_withdrawal_cleanup_attempts "
                "WHERE tenant_id = ? AND attempt_id = ? AND event_type = 'finished'",
                ("ledger-tenant-a", start["attempt_id"]),
            ),
        )
        for statement, parameters in mutations:
            with pytest.raises(Exception):
                with ledger.database.connect("ledger-tenant-a") as connection:
                    connection.execute(statement, parameters)

        with psycopg.connect(admin_dsn) as admin:
            assert admin.execute(
                "SELECT relrowsecurity, relforcerowsecurity FROM pg_class "
                "WHERE oid = 'purpose_withdrawal_cleanup_attempts'::regclass"
            ).fetchone() == (True, True)
            assert admin.execute(
                "SELECT EXISTS (SELECT 1 FROM pg_policies "
                "WHERE tablename = 'purpose_withdrawal_cleanup_attempts' "
                "AND policyname = 'tenant_isolation')"
            ).fetchone()[0] is True
    finally:
        ledger.database.engine.dispose()
        with psycopg.connect(admin_dsn, autocommit=True) as admin:
            admin.execute(f'DROP OWNED BY "{role}"')
            admin.execute(f'DROP ROLE IF EXISTS "{role}"')
