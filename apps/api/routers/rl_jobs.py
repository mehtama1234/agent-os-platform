"""TITO training-source registration & RL job lifecycle router (/v1/rl/*)."""

from fastapi import APIRouter


def build_rl_jobs_router(
    *,
    adjudication_receipts,
    blind_reviewers,
    finance_adjudicators,
    hosted_purpose_response,
    journal,
    learning_controls,
    load,
    published_job,
    purpose_consents,
    purpose_use_retention_days,
    release_state,
    reviews,
    runtime,
    tenant,
    tito_training_sources,
    training_sources_active,
    trajectories,
) -> APIRouter:
    from apps.api import main as _m

    AsyncGRPOTrainer = _m.AsyncGRPOTrainer
    CACHE_CONTROL_NO_STORE_HEADER = _m.CACHE_CONTROL_NO_STORE_HEADER
    Conflict = _m.Conflict
    Depends = _m.Depends
    HTTPException = _m.HTTPException
    IncompatibleTrainingTarget = _m.IncompatibleTrainingTarget
    IntegrityError = _m.IntegrityError
    Response = _m.Response
    SQLAlchemyError = _m.SQLAlchemyError
    TERMINAL = _m.TERMINAL
    TITOTurn = _m.TITOTurn
    TitoTrainingManifestIntegrityError = _m.TitoTrainingManifestIntegrityError
    TitoTrainingSourceManifest = _m.TitoTrainingSourceManifest
    TrainingRequest = _m.TrainingRequest
    TrainingResult = _m.TrainingResult
    asyncio = _m.asyncio
    build_tito_sft_episodes = _m.build_tito_sft_episodes
    compare_routing = _m.compare_routing
    datetime = _m.datetime
    digest = _m.digest
    episode_origin = _m.episode_origin
    evaluate = _m.evaluate
    freeze_case = _m.freeze_case
    freeze_routing_suite = _m.freeze_routing_suite
    fresh_producers = _m.fresh_producers
    learner_for = _m.learner_for
    logger = _m.logger
    recorded_producers = _m.recorded_producers
    records = _m.records
    reserve = _m.reserve
    resolve_vaultops_finance_outcome = _m.resolve_vaultops_finance_outcome
    select = _m.select
    set_tenant_context = _m.set_tenant_context
    stitch_trajectory = _m.stitch_trajectory
    timezone = _m.timezone
    tito_gateway = _m.tito_gateway
    tito_turns = _m.tito_turns
    training_source_digest = _m.training_source_digest
    uuid4 = _m.uuid4
    router = APIRouter()

    @router.post(
        "/v1/rl/tito-training-sources",
        status_code=201,
        responses={
            **hosted_purpose_response,
            403: {"description": "Tenant credential or manifest tenant binding is invalid"},
            409: {
                "description": "Manifest identity is already registered or its source bindings are no longer current"
            },
        },
    )
    async def register_tito_training_source(
        body: TitoTrainingSourceManifest,
        response: Response,
        owner=Depends(tenant),
    ):
        """Register a VaultOps-outcome-bound TITO source without admitting training."""
        response.headers["Cache-Control"] = "no-store"
        if runtime.environment in {"staging", "production"}:
            raise HTTPException(
                503,
                "TITO training-source registration remains held until governed training use is implemented",
            )
        if body.tenant_id != owner:
            raise HTTPException(403, "Tenant mismatch")
        if body.outcome.product != "vaultops":
            raise HTTPException(
                422,
                "TITO training sources currently require a registered VaultOps family and finance outcome",
            )
        family_member = body.outcome.source_family_member
        try:
            study_id, separator, case_id = body.outcome.record_id.partition("/")
            if not separator or not study_id or not case_id or "/" in case_id:
                raise ValueError("invalid finance outcome record identity")
            finance_outcomes = await adjudication_receipts.list_finance_outcomes_for_study(
                owner, study_id
            )
            receipt = finance_outcomes.get(case_id)
            expected_source_ref = f"vaultops-finance-outcome/{study_id}/{case_id}"
            current_study = await journal.load(owner, "blind-study-" + study_id)
            if current_study is None:
                raise ValueError("sealed VaultOps study is unavailable")
            study_revision, study_document = current_study
            if not isinstance(study_document, dict):
                raise ValueError("sealed VaultOps study is malformed")
            study_cases = study_document.get("cases")
            study_protocol = study_document.get("protocol")
            if not isinstance(study_cases, dict) or not isinstance(study_protocol, dict):
                raise ValueError("sealed VaultOps study cases or protocol are malformed")
            case = study_cases.get(case_id)
            adjudicator = receipt.get("adjudicator") if receipt else None
            histories_are_valid_and_independent = bool(study_cases) and all(
                isinstance(enrolled_case, dict)
                and isinstance(enrolled_case.get("history"), list)
                and all(
                    isinstance(entry, dict)
                    and entry.get("actor") != adjudicator
                    for entry in enrolled_case["history"]
                )
                for enrolled_case in study_cases.values()
            )
            adjudicator_independent = bool(
                adjudicator
                and adjudicator in finance_adjudicators.get(owner, [])
                and adjudicator not in blind_reviewers.get(owner, [])
                and adjudicator not in {
                    study_document.get("enrolled_by"),
                    study_document.get("sealed_by"),
                }
                and histories_are_valid_and_independent
            )
            if (
                receipt is None
                or study_document.get("status") != "sealed"
                or study_document.get("sealed_revision") != study_revision
                or receipt.get("study_revision") != study_revision
                or receipt.get("snapshot_sha256") != study_document.get("snapshot_sha256")
                or receipt.get("source_family_id")
                != study_protocol.get("cohort_ref")
                or not isinstance(case, dict)
                or case.get("evidence_hash") != receipt.get("case_evidence_sha256")
                or not adjudicator_independent
                or family_member.record_id != study_id
                or receipt.get("record_id") != body.outcome.record_id
                or receipt.get("source_family_id") != body.source_family_id
                or body.outcome.source_ref != expected_source_ref
                or body.outcome.source_sha256 != receipt.get("digest")
                or body.outcome.record_digest != receipt.get("digest")
                or body.outcome.record_version != receipt.get("version")
                or body.outcome.verifier_receipt_sha256 != receipt.get("digest")
                or body.outcome.verifier_version != "vaultops-finance-outcome.v1"
            ):
                raise ValueError("manifest does not match the current VaultOps finance outcome receipt")

            def verify_resolved_outcome(reference):
                return bool(
                    receipt
                    and reference == body.outcome
                    and reference.product == "vaultops"
                    and reference.record_id == receipt.get("record_id")
                    and reference.record_digest == receipt.get("digest")
                    and reference.record_version == receipt.get("version")
                    and reference.verifier_receipt_sha256 == receipt.get("digest")
                    and reference.verifier_version == "vaultops-finance-outcome.v1"
                    and reference.source_family_member == family_member
                    and body.source_family_id == receipt.get("source_family_id")
                )

            def verify_resolved_outcome_in_transaction(connection, manifest):
                if manifest != body:
                    return False
                resolved = resolve_vaultops_finance_outcome(
                    connection,
                    manifest,
                    finance_adjudicators=finance_adjudicators,
                    blind_reviewers=blind_reviewers,
                )
                return bool(
                    resolved
                    and resolved.get("record_id") == body.outcome.record_id
                    and resolved.get("digest")
                    == body.outcome.verifier_receipt_sha256
                    and resolved.get("source_family_id") == body.source_family_id
                )

            existing = tito_training_sources.get(
                tenant_id=owner, manifest_id=body.manifest_id
            )
            if existing is not None:
                if existing != body or not tito_training_sources.validate_for_preparation(
                    body,
                    ledger=purpose_consents,
                    verify_outcome=verify_resolved_outcome,
                    verify_outcome_in_transaction=verify_resolved_outcome_in_transaction,
                ):
                    raise HTTPException(409, "TITO training source identity is already bound")
                return {"status": "already_registered", "manifest_id": body.manifest_id,
                        "authorization_sha256": body.authorization_sha256,
                        "training_use_authorized": False}
            tito_training_sources.register(
                body,
                created_at=datetime.now(timezone.utc),
                ledger=purpose_consents,
                verify_outcome=verify_resolved_outcome,
                verify_outcome_in_transaction=verify_resolved_outcome_in_transaction,
            )
        except HTTPException:
            raise
        except IntegrityError as exc:
            raise HTTPException(409, "TITO training source identity cannot be reused") from exc
        except Conflict as exc:
            raise HTTPException(409, "VaultOps outcome receipt is no longer current") from exc
        except ValueError as exc:
            raise HTTPException(409, "TITO training source failed current receipt/grant validation") from exc
        except SQLAlchemyError as exc:
            logger.exception("TITO training-source registration failed")
            raise HTTPException(503, "TITO training-source storage is unavailable") from exc
        return {"status": "registered", "manifest_id": body.manifest_id,
                "authorization_sha256": body.authorization_sha256,
                "training_use_authorized": False}

    @router.post(
        "/v1/rl/jobs",
        status_code=201,
        response_model=TrainingResult,
        response_model_exclude_unset=True,
        responses={
            **hosted_purpose_response,
            **tito_gateway.TITO_BODY_LIMIT_RESPONSE,
            409: {
                "description": "Source authorization changed, or the request ID is already bound to a different training request"
            },
        },
    )
    async def train(body: TrainingRequest, response: Response, owner=Depends(tenant)):
        response.headers["Cache-Control"] = "no-store"
        if body.tenant_id != owner:
            raise HTTPException(403, "Tenant mismatch")
        if runtime.environment in {"staging", "production"}:
            raise HTTPException(
                503,
                "Model training and checkpoint scoring are disabled until purpose-specific consent is enforced",
            )
        tito_job = bool(body.tito_training_manifest_ids)
        if tito_job:
            if body.tito_training_request_id is None:
                raise HTTPException(422, "TITO training requires a stable request ID for retry safety")
            if len(set(body.tito_training_manifest_ids)) != len(body.tito_training_manifest_ids):
                raise HTTPException(422, "TITO training manifest IDs must be unique")
            if (body.algorithm != "sft_masked" or body.source_run_ids
                    or body.fresh_rollouts or body.vaultops_evaluation is not None):
                raise HTTPException(
                    422,
                    "TITO manifest training currently requires verified-only masked SFT with no mixed sources or fresh rollouts",
                )
        elif body.tito_training_request_id is not None:
            raise HTTPException(422, "TITO training request ID requires TITO manifest sources")
        if learning_controls.is_disabled(owner):
            raise HTTPException(423, "Model and learning work is disabled by tenant control")
        if body.algorithm == "async_grpo" and not body.importance_weights:
            raise HTTPException(422, "Behavior probabilities are required")
        state = await release_state(owner)
        fresh = body.fresh_rollouts
        job_id = (
            fresh.request_id if fresh
            else body.tito_training_request_id if tito_job
            else uuid4().hex
        )
        intent = digest(body.model_dump()) if fresh or tito_job else None

        async def prior_job():
            row = await journal.load(owner, "job-" + job_id)
            if row and row[1].get("request_digest") != intent:
                raise HTTPException(
                    409, "Training request ID already belongs to a different job"
                )
            return await published_job(
                owner, row[1], expected_job_id=job_id
            ) if row else None

        if fresh or tito_job:
            if existing := await prior_job():
                return existing
        if fresh:
            if (
                body.algorithm == "sft_masked"
                or not body.importance_weights
                or not 1 <= len(set(body.source_run_ids)) <= fresh.groups
            ):
                raise HTTPException(
                    422,
                    "Fresh sampling needs GRPO with importance weights and at least one group per selected source",
                )
        source_and_holdout_ids = body.source_run_ids + body.holdout_run_ids
        if set(source_and_holdout_ids).intersection(state.get("revoked_sources", [])):
            raise HTTPException(409, "A selected training source has been revoked")
        if await trajectories.list_revoked(owner, source_and_holdout_ids):
            raise HTTPException(409, "A selected training source has been revoked")
        groups = {}
        origin = None
        behavior_versions = {}
        source_manifest = []
        training_products = set()
        rollout_docs = []
        tito_manifests = []
        tito_outcomes = {}
        if tito_job:
            for manifest_id in body.tito_training_manifest_ids:
                try:
                    registered = await asyncio.to_thread(
                        tito_training_sources.get,
                        tenant_id=owner,
                        manifest_id=manifest_id,
                    )
                except TitoTrainingManifestIntegrityError as exc:
                    raise HTTPException(
                        409, "TITO training manifest requires owner integrity review"
                    ) from exc
                if registered is None:
                    raise HTTPException(409, "TITO training manifest is missing or purged")
                tito_manifests.append(registered)
            seen_turns = set()
            with tito_training_sources.database.connect(owner) as connection:
                for registered in tito_manifests:
                    resolved = resolve_vaultops_finance_outcome(
                        connection,
                        registered,
                        finance_adjudicators=finance_adjudicators,
                        blind_reviewers=blind_reviewers,
                    )
                    if resolved is None:
                        raise HTTPException(409, "TITO outcome receipt or exact grants are no longer current")
                    if resolved["outcome"] != "verified":
                        raise HTTPException(422, "Only independently verified VaultOps outcomes admit masked SFT")
                    payloads = {}
                    for reference in registered.turns:
                        identity = (reference.run_id, reference.turn_index)
                        if identity in seen_turns:
                            raise HTTPException(422, "TITO manifests cannot reuse the same captured turn")
                        seen_turns.add(identity)
                        row = connection.execute(
                            select(tito_turns.c.payload).where(
                                tito_turns.c.tenant_id == owner,
                                tito_turns.c.run_id == reference.run_id,
                                tito_turns.c.turn_index == reference.turn_index,
                                tito_turns.c.purged_at.is_(None),
                            )
                        ).fetchone()
                        if row is None:
                            raise HTTPException(409, "TITO capture turn is missing or purged")
                        payloads[identity] = row[0]
                    try:
                        episodes = build_tito_sft_episodes(
                            registered,
                            payloads,
                            resolved_outcome=resolved,
                            preserve_thinking=body.preserve_thinking,
                        )
                    except ValueError as exc:
                        raise HTTPException(409, "TITO source failed current SFT lineage validation") from exc
                    if not episodes:
                        raise HTTPException(422, "TITO source has no verified SFT episodes")
                    tito_outcomes[registered.manifest_id] = resolved
                    training_products.add("vaultops")
                    source_lineage = episodes[0]["lineage"]
                    source_version = episodes[0]["policy_version"]
                    if any(
                        item["lineage"] != source_lineage
                        or item["policy_version"] != source_version
                        for item in episodes[1:]
                    ):
                        raise HTTPException(
                            422,
                            "One TITO manifest cannot combine different behavior checkpoints or sampling versions",
                        )
                    if (origin is not None
                            and origin.training_target != source_lineage.training_target):
                        raise HTTPException(422, "TITO sources must share one provider, base checkpoint, and tokenizer")
                    origin = source_lineage
                    if (behavior_versions.setdefault(
                        source_version, source_lineage.behavior_checkpoint
                    ) != source_lineage.behavior_checkpoint):
                        raise HTTPException(422, "One policy version identifies conflicting behavior checkpoints")
                    turn_refs = [reference.model_dump(mode="json") for reference in registered.turns]
                    source_entry = dict(
                        source_kind="tito_manifest",
                        source_id=registered.manifest_id,
                        run_id=registered.manifest_id,
                        manifest_id=registered.manifest_id,
                        product="vaultops",
                        model_id=body.base_model,
                        source_sha256=registered.authorization_sha256,
                        authorization_sha256=registered.authorization_sha256,
                        turns_sha256=digest(turn_refs),
                        turns=turn_refs,
                        capture_grant_ids=sorted({
                            grant_id for reference in registered.turns
                            for grant_id in reference.capture_grant_ids
                        }),
                        training_grant_id=registered.training_grant_id,
                        retention_grant_id=registered.retention_grant_id,
                        outcome_receipt_sha256=registered.outcome.verifier_receipt_sha256,
                        source_family_id=registered.source_family_id,
                        source_family_registration_sha256=registered.source_family_registration_sha256,
                        lineage=source_lineage.model_dump(),
                        policy_version=source_version,
                        used_for_update=False,
                    )
                    source_manifest.append(source_entry)
                    for episode in episodes:
                        group_key = (
                            "vaultops",
                            "verified_tito_sft",
                            registered.manifest_id,
                            episode["run_id"],
                            episode["policy_version"],
                            episode["lineage"].behavior_checkpoint,
                        )
                        groups.setdefault(group_key, []).append(
                            (episode["trajectory"], episode["reward"], registered.manifest_id)
                        )

        for source in (() if tito_job else dict.fromkeys(body.source_run_ids)):
            _, doc = await load(owner, source)
            if (
                doc.get("run", {}).get("model_id") != body.base_model
                or not doc.get("proof")
                or not doc["turns"]
            ):
                raise HTTPException(
                    422, "Source lacks machine-checked evidence or matching model"
                )
            training_products.add(doc["run"]["product"])
            reward = float(doc["proof"]["verified"])
            if body.algorithm == "sft_masked" and reward == 0:
                continue
            source_sha256 = training_source_digest(doc)
            training_grant = purpose_consents.active_grant(
                owner, "training", source, source_sha256
            )
            if training_grant is None:
                raise HTTPException(
                    409,
                    "Training requires an active purpose grant for the exact source digest",
                )
            if fresh:
                if not reward or doc["run"]["status"] not in TERMINAL:
                    raise HTTPException(
                        422,
                        "Fresh sampling requires a completed source with a verified product artifact",
                    )
                rollout_docs.append(doc)
            try:
                turns = [TITOTurn.model_validate(t) for t in doc["turns"]]
                lineage, version = episode_origin(turns)
            except ValueError as exc:
                raise HTTPException(
                    422, "Source contains invalid or incomplete sampling lineage"
                ) from exc
            if origin is not None and origin.training_target != lineage.training_target:
                raise HTTPException(
                    422,
                    "Training sources must share a provider, base checkpoint and tokenizer revision",
                )
            origin = lineage
            if (
                behavior_versions.setdefault(version, lineage.behavior_checkpoint)
                != lineage.behavior_checkpoint
            ):
                raise HTTPException(
                    422,
                    "One policy version identifies conflicting behavior checkpoints",
                )
            source_manifest.append(
                dict(
                    source_kind="journal_run",
                    run_id=source,
                    product=doc["run"]["product"],
                    model_id=body.base_model,
                    lineage=lineage.model_dump(),
                    policy_version=version,
                    turns_sha256=digest(doc["turns"]),
                    proof_sha256=digest(doc["proof"]),
                    source_sha256=source_sha256,
                    training_grant_id=training_grant["grant_id"],
                    skill_revisions=doc.get("skill_revisions"),
                    used_for_update=False,
                )
            )
            if fresh:
                continue
            group_key = (
                doc["run"]["product"],
                doc["request"]["task"],
                doc["run"]["pinned_rules_sha256"],
                digest(doc["answers"]),
                digest(turns[0].prompt_token_ids),
                version,
                lineage.behavior_checkpoint,
            )
            group = groups.setdefault(group_key, [])
            group.append(
                (stitch_trajectory(turns, body.preserve_thinking), reward, source)
            )
        holdouts = []
        target = origin.training_target if origin else None
        for run_id in sorted(set(body.holdout_run_ids)):
            _, doc = await load(owner, run_id)
            try:
                case = freeze_case(
                    run_id, doc, body.base_model, training_products, target
                )
            except ValueError as exc:
                raise HTTPException(422, str(exc)) from exc
            holdouts.append(case)
            target = case[1][0].lineage.training_target
        job = dict(
            job_id=job_id,
            tenant_id=owner,
            status="awaiting_samples",
            checkpoint=None,
            max_staleness=0
            if body.algorithm == "sync_grpo"
            else min(4, body.max_staleness),
            source_run_ids=body.source_run_ids,
            source_manifest=source_manifest,
            release_protocol=1,
        )
        if tito_job:
            job["request_digest"] = intent
        if holdouts:
            manifest = [entry for entry, _ in holdouts]
            job["holdout"] = dict(
                metric="reference_action_nll",
                status="awaiting_checkpoint",
                suite_sha256=digest(manifest),
                manifest=manifest,
                capture_base_checkpoint=manifest[0]["lineage"]["base_checkpoint"],
            )
        if body.vaultops_evaluation is not None:
            if "vaultops" in training_products:
                raise HTTPException(
                    422, "VaultOps evaluation requires a disjoint training product"
                )
            pilot = await reviews.report(owner, body.vaultops_evaluation)
            try:
                routing, prompts = freeze_routing_suite(pilot)
            except ValueError as exc:
                raise HTTPException(422, str(exc)) from exc
            job["vaultops_evaluation"] = routing
            await reserve(journal.engine, owner, pilot)
            job["evaluation_families_reserved"] = True
            if not prompts:
                routing["status"] = "awaiting_reviews"
        if groups or fresh:
            size = 1 if body.algorithm == "sft_masked" else body.group_size_g
            producers = recorded_producers(groups, size)
            if producers or fresh:
                revision = 0
                if tito_job:
                    job["status"] = "training"

                    def verify_tito_outcome_in_transaction(connection, manifest):
                        current = resolve_vaultops_finance_outcome(
                            connection,
                            manifest,
                            finance_adjudicators=finance_adjudicators,
                            blind_reviewers=blind_reviewers,
                        )
                        return current is not None and current == tito_outcomes.get(
                            manifest.manifest_id
                        )

                    try:
                        job, admitted_new = await asyncio.to_thread(
                            tito_training_sources.admit_job,
                            tenant_id=owner,
                            job_id=job_id,
                            job_document=job,
                            manifests=tito_manifests,
                            receipt_retention_days=purpose_use_retention_days.get(owner),
                            verify_outcome=verify_tito_outcome_in_transaction,
                        )
                        if not admitted_new:
                            return await published_job(owner, job)
                    except ValueError as exc:
                        raise HTTPException(409, "TITO authorization changed before durable job admission") from exc
                    except IntegrityError as exc:
                        existing = await prior_job()
                        if existing is not None:
                            return existing
                        logger.exception("TITO training job admission identity conflicted")
                        raise HTTPException(503, "TITO training admission conflicted before commit") from exc
                    except SQLAlchemyError as exc:
                        logger.exception("TITO training job admission failed")
                        raise HTTPException(503, "TITO training admission storage is unavailable") from exc
                    source_manifest = job.get("source_manifest", [])
                if fresh:
                    job.update(
                        request_digest=intent,
                        status="sampling",
                        rollouts=[],
                        fresh_rollouts=fresh.model_dump(),
                    )
                    try:
                        await journal.create(owner, "job-" + job_id, job)
                    except IntegrityError:
                        return await prior_job()

                async def persist_group(group):
                    nonlocal revision
                    trace = group.trace
                    trace.update(
                        disposition=group.disposition,
                        consumed_at_version=group.consumed_at_version,
                        consumption_order=revision,
                    )
                    if group.disposition == "accepted":
                        trace["published_to_learner"] = trainer.checkpoints[
                            trainer.version
                        ]
                    job["checkpoint_version"] = trainer.version
                    for entry in source_manifest:
                        entry["used_for_update"] = (
                            entry["run_id"] in trainer.used_sources
                        )
                    await journal.save(owner, "job-" + job_id, revision, job)
                    revision += 1

                async def check_active():
                    if learning_controls.is_disabled(owner):
                        raise HTTPException(423, "Model and learning work was stopped by tenant control")
                    async with journal.engine.connect() as conn:
                        await set_tenant_context(conn, owner)
                        status = await conn.scalar(
                            select(records.c.document["status"].as_string()).where(
                                records.c.tenant == owner,
                                records.c.id == "job-" + job_id,
                            )
                        )
                    if status not in {"sampling", "training"}:
                        raise Conflict("Training job interrupted")
                    current_state = await release_state(owner)
                    if set(body.source_run_ids).intersection(
                        current_state.get("revoked_sources", [])
                    ):
                        raise ValueError("Training source withdrawn")
                    if await trajectories.list_revoked(owner, source_and_holdout_ids):
                        raise ValueError("Training source withdrawn")
                    if not await training_sources_active(owner, source_manifest, job):
                        raise ValueError("Training purpose grant expired or was withdrawn")

                async def save_outcome():
                    try:
                        await journal.save(owner, "job-" + job_id, revision, job)
                    except Conflict:
                        existing = await prior_job()
                        if existing["status"] == "interrupted":
                            return existing
                        raise
                    return await published_job(owner, job)

                try:
                    learner = learner_for(body.base_model, origin)
                    if fresh:
                        producers = await fresh_producers(
                            learner, rollout_docs, fresh, size, origin, job["rollouts"]
                        )
                    trainer = AsyncGRPOTrainer(
                        learner,
                        max_staleness=job["max_staleness"],
                        base_checkpoint=learner.reference_baseline_id
                        if fresh
                        else origin.base_checkpoint,
                    )
                    job["checkpoint"] = await trainer.fit(
                        producers,
                        body.algorithm,
                        on_group=persist_group if fresh else None,
                        check_active=check_active if fresh or tito_job else None,
                    )
                except Exception as exc:
                    if fresh or tito_job:
                        if isinstance(exc, HTTPException) and exc.status_code == 423:
                            job.update(status="interrupted", error=str(exc.detail), checkpoint=None)
                            return await save_outcome()
                        reason = (
                            str(exc)
                            if isinstance(exc, IncompatibleTrainingTarget)
                            else "Sampling or training failed before a checkpoint was published."
                        )
                        job.update(status="failed", error=reason, checkpoint=None)
                        if isinstance(exc, ValueError) and str(exc).startswith(
                            "Training purpose grant"
                        ):
                            job["availability"] = "revoked"
                        return await save_outcome()
                    if isinstance(exc, IncompatibleTrainingTarget):
                        raise HTTPException(422, str(exc)) from exc
                    raise
                job["status"] = "completed" if job["checkpoint"] else "awaiting_samples"
                job["zero_variance_groups"] = trainer.zero_variance
                job["dropped_groups"] = trainer.dropped
                job["checkpoint_version"] = trainer.version
                for entry in source_manifest:
                    entry["used_for_update"] = entry["run_id"] in trainer.used_sources
                if job["checkpoint"]:
                    used_sources = [
                        entry
                        for entry in source_manifest
                        if entry["used_for_update"]
                    ]
                    job["checkpoint_lineage"] = {
                        "checkpoint_id": job["checkpoint"]["checkpoint_id"],
                        "sources": [
                            {
                                "source_kind": entry.get("source_kind", "journal_run"),
                                "run_id": entry["run_id"],
                                "source_sha256": entry["source_sha256"],
                                "training_grant_id": entry["training_grant_id"],
                                **(
                                    {
                                        key: entry.get(key)
                                        for key in (
                                            "manifest_id",
                                            "authorization_sha256",
                                            "retention_grant_id",
                                            "capture_grant_ids",
                                            "outcome_receipt_sha256",
                                            "source_family_id",
                                            "source_family_registration_sha256",
                                            "turns_sha256",
                                            "turns",
                                            "training_use_snapshot_sha256",
                                            "purpose_use_receipt_ids",
                                        )
                                    }
                                    if entry.get("source_kind") == "tito_manifest"
                                    else {}
                                ),
                            }
                            for entry in used_sources
                        ],
                    }
                if job["checkpoint"] and not await training_sources_active(
                    owner, used_sources, job,
                ):
                    job["checkpoint"] = None
                    job["availability"] = "revoked"
                    job["error"] = "Training authorization became inactive before publication."
                if holdouts and job["checkpoint"]:
                    report = job["holdout"]
                    report["baseline_checkpoint"] = learner.reference_baseline_id
                    report["candidate_checkpoint"] = job["checkpoint"]["checkpoint_id"]
                    try:
                        report.update(
                            await evaluate(learner, job["checkpoint"], holdouts)
                        )
                    except Exception:
                        # A sampler failure must preserve the optimizer result and never publish partial scores.
                        report["status"] = "scoring_failed"
                if (
                    body.vaultops_evaluation is not None
                    and prompts
                    and job["checkpoint"]
                ):
                    routing["candidate_checkpoint"] = job["checkpoint"]["checkpoint_id"]
                    try:
                        routing.update(
                            await compare_routing(
                                learner, job["checkpoint"], routing, prompts
                            )
                        )
                    except Exception:
                        routing["status"] = "scoring_failed"
            else:
                job.update(
                    zero_variance_groups=0, dropped_groups=0, checkpoint_version=0
                )
        if learning_controls.is_disabled(owner):
            if fresh or tito_job:
                job.update(
                    status="interrupted",
                    checkpoint=None,
                    error="Model and learning work was stopped by tenant control.",
                )
            else:
                raise HTTPException(
                    423, "Model and learning work was stopped by tenant control"
                )
        if fresh:
            return await save_outcome()
        if tito_job:
            try:
                await journal.save(owner, "job-" + job_id, revision, job)
            except Conflict:
                existing = await prior_job()
                return existing or await published_job(owner, job)
            return await published_job(owner, job)
        await journal.create(owner, "job-" + job_id, job)
        return await published_job(owner, job)

    @router.get("/v1/rl/jobs/{key}", responses=hosted_purpose_response)
    async def get_job(key: str, response: Response, owner=Depends(tenant)):
        response.headers["Cache-Control"] = "no-store"
        job = (await load(owner, "job-" + key, run=False))[1]
        return await published_job(
            owner,
            job | {"job_id": job.get("job_id", key)},
            expected_job_id=key,
        )

    @router.post(
        "/v1/rl/jobs/{key}/interrupt",
        responses={
            200: {"headers": CACHE_CONTROL_NO_STORE_HEADER},
            409: {"description": "Job is not an unfinished sampling or authorized TITO training job"},
        },
    )
    async def interrupt_job(key: str, response: Response, owner=Depends(tenant)):
        response.headers["Cache-Control"] = "no-store"
        revision, job = await load(owner, "job-" + key, run=False)
        if job["status"] == "interrupted":
            return await published_job(owner, job)
        interruptible_training = (
            job["status"] == "training"
            and isinstance(job.get("tito_training_binding_sha256"), str)
        )
        if job["status"] != "sampling" and not interruptible_training:
            raise HTTPException(
                409, "Only an unfinished sampling or authorized TITO training job can be interrupted"
            )
        job.update(
            status="interrupted",
            checkpoint=None,
            error="Publication stopped. An operation already submitted may finish.",
        )
        await journal.save(owner, "job-" + key, revision, job)
        return await published_job(owner, job)

    return router
