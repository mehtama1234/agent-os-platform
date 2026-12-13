"""Cross-product trajectory proposals, integrity receipts, revocation, and grouped splits router."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from packages.core.database import Conflict
from packages.plane3_flywheel.integrity_index import (
    IntegrityReceiptConflict,
    manifest_digest,
    receipt_payload,
)
from packages.plane3_flywheel.split_registry import GroupedSplit, freeze_grouped_split
from packages.plane3_flywheel.trajectory_manifest import TrajectoryManifest


def build_trajectories_router(
    *,
    tenant,
    trajectories,
    source_family_registry,
    evidence_verifier,
    integrity_index,
    splits,
    scrub_training_jobs_for_revocation,
    digest,
    logger,
    revocation_request_model,
    freeze_split_request_model,
    hosted_purpose_response: dict,
    cache_control_header: dict,
) -> APIRouter:
    router = APIRouter()

    @router.post("/v1/trajectories", status_code=201, responses=hosted_purpose_response)
    async def submit_trajectory(manifest: TrajectoryManifest, owner=Depends(tenant)):
        """Persist a tenant-submitted proposal without treating claims as verified."""
        if manifest.tenant_id != owner:
            raise HTTPException(403, "Tenant mismatch")
        try:
            payload = await trajectories.put(owner, manifest)
        except Conflict as exc:
            raise HTTPException(409, str(exc)) from exc
        return {
            "status": "proposed_unverified",
            "eligible_for_evaluation": False,
            "eligible_for_training": False,
            "manifest": payload,
            "revocation": None,
        }

    @router.get("/v1/trajectories/{trajectory_id}", responses=hosted_purpose_response)
    async def get_trajectory(trajectory_id: str, owner=Depends(tenant)):
        payload = await trajectories.get(owner, trajectory_id)
        if payload is None:
            raise HTTPException(404, "Trajectory unavailable")
        revocation = await trajectories.get_revocation(owner, trajectory_id)
        return {
            "status": "revoked" if revocation else "proposed_unverified",
            "eligible_for_evaluation": False,
            "eligible_for_training": False,
            "manifest": payload,
            "revocation": revocation,
        }

    @router.get(
        "/v1/trajectories/{trajectory_id}/integrity",
        responses=hosted_purpose_response,
    )
    async def verify_trajectory_record_integrity(trajectory_id: str, owner=Depends(tenant)):
        """Check supported persisted record identity without granting eligibility."""
        payload = await trajectories.get(owner, trajectory_id)
        if payload is None:
            tombstone = await trajectories.get_withdrawal_tombstone(owner, trajectory_id)
            if tombstone is not None:
                family_id = tombstone["source_family_id"]
                family = await source_family_registry.get(owner, family_id)
                if family is not None and family["status"] == "withdrawn":
                    checks = [
                        {
                            "product": member["product"],
                            "record_id": member["record_id"],
                            "record_integrity_status": "revoked",
                            "reason": f"{member['product']}_source_family_withdrawn",
                            "digest_matches": False,
                            "version_matches": False,
                        }
                        for member in family["members"]
                    ]
                    resolution = await source_family_registry.resolve_verified_records(
                        owner, family_id, checks
                    )
                    return {
                        "trajectory_id": trajectory_id,
                        "record_integrity_checks": checks,
                        "source_family_resolution": resolution,
                        "revoked": True,
                        "evaluation_eligible": False,
                        "training_eligible": False,
                        "eligibility_reasons": ["source_family_withdrawn"],
                    }
            raise HTTPException(404, "Trajectory unavailable")
        manifest = TrajectoryManifest.model_validate(payload)
        result = await evidence_verifier.verify(owner, manifest)
        revocation = await trajectories.get_revocation(owner, trajectory_id)
        result["revoked"] = revocation is not None
        return result

    @router.post(
        "/v1/trajectories/{trajectory_id}/integrity/receipts",
        status_code=201,
        responses={
            **hosted_purpose_response,
            409: {"description": "Current four-product evidence verification failed"},
        },
    )
    async def record_trajectory_integrity_receipt(
        trajectory_id: str, owner=Depends(tenant)
    ):
        """Persist a receipt only after the server verifies all current evidence."""
        payload = await trajectories.get(owner, trajectory_id)
        if payload is None:
            raise HTTPException(404, "Trajectory unavailable")
        if await trajectories.get_revocation(owner, trajectory_id):
            raise HTTPException(409, "Revoked trajectories cannot receive integrity receipts")
        manifest = TrajectoryManifest.model_validate(payload)
        report = await evidence_verifier.verify(owner, manifest)
        if not report.get("cross_product_record_identity_match", False):
            raise HTTPException(
                409,
                "Current four-product evidence and source-family verification failed",
            )
        try:
            result = await integrity_index.record(owner, manifest, report)
        except IntegrityReceiptConflict as exc:
            raise HTTPException(409, str(exc)) from exc
        return {
            **result,
            "receipt_integrity_valid": True,
            "currently_verified": True,
            "eligible_for_evaluation": False,
            "eligible_for_training": False,
        }

    @router.get(
        "/v1/trajectories/{trajectory_id}/integrity/receipts/{receipt_id}",
        responses={
            **hosted_purpose_response,
            404: {"description": "Integrity receipt unavailable"},
        },
    )
    async def get_trajectory_integrity_receipt(
        trajectory_id: str, receipt_id: str, owner=Depends(tenant)
    ):
        stored = await integrity_index.get(owner, trajectory_id, receipt_id)
        if stored is None:
            raise HTTPException(404, "Integrity receipt unavailable")
        manifest_payload = await trajectories.get(owner, trajectory_id)
        revoked = await trajectories.get_revocation(owner, trajectory_id) is not None
        current = False
        current_sha256 = None
        if manifest_payload is not None:
            manifest = TrajectoryManifest.model_validate(manifest_payload)
            current_sha256 = manifest_digest(manifest)
            if not revoked:
                report = await evidence_verifier.verify(owner, manifest)
                latest = receipt_payload(
                    owner, manifest, report, stored["receipt"].get("checked_at", "")
                )
                current = (
                    stored["receipt_integrity_valid"]
                    and current_sha256 == stored["receipt"]["manifest_sha256"]
                    and latest["record_integrity_checks"]
                    == stored["receipt"]["record_integrity_checks"]
                    and latest["source_family_resolution"]
                    == stored["receipt"].get("source_family_resolution")
                    and report.get("cross_product_record_identity_match") is True
                )
        return {
            **stored,
            "currently_verified": current,
            "revoked": revoked,
            "current_manifest_sha256": current_sha256,
            "eligible_for_evaluation": False,
            "eligible_for_training": False,
        }

    @router.post(
        "/v1/trajectories/{trajectory_id}/revoke",
        responses={
            200: {"headers": cache_control_header},
            202: {
                "description": "Revocation recorded; dependent training cleanup needs owner review",
                "headers": cache_control_header,
            },
        },
    )
    async def revoke_trajectory(
        trajectory_id: str,
        body: revocation_request_model,
        request: Request,
        response: Response,
        owner=Depends(tenant),
    ):
        event = await trajectories.revoke(
            owner,
            trajectory_id,
            body.reason,
            getattr(request.state, "operator", None) or owner,
        )
        if event is None:
            raise HTTPException(404, "Trajectory unavailable")
        response.headers["Cache-Control"] = "no-store"
        training_cleanup_status = "complete"
        try:
            await scrub_training_jobs_for_revocation(
                owner,
                source_run_id=trajectory_id,
                reason="trajectory_revoked",
            )
        except Exception:
            logger.error("Trajectory revocation training cleanup needs owner review")
            response.status_code = 202
            training_cleanup_status = "review_required"
        return {
            "status": "revoked",
            "training_cleanup_status": training_cleanup_status,
            "eligible_for_evaluation": False,
            "eligible_for_training": False,
            "revocation": event,
        }

    @router.post(
        "/v1/trajectory-splits", status_code=201, responses=hosted_purpose_response
    )
    async def freeze_trajectory_split(body: freeze_split_request_model, owner=Depends(tenant)):
        if body.tenant_id != owner:
            raise HTTPException(403, "Tenant mismatch")
        withdrawn_holdouts = await source_family_registry.list_withdrawn(
            owner, set(body.holdout_source_families)
        )
        if withdrawn_holdouts:
            raise HTTPException(
                409,
                "Withdrawn source families cannot enter a new split",
            )
        manifests = []
        for trajectory_id in body.trajectory_ids:
            if await trajectories.get_revocation(owner, trajectory_id):
                raise HTTPException(409, "Revoked trajectories cannot enter new splits")
            payload = await trajectories.get(owner, trajectory_id)
            if payload is None:
                raise HTTPException(404, "Trajectory unavailable")
            manifests.append(TrajectoryManifest.model_validate(payload))
        try:
            split = freeze_grouped_split(
                tenant_id=owner,
                split_id=body.split_id,
                manifests=manifests,
                holdout_source_families=set(body.holdout_source_families),
            )
            revoked_families = await source_family_registry.list_withdrawn(
                owner,
                set(split.train_source_families) | set(split.holdout_source_families),
            )
            if revoked_families:
                raise HTTPException(
                    409,
                    "Withdrawn source families cannot enter a new split",
                )
            payload = await splits.put(owner, split)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        except Conflict as exc:
            raise HTTPException(409, str(exc)) from exc
        return await get_trajectory_split(body.split_id, owner)

    @router.get(
        "/v1/trajectory-splits/{split_id}", responses=hosted_purpose_response
    )
    async def get_trajectory_split(split_id: str, owner=Depends(tenant)):
        payload = await splits.get(owner, split_id)
        if payload is None:
            raise HTTPException(404, "Split unavailable")
        try:
            split = GroupedSplit.model_validate(payload)
        except (TypeError, ValueError):
            return {
                "status": "lineage_review_required",
                "eligible_for_evaluation": False,
                "eligible_for_training": False,
                "split": None,
                "revoked_trajectory_ids": [],
                "revoked_source_family_ids": [],
                "lineage_review_candidate_count": 1,
                "lineage_review_candidate_ids_sha256": digest([owner, split_id]),
            }
        train_ids = list(split.train_trajectory_ids)
        holdout_ids = list(split.holdout_trajectory_ids)
        all_trajectory_ids = train_ids + holdout_ids
        revoked_ids = sorted(
            await trajectories.list_revoked(owner, all_trajectory_ids)
        )
        split_families = set(split.train_source_families) | set(split.holdout_source_families)
        revoked_families = sorted(
            await source_family_registry.list_withdrawn(owner, split_families)
        )
        current_manifests = await trajectories.get_many(owner, all_trajectory_ids)
        missing_ids = sorted(set(all_trajectory_ids) - set(current_manifests))
        expired_ids: list[str] = []
        lineage_review_ids: set[str] = set(missing_ids)
        manifest_models: list[TrajectoryManifest] = []
        expected_family_by_id = {
            **{trajectory_id: set(split.train_source_families) for trajectory_id in train_ids},
            **{trajectory_id: set(split.holdout_source_families) for trajectory_id in holdout_ids},
        }
        current_time = datetime.now(timezone.utc)
        for trajectory_id, document in current_manifests.items():
            try:
                manifest = TrajectoryManifest.model_validate(document)
            except (TypeError, ValueError):
                lineage_review_ids.add(trajectory_id)
                continue
            if manifest.tenant_id != owner or manifest.trajectory_id != trajectory_id:
                lineage_review_ids.add(trajectory_id)
                continue
            if manifest.source_family_id not in expected_family_by_id[trajectory_id]:
                lineage_review_ids.add(trajectory_id)
            if manifest.retention_until <= current_time:
                expired_ids.append(trajectory_id)
            manifest_models.append(manifest)
        if not missing_ids and not lineage_review_ids and not expired_ids:
            try:
                recomputed = freeze_grouped_split(
                    tenant_id=owner,
                    split_id=split_id,
                    manifests=manifest_models,
                    holdout_source_families=set(split.holdout_source_families),
                )
                if recomputed.model_dump(mode="json") != split.model_dump(mode="json"):
                    lineage_review_ids.update(all_trajectory_ids)
            except ValueError:
                lineage_review_ids.update(all_trajectory_ids)
        invalidated = bool(revoked_ids or revoked_families or expired_ids or lineage_review_ids)
        status = (
            "invalidated_by_revocation"
            if revoked_ids or revoked_families
            else "invalidated_by_retention"
            if expired_ids
            else "lineage_review_required"
            if lineage_review_ids
            else "frozen_unverified"
        )
        return {
            "status": status,
            "eligible_for_evaluation": False,
            "eligible_for_training": False,
            "split": None if invalidated else payload,
            "revoked_trajectory_ids": revoked_ids,
            "revoked_source_family_ids": revoked_families,
            "expired_trajectory_count": len(expired_ids),
            "expired_trajectory_ids_sha256": digest(sorted(expired_ids)),
            "lineage_review_candidate_count": len(lineage_review_ids),
            "lineage_review_candidate_ids_sha256": digest(sorted(lineage_review_ids)),
        }

    return router
