"""Supervised agent run lifecycle router (/v1/runs, /clarify, /approve, /stream)."""

import asyncio
import json
import time
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from fastapi.responses import StreamingResponse

from packages.core.database import Conflict
from packages.core.schemas import AgentRun


def build_runs_router(
    *,
    tenant,
    runtime,
    policy,
    source_family_registry,
    product_artifact_retention_deadline,
    digest,
    tenant_catalog,
    journal,
    root: Path,
    fingerprint,
    products: dict,
    emit,
    purpose_consents,
    advance,
    load,
    training_source_digest,
    approve,
    terminal_statuses,
    run_request_model,
    clarification_model,
    approval_model,
    hosted_sensitive_purpose_response: dict,
    cache_control_header: dict,
) -> APIRouter:
    router = APIRouter()

    async def execute(doc, owner, revision):
        if doc["run"]["product"] == "forgeproof" and runtime.environment in {
            "staging",
            "production",
        }:
            raise HTTPException(
                503,
                "ForgeProof execution is disabled until the hosted sandbox passes qualification.",
            )

        async def persist():
            nonlocal revision
            doc["lease_until"] = time.time() + 90
            await journal.save(owner, doc["run"]["run_id"], revision, doc)
            revision += 1

        try:
            await advance(doc, policy, persist)
        except Conflict:
            raise
        except Exception:
            doc["run"]["status"] = "failed"
            doc["cap_hash"] = None
            emit(
                doc,
                "verifier_completed",
                verified=False,
                reason="Execution failed before proof. Inspect provider or sandbox configuration.",
            )
        doc["lease_until"] = 0
        await journal.save(owner, doc["run"]["run_id"], revision, doc)

    @router.post(
        "/v1/runs",
        status_code=201,
        response_model=AgentRun,
        responses={
            **hosted_sensitive_purpose_response,
            201: {"headers": cache_control_header},
        },
    )
    async def launch(body: run_request_model, owner=Depends(tenant)):
        if owner != body.tenant_id:
            raise HTTPException(403, "Tenant mismatch")
        if body.product == "forgeproof" and runtime.environment in {
            "staging",
            "production",
        }:
            raise HTTPException(
                503,
                "ForgeProof execution is disabled until the hosted sandbox passes qualification.",
            )
        if body.model_id != policy.model_id or body.risk_policy_id not in (
            None,
            "fixture",
        ):
            raise HTTPException(422, "Unknown model or policy")
        purpose_binding = None
        if body.source_family_id is not None:
            family = await source_family_registry.get(owner, body.source_family_id)
            if family is None or family.get("status") != "active":
                raise HTTPException(403, "An active registered source family is required")
            if not any(
                isinstance(member, dict)
                and member.get("product") == body.product
                and member.get("source_ref") == body.source_ref
                and member.get("source_sha256") == body.source_sha256
                for member in family.get("members", [])
            ):
                raise HTTPException(
                    403, "Run source does not match the registered family member"
                )
            retention_until = product_artifact_retention_deadline(owner)
            if retention_until is None:
                raise HTTPException(
                    503,
                    "Source-bound runs require an owner-configured product retention horizon.",
                )
            grant_bindings = [
                {
                    "grant_id": body.evaluation_grant_id,
                    "purpose": "evaluation",
                    "source_ref": body.source_ref,
                    "source_sha256": body.source_sha256,
                },
                {
                    "grant_id": body.retention_grant_id,
                    "purpose": "retention",
                    "source_ref": body.source_ref,
                    "source_sha256": body.source_sha256,
                },
            ]
            snapshot_sha256 = digest(body.model_dump(mode="json"))
            purpose_binding = {
                "schema_version": "run-purpose-binding.v1",
                "tenant_id": owner,
                "source_family_id": body.source_family_id,
                "source_ref": body.source_ref,
                "source_sha256": body.source_sha256,
                "snapshot_sha256": snapshot_sha256,
                "grant_bindings": grant_bindings,
                "retention_until": retention_until,
            }
        catalog, releases, _ = await tenant_catalog(
            journal, owner, root / "skills", policy
        )
        if set(body.skill_slugs) - catalog.keys():
            raise HTTPException(422, "Unknown skill")
        if any(
            slug not in body.skill_slugs or fingerprint(catalog[slug]) != expected
            for slug, expected in body.expected_skill_revisions.items()
        ):
            raise HTTPException(
                409, "The selected skill changed. Refresh and review its revision."
            )
        run = AgentRun(
            run_id=uuid4().hex,
            tenant_id=owner,
            product=body.product,
            model_id=policy.model_id,
            status="clarifying",
            pinned_rules_sha256=digest(body.pinned_rules),
        )
        doc = dict(
            run=run.model_dump(),
            request=body.model_dump(),
            skill_snapshot={
                slug: catalog[slug].model_dump() for slug in body.skill_slugs
            },
            skill_revisions={
                slug: {
                    "sha256": fingerprint(catalog[slug]),
                    "proof_id": releases.get(slug, {}).get("proof_id"),
                }
                for slug in body.skill_slugs
            },
            events=[],
            turns=[],
            answers={},
            cap_hash=None,
            purpose_binding=purpose_binding,
            retention_until=(purpose_binding or {}).get("retention_until"),
        )
        if body.clarify_first or body.product in {"forgeproof", "vaultops"}:
            questions = products[body.product][0].clarification_questions(body.task)
            emit(
                doc,
                "clarification_needed",
                questions=[q.model_dump() for q in questions],
            )
        if purpose_binding is not None and not purpose_consents.authorize_and_record_use_bundle(
            owner,
            purpose_binding["grant_bindings"],
            source_family_id=purpose_binding["source_family_id"],
            product=body.product,
            operation="supervised_run",
            snapshot_sha256=purpose_binding["snapshot_sha256"],
        ):
            raise HTTPException(
                403,
                "Active exact-source evaluation and retention grants are required.",
            )
        await journal.create(owner, run.run_id, doc)
        if not doc["events"]:
            await execute(doc, owner, 0)
        return doc["run"]

    @router.get(
        "/v1/runs/{key}",
        responses={
            **hosted_sensitive_purpose_response,
            200: {"headers": cache_control_header},
        },
    )
    async def read_run(key: str, owner=Depends(tenant)):
        _, doc = await load(owner, key)
        return {
            "run": doc["run"],
            "proof": doc.get("proof"),
            "draft_rule": doc.get("draft_rule"),
            "training_source_sha256": training_source_digest(doc),
        }

    @router.post(
        "/v1/runs/{key}/clarify",
        responses={
            **hosted_sensitive_purpose_response,
            200: {"headers": cache_control_header},
        },
    )
    async def clarify(key: str, body: clarification_model, owner=Depends(tenant)):
        revision, doc = await load(owner, key)
        recovering = (
            doc["run"]["status"] == "running"
            and doc.get("lease_until", 0) < time.time()
            and doc["answers"] == body.answers
        )
        if doc["run"]["status"] != "clarifying" and not recovering:
            if doc["answers"] == body.answers:
                return doc["run"]
            raise HTTPException(409, "No clarification pending")
        if set(body.answers) != {"scope"} or not body.answers["scope"].strip():
            raise HTTPException(422, "Answer the scope question")
        doc["answers"] = body.answers
        await execute(doc, owner, revision)
        return doc["run"]

    @router.post(
        "/v1/runs/{key}/approve",
        responses={
            **hosted_sensitive_purpose_response,
            200: {"headers": cache_control_header},
        },
    )
    async def review(key: str, body: approval_model, owner=Depends(tenant)):
        revision, doc = await load(owner, key)
        if doc.get("artifacts", {}).get("review") == body.model_dump():
            return doc["run"]
        try:
            approve(doc, body)
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        await journal.save(owner, key, revision, doc)
        return doc["run"]

    @router.get(
        "/v1/runs/{key}/stream",
        responses={
            **hosted_sensitive_purpose_response,
            200: {"headers": cache_control_header},
        },
    )
    async def stream(
        key: str,
        request: Request,
        owner=Depends(tenant),
        last_event_id: int = Header(0, ge=0),
    ):
        await load(owner, key)

        async def events():
            cursor = last_event_id
            while not await request.is_disconnected():
                _, doc = await load(owner, key)
                for event in doc["events"][cursor:]:
                    cursor = int(event["event_id"])
                    yield f"id: {cursor}\ndata: {json.dumps(event)}\n\n"
                if doc["run"]["status"] in terminal_statuses:
                    break
                await asyncio.sleep(0.15)

        return StreamingResponse(
            events(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
        )

    return router
