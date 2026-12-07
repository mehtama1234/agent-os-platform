"""Owner-run, tenant-scoped purge for expired study and derived evidence.

The default mode is a dry run. Pass --apply only from the approved operations
job after reviewing its output. This command does not delete backups or copies
outside application stores. VaultOps intent cleanup preserves replay tombstones
and cumulative charge-cap state.
"""

from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path

from apps.api.purpose_consent import PurposeConsentLedger, purpose_consent_uses
from apps.api.citedesk_evidence import CiteDeskEvidenceStore
from apps.api.vaultops_releases import (
    purge_expired_release_evaluations,
    purge_expired_release_history,
    scrub_release_artifacts_for_job,
)
from apps.api.shadow_reviews import purge_review_events
from apps.api.tito_retention import (
    purge_expired_tito_turns,
    purge_tito_turns_for_inactive_grants,
)
from apps.api.vaultops_studies import purge_expired_studies
from apps.api.telemetry import purge_legacy_study_telemetry
from packages.plane3_flywheel.retention import purge_expired_vaultops_case_exposures
from apps.api.vaultops_write_retention import (
    purge_vaultops_intents,
    purge_vaultops_recovery_attempts,
)
from packages.core.database import (
    Conflict,
    Journal,
    PilotDatabase,
    records,
    set_tenant_context,
    tito_turns,
    tito_training_job_bindings,
)
from packages.plane3_flywheel.tito_training import (
    TitoTrainingManifestIntegrityError,
    TitoTrainingSourceStore,
    resolve_vaultops_finance_outcome,
    valid_tito_training_job_binding,
)
from packages.plane3_flywheel.training_consent import TrainingInvalidationStore
from packages.plane3_flywheel.training_tombstones import (
    valid_training_job_tombstone,
)
from packages.plane1_execution.tool_dispatch import digest


def _reserve_report_file(path: Path) -> tuple[Path, int]:
    """Reserve a private report outside the checkout before a purge can run."""
    resolved = path.resolve()
    repository_root = Path(__file__).resolve().parents[1]
    if resolved.is_relative_to(repository_root):
        raise ValueError("--report-out must be outside the repository")
    if not resolved.parent.is_dir():
        raise ValueError("--report-out parent directory must already exist")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    descriptor = os.open(resolved, flags, 0o600)
    os.fchmod(descriptor, 0o600)
    return resolved, descriptor


def _write_retention_report(descriptor: int, report: dict, *, apply: bool) -> str:
    envelope = {
        "format": "agent-os-retention-run-report/v1",
        "mode": "apply" if apply else "dry_run",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "report": report,
    }
    canonical = json.dumps(envelope, sort_keys=True, separators=(",", ":"))
    evidence_sha256 = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    envelope["evidence_sha256"] = evidence_sha256
    payload = json.dumps(envelope, sort_keys=True, separators=(",", ":")) + "\n"
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        handle.write(payload)
        handle.flush()
        os.fsync(handle.fileno())
    return evidence_sha256
from sqlalchemy import select
from packages.plane3_flywheel.vaultops_receipts import VaultOpsReceiptStore
from packages.plane3_flywheel.retention import purge_expired_trajectory_artifacts
from packages.plane3_flywheel.retention import purge_expired_integrity_receipts
from packages.plane3_flywheel.retention import purge_expired_forgeproof_bundles
from packages.plane3_flywheel.retention import (
    purge_expired_product_artifacts,
    purge_closed_loop_outcome_evidence,
    purge_purpose_bound_runs,
)


