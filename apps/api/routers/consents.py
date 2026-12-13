"""Purpose-consent grants & withdrawal cleanup router (/v1/consents/grants*)."""

from fastapi import APIRouter


def build_consents_router(
    *,
    adjudication_receipts,
    citedesk_evidence_store,
    consent_authority_errors,
    journal,
    purpose_consents,
    purpose_grantor,
    scrub_training_jobs_for_revocation,
    scrub_training_jobs_with_inactive_sources,
    tito_training_sources,
) -> APIRouter:
    from apps.api import main as _m

    CleanupHistoryChanged = _m.CleanupHistoryChanged
    ConsentPurpose = _m.ConsentPurpose
    Depends = _m.Depends
    GrantConflict = _m.GrantConflict
    HTTPException = _m.HTTPException
    InvalidGrant = _m.InvalidGrant
    PilotError = _m.PilotError
    PurposeGrantInput = _m.PurposeGrantInput
    PurposeGrantList = _m.PurposeGrantList
    PurposeGrantRecord = _m.PurposeGrantRecord
    PurposeGrantWithdrawal = _m.PurposeGrantWithdrawal
    Query = _m.Query
    Request = _m.Request
    Response = _m.Response
    WithdrawalCleanupAttemptHistory = _m.WithdrawalCleanupAttemptHistory
    closed_loop = _m.closed_loop
    datetime = _m.datetime
    forgeproof_pilot = _m.forgeproof_pilot
    hashlib = _m.hashlib
    logger = _m.logger
    purge_closed_loop_outcome_evidence = _m.purge_closed_loop_outcome_evidence
    purge_expired_studies = _m.purge_expired_studies
    purge_purpose_bound_runs = _m.purge_purpose_bound_runs
    purge_review_events_for_grant = _m.purge_review_events_for_grant
    purge_tito_turns_for_inactive_grants = _m.purge_tito_turns_for_inactive_grants
    timezone = _m.timezone
    router = APIRouter()

    @router.post(
        "/v1/consents/grants",
        status_code=201,
        response_model=PurposeGrantRecord,
        responses={
            201: {"headers": {"Cache-Control": {"schema": {"type": "string"}}}},
            403: {"model": PilotError, "description": "Configured purpose-grant authority required"},
            409: {"model": PilotError, "description": "Grant ID belongs to a different intent"},
        },
    )
    def create_purpose_grant(
        body: PurposeGrantInput, auth=Depends(purpose_grantor)
    ):
        owner, actor = auth
        try:
            return purpose_consents.create(owner, actor, body.model_dump())
        except InvalidGrant as exc:
            raise HTTPException(422, str(exc)) from exc
        except GrantConflict as exc:
            raise HTTPException(409, str(exc)) from exc

    @router.get(
        "/v1/consents/grants",
        response_model=PurposeGrantList,
        responses={
            **consent_authority_errors,
            200: {"headers": {"Cache-Control": {"schema": {"type": "string"}}}},
        },
    )
    def list_purpose_grants(
        purpose: ConsentPurpose,
        source_ref: str = Query(..., min_length=1, max_length=256),
        auth=Depends(purpose_grantor),
    ):
        owner, _ = auth
        return {
            "grants": purpose_consents.list(owner, purpose, source_ref),
        }

    @router.get(
        "/v1/consents/grants/{grant_id}",
        response_model=PurposeGrantRecord,
        responses={
            **consent_authority_errors,
            401: {"model": PilotError, "description": "Tenant credential required."},
            404: {"model": PilotError, "description": "Purpose grant unavailable"},
            200: {"headers": {"Cache-Control": {"schema": {"type": "string"}}}},
        },
    )
    def get_purpose_grant(
        grant_id: str,
        response: Response,
        auth=Depends(purpose_grantor),
    ):
        response.headers["Cache-Control"] = "no-store"
        owner, _ = auth
        grant = purpose_consents.get(owner, grant_id)
        if grant is None:
            raise HTTPException(404, "Purpose grant unavailable")
        return grant

    @router.get(
        "/v1/consents/grants/{grant_id}/cleanup-attempts",
        response_model=WithdrawalCleanupAttemptHistory,
        responses={
            **consent_authority_errors,
            401: {"model": PilotError, "description": "Tenant credential required."},
            404: {"model": PilotError, "description": "Purpose grant unavailable"},
            409: {"model": PilotError, "description": "Cleanup history changed during pagination"},
            200: {"headers": {"Cache-Control": {"schema": {"type": "string"}}}},
        },
    )
    def get_purpose_grant_cleanup_attempts(
        grant_id: str,
        request: Request,
        response: Response,
        limit: int = Query(default=20, ge=1, le=100),
        cursor: str | None = Query(default=None, max_length=2048),
        auth=Depends(purpose_grantor),
    ):
        response.headers["Cache-Control"] = "no-store"
        owner, _ = auth
        if purpose_consents.get(owner, grant_id) is None:
            raise HTTPException(404, "Purpose grant unavailable")
        if (
            len(request.query_params.getlist("cursor")) > 1
            or len(request.query_params.getlist("limit")) > 1
        ):
            raise HTTPException(422, "cleanup-history pagination parameters must be supplied once")
        try:
            return purpose_consents.page_cleanup_attempts(
                owner,
                target_type="purpose_grant",
                target_id=grant_id,
                limit=limit,
                cursor=cursor,
            )
        except InvalidGrant as exc:
            raise HTTPException(422, str(exc)) from exc
        except CleanupHistoryChanged as exc:
            raise HTTPException(409, str(exc)) from exc

    @router.post(
        "/v1/consents/grants/{grant_id}/withdraw",
        response_model=PurposeGrantRecord,
        responses={
            401: {"model": PilotError, "description": "Tenant credential required."},
            403: {"model": PilotError, "description": "Configured purpose-grant authority required"},
            404: {"model": PilotError, "description": "Purpose grant unavailable"},
            422: {"model": PilotError, "description": "Malformed purpose-grant withdrawal"},
            200: {
                "headers": {
                    "Cache-Control": {"schema": {"type": "string"}},
                    "X-Review-Events-Needs-Review": {"schema": {"type": "integer"}},
                    "X-TITO-Completion-Needs-Review": {"schema": {"type": "integer"}},
                    "X-TITO-Completion-Keys-SHA256": {"schema": {"type": "string"}},
                    "X-TITO-Training-Sources-Purged": {"schema": {"type": "integer"}},
                    "X-TITO-Training-Sources-Needs-Review": {"schema": {"type": "integer"}},
                    "X-TITO-Training-Sources-Candidate-IDs-SHA256": {"schema": {"type": "string"}},
                    "X-TITO-Training-Sources-Purged-IDs-SHA256": {"schema": {"type": "string"}},
                    "X-TITO-Training-Sources-Review-IDs-SHA256": {"schema": {"type": "string"}},
                    "X-TITO-Provider-Outcome-Needs-Review": {"schema": {"type": "integer"}},
                    "X-TITO-Provider-Outcome-Keys-SHA256": {"schema": {"type": "string"}},
                    "X-TITO-Cleanup-Status": {"schema": {"type": "string"}},
                    "X-Closed-Loop-Grant-Purged": {"schema": {"type": "integer"}},
                    "X-Closed-Loop-Grant-Needs-Review": {"schema": {"type": "integer"}},
                    "X-Closed-Loop-Outcome-Evidence-Purged": {"schema": {"type": "integer"}},
                    "X-Closed-Loop-Outcome-Evidence-Needs-Review": {"schema": {"type": "integer"}},
                    "X-Closed-Loop-Outcome-Evidence-IDs-SHA256": {"schema": {"type": "string"}},
                    "X-VaultOps-Grant-Bound-Receipts-Purged": {"schema": {"type": "integer"}},
                    "X-VaultOps-Receipt-Lineage-Needs-Review": {"schema": {"type": "integer"}},
                    "X-VaultOps-Receipt-Lineage-Candidates-SHA256": {"schema": {"type": "string"}},
                    "X-VaultOps-Study-Purge-Needs-Review": {"schema": {"type": "integer"}},
                    "X-Purpose-Bound-Runs-Purged": {"schema": {"type": "integer"}},
                    "X-Purpose-Bound-Runs-Needs-Review": {"schema": {"type": "integer"}},
                    "X-Cleanup-Needs-Review-Components": {"schema": {"type": "string"}},
                    "X-Withdrawal-Cleanup-Attempt-ID": {"schema": {"type": "string"}},
                    "X-Withdrawal-Cleanup-Result-SHA256": {"schema": {"type": "string"}},
                }
            },
            202: {
                "description": "Grant is withdrawn; dependent cleanup or intent integrity remains under review",
                "headers": {
                    "Cache-Control": {"schema": {"type": "string"}},
                    "X-TITO-Completion-Needs-Review": {"schema": {"type": "integer"}},
                    "X-TITO-Completion-Keys-SHA256": {"schema": {"type": "string"}},
                    "X-TITO-Training-Sources-Purged": {"schema": {"type": "integer"}},
                    "X-TITO-Training-Sources-Needs-Review": {"schema": {"type": "integer"}},
                    "X-TITO-Training-Sources-Candidate-IDs-SHA256": {"schema": {"type": "string"}},
                    "X-TITO-Training-Sources-Purged-IDs-SHA256": {"schema": {"type": "string"}},
                    "X-TITO-Training-Sources-Review-IDs-SHA256": {"schema": {"type": "string"}},
                    "X-TITO-Provider-Outcome-Needs-Review": {"schema": {"type": "integer"}},
                    "X-TITO-Provider-Outcome-Keys-SHA256": {"schema": {"type": "string"}},
                    "X-TITO-Cleanup-Status": {"schema": {"type": "string"}},
                    "X-Closed-Loop-Grant-Purged": {"schema": {"type": "integer"}},
                    "X-Closed-Loop-Grant-Needs-Review": {"schema": {"type": "integer"}},
                    "X-Closed-Loop-Outcome-Evidence-Purged": {"schema": {"type": "integer"}},
                    "X-Closed-Loop-Outcome-Evidence-Needs-Review": {"schema": {"type": "integer"}},
                    "X-Closed-Loop-Outcome-Evidence-IDs-SHA256": {"schema": {"type": "string"}},
                    "X-VaultOps-Grant-Bound-Receipts-Purged": {"schema": {"type": "integer"}},
                    "X-VaultOps-Receipt-Lineage-Needs-Review": {"schema": {"type": "integer"}},
                    "X-VaultOps-Receipt-Lineage-Candidates-SHA256": {"schema": {"type": "string"}},
                    "X-VaultOps-Study-Purge-Needs-Review": {"schema": {"type": "integer"}},
                    "X-Purpose-Bound-Runs-Purged": {"schema": {"type": "integer"}},
                    "X-Purpose-Bound-Runs-Needs-Review": {"schema": {"type": "integer"}},
                    "X-Cleanup-Needs-Review-Components": {"schema": {"type": "string"}},
                    "X-Withdrawal-Cleanup-Attempt-ID": {"schema": {"type": "string"}},
                    "X-Withdrawal-Cleanup-Result-SHA256": {"schema": {"type": "string"}},
                },
            },
        },
    )
    async def withdraw_purpose_grant(
        grant_id: str,
        body: PurposeGrantWithdrawal,
        response: Response,
        auth=Depends(purpose_grantor),
    ):
        response.headers["Cache-Control"] = "no-store"
        owner, actor = auth
        try:
            grant = purpose_consents.withdraw(
                owner,
                actor,
                grant_id,
                body.reason,
                start_cleanup_attempt=True,
            )
        except InvalidGrant as exc:
            raise HTTPException(422, str(exc)) from exc
        if grant is None:
            raise HTTPException(404, "Purpose grant unavailable")
        grant_integrity_invalid = grant.get("status") == "invalid"
        grant_revoked = grant.get("withdrawal") is not None
        if grant_integrity_invalid:
            response.status_code = 202
        cleanup_failures = set()
        cleanup_attempted = set()
        cleanup_attempt_info = grant.pop("_cleanup_attempt_start", None)
        if grant_integrity_invalid:
            cleanup_failures.add("grant_integrity")
        if cleanup_attempt_info is None:
            logger.error("Purpose-grant cleanup attempt was not atomically recorded")
            cleanup_failures.add("cleanup_ledger")
            response.status_code = 202
        unknown_candidates_digest = hashlib.sha256(
            b"cleanup_failure_candidate_ids_unavailable"
        ).hexdigest()
        empty_manifest_ids_digest = hashlib.sha256(b"[]").hexdigest()

        async def attempt_cleanup(component, operation, fallback):
            cleanup_attempted.add(component)
            try:
                result = operation()
                if hasattr(result, "__await__"):
                    result = await result
                return result
            except Exception:
                logger.error("Purpose-grant withdrawal cleanup failed for component %s", component)
                cleanup_failures.add(component)
                response.status_code = 202
                return fallback

        training_job_cleanup_incomplete = False
        if grant_revoked:
            await attempt_cleanup(
                "training_jobs_by_grant",
                lambda: scrub_training_jobs_for_revocation(
                    owner,
                    grant_id=grant_id,
                    reason="purpose_grant_withdrawn",
                ),
                0,
            )
            await attempt_cleanup(
                "training_jobs",
                lambda: scrub_training_jobs_with_inactive_sources(
                    owner,
                    reason="purpose_grant_withdrawn",
                ),
                0,
            )
            training_job_cleanup_incomplete = bool(
                {"training_jobs_by_grant", "training_jobs"} & cleanup_failures
            )

        purpose_run_cleanup = None
        if grant.get("purpose") in {"evaluation", "retention"} or grant_integrity_invalid:
            try:
                purpose_run_cleanup = await purge_purpose_bound_runs(
                    journal.engine, owner, grant_id=grant_id, apply=True
                )
            except Exception:
                logger.error("Purpose-bound run purge failed after grant withdrawal")
                cleanup_failures.add("purpose_bound_runs")
                purpose_run_cleanup = {
                    "purged_count": 0,
                    "invalid_lineage_count": 1,
                    "changed_during_purge": 0,
                    "status": "review_required",
                }
            response.headers["X-Purpose-Bound-Runs-Purged"] = str(
                purpose_run_cleanup["purged_count"]
            )
            response.headers["X-Purpose-Bound-Runs-Needs-Review"] = str(
                purpose_run_cleanup["invalid_lineage_count"]
                + purpose_run_cleanup["changed_during_purge"]
            )
        if citedesk_evidence_store is not None:
            await attempt_cleanup(
                "citedesk",
                lambda: citedesk_evidence_store.purge_for_grant(owner, grant_id),
                0,
            )
        if grant.get("purpose") in {"evaluation", "retention"} or grant_integrity_invalid:
            closed_loop_cleanup = await attempt_cleanup(
                "closed_loop",
                lambda: closed_loop.get_orchestrator().purge_for_grant(owner, grant_id),
                {"purged_count": 0, "review_required_count": 1},
            )
            response.headers["X-Closed-Loop-Grant-Purged"] = str(
                closed_loop_cleanup["purged_count"]
            )
            response.headers["X-Closed-Loop-Grant-Needs-Review"] = str(
                closed_loop_cleanup["review_required_count"]
            )
            outcome_cleanup = await attempt_cleanup(
                "closed_loop_outcomes",
                lambda: purge_closed_loop_outcome_evidence(
                    journal.engine, owner, retention_days=None, apply=True
                ),
                {
                    "purged_events": 0,
                    "purged_event_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
                    "lineage_review_groups": 1,
                    "invalid_or_missing_timestamps": 0,
                },
            )
            response.headers["X-Closed-Loop-Outcome-Evidence-Purged"] = str(
                outcome_cleanup.get("purged_events", 0)
            )
            response.headers["X-Closed-Loop-Outcome-Evidence-Needs-Review"] = str(
                outcome_cleanup.get("lineage_review_groups", 0)
                + outcome_cleanup.get("invalid_or_missing_timestamps", 0)
            )
            response.headers["X-Closed-Loop-Outcome-Evidence-IDs-SHA256"] = outcome_cleanup.get(
                "purged_event_ids_sha256", hashlib.sha256(b"[]").hexdigest()
            )
            if (
                closed_loop_cleanup["review_required_count"]
                or outcome_cleanup.get("lineage_review_groups", 0)
                or outcome_cleanup.get("invalid_or_missing_timestamps", 0)
            ):
                response.status_code = 202
                if closed_loop_cleanup["review_required_count"]:
                    cleanup_failures.add("closed_loop")
                if (
                    outcome_cleanup.get("lineage_review_groups", 0)
                    or outcome_cleanup.get("invalid_or_missing_timestamps", 0)
                ):
                    cleanup_failures.add("closed_loop_outcomes")
        if (
            grant.get("purpose") in {"evaluation", "retention"}
            or grant_integrity_invalid
        ):
            review_cleanup = await attempt_cleanup(
                "review_events",
                lambda: purge_review_events_for_grant(
                    journal.engine,
                    owner,
                    grant_id=grant_id,
                    source_ref=grant["source_ref"],
                    source_sha256=grant["source_sha256"],
                    apply=True,
                ),
                {"unbound_legacy_review_count": 1},
            )
            response.headers["X-Review-Events-Needs-Review"] = str(
                review_cleanup["unbound_legacy_review_count"]
            )
            if review_cleanup["unbound_legacy_review_count"]:
                response.status_code = 202
                cleanup_failures.add("review_events")
            await attempt_cleanup(
                "forgeproof",
                lambda: forgeproof_pilot.get_cage().purge_for_grant(
                    owner, grant_id, purpose_consents
                ),
                0,
            )
            study_cleanup = await attempt_cleanup(
                "vaultops",
                lambda: _m.purge_expired_studies(
                    journal,
                    owner,
                    purpose_consents=purpose_consents,
                    receipt_store=adjudication_receipts,
                    # Purge studies lacking any active exact-source grant first;
                    # the targeted pass below also removes receipts bound to this
                    # grant when a replacement grant keeps the study itself valid.
                    apply=True,
                ),
                {
                    "consent_bound_receipts_purged": 0,
                    "consent_bound_receipts_review_required": 1,
                    "consent_bound_receipts_review_candidate_ids_sha256": unknown_candidates_digest,
                    "consent_check_errors": 1,
                },
            )
            study_purge_needs_review = (
                study_cleanup.get("consent_check_errors", 0)
                + study_cleanup.get("changed_during_purge", 0)
            )
            response.headers["X-VaultOps-Study-Purge-Needs-Review"] = str(
                study_purge_needs_review
            )
            response.headers["X-VaultOps-Grant-Bound-Receipts-Purged"] = str(
                study_cleanup["consent_bound_receipts_purged"]
            )
            response.headers["X-VaultOps-Receipt-Lineage-Needs-Review"] = str(
                study_cleanup["consent_bound_receipts_review_required"]
            )
            response.headers["X-VaultOps-Receipt-Lineage-Candidates-SHA256"] = study_cleanup[
                "consent_bound_receipts_review_candidate_ids_sha256"
            ]
            if study_cleanup["consent_bound_receipts_review_required"]:
                response.status_code = 202
                cleanup_failures.add("vaultops")
            if study_purge_needs_review:
                response.status_code = 202
                cleanup_failures.add("vaultops")
            if purpose_run_cleanup and purpose_run_cleanup["status"] != "complete":
                response.status_code = 202
                cleanup_failures.add("purpose_bound_runs")
        if grant_revoked:
            if training_job_cleanup_incomplete:
                manifest_cleanup = {
                    "purged_count": 0,
                    "needs_review_count": 1,
                    "status": "blocked_by_training_job_review",
                    "candidate_manifest_ids_sha256": unknown_candidates_digest,
                    "purged_manifest_ids_sha256": empty_manifest_ids_digest,
                    "review_manifest_ids_sha256": unknown_candidates_digest,
                }
                cleanup_failures.add("tito_training_sources")
                response.status_code = 202
            else:
                manifest_cleanup = await attempt_cleanup(
                    "tito_training_sources",
                    lambda: tito_training_sources.purge_for_grant(
                        tenant_id=owner,
                        grant_id=grant_id,
                        purged_at=datetime.now(timezone.utc),
                    ),
                    {
                        "purged_count": 0,
                        "needs_review_count": 1,
                        "candidate_manifest_ids_sha256": unknown_candidates_digest,
                        "purged_manifest_ids_sha256": empty_manifest_ids_digest,
                        "review_manifest_ids_sha256": unknown_candidates_digest,
                    },
                )
            response.headers["X-TITO-Training-Sources-Purged"] = str(
                manifest_cleanup["purged_count"]
            )
            response.headers["X-TITO-Training-Sources-Needs-Review"] = str(
                manifest_cleanup["needs_review_count"]
            )
            response.headers[
                "X-TITO-Training-Sources-Candidate-IDs-SHA256"
            ] = manifest_cleanup["candidate_manifest_ids_sha256"]
            response.headers[
                "X-TITO-Training-Sources-Purged-IDs-SHA256"
            ] = manifest_cleanup["purged_manifest_ids_sha256"]
            response.headers[
                "X-TITO-Training-Sources-Review-IDs-SHA256"
            ] = manifest_cleanup["review_manifest_ids_sha256"]
            if manifest_cleanup["needs_review_count"]:
                response.status_code = 202
                cleanup_failures.add("tito_training_sources")
            training_source_cleanup_incomplete = bool(
                manifest_cleanup["needs_review_count"]
            )
            if grant.get("purpose") in {"inference", "provider_processing", "retention"} or grant_integrity_invalid:
                if training_job_cleanup_incomplete or training_source_cleanup_incomplete:
                    block_reason = (
                        "blocked_by_training_job_review"
                        if training_job_cleanup_incomplete
                        else "blocked_by_training_source_review"
                    )
                    tito_cleanup = {
                        "pending_completion_count": 1,
                        "pending_completion_keys_sha256": unknown_candidates_digest,
                        "ambiguous_provider_outcome_count": 1,
                        "ambiguous_provider_outcome_keys_sha256": unknown_candidates_digest,
                        "status": block_reason,
                    }
                    cleanup_failures.add("tito")
                    response.status_code = 202
                else:
                    tito_cleanup = await attempt_cleanup(
                        "tito",
                        lambda: purge_tito_turns_for_inactive_grants(
                            journal.engine,
                            owner,
                            purpose_consents,
                            grant_id=grant_id,
                            apply=True,
                        ),
                        {
                            "pending_completion_count": 1,
                            "pending_completion_keys_sha256": unknown_candidates_digest,
                            "ambiguous_provider_outcome_count": 1,
                            "ambiguous_provider_outcome_keys_sha256": unknown_candidates_digest,
                            "status": "review_required",
                        },
                    )
                response.headers["X-TITO-Completion-Needs-Review"] = str(
                    tito_cleanup["pending_completion_count"]
                )
                response.headers["X-TITO-Completion-Keys-SHA256"] = tito_cleanup[
                    "pending_completion_keys_sha256"
                ]
                response.headers["X-TITO-Cleanup-Status"] = tito_cleanup["status"]
                response.headers["X-TITO-Provider-Outcome-Needs-Review"] = str(
                    tito_cleanup["ambiguous_provider_outcome_count"]
                )
                response.headers["X-TITO-Provider-Outcome-Keys-SHA256"] = tito_cleanup[
                    "ambiguous_provider_outcome_keys_sha256"
                ]
                if tito_cleanup["status"] != "complete":
                    response.status_code = 202
                    cleanup_failures.add("tito")
        if cleanup_failures:
            response.headers["X-Cleanup-Needs-Review-Components"] = ",".join(
                sorted(cleanup_failures)
            )
        try:
            if cleanup_attempt_info is None:
                raise RuntimeError("cleanup attempt start is missing")
            cleanup_attempt = purpose_consents.record_cleanup_attempt(
                owner,
                attempt_id=cleanup_attempt_info["attempt_id"],
                target_type="purpose_grant",
                target_id=grant_id,
                status=("review_required" if response.status_code == 202 or cleanup_failures else "complete"),
                started_at=cleanup_attempt_info["started_at"],
                completed_components=sorted(cleanup_attempted - cleanup_failures),
                failed_components=sorted(cleanup_failures),
            )
            response.headers["X-Withdrawal-Cleanup-Attempt-ID"] = cleanup_attempt[
                "attempt_id"
            ]
            response.headers["X-Withdrawal-Cleanup-Result-SHA256"] = cleanup_attempt[
                "result_sha256"
            ]
        except Exception:
            logger.error("Purpose-grant cleanup attempt could not be persisted")
            cleanup_failures.add("cleanup_ledger")
            response.status_code = 202
            response.headers["X-Cleanup-Needs-Review-Components"] = ",".join(
                sorted(cleanup_failures)
            )
        return grant

    return router
