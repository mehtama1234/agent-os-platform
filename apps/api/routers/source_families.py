"""Source-family registration, authorization & withdrawal router (/v1/source-families*)."""

from fastapi import APIRouter


def build_source_families_router(
    *,
    adjudication_receipts,
    citedesk_evidence_store,
    integrity_index,
    journal,
    purpose_consents,
    purpose_grantor,
    scrub_training_jobs_for_revocation,
    source_family_registry,
    splits,
    tito_training_sources,
    trajectories,
) -> APIRouter:
    from apps.api import main as _m

    CleanupHistoryChanged = _m.CleanupHistoryChanged
    Depends = _m.Depends
    HTTPException = _m.HTTPException
    InvalidGrant = _m.InvalidGrant
    PilotError = _m.PilotError
    Query = _m.Query
    Request = _m.Request
    Response = _m.Response
    SourceFamilyConflict = _m.SourceFamilyConflict
    SourceFamilyRegistrationInput = _m.SourceFamilyRegistrationInput
    SourceFamilySourceAuthorizationInput = _m.SourceFamilySourceAuthorizationInput
    SourceFamilyWithdrawalInput = _m.SourceFamilyWithdrawalInput
    WithdrawalCleanupAttemptHistory = _m.WithdrawalCleanupAttemptHistory
    closed_loop = _m.closed_loop
    datetime = _m.datetime
    forgeproof_pilot = _m.forgeproof_pilot
    hashlib = _m.hashlib
    logger = _m.logger
    purge_closed_loop_outcome_evidence = _m.purge_closed_loop_outcome_evidence
    purge_purpose_bound_runs = _m.purge_purpose_bound_runs
    purge_tito_turns_for_source_family = _m.purge_tito_turns_for_source_family
    timezone = _m.timezone
    router = APIRouter()

    @router.post(
        "/v1/source-families/{source_family_id}",
        status_code=201,
        responses={
            403: {"model": PilotError, "description": "Configured purpose-grant authority required"},
            409: {"model": PilotError, "description": "Source-family ID is already bound"},
        },
    )
    async def register_source_family(
        source_family_id: str,
        body: SourceFamilyRegistrationInput,
        auth=Depends(purpose_grantor),
    ):
        """Record an immutable named-owner family claim for verifier resolution."""
        owner, actor = auth
        try:
            return await source_family_registry.register(
                owner,
                source_family_id,
                authority_ref=body.authority_ref,
                authority_sha256=body.authority_sha256,
                registered_by=actor,
                members=[member.model_dump() for member in body.members],
            )
        except SourceFamilyConflict as exc:
            raise HTTPException(409, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @router.post(
        "/v1/source-families/{source_family_id}/authorization",
        status_code=201,
        responses={
            403: {"model": PilotError, "description": "Configured purpose-grant authority required"},
            409: {"model": PilotError, "description": "Source-family authorization is already bound"},
        },
    )
    async def authorize_source_family(
        source_family_id: str,
        body: SourceFamilySourceAuthorizationInput,
        auth=Depends(purpose_grantor),
    ):
        """Bind exact VaultOps sources before product artifacts are created."""
        owner, actor = auth
        try:
            return await source_family_registry.authorize_sources(
                owner,
                source_family_id,
                authority_ref=body.authority_ref,
                authority_sha256=body.authority_sha256,
                authorized_by=actor,
                sources=[source.model_dump() for source in body.sources],
            )
        except SourceFamilyConflict as exc:
            raise HTTPException(409, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @router.get(
        "/v1/source-families/{source_family_id}",
        responses={
            403: {"model": PilotError, "description": "Configured purpose-grant authority required"},
            404: {"model": PilotError, "description": "Source family unavailable"},
        },
    )
    async def read_source_family(
        source_family_id: str,
        auth=Depends(purpose_grantor),
    ):
        owner, _ = auth
        registration = await source_family_registry.get(owner, source_family_id)
        if registration is None:
            raise HTTPException(404, "Source family unavailable")
        return registration

    @router.get(
        "/v1/source-families/{source_family_id}/cleanup-attempts",
        response_model=WithdrawalCleanupAttemptHistory,
        responses={
            401: {"model": PilotError, "description": "Tenant credential required."},
            403: {"model": PilotError, "description": "Configured purpose-grant authority required"},
            404: {"model": PilotError, "description": "Source family unavailable"},
            409: {"model": PilotError, "description": "Cleanup history changed during pagination"},
            200: {"headers": {"Cache-Control": {"schema": {"type": "string"}}}},
        },
    )
    async def get_source_family_cleanup_attempts(
        source_family_id: str,
        request: Request,
        response: Response,
        limit: int = Query(default=20, ge=1, le=100),
        cursor: str | None = Query(default=None, max_length=2048),
        auth=Depends(purpose_grantor),
    ):
        response.headers["Cache-Control"] = "no-store"
        owner, _ = auth
        if await source_family_registry.get(owner, source_family_id) is None:
            raise HTTPException(404, "Source family unavailable")
        if (
            len(request.query_params.getlist("cursor")) > 1
            or len(request.query_params.getlist("limit")) > 1
        ):
            raise HTTPException(422, "cleanup-history pagination parameters must be supplied once")
        try:
            return purpose_consents.page_cleanup_attempts(
                owner,
                target_type="source_family",
                target_id=source_family_id,
                limit=limit,
                cursor=cursor,
            )
        except InvalidGrant as exc:
            raise HTTPException(422, str(exc)) from exc
        except CleanupHistoryChanged as exc:
            raise HTTPException(409, str(exc)) from exc

    @router.post(
        "/v1/source-families/{source_family_id}/withdraw",
        responses={
            403: {"model": PilotError, "description": "Configured purpose-grant authority required"},
            404: {"model": PilotError, "description": "Source family unavailable"},
        },
    )
    async def withdraw_source_family(
        source_family_id: str,
        body: SourceFamilyWithdrawalInput,
        response: Response,
        auth=Depends(purpose_grantor),
    ):
        """Withdraw a source family, purge linked product evidence and derived artifacts, and report minimized lineage-review counts."""
        response.headers["Cache-Control"] = "no-store"
        owner, actor = auth
        registration = await source_family_registry.withdraw(
            owner,
            source_family_id,
            withdrawn_by=actor,
            reason=body.reason,
            start_cleanup_attempt=True,
        )
        if registration is None:
            raise HTTPException(404, "Source family unavailable")
        cleanup_attempt_info = registration.pop("_cleanup_attempt_start", None)
        citedesk_purged = 0
        forgeproof_purged = 0
        tito_family_purge = {
            "status": "complete",
            "candidate_turns": 0,
            "purged_turns": 0,
            "candidate_completions": 0,
            "purged_completions": 0,
            "scrubbed_provider_responses": 0,
            "pending_provider_operations": 0,
            "ambiguous_provider_operations": 0,
            "lineage_review": 0,
            "candidate_keys_sha256": hashlib.sha256(b"[]").hexdigest(),
        }
        cleanup_failures = set()
        cleanup_attempted = set()
        if cleanup_attempt_info is None:
            logger.error("Source-family cleanup attempt was not atomically recorded")
            cleanup_failures.add("cleanup_ledger")

        async def attempt_cleanup(component, operation, fallback):
            cleanup_attempted.add(component)
            try:
                result = operation()
                if hasattr(result, "__await__"):
                    result = await result
                return result
            except Exception:
                logger.error(
                    "Source-family withdrawal cleanup failed for component %s",
                    component,
                    exc_info=True,
                )
                cleanup_failures.add(component)
                return fallback

        registration["purpose_use_receipts"] = await attempt_cleanup(
            "purpose_use_receipt_summary",
            lambda: purpose_consents.family_use_summary(owner, source_family_id),
            {
                "status": "unavailable",
                "attributed_use_count": None,
                "attributed_use_ids_sha256": None,
                "legacy_unattributed_citedesk_use_count": None,
            },
        )

        training_job_cleanup_incomplete = False
        if registration["status"] == "withdrawn":
            member_source_ids = {
                member["record_id"]
                for member in registration.get("members", [])
                if isinstance(member, dict)
                and isinstance(member.get("record_id"), str)
            }
            listed_source_ids = await attempt_cleanup(
                "trajectory_source_inventory",
                lambda: trajectories.list_source_family_ids(owner, source_family_id),
                [],
            )
            affected_source_ids = member_source_ids | set(listed_source_ids)
            training_jobs_purged = await attempt_cleanup(
                "training_jobs",
                lambda: scrub_training_jobs_for_revocation(
                    owner,
                    source_run_ids=affected_source_ids,
                    source_family_id=source_family_id,
                    reason="source_family_withdrawn",
                ),
                0,
            )
            training_job_cleanup_incomplete = bool(
                {"training_jobs", "trajectory_source_inventory"} & cleanup_failures
            )

        purpose_bound_run_purge = await attempt_cleanup(
            "purpose_bound_runs",
            lambda: purge_purpose_bound_runs(
                journal.engine,
                owner,
                source_family_id=source_family_id,
                apply=True,
            ),
            {"purged_count": 0, "invalid_lineage_count": 1, "changed_during_purge": 0, "status": "review_required"},
        )
        if purpose_bound_run_purge["status"] != "complete":
            cleanup_failures.add("purpose_bound_runs_review")
        registration["purpose_bound_runs_purged"] = purpose_bound_run_purge["purged_count"]
        registration["purpose_bound_runs_lineage_review"] = (
            purpose_bound_run_purge["invalid_lineage_count"]
            + purpose_bound_run_purge["changed_during_purge"]
        )

        if registration["status"] == "withdrawn" and citedesk_evidence_store is not None:
            citedesk_purged = await attempt_cleanup(
                "citedesk",
                lambda: citedesk_evidence_store.purge_for_source_family(
                    owner, source_family_id
                ),
                0,
            )
        if registration["status"] == "withdrawn":
            if training_job_cleanup_incomplete:
                training_source_purge = {
                    "purged_count": 0,
                    "needs_review_count": 1,
                    "status": "blocked_by_training_job_review",
                    "candidate_manifest_ids_sha256": hashlib.sha256(
                        b"cleanup_failure_candidate_ids_unavailable"
                    ).hexdigest(),
                    "purged_manifest_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
                    "review_manifest_ids_sha256": hashlib.sha256(
                        b"cleanup_failure_candidate_ids_unavailable"
                    ).hexdigest(),
                }
                tito_family_purge = {
                    **tito_family_purge,
                    "status": "blocked_by_training_job_review",
                    "lineage_review": 1,
                }
                cleanup_failures.update(
                    {"tito_training_sources_review", "tito_family_payload_review"}
                )
            else:
                training_source_purge = await attempt_cleanup(
                    "tito_training_sources",
                    lambda: tito_training_sources.purge_for_source_family(
                        tenant_id=owner,
                        source_family_id=source_family_id,
                        purged_at=datetime.now(timezone.utc),
                    ),
                    {
                        "purged_count": 0,
                        "needs_review_count": 1,
                        "candidate_manifest_ids_sha256": hashlib.sha256(
                            b"cleanup_failure_candidate_ids_unavailable"
                        ).hexdigest(),
                        "purged_manifest_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
                        "review_manifest_ids_sha256": hashlib.sha256(
                            b"cleanup_failure_candidate_ids_unavailable"
                        ).hexdigest(),
                    },
                )
                if training_source_purge["needs_review_count"]:
                    tito_family_purge = {
                        **tito_family_purge,
                        "status": "blocked_by_training_source_review",
                        "lineage_review": 1,
                    }
                else:
                    tito_family_purge = await attempt_cleanup(
                        "tito_family_payloads",
                        lambda: purge_tito_turns_for_source_family(
                            journal.engine, owner, source_family_id, apply=True
                        ),
                        {
                            **tito_family_purge,
                            "status": "review_required",
                            "lineage_review": 1,
                        },
                    )
            registration["tito_training_sources_purged"] = training_source_purge[
                "purged_count"
            ]
            registration["tito_training_sources_needs_review"] = training_source_purge[
                "needs_review_count"
            ]
            registration["tito_training_sources_candidate_manifest_ids_sha256"] = (
                training_source_purge["candidate_manifest_ids_sha256"]
            )
            registration["tito_training_sources_purged_manifest_ids_sha256"] = (
                training_source_purge["purged_manifest_ids_sha256"]
            )
            registration["tito_training_sources_review_manifest_ids_sha256"] = (
                training_source_purge["review_manifest_ids_sha256"]
            )
            if training_source_purge["needs_review_count"]:
                cleanup_failures.add("tito_training_sources_review")
                cleanup_failures.add("tito_family_payload_review")
            if tito_family_purge.get("status") != "complete":
                cleanup_failures.add("tito_family_payload_review")
            forgeproof_purged = await attempt_cleanup(
                "forgeproof",
                lambda: forgeproof_pilot.get_cage().purge_for_source_family(
                    owner, source_family_id
                ),
                0,
            )
            integrity_receipts_purged = await attempt_cleanup(
                "trajectory_integrity_receipts",
                lambda: integrity_index.purge_source_family(owner, source_family_id),
                0,
            )
            trajectory_purge = await attempt_cleanup(
                "trajectory_manifests",
                lambda: trajectories.purge_source_family(owner, source_family_id),
                {"purged": 0, "status": "review_required", "lineage_review_candidate_count": 0},
            )
            split_purge = await attempt_cleanup(
                "trajectory_splits",
                lambda: splits.purge_source_family(owner, source_family_id),
                {"purged": 0, "status": "review_required", "lineage_review_candidate_count": 0},
            )
            vaultops_purge = await attempt_cleanup(
                "vaultops_studies_and_receipts",
                lambda: adjudication_receipts.purge_source_family(owner, source_family_id),
                {"studies_purged": 0, "receipts_purged": 0},
            )
            scottystudio_runs_purged = await attempt_cleanup(
                "scottystudio_runs",
                lambda: source_family_registry.purge_scottystudio_runs(
                    owner, source_family_id
                ),
                0,
            )
            closed_loop_purge = await attempt_cleanup(
                "closed_loop_cycles",
                lambda: closed_loop.get_orchestrator().purge_for_source_family(
                    owner, source_family_id
                ),
                {
                    "purged_count": 0,
                    "purged_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
                    "lineage_review_candidate_count": 0,
                    "lineage_review_candidate_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
                },
            )
            closed_loop_outcome_purge = await attempt_cleanup(
                "closed_loop_outcome_evidence",
                lambda: purge_closed_loop_outcome_evidence(
                    journal.engine, owner, retention_days=None, apply=True
                ),
                {
                    "status": "review_required",
                    "purged_events": 0,
                    "purged_event_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
                    "lineage_review_groups": 1,
                },
            )
        else:
            training_jobs_purged = 0
            integrity_receipts_purged = 0
            trajectory_purge = {"purged": 0, "status": "complete", "lineage_review_candidate_count": 0}
            split_purge = {"purged": 0, "status": "complete", "lineage_review_candidate_count": 0}
            vaultops_purge = {"studies_purged": 0, "receipts_purged": 0}
            scottystudio_runs_purged = 0
            closed_loop_purge = {
                "purged_count": 0,
                "purged_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
                "lineage_review_candidate_count": 0,
                "lineage_review_candidate_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
            }
            closed_loop_outcome_purge = {
                "status": "complete",
                "purged_events": 0,
                "purged_event_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
                "lineage_review_groups": 0,
            }
        registration["citedesk_evidence_payloads_purged"] = citedesk_purged
        registration["tito_family_payload_purge"] = tito_family_purge
        registration["forgeproof_bundles_purged"] = forgeproof_purged
        registration["trajectory_integrity_receipts_purged"] = integrity_receipts_purged
        registration["trajectory_manifests_purged"] = trajectory_purge["purged"]
        registration["trajectory_splits_purged"] = split_purge["purged"]
        registration["training_jobs_purged"] = training_jobs_purged
        registration["trajectory_manifest_lineage_review"] = {
            "status": trajectory_purge["status"],
            "candidate_count": trajectory_purge["lineage_review_candidate_count"],
            "candidate_ids_sha256": trajectory_purge.get(
                "lineage_review_candidate_ids_sha256"
            ),
            "changed_during_purge": trajectory_purge.get("changed_during_purge", 0),
        }
        registration["trajectory_split_lineage_review"] = {
            "status": split_purge["status"],
            "candidate_count": split_purge["lineage_review_candidate_count"],
            "candidate_ids_sha256": split_purge.get(
                "lineage_review_candidate_ids_sha256"
            ),
            "changed_during_purge": split_purge.get("changed_during_purge", 0),
        }
        registration["vaultops_studies_purged"] = vaultops_purge["studies_purged"]
        registration["vaultops_receipts_purged"] = vaultops_purge["receipts_purged"]
        registration["scottystudio_runs_purged"] = scottystudio_runs_purged
        registration["closed_loop_cycles_purged"] = closed_loop_purge["purged_count"]
        registration["closed_loop_cycle_purged_ids_sha256"] = closed_loop_purge[
            "purged_ids_sha256"
        ]
        registration["closed_loop_cycle_lineage_review"] = {
            "status": (
                "review_required"
                if closed_loop_purge["lineage_review_candidate_count"]
                else "clear"
            ),
            "candidate_count": closed_loop_purge["lineage_review_candidate_count"],
            "candidate_ids_sha256": closed_loop_purge[
                "lineage_review_candidate_ids_sha256"
            ],
        }
        registration["closed_loop_execution_intent_review"] = {
            "status": (
                "review_required"
                if closed_loop_purge.get("in_flight_intents_review_count", 0)
                else "clear"
            ),
            "candidate_count": closed_loop_purge.get("in_flight_intents_review_count", 0),
            "candidate_ids_sha256": closed_loop_purge.get(
                "in_flight_intents_review_ids_sha256",
                hashlib.sha256(b"[]").hexdigest(),
            ),
        }
        registration["closed_loop_outcome_evidence"] = {
            "status": (
                "review_required"
                if closed_loop_outcome_purge.get("lineage_review_groups", 0)
                or closed_loop_outcome_purge.get("invalid_or_missing_timestamps", 0)
                else "purged_or_clear"
            ),
            "purged_count": closed_loop_outcome_purge.get("purged_events", 0),
            "purged_event_ids_sha256": closed_loop_outcome_purge.get(
                "purged_event_ids_sha256", hashlib.sha256(b"[]").hexdigest()
            ),
            "lineage_review_count": closed_loop_outcome_purge.get(
                "lineage_review_groups", 0
            ),
        }
        registration["withdrawal_cleanup_status"] = (
            "review_required"
            if cleanup_failures
            or tito_family_purge.get("status") != "complete"
            or trajectory_purge["status"] != "complete"
            or split_purge["status"] != "complete"
            or closed_loop_purge["lineage_review_candidate_count"]
            or closed_loop_purge.get("in_flight_intents_review_count", 0)
            or closed_loop_outcome_purge.get("lineage_review_groups", 0)
            or closed_loop_outcome_purge.get("invalid_or_missing_timestamps", 0)
            else "complete"
        )
        registration["withdrawal_cleanup_failed_components"] = sorted(
            set(cleanup_failures)
        )
        registration["withdrawal_cleanup_retryable"] = (
            registration["withdrawal_cleanup_status"] == "review_required"
        )
        try:
            if cleanup_attempt_info is None:
                raise RuntimeError("cleanup attempt start is missing")
            registration["cleanup_attempt"] = purpose_consents.record_cleanup_attempt(
                owner,
                attempt_id=cleanup_attempt_info["attempt_id"],
                target_type="source_family",
                target_id=source_family_id,
                status=registration["withdrawal_cleanup_status"],
                started_at=cleanup_attempt_info["started_at"],
                completed_components=sorted(cleanup_attempted - cleanup_failures),
                failed_components=sorted(cleanup_failures),
            )
        except Exception:
            logger.error("Source-family cleanup attempt could not be persisted", exc_info=True)
            registration["withdrawal_cleanup_status"] = "review_required"
            registration["withdrawal_cleanup_retryable"] = True
            registration["withdrawal_cleanup_failed_components"] = sorted(
                set(cleanup_failures) | {"cleanup_ledger"}
            )
        return registration

    return router