async def scrub_inactive_tito_training_jobs(
    journal,
    tenant_id: str,
    source_store: TitoTrainingSourceStore,
    ledger: PurposeConsentLedger,
    invalidations: TrainingInvalidationStore,
    *,
    finance_adjudicators: dict[str, list[str]],
    blind_reviewers: dict[str, list[str]],
    turn_retention_days: int | None,
    now: datetime,
    apply: bool,
) -> dict:
    """Scrub jobs whose TITO source or outcome failed retention-time revalidation."""
    async with journal.engine.connect() as connection:
        await set_tenant_context(connection, tenant_id)
        rows = (await connection.execute(
            select(records.c.id, records.c.revision, records.c.document).where(
                records.c.tenant == tenant_id,
                records.c.id.like("job-%"),
            )
        )).all()
        registered_job_ids = (
            await connection.execute(
                select(tito_training_job_bindings.c.job_id).where(
                    tito_training_job_bindings.c.tenant_id == tenant_id,
                )
            )
        ).scalars().all()

    candidates = []
    release_retry_candidates = []
    needs_review = 0
    review_job_ids: set[tuple[str, str]] = set()

    def mark_review(job_key: str) -> None:
        nonlocal needs_review
        needs_review += 1
        review_job_ids.add((tenant_id, job_key))

    present_job_keys = {row.id for row in rows}
    for job_id in registered_job_ids:
        if "job-" + job_id not in present_job_keys:
            mark_review("job-" + job_id)

    for row in rows:
        job = row.document
        if not isinstance(job, dict):
            mark_review(row.id)
            continue
        if "payload_purged" in job and type(job.get("payload_purged")) is not bool:
            mark_review(row.id)
            continue
        if job.get("payload_purged"):
            if not valid_training_job_tombstone(
                job,
                tenant_id=tenant_id,
                job_id=row.id.removeprefix("job-"),
            ):
                mark_review(row.id)
            if (
                type(job.get("release_cleanup_version")) is not int
                or job.get("release_cleanup_version") != 1
            ):
                job_id = job.get("job_id")
                if not isinstance(job_id, str) or not job_id:
                    job_id = row.id.removeprefix("job-")
                if isinstance(job_id, str) and job_id:
                    release_retry_candidates.append(
                        (row.id, job_id, row.revision, job)
                    )
                else:
                    mark_review(row.id)
            continue
        source_manifest = job.get("source_manifest")
        if not isinstance(source_manifest, list):
            # A TITO-admitted job always has a source manifest. The durable
            # request digest identifies that admission path if the manifest
            # itself has been removed or replaced with a malformed value.
            # Preserve it for owner review instead of silently treating it as
            # an unrelated non-TITO job.
            if "source_manifest" in job or isinstance(job.get("request_digest"), str):
                mark_review(row.id)
            continue
        if any(not isinstance(source, dict) for source in source_manifest):
            mark_review(row.id)
            continue
        tito_sources = [
            source for source in source_manifest
            if source.get("source_kind") == "tito_manifest"
        ]
        has_tito_context = bool(tito_sources) or any(
            field in job for field in (
                "tito_training_use", "tito_training_binding_sha256"
            )
        )
        if has_tito_context and not valid_tito_training_job_binding(job):
            mark_review(row.id)
            continue
        if not await asyncio.to_thread(
            source_store.job_binding_matches,
            tenant_id=tenant_id,
            job_id=job.get("job_id", row.id.removeprefix("job-")),
            job_document=job,
        ):
            mark_review(row.id)
            continue
        if not tito_sources:
            continue
        stale = []
        outcome_needs_review = False
        for source in tito_sources:
            manifest_id = source.get("manifest_id") or source.get("source_id")
            if not isinstance(manifest_id, str):
                stale.append((source, "tito_source_binding_invalid"))
                continue
            try:
                manifest = source_store.get(
                    tenant_id=tenant_id, manifest_id=manifest_id
                )
            except TitoTrainingManifestIntegrityError:
                outcome_needs_review = True
                continue
            if manifest is None:
                stale.append((source, "tito_source_retention_expired"))
                continue
            if (manifest.authorization_sha256 != source.get("source_sha256")
                    or manifest.authorization_sha256 != source.get("authorization_sha256")
                    or manifest.training_grant_id != source.get("training_grant_id")
                    or manifest.retention_grant_id != source.get("retention_grant_id")
                    or manifest.outcome.verifier_receipt_sha256
                    != source.get("outcome_receipt_sha256")
                    or manifest.source_family_id != source.get("source_family_id")
                    or manifest.source_family_registration_sha256
                    != source.get("source_family_registration_sha256")
                    or [turn.model_dump(mode="json") for turn in manifest.turns]
                    != source.get("turns")
                    or sorted({grant_id for turn in manifest.turns
                               for grant_id in turn.capture_grant_ids})
                    != source.get("capture_grant_ids")):
                stale.append((source, "tito_source_binding_invalid"))
                continue
            if manifest.retention_until.astimezone(timezone.utc) <= now:
                stale.append((source, "tito_source_retention_expired"))
                continue
            if turn_retention_days is not None:
                expired_turn = False
                malformed_turn_time = False
                with source_store.database.connect(tenant_id) as sync_connection:
                    for turn in manifest.turns:
                        turn_row = sync_connection.execute(
                            select(
                                tito_turns.c.captured_at,
                                tito_turns.c.purged_at,
                            ).where(
                                tito_turns.c.tenant_id == tenant_id,
                                tito_turns.c.run_id == turn.run_id,
                                tito_turns.c.turn_index == turn.turn_index,
                            )
                        ).fetchone()
                        if turn_row is None or turn_row[1] is not None:
                            expired_turn = True
                            break
                        try:
                            captured_at = datetime.fromisoformat(turn_row[0])
                        except (TypeError, ValueError):
                            malformed_turn_time = True
                            break
                        if captured_at.tzinfo is None or captured_at.utcoffset() is None:
                            malformed_turn_time = True
                            break
                        if captured_at.astimezone(timezone.utc) <= now - timedelta(
                            days=turn_retention_days
                        ):
                            expired_turn = True
                            break
                if malformed_turn_time:
                    outcome_needs_review = True
                    continue
                if expired_turn:
                    stale.append((source, "tito_turn_retention_expired"))
                    continue

            def verify_outcome(reference):
                with source_store.database.connect(tenant_id) as sync_connection:
                    resolved = resolve_vaultops_finance_outcome(
                        sync_connection,
                        manifest,
                        finance_adjudicators=finance_adjudicators,
                        blind_reviewers=blind_reviewers,
                    )
                return bool(
                    resolved
                    and reference == manifest.outcome
                    and resolved.get("outcome") == "verified"
                )

            reviewer_maps_configured = (
                tenant_id in finance_adjudicators
                and bool(finance_adjudicators.get(tenant_id))
                and tenant_id in blind_reviewers
                and bool(blind_reviewers.get(tenant_id))
            )
            if reviewer_maps_configured:
                authorized = source_store.validate_for_preparation(
                    manifest,
                    ledger=ledger,
                    verify_outcome=verify_outcome,
                )
            else:
                # Missing owner role maps cannot establish whether a current
                # outcome receipt is valid. Preserve it for review; don't turn
                # an unavailable verifier into a destructive purge decision.
                authorized = source_store.validate_for_preparation(
                    manifest,
                    ledger=ledger,
                    verify_outcome=lambda _reference: True,
                )
                outcome_needs_review = True
            if not authorized:
                stale.append((source, "tito_auth_inactive"))
                continue

            use_ids = source.get("purpose_use_receipt_ids")
            snapshot_sha256 = source.get("training_use_snapshot_sha256")
            expected_grants = {
                manifest.training_grant_id,
                manifest.retention_grant_id,
                *(grant_id for turn in manifest.turns
                  for grant_id in turn.capture_grant_ids),
            }
            if (not isinstance(use_ids, list) or not use_ids
                    or any(not isinstance(use_id, str) for use_id in use_ids)
                    or len(set(use_ids)) != len(use_ids)
                    or not isinstance(snapshot_sha256, str)):
                stale.append((source, "training_use_receipt_missing"))
                continue
            with source_store.database.connect(tenant_id) as sync_connection:
                use_rows = sync_connection.execute(
                    select(
                        purpose_consent_uses.c.use_id,
                        purpose_consent_uses.c.grant_id,
                        purpose_consent_uses.c.source_family_id,
                        purpose_consent_uses.c.operation,
                        purpose_consent_uses.c.snapshot_sha256,
                        purpose_consent_uses.c.retention_until,
                    ).where(
                        purpose_consent_uses.c.tenant_id == tenant_id,
                        purpose_consent_uses.c.use_id.in_(use_ids),
                    )
                ).fetchall()
            def use_receipt_expired(value: str) -> bool:
                try:
                    deadline = datetime.fromisoformat(value)
                except (TypeError, ValueError):
                    return True
                return (
                    deadline.tzinfo is None
                    or deadline.utcoffset() is None
                    or deadline.astimezone(timezone.utc) <= datetime.now(timezone.utc)
                )

            if (len(use_rows) != len(use_ids)
                    or {use[0] for use in use_rows} != set(use_ids)
                    or {use[1] for use in use_rows} != expected_grants
                    or any(use[2] != manifest.source_family_id
                           or use[3] != "training.tito_manifest"
                           or use[4] != snapshot_sha256
                           or use_receipt_expired(use[5])
                           for use in use_rows)):
                stale.append((source, "training_use_receipt_invalid"))

        if stale:
            job_id = job.get("job_id", row.id.removeprefix("job-"))
            if not isinstance(job_id, str) or not job_id:
                mark_review(row.id)
                continue
            candidates.append((tenant_id, row.id, job_id, row.revision, job, stale))
        elif outcome_needs_review:
            mark_review(row.id)

    scrubbed = 0
    release_reconciled = 0
    if apply:
        for _tenant, key, job_id, revision, job, stale in candidates:
            sources = [source for source in job.get("source_manifest", [])
                       if isinstance(source, dict)]
            stale_reasons = {id(source): reason for source, reason in stale}
            try:
                for source in sources:
                    if not all(
                        isinstance(source.get(field), str) and source.get(field)
                        for field in ("run_id", "source_sha256", "training_grant_id")
                    ):
                        raise ValueError("job source cannot be safely invalidated")
                    invalidations.record(
                        tenant_id,
                        job,
                        source,
                        stale_reasons.get(id(source), "derived_checkpoint_purged"),
                    )
                checkpoint = job.get("checkpoint") or {}
                checkpoint_ref = checkpoint.get("checkpoint_id") or checkpoint.get("path")
                tombstone = {
                    "job_id": job_id,
                    "tenant_id": tenant_id,
                    "status": "revoked",
                    "availability": "revoked",
                    "checkpoint": None,
                    "payload_purged": True,
                    "payload_purged_at": datetime.now(timezone.utc).isoformat(),
                    "purge_reason_code": "tito_source_inactive",
                    "source_bindings_sha256": digest(sorted(
                        (str(source.get("run_id", "")),
                         str(source.get("source_sha256", "")),
                         str(source.get("training_grant_id", "")))
                        for source in sources
                    )),
                    "checkpoint_sha256": digest(checkpoint_ref) if checkpoint_ref else None,
                    "release_cleanup_version": None,
                    "application_payload_erased": True,
                    "external_checkpoint_deletion": "not_verified",
                }
                # Scrub dependent releases first. If that step partially fails,
                # the job stays visible to the next owner sweep and can retry;
                # tombstoning the job first would make a later pass skip it.
                await scrub_release_artifacts_for_job(
                    journal, tenant_id, job_id, "tito_source_inactive"
                )
                tombstone["release_artifacts_scrubbed_at"] = (
                    datetime.now(timezone.utc).isoformat()
                )
                tombstone["release_cleanup_version"] = 1
                try:
                    await journal.save(tenant_id, key, revision, tombstone)
                except Conflict:
                    current = await journal.load(tenant_id, key)
                    if (
                        current
                        and isinstance(current[1], dict)
                        and current[1].get("payload_purged") is True
                        and valid_training_job_tombstone(
                            current[1],
                            tenant_id=tenant_id,
                            job_id=row.id.removeprefix("job-"),
                        )
                        and type(
                            current[1].get("release_cleanup_version")
                        ) is int
                        and current[1].get("release_cleanup_version") == 1
                    ):
                        continue
                    raise
                scrubbed += 1
            except Exception:
                mark_review(key)

        for key, job_id, revision, job in release_retry_candidates:
            try:
                reason = job.get("purge_reason_code")
                if not isinstance(reason, str) or not reason or len(reason) > 32:
                    reason = "revoked_training_job"
                await scrub_release_artifacts_for_job(
                    journal, tenant_id, job_id, reason
                )
                reconciled = dict(job)
                reconciled["release_artifacts_scrubbed_at"] = (
                    datetime.now(timezone.utc).isoformat()
                )
                reconciled["release_cleanup_version"] = 1
                try:
                    await journal.save(tenant_id, key, revision, reconciled)
                except Conflict:
                    current = await journal.load(tenant_id, key)
                    if (
                        current
                        and isinstance(current[1], dict)
                        and valid_training_job_tombstone(
                            current[1], tenant_id=tenant_id, job_id=job_id
                        )
                        and type(
                            current[1].get("release_cleanup_version")
                        ) is int
                        and current[1].get("release_cleanup_version") == 1
                    ):
                        continue
                    raise
                release_reconciled += 1
            except Exception:
                mark_review(key)

    candidate_ids = sorted(
        [(tenant, job_id) for tenant, _key, job_id, *_ in candidates]
        + [(tenant_id, job_id) for _key, job_id, *_ in release_retry_candidates]
    )
    return {
        "status": "review_required" if needs_review else
                  "purged" if apply and (scrubbed or release_reconciled) else
                  "clean" if apply else "dry_run_complete",
        "candidate_jobs": len(candidates),
        "release_retry_candidates": len(release_retry_candidates),
        "jobs_scrubbed": scrubbed,
        "release_artifacts_reconciled": release_reconciled,
        "needs_review": needs_review,
        "review_job_ids_sha256": digest(sorted(review_job_ids)),
        "candidate_job_ids_sha256": digest(candidate_ids),
    }


async def run_purge(
    database_url: str,
    tenant_ids: list[str],
    *,
    apply: bool,
    review_event_retention_days: dict[str, int] | None = None,
    tito_turn_retention_days: dict[str, int] | None = None,
    forgeproof_retention_days: dict[str, int] | None = None,
    product_artifact_retention_days: dict[str, int] | None = None,
    closed_loop_outcome_retention_days: dict[str, int] | None = None,
    legacy_study_telemetry_retention_days: dict[str, int] | None = None,
    vaultops_recovery_retention_days: dict[str, int] | None = None,
    vaultops_intent_retention_days: dict[str, int] | None = None,
    vaultops_case_exposure_retention_days: dict[str, int] | None = None,
    vaultops_release_retention_days: dict[str, int] | None = None,
    vaultops_routing_history_retention_days: dict[str, int] | None = None,
    purpose_withdrawal_cleanup_retention_days: dict[str, int] | None = None,
) -> dict:
    journal = Journal(database_url)
    tito_training_sources = TitoTrainingSourceStore(PilotDatabase(database_url))
    training_invalidations = TrainingInvalidationStore(database_url)
    purpose_withdrawal_cleanup_retention_days = purpose_withdrawal_cleanup_retention_days or {}
    purpose_consents = PurposeConsentLedger(
        database_url, cleanup_retention_days=purpose_withdrawal_cleanup_retention_days
    )
    citedesk_artifact_key = os.environ.get("CITEDESK_ARTIFACT_KEY")
    citedesk_evidence = None
    citedesk_evidence_error = None
    try:
        citedesk_evidence = CiteDeskEvidenceStore(
            database_url, citedesk_artifact_key, purpose_consents
        )
    except Exception as exc:
        citedesk_evidence_error = type(exc).__name__
    receipts = VaultOpsReceiptStore(journal.engine)
    review_event_retention_days = review_event_retention_days or {}
    tito_turn_retention_days = tito_turn_retention_days or {}
    forgeproof_retention_days = forgeproof_retention_days or {}
    product_artifact_retention_days = product_artifact_retention_days or {}
    closed_loop_outcome_retention_days = closed_loop_outcome_retention_days or {}
    legacy_study_telemetry_retention_days = legacy_study_telemetry_retention_days or {}
    vaultops_recovery_retention_days = vaultops_recovery_retention_days or {}
    vaultops_intent_retention_days = vaultops_intent_retention_days or {}
    vaultops_case_exposure_retention_days = vaultops_case_exposure_retention_days or {}
    vaultops_release_retention_days = vaultops_release_retention_days or {}
    vaultops_routing_history_retention_days = vaultops_routing_history_retention_days or {}
    try:
        finance_adjudicators = json.loads(
            os.environ.get("VAULTOPS_FINANCE_ADJUDICATORS", "{}")
        )
        blind_reviewers = json.loads(
            os.environ.get("VAULTOPS_STUDY_REVIEWERS", "{}")
        )
        if any(
            not isinstance(mapping, dict)
            or any(not isinstance(actors, list)
                   or not all(isinstance(actor, str) for actor in actors)
                   for actors in mapping.values())
            for mapping in (finance_adjudicators, blind_reviewers)
        ):
            raise ValueError("reviewer configuration must map tenant IDs to actor lists")
    except (json.JSONDecodeError, ValueError):
        finance_adjudicators = {}
        blind_reviewers = {}
    reports = []
    try:
        await journal.open()
        for tenant_id in sorted(set(tenant_ids)):
            try:
                report = await purge_expired_studies(
                    journal,
                    tenant_id,
                    purpose_consents=purpose_consents,
                    receipt_store=receipts,
                    apply=apply,
                )
                report["trajectory_artifacts"] = await purge_expired_trajectory_artifacts(
                    journal.engine,
                    tenant_id,
                    apply=apply,
                )
                report["integrity_receipts"] = await purge_expired_integrity_receipts(
                    journal.engine,
                    tenant_id,
                    apply=apply,
                )
                report["forgeproof_bundles"] = await purge_expired_forgeproof_bundles(
                    journal.engine,
                    tenant_id,
                    retention_days=forgeproof_retention_days.get(tenant_id),
                    apply=apply,
                )
                report["product_artifacts"] = await purge_expired_product_artifacts(
                    journal.engine,
                    tenant_id,
                    retention_days=product_artifact_retention_days.get(tenant_id),
                    apply=apply,
                )
                report["purpose_bound_runs"] = await purge_purpose_bound_runs(
                    journal.engine,
                    tenant_id,
                    apply=apply,
                )
                report["vaultops_release_evaluations"] = (
                    await purge_expired_release_evaluations(
                        journal.engine,
                        tenant_id,
                        retention_days=vaultops_release_retention_days.get(tenant_id),
                        apply=apply,
                    )
                )
                report["vaultops_routing_history"] = await purge_expired_release_history(
                    journal.engine,
                    tenant_id,
                    retention_days=vaultops_routing_history_retention_days.get(tenant_id),
                    apply=apply,
                )
                if citedesk_evidence_error:
                    report["citedesk_evidence_expired"] = {
                        "status": "review_required",
                        "error": citedesk_evidence_error,
                    }
                    report["citedesk_evidence_inactive_grants"] = {
                        "status": "review_required",
                        "error": citedesk_evidence_error,
                    }
                elif citedesk_evidence is None:
                    report["citedesk_evidence_expired"] = {
                        "status": "not_configured",
                        "detail": "CiteDesk evidence database is not configured",
                    }
                    report["citedesk_evidence_inactive_grants"] = {
                        "status": "not_configured",
                        "detail": "CiteDesk evidence database is not configured",
                    }
                else:
                    for name, result in (
                        (
                            "citedesk_evidence_expired",
                            citedesk_evidence.purge_expired(tenant_id, apply=apply),
                        ),
                        (
                            "citedesk_evidence_inactive_grants",
                            citedesk_evidence.purge_inactive_grants(
                                tenant_id, apply=apply
                            ),
                        ),
                    ):
                        result["encryption_available"] = citedesk_evidence.encryption_ready
                        report[name] = result
                report["vaultops_case_exposures"] = (
                    await purge_expired_vaultops_case_exposures(
                        journal.engine,
                        tenant_id,
                        retention_days=vaultops_case_exposure_retention_days.get(tenant_id),
                        apply=apply,
                    )
                )
                report["closed_loop_outcome_evidence"] = await purge_closed_loop_outcome_evidence(
                    journal.engine,
                    tenant_id,
                    retention_days=closed_loop_outcome_retention_days.get(tenant_id),
                    apply=apply,
                )
                legacy_telemetry_retention = legacy_study_telemetry_retention_days.get(tenant_id)
                report["legacy_study_telemetry"] = await purge_legacy_study_telemetry(
                    journal.engine,
                    tenant_id,
                    retention_days=legacy_telemetry_retention,
                    apply=apply,
                )
                retention_days = review_event_retention_days.get(tenant_id)
                if retention_days is None:
                    report["legacy_shadow_audit"] = {
                        "status": "not_configured",
                        "detail": "Tenant-specific audit retention is required",
                    }
                elif type(retention_days) is not int or not 1 <= retention_days <= 36500:
                    report["legacy_shadow_audit"] = {
                        "status": "review_required",
                        "error": "invalid_retention_days",
                    }
                else:
                    cutoff = datetime.now(timezone.utc) - timedelta(days=retention_days)
                    report["legacy_shadow_audit"] = await purge_review_events(
                        journal.engine,
                        tenant_id,
                        before=cutoff,
                        apply=apply,
                    )
                retention_now = datetime.now(timezone.utc)
                tito_retention = tito_turn_retention_days.get(tenant_id)
                report["tito_training_jobs"] = await scrub_inactive_tito_training_jobs(
                    journal,
                    tenant_id,
                    tito_training_sources,
                    purpose_consents,
                    training_invalidations,
                    finance_adjudicators=finance_adjudicators,
                    blind_reviewers=blind_reviewers,
                    turn_retention_days=(
                        tito_retention
                        if type(tito_retention) is int and 1 <= tito_retention <= 36500
                        else None
                    ),
                    now=retention_now,
                    apply=apply,
                )
                # Scrub dependent jobs and release artifacts before removing
                # expired authorization receipts that those jobs cite.
                report["purpose_use_receipts"] = purpose_consents.purge_expired_uses(
                    tenant_id,
                    now=retention_now,
                    apply=apply,
                )
                report["purpose_withdrawal_cleanup_history"] = purpose_consents.purge_expired_cleanup_attempts(
                    tenant_id, now=retention_now, apply=apply
                )
                hold_tito_purges = (
                    apply and report["tito_training_jobs"]["status"] == "review_required"
                )
                if hold_tito_purges:
                    held = {
                        "status": "blocked_by_training_job_review",
                        "mode": "apply",
                        "detail": "TITO source deletion is held until dependent job and release cleanup completes",
                    }
                    report["tito_turn_payloads"] = held
                    report["tito_inactive_grant_payloads"] = held
                    report["tito_training_source_manifests"] = held
                    report["tito_training_inactive_grants"] = held
                else:
                    # Inspect and remove source manifests only after dependent
                    # jobs are scrubbed, but before capture payloads disappear.
                    report["tito_training_source_manifests"] = (
                        tito_training_sources.purge_expired(
                            tenant_id=tenant_id,
                            now=retention_now,
                            apply=apply,
                        )
                    )
                    report["tito_training_inactive_grants"] = (
                        tito_training_sources.purge_for_inactive_grants(
                            tenant_id=tenant_id,
                            ledger=purpose_consents,
                            now=retention_now,
                            apply=apply,
                        )
                    )
                    source_review = (
                        report["tito_training_source_manifests"].get("status")
                        == "review_required"
                        or report["tito_training_inactive_grants"].get("status")
                        == "review_required"
                    )
                    hold_capture_purges = apply and source_review
                    if hold_capture_purges:
                        held = {
                            "status": "blocked_by_training_source_review",
                            "mode": "apply",
                            "detail": "Capture deletion is held until source-manifest lineage review completes",
                        }
                        report["tito_turn_payloads"] = held
                        report["tito_inactive_grant_payloads"] = held
                    else:
                        if tito_retention is None:
                            report["tito_turn_payloads"] = {
                                "status": "not_configured",
                                "detail": "Tenant-specific token-exact payload retention is required",
                            }
                        else:
                            try:
                                report["tito_turn_payloads"] = await purge_expired_tito_turns(
                                    journal.engine,
                                    tenant_id,
                                    tito_retention,
                                    now=retention_now,
                                    apply=apply,
                                )
                            except ValueError:
                                report["tito_turn_payloads"] = {
                                    "status": "review_required",
                                    "error": "invalid_retention_days",
                                }
                        report["tito_inactive_grant_payloads"] = (
                            await purge_tito_turns_for_inactive_grants(
                                journal.engine,
                                tenant_id,
                                purpose_consents,
                                now=retention_now,
                                apply=apply,
                            )
                        )
                recovery_retention = vaultops_recovery_retention_days.get(tenant_id)
                if recovery_retention is None:
                    report["vaultops_recovery_attempts"] = {
                        "status": "not_configured",
                        "detail": "Tenant-specific recovery telemetry retention is required",
                    }
                else:
                    report["vaultops_recovery_attempts"] = (
                        await purge_vaultops_recovery_attempts(
                            journal.engine,
                            tenant_id,
                            retention_days=recovery_retention,
                            apply=apply,
                        )
                    )
                intent_retention = vaultops_intent_retention_days.get(tenant_id)
                if intent_retention is None:
                    report["vaultops_intents"] = {
                        "status": "not_configured",
                        "detail": "Tenant-specific intent payload retention is required",
                    }
                else:
                    report["vaultops_intents"] = await purge_vaultops_intents(
                        journal.engine,
                        tenant_id,
                        retention_days=intent_retention,
                        apply=apply,
                    )
                reports.append(report)
            except Exception as exc:
                # Do not include database URLs, credentials, or row content in output.
                reports.append({"tenant_id": tenant_id, "error": type(exc).__name__})
    finally:
        await journal.engine.dispose()
    failed = any("error" in report for report in reports)
    review_required = any(
        report.get("invalid_or_missing_deadline", 0)
        or report.get("consent_check_errors", 0)
        or report.get("changed_during_purge", 0)
        or report.get("trajectory_artifacts", {}).get("status") == "review_required"
        or report.get("integrity_receipts", {}).get("status") == "review_required"
        or report.get("forgeproof_bundles", {}).get("status") == "review_required"
        or report.get("forgeproof_bundles", {}).get("lineage_review", {}).get("status")
        == "review_required"
        or report.get("product_artifacts", {}).get("missing_policy", 0) > 0
        or report.get("product_artifacts", {}).get("invalid_deadline_or_created_at", 0) > 0
        or report.get("product_artifacts", {}).get("lineage_review", {}).get("status")
        == "review_required"
        or report.get("purpose_bound_runs", {}).get("status") == "review_required"
        or report.get("vaultops_release_evaluations", {}).get("status")
        in {"review_required", "not_configured"}
        or report.get("vaultops_routing_history", {}).get("status")
        in {"review_required", "not_configured"}
        or report.get("citedesk_evidence_expired", {}).get("status")
        in {"review_required", "not_configured"}
        or report.get("citedesk_evidence_inactive_grants", {}).get("status")
        in {"review_required", "not_configured"}
        or report.get("vaultops_case_exposures", {}).get("status")
        in {"review_required", "not_configured"}
        or report.get("closed_loop_outcome_evidence", {}).get("status")
        in {"review_required", "not_configured"}
        or report.get("legacy_study_telemetry", {}).get("status")
        in {"review_required", "not_configured"}
        or report.get("legacy_shadow_audit", {}).get("status")
        in {"review_required", "not_configured"}
        or report.get("tito_turn_payloads", {}).get("status")
        in {"review_required", "not_configured"}
        or report.get("tito_inactive_grant_payloads", {}).get("status")
        == "review_required"
        or report.get("tito_training_source_manifests", {}).get("status")
        == "review_required"
        or report.get("tito_training_inactive_grants", {}).get("status")
        == "review_required"
        or report.get("tito_training_jobs", {}).get("status")
        == "review_required"
        or report.get("purpose_use_receipts", {}).get("status")
        == "review_required"
        or report.get("purpose_withdrawal_cleanup_history", {}).get("status")
        == "review_required"
        or report.get("vaultops_recovery_attempts", {}).get("status")
        in {"review_required", "not_configured"}
        or report.get("vaultops_intents", {}).get("status")
        in {"review_required", "not_configured"}
        for report in reports
    )
    return {
        "format": "vaultops-retention-purge/v1",
        "scope": [
            "tenant run_journal keys with prefix blind-study-",
            "expired trajectory manifests and dependent split payloads, scrubbed to no-reuse tombstones",
            "expired trajectory integrity receipts deleted to hash-only immutable tombstones",
            "expired ForgeProof bundles deleted to hash-only immutable tombstones",
            "legacy ForgeProof deadlines assigned only from explicit tenant retention policy",
            "ForgeProof bundles with source-linkage fields but missing exact v2 grant bindings listed for protected owner review",
            "expired Closed-Loop and Fast-Loop product artifacts deleted to immutable hash tombstones",
            "generic source-bound run payloads purged after exact family/grant withdrawal or retention expiry, with digest tombstones",
            "expired or inactive-grant CiteDesk ciphertext scrubbed to existing evidence tombstones; candidate and deletion identities are digest-only in the report",
            "legacy product artifact deadlines assigned only from explicit tenant retention policy",
            "Closed-Loop cycles with missing or malformed family bindings listed for protected owner review",
            "Closed-Loop outcome evidence purged to immutable digest tombstones after an approved per-tenant horizon or exact grant/family revocation",
            "tenant vaultops_review_events rows older than an explicitly configured per-tenant cutoff",
            "expired tenant TITO turns scrubbed to no-resample tombstones using an explicit per-tenant cutoff",
            "TITO turn/provider payloads scrubbed when exact inference, provider-processing, or retention grants are withdrawn or expired",
            "unbound or malformed TITO purpose lineage listed for review and left untouched",
            "TITO-derived training jobs and local release artifacts scrubbed when exact source authorization, purpose-use receipts, outcome verification, or retention expires",
            "expired purpose-use authorization receipts purged only after dependent TITO training jobs and releases have been scrubbed",
            "expired, integrity-checked completed cleanup-event pairs purged only under explicit per-tenant policy and retained as immutable digest-only tombstones; legacy and unresolved attempts remain",
            "TITO jobs whose finance outcome cannot be revalidated because owner reviewer maps are missing are reported for review and preserved",
            "successful local provider-call response payloads linked to expired TITO turns by exact upstream request ID",
            "unbound legacy VaultOps telemetry totals older than an explicit per-tenant horizon from migration time",
            "terminal VaultOps recovery-attempt telemetry older than an explicit per-tenant horizon",
            "terminal VaultOps intent payloads older than an explicit per-tenant horizon, replaced with no-replay identity tombstones while charge-cap counters are preserved",
            "tenant VaultOps case exposure reservations older than an explicit per-tenant horizon; after expiry the no-resample reservation is removed",
            "terminal VaultOps release evaluations older than an explicit per-tenant horizon are compacted to no-reuse tombstones; active releases and pending evaluations remain reviewable",
            "VaultOps routing history events older than an explicit per-tenant horizon are removed while request IDs remain as hash-only no-reuse tombstones; malformed metadata remains for review",
        ],
        "excluded_scope": [
            "other run_journal keys and application tables",
            "upstream provider systems, backups, logs, and operator exports",
        ],
        "status_applies_to_scope_only": True,
        "run_at": datetime.now(timezone.utc).isoformat(),
        "mode": "apply" if apply else "dry_run",
        "status": (
            "partial_failure"
            if failed
            else "review_required"
            if review_required
            else "complete"
        ),
        "tenants": reports,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--report-out",
        type=Path,
        help=(
            "Write the run report to a new mode-0600 file outside the repository. "
            "The destination is reserved before any --apply purge begins."
        ),
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Scrub expired and inactive-grant study/trajectory/TITO payloads and delete expired receipts plus configured audit events. Without this flag, only report candidates.",
    )
    parser.add_argument(
        "--review-event-retention-days",
        action="append",
        metavar="TENANT=DAYS",
        help=(
            "Approved per-tenant retention for legacy shadow audit events; may be repeated. "
            "Without a tenant value, that audit store is reported as not configured."
        ),
    )
    parser.add_argument(
        "--purpose-withdrawal-cleanup-retention-days", action="append", metavar="TENANT=DAYS",
        help="Owner-approved per-tenant cleanup audit horizon; must match API PURPOSE_WITHDRAWAL_CLEANUP_RETENTION_DAYS.",
    )
    parser.add_argument(
        "--tito-turn-retention-days",
        action="append",
        metavar="TENANT=DAYS",
        help=(
            "Approved per-tenant retention for token-exact TITO turn payloads; may be repeated. "
            "The payload is scrubbed while the run/turn key and completion intent remain to prevent resampling."
        ),
    )
    parser.add_argument(
        "--product-artifact-retention-days",
        action="append",
        metavar="TENANT=DAYS",
        help="Approved tenant retention for Closed-Loop and Fast-Loop artifacts; may be repeated.",
    )
    parser.add_argument(
        "--closed-loop-outcome-retention-days",
        action="append",
        metavar="TENANT=DAYS",
        help="Approved per-tenant horizon for Closed-Loop outcome evidence; withdrawn or expired exact grants purge immediately.",
    )
    parser.add_argument(
        "--legacy-study-telemetry-retention-days",
        action="append",
        metavar="TENANT=DAYS",
        help=(
            "Approved per-tenant horizon for unbound legacy telemetry, measured from "
            "migration adoption time; may be repeated."
        ),
    )
    parser.add_argument(
        "--vaultops-recovery-retention-days",
        action="append",
        metavar="TENANT=DAYS",
        help=(
            "Approved per-tenant age horizon for terminal recovery-attempt telemetry; "
            "pending intent, idempotency, and charge-cap state is preserved."
        ),
    )
    parser.add_argument(
        "--vaultops-intent-retention-days",
        action="append",
        metavar="TENANT=DAYS",
        help="Approved per-tenant horizon for terminal VaultOps intent payloads; replay identity tombstones and charge-cap counters are retained.",
    )
    parser.add_argument(
        "--vaultops-case-exposure-retention-days",
        action="append",
        metavar="TENANT=DAYS",
        help="Approved per-tenant horizon for case-family no-resample reservations; may be repeated.",
    )
    parser.add_argument(
        "--vaultops-release-retention-days",
        action="append",
        metavar="TENANT=DAYS",
        help="Approved per-tenant horizon for terminal VaultOps release evaluations; active and pending evaluations are retained for review.",
    )
    parser.add_argument(
        "--vaultops-routing-history-retention-days",
        action="append",
        metavar="TENANT=DAYS",
        help="Approved per-tenant horizon for VaultOps routing history; request IDs remain as hash-only no-reuse tombstones.",
    )
    args = parser.parse_args()
    raw_tenants = os.getenv("AGENT_TENANT_KEYS", "")
    database_url = os.getenv("DATABASE_URL", "")
    if not database_url:
        parser.error("DATABASE_URL is required")
    try:
        audit_retention = {}
        for item in args.review_event_retention_days or []:
            tenant_id, separator, raw_days = item.partition("=")
            if not separator or not tenant_id.strip() or not raw_days.isdigit():
                parser.error("--review-event-retention-days must use TENANT=DAYS")
            if tenant_id in audit_retention:
                parser.error("--review-event-retention-days cannot repeat a tenant")
            audit_retention[tenant_id] = int(raw_days)
        cleanup_history_retention = {}
        for item in args.purpose_withdrawal_cleanup_retention_days or []:
            tenant_id, separator, raw_days = item.partition("=")
            if not separator or not tenant_id or not raw_days or not raw_days.isdigit():
                parser.error("--purpose-withdrawal-cleanup-retention-days must use TENANT=DAYS")
            if tenant_id in cleanup_history_retention:
                parser.error("--purpose-withdrawal-cleanup-retention-days cannot repeat a tenant")
            days = int(raw_days)
            if not 1 <= days <= 36500:
                parser.error("--purpose-withdrawal-cleanup-retention-days must be from 1 to 36500 days")
            cleanup_history_retention[tenant_id] = days
        tito_retention = {}
        for item in args.tito_turn_retention_days or []:
            tenant_id, separator, raw_days = item.partition("=")
            if not separator or not tenant_id.strip() or not raw_days.isdigit():
                parser.error("--tito-turn-retention-days must use TENANT=DAYS")
            if tenant_id in tito_retention:
                parser.error("--tito-turn-retention-days cannot repeat a tenant")
            tito_retention[tenant_id] = int(raw_days)
        product_retention = {}
        for item in args.product_artifact_retention_days or []:
            tenant_id, separator, raw_days = item.partition("=")
            if not separator or not tenant_id.strip() or not raw_days.isdigit():
                parser.error("--product-artifact-retention-days must use TENANT=DAYS")
            if tenant_id in product_retention:
                parser.error("--product-artifact-retention-days cannot repeat a tenant")
            product_retention[tenant_id] = int(raw_days)
        closed_loop_outcome_retention = {}
        for item in args.closed_loop_outcome_retention_days or []:
            tenant_id, separator, raw_days = item.partition("=")
            if not separator or not tenant_id.strip() or not raw_days.isdigit():
                parser.error("--closed-loop-outcome-retention-days must use TENANT=DAYS")
            if tenant_id in closed_loop_outcome_retention:
                parser.error("--closed-loop-outcome-retention-days cannot repeat a tenant")
            closed_loop_outcome_retention[tenant_id] = int(raw_days)
        legacy_telemetry_retention = {}
        for item in args.legacy_study_telemetry_retention_days or []:
            tenant_id, separator, raw_days = item.partition("=")
            if not separator or not tenant_id.strip() or not raw_days.isdigit():
                parser.error("--legacy-study-telemetry-retention-days must use TENANT=DAYS")
            if tenant_id in legacy_telemetry_retention:
                parser.error("--legacy-study-telemetry-retention-days cannot repeat a tenant")
            legacy_telemetry_retention[tenant_id] = int(raw_days)
        recovery_retention = {}
        for item in args.vaultops_recovery_retention_days or []:
            tenant_id, separator, raw_days = item.partition("=")
            if not separator or not tenant_id.strip() or not raw_days.isdigit():
                parser.error("--vaultops-recovery-retention-days must use TENANT=DAYS")
            if tenant_id in recovery_retention:
                parser.error("--vaultops-recovery-retention-days cannot repeat a tenant")
            recovery_retention[tenant_id] = int(raw_days)
        intent_retention = {}
        for item in args.vaultops_intent_retention_days or []:
            tenant_id, separator, raw_days = item.partition("=")
            if not separator or not tenant_id.strip() or not raw_days.isdigit():
                parser.error("--vaultops-intent-retention-days must use TENANT=DAYS")
            if tenant_id in intent_retention:
                parser.error("--vaultops-intent-retention-days cannot repeat a tenant")
            intent_retention[tenant_id] = int(raw_days)
        case_exposure_retention = {}
        for item in args.vaultops_case_exposure_retention_days or []:
            tenant_id, separator, raw_days = item.partition("=")
            if not separator or not tenant_id.strip() or not raw_days.isdigit():
                parser.error("--vaultops-case-exposure-retention-days must use TENANT=DAYS")
            if tenant_id in case_exposure_retention:
                parser.error("--vaultops-case-exposure-retention-days cannot repeat a tenant")
            case_exposure_retention[tenant_id] = int(raw_days)
        release_retention = {}
        for item in args.vaultops_release_retention_days or []:
            tenant_id, separator, raw_days = item.partition("=")
            if not separator or not tenant_id.strip() or not raw_days.isdigit():
                parser.error("--vaultops-release-retention-days must use TENANT=DAYS")
            if tenant_id in release_retention:
                parser.error("--vaultops-release-retention-days cannot repeat a tenant")
            release_retention[tenant_id] = int(raw_days)
        routing_history_retention = {}
        for item in args.vaultops_routing_history_retention_days or []:
            tenant_id, separator, raw_days = item.partition("=")
            if not separator or not tenant_id.strip() or not raw_days.isdigit():
                parser.error("--vaultops-routing-history-retention-days must use TENANT=DAYS")
            if tenant_id in routing_history_retention:
                parser.error("--vaultops-routing-history-retention-days cannot repeat a tenant")
            routing_history_retention[tenant_id] = int(raw_days)
        try:
            forgeproof_retention = json.loads(
                os.getenv("FORGEPROOF_RETENTION_DAYS", "{}")
            )
        except json.JSONDecodeError:
            parser.error("FORGEPROOF_RETENTION_DAYS must be valid JSON")
        if not isinstance(forgeproof_retention, dict) or any(
            not isinstance(tenant_id, str)
            or not tenant_id.strip()
            or type(days) is not int
            or not 1 <= days <= 36500
            for tenant_id, days in forgeproof_retention.items()
        ):
            parser.error(
                "FORGEPROOF_RETENTION_DAYS must map tenant IDs to integer day counts from 1 to 36500"
            )
        tenants = json.loads(raw_tenants)
    except json.JSONDecodeError:
        parser.error("AGENT_TENANT_KEYS must be valid JSON")
    if not isinstance(tenants, dict) or not tenants or any(
        not isinstance(tenant_id, str) or not tenant_id.strip()
        for tenant_id in tenants
    ):
        parser.error("AGENT_TENANT_KEYS must define at least one tenant")
    if (
        set(audit_retention) - set(tenants)
        or set(cleanup_history_retention) - set(tenants)
        or set(tito_retention) - set(tenants)
        or set(forgeproof_retention) - set(tenants)
        or set(product_retention) - set(tenants)
        or set(closed_loop_outcome_retention) - set(tenants)
        or set(legacy_telemetry_retention) - set(tenants)
        or set(recovery_retention) - set(tenants)
        or set(intent_retention) - set(tenants)
        or set(case_exposure_retention) - set(tenants)
        or set(release_retention) - set(tenants)
        or set(routing_history_retention) - set(tenants)
    ):
        parser.error(
            "retention tenant keys must exist in AGENT_TENANT_KEYS"
        )
    report_path = None
    report_descriptor = None
    if args.report_out is not None:
        try:
            report_path, report_descriptor = _reserve_report_file(args.report_out)
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
    try:
        report = asyncio.run(
            run_purge(
                database_url,
                list(tenants),
                apply=args.apply,
                review_event_retention_days=audit_retention,
                tito_turn_retention_days=tito_retention,
                forgeproof_retention_days=forgeproof_retention,
                product_artifact_retention_days=product_retention,
                closed_loop_outcome_retention_days=closed_loop_outcome_retention,
                legacy_study_telemetry_retention_days=legacy_telemetry_retention,
                vaultops_recovery_retention_days=recovery_retention,
                vaultops_intent_retention_days=intent_retention,
                vaultops_case_exposure_retention_days=case_exposure_retention,
                vaultops_release_retention_days=release_retention,
                vaultops_routing_history_retention_days=routing_history_retention,
                purpose_withdrawal_cleanup_retention_days=cleanup_history_retention,
            )
        )
    except Exception as exc:
        if report_descriptor is not None:
            try:
                evidence_sha256 = _write_retention_report(
                    report_descriptor,
                    {"status": "failed", "error_class": type(exc).__name__},
                    apply=args.apply,
                )
            except OSError:
                try:
                    os.close(report_descriptor)
                except OSError:
                    pass
                report_path.unlink(missing_ok=True)
                parser.error(
                    "retention purge failed and its protected report could not be finalized"
                )
            parser.error(
                "retention purge failed "
                f"({type(exc).__name__}); failure report evidence_sha256={evidence_sha256}"
            )
        parser.error(
            f"retention purge could not connect or verify schema ({type(exc).__name__})"
        )
    if report_descriptor is not None:
        try:
            evidence_sha256 = _write_retention_report(
                report_descriptor, report, apply=args.apply
            )
        except OSError as exc:
            report_path.unlink(missing_ok=True)
            parser.error(
                f"retention report could not be written ({type(exc).__name__})"
            )
        print(
            "retention report saved; "
            f"mode={'apply' if args.apply else 'dry_run'}; "
            f"evidence_sha256={evidence_sha256}"
        )
    else:
        print(json.dumps(report, sort_keys=True, separators=(",", ":")))
    return 2 if report["status"] != "complete" else 0


if __name__ == "__main__":
    raise SystemExit(main())
