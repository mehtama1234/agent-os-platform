"""Tenant-local, read-only routing releases. The rules queue remains the recovery path."""

from datetime import datetime, timezone
import hashlib
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import func, insert, select, update
from sqlalchemy.exc import IntegrityError

from packages.core.database import Conflict, records, set_tenant_context
from packages.plane1_execution.tool_dispatch import digest
from packages.plane2_verification.macro_mcc import score_macro_mcc
from packages.plane3_flywheel.tinker_adapter import open_checkpoint
from packages.products.vaultops.routing_eval import (
    freeze_routing_suite,
    routing_choice,
    routing_prompts,
)
from packages.products.vaultops.shadow import ShadowInput, Source
from .release_cohorts import reserve
from .shadow_reviews import events, identified_report
from .shadow_contract import PilotError, Routing, RoutingMetrics

KEY = "vaultops-routing-state"
Id = Annotated[str, Field(pattern="^[a-f0-9]{32}$")]


class Evaluation(Source):
    request_id: Id
    job_id: Id
    snapshots: ShadowInput


class Change(Source):
    request_id: Id
    expected_revision: int = Field(ge=0)
    action: Literal["promote", "rollback", "revoke_checkpoint", "revoke_source"]
    target_id: str = Field(min_length=1, max_length=1024)
    reason: str = Field(min_length=1, max_length=1000, pattern=r"\S")


class ReleaseRef(BaseModel):
    job_id: Id
    checkpoint_id: str
    sources: list[str]
    evaluation_id: Id


class ReleaseEvent(Change):
    actor: str
    at: str
    intent: str
    active: Id | None
    target_redacted: bool = False


class ReleaseState(BaseModel):
    revision: int
    stack: list[ReleaseRef]
    revoked_checkpoints: list[str]
    revoked_sources: list[str]
    history: list[ReleaseEvent]
    invalidations: list[dict] = Field(default_factory=list)


class DecisionTrace(BaseModel):
    disposition: Routing
    prompt_token_ids: list[int]
    output_token_ids: list[int]
    sampling_logprobs: list[float]
    action_loss_mask: list[int]
    choice_token_ids: list[int]
    choice_logprobs: list[float]


class ReleaseCase(BaseModel):
    case_id: str
    evidence_hash: str
    review_revision: int
    incumbent: Routing
    expected: Routing
    operator_source: Literal["credential"]
    prompt_sha256: str


class ReleaseSuite(BaseModel):
    suite_sha256: str
    manifest: list[ReleaseCase]
    total: int
    eligible: int


class ReleaseEvaluation(BaseModel):
    evaluation_id: Id
    status: Literal["pending", "eligible", "rejected"]
    revision: int
    actor: str
    created_at: str
    reference: ReleaseRef
    incumbent: ReleaseRef | None
    suite: ReleaseSuite
    candidate: RoutingMetrics | None = None
    rules: RoutingMetrics | None = None
    incumbent_score: RoutingMetrics | None = None
    decisions: dict[str, DecisionTrace] | None = None
    incumbent_decisions: dict[str, DecisionTrace] | None = None


class RoutingPrediction(BaseModel):
    source: Literal["rules", "checkpoint"]
    reason: str | None = None
    prediction_id: Id | None = None
    at: str | None = None
    revision: int | None = None
    release: ReleaseRef | None = None
    traces: dict[str, DecisionTrace] | None = None
    evidence: dict[str, str] | None = None
    decisions: dict[str, Routing]


def clock():
    return datetime.now(timezone.utc).isoformat()


def empty_state():
    return dict(
        revision=0, stack=[], revoked_checkpoints=[], revoked_sources=[], history=[],
        invalidations=[], history_tombstones=[],
    )


def valid_release_tombstone(document, *, record_id: str | None = None) -> bool:
    """Return whether a release purge marker is a complete digest-only record."""
    if not isinstance(document, dict):
        return False
    allowed_fields = {
        "evaluation_id",
        "tenant_id",
        "status",
        "payload_purged",
        "payload_purged_at",
        "purge_reason_code",
        "release_payload_sha256",
        "job_id_sha256",
        "external_checkpoint_deletion",
    }
    evaluation_id = document.get("evaluation_id")
    payload_digest = document.get("release_payload_sha256")
    purge_time = document.get("payload_purged_at")
    reason = document.get("purge_reason_code")
    status = document.get("status")
    if (
        set(document) - allowed_fields
        or type(document.get("payload_purged")) is not bool
        or document["payload_purged"] is not True
        or not isinstance(status, str)
        or status not in {"purged", "revoked"}
        or not isinstance(evaluation_id, str)
        or len(evaluation_id) != 32
        or any(char not in "0123456789abcdef" for char in evaluation_id)
        or (record_id is not None and record_id != "release-" + evaluation_id)
        or not isinstance(payload_digest, str)
        or len(payload_digest) != 64
        or any(char not in "0123456789abcdef" for char in payload_digest)
        or not isinstance(reason, str)
        or not reason
        or len(reason) > 32
        or not isinstance(purge_time, str)
    ):
        return False
    tenant_id = document.get("tenant_id")
    if tenant_id is not None and (not isinstance(tenant_id, str) or not tenant_id):
        return False
    job_digest = document.get("job_id_sha256")
    if job_digest is not None and (
        not isinstance(job_digest, str)
        or len(job_digest) != 64
        or any(char not in "0123456789abcdef" for char in job_digest)
    ):
        return False
    external_deletion = document.get("external_checkpoint_deletion")
    if external_deletion is not None and external_deletion != "not_verified":
        return False
    try:
        parsed_time = datetime.fromisoformat(purge_time.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError):
        return False
    return parsed_time.tzinfo is not None and parsed_time.utcoffset() is not None


def release_payload_is_purged(document, *, record_id: str) -> bool:
    if "payload_purged" not in document:
        return False
    if type(document.get("payload_purged")) is not bool:
        raise HTTPException(503, "Release record requires owner review")
    if not document["payload_purged"]:
        return False
    if not valid_release_tombstone(document, record_id=record_id):
        raise HTTPException(503, "Release tombstone requires owner review")
    return True


async def purge_expired_release_evaluations(
    engine,
    tenant_id: str,
    *,
    retention_days: int | None,
    now: datetime | None = None,
    apply: bool = False,
) -> dict:
    """Scrub expired terminal evaluations while preserving active releases and IDs."""
    if retention_days is None:
        return {
            "status": "not_configured",
            "mode": "apply" if apply else "dry_run",
            "detail": "Tenant-specific VaultOps release retention is required",
        }
    if type(retention_days) is not int or not 1 <= retention_days <= 36500:
        return {
            "status": "review_required",
            "mode": "apply" if apply else "dry_run",
            "error": "invalid_retention_days",
        }
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        raise ValueError("release retention time must include a timezone")
    current = current.astimezone(timezone.utc)
    cutoff = current.timestamp() - retention_days * 86400
    candidates = []
    active_expired = 0
    pending_expired = 0
    invalid_evaluation_metadata = 0
    state_invalid = False
    scrubbed_history = 0
    async with engine.begin() as connection:
        await set_tenant_context(connection, tenant_id)
        state_row = (await connection.execute(
            select(records.c.revision, records.c.document)
            .where(records.c.tenant == tenant_id, records.c.id == KEY)
            .with_for_update()
        )).first()
        state = state_row.document if state_row else None
        active_ids = set()
        if state_row:
            if (
                not isinstance(state, dict)
                or type(state.get("revision")) is not int
                or state["revision"] < 0
                or state["revision"] != state_row.revision
                or not isinstance(state.get("stack"), list)
                or any(
                    not isinstance(ref, dict)
                    or not isinstance(ref.get("evaluation_id"), str)
                    for ref in state.get("stack", [])
                )
                or not isinstance(state.get("history"), list)
                or not isinstance(state.get("invalidations", []), list)
                or not isinstance(state.get("history_tombstones", []), list)
                or any(
                    not isinstance(value, str)
                    or len(value) != 64
                    or any(char not in "0123456789abcdef" for char in value)
                    for value in state.get("history_tombstones", [])
                )
                or any(not isinstance(event, dict) for event in state.get("history", []))
                or any(not isinstance(event, dict) for event in state.get("invalidations", []))
            ):
                state_invalid = True
            else:
                active_ids = {
                    ref.get("evaluation_id")
                    for ref in state["stack"]
                    if isinstance(ref, dict) and isinstance(ref.get("evaluation_id"), str)
                }
        rows = (await connection.execute(
            select(records.c.id, records.c.revision, records.c.document)
            .where(
                records.c.tenant == tenant_id,
                records.c.id.like("release-%"),
            )
            .order_by(records.c.id)
            .with_for_update()
        )).all()
        for row in rows:
            document = row.document
            if isinstance(document, dict) and "payload_purged" in document:
                if type(document.get("payload_purged")) is not bool:
                    invalid_evaluation_metadata += 1
                    continue
                if document["payload_purged"]:
                    if valid_release_tombstone(document, record_id=row.id):
                        continue
                    invalid_evaluation_metadata += 1
                    continue
            if not isinstance(document, dict):
                invalid_evaluation_metadata += 1
                continue
            created_at = document.get("created_at")
            try:
                created = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
                if created.tzinfo is None or created.utcoffset() is None:
                    raise ValueError("release evaluation timestamp lacks timezone")
                timestamp = created.astimezone(timezone.utc).timestamp()
            except (AttributeError, TypeError, ValueError, OverflowError):
                invalid_evaluation_metadata += 1
                continue
            if timestamp > cutoff:
                continue
            evaluation_id = document.get("evaluation_id")
            if (
                not isinstance(evaluation_id, str)
                or len(evaluation_id) != 32
                or any(char not in "0123456789abcdef" for char in evaluation_id)
                or row.id != "release-" + evaluation_id
            ):
                invalid_evaluation_metadata += 1
                continue
            if document.get("status") == "pending":
                pending_expired += 1
            elif document.get("status") not in {"eligible", "rejected"}:
                invalid_evaluation_metadata += 1
            elif evaluation_id in active_ids:
                active_expired += 1
            else:
                candidates.append((row, evaluation_id, document))

        blocked_by_state = state_invalid and bool(candidates)
        if apply and not blocked_by_state:
            purged_ids = {evaluation_id for _row, evaluation_id, _doc in candidates}
            purged_at = current.isoformat()
            for row, evaluation_id, document in candidates:
                tombstone = {
                    "evaluation_id": evaluation_id,
                    "tenant_id": tenant_id,
                    "status": "purged",
                    "payload_purged": True,
                    "payload_purged_at": purged_at,
                    "purge_reason_code": "retention_expired",
                    "release_payload_sha256": digest(document),
                }
                result = await connection.execute(
                    update(records)
                    .where(
                        records.c.tenant == tenant_id,
                        records.c.id == row.id,
                        records.c.revision == row.revision,
                    )
                    .values(revision=row.revision + 1, document=tombstone)
                )
                if result.rowcount != 1:
                    raise RuntimeError("VaultOps release retention lost an evaluation race")
            if purged_ids:
                if state_row:
                    for event in state["history"]:
                        changed = False
                        target = event.get("target_id")
                        if isinstance(target, str) and target in purged_ids:
                            event["target_id"] = "sha256:" + digest(target)
                            event["target_redacted"] = True
                            event["reason"] = "retention_expired"
                            changed = True
                        active_id = event.get("active")
                        if isinstance(active_id, str) and active_id in purged_ids:
                            event["active"] = None
                            changed = True
                        if changed:
                            scrubbed_history += 1
                    for invalidation in state.get("invalidations", []):
                        evaluation_id = invalidation.get("evaluation_id")
                        if isinstance(evaluation_id, str) and evaluation_id in purged_ids:
                            invalidation["evaluation_id"] = "sha256:" + digest(evaluation_id)
                    state["revision"] += 1
                    result = await connection.execute(
                        update(records)
                        .where(
                            records.c.tenant == tenant_id,
                            records.c.id == KEY,
                            records.c.revision == state_row.revision,
                        )
                        .values(revision=state_row.revision + 1, document=state)
                    )
                    if result.rowcount != 1:
                        raise RuntimeError("VaultOps release retention lost a state race")
                else:
                    # Materialize a revision so a concurrently loaded empty state
                    # cannot promote one of the just-purged evaluations afterward.
                    state = empty_state()
                    state["revision"] = 1
                    await connection.execute(
                        insert(records).values(
                            tenant=tenant_id,
                            id=KEY,
                            revision=1,
                            document=state,
                        )
                    )

    candidate_ids = sorted(evaluation_id for _row, evaluation_id, _doc in candidates)
    purged_ids = candidate_ids if apply and not blocked_by_state else []
    status = (
        "review_required"
        if invalid_evaluation_metadata or pending_expired or active_expired or blocked_by_state or state_invalid
        else "complete"
    )
    return {
        "status": status,
        "mode": "apply" if apply else "dry_run",
        "retention_days": retention_days,
        "cutoff": datetime.fromtimestamp(cutoff, timezone.utc).isoformat(),
        "candidate_count": len(candidate_ids),
        "candidate_ids_sha256": hashlib.sha256("\n".join(candidate_ids).encode()).hexdigest(),
        "purged_count": len(purged_ids),
        "purged_ids_sha256": hashlib.sha256("\n".join(purged_ids).encode()).hexdigest(),
        "active_expired_retained": active_expired,
        "pending_expired_retained": pending_expired,
        "invalid_or_missing_evaluation_metadata": invalid_evaluation_metadata,
        "routing_history_events_redacted": scrubbed_history if apply else 0,
        "state_malformed": state_invalid,
    }


async def purge_expired_release_history(
    engine,
    tenant_id: str,
    *,
    retention_days: int | None,
    now: datetime | None = None,
    apply: bool = False,
) -> dict:
    """Prune expired operator events but keep request-ID reuse tombstones."""
    if retention_days is None:
        return {
            "status": "not_configured",
            "mode": "apply" if apply else "dry_run",
            "detail": "Tenant-specific VaultOps routing-history retention is required",
        }
    if type(retention_days) is not int or not 1 <= retention_days <= 36500:
        return {
            "status": "review_required",
            "mode": "apply" if apply else "dry_run",
            "error": "invalid_retention_days",
        }
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        raise ValueError("routing-history retention time must include a timezone")
    current = current.astimezone(timezone.utc)
    cutoff = current.timestamp() - retention_days * 86400
    candidate_ids = []
    candidate_event_count = 0
    invalid_metadata = 0
    state_malformed = False
    purged_count = 0
    added_tombstone_count = 0
    async with engine.begin() as connection:
        await set_tenant_context(connection, tenant_id)
        state_row = (await connection.execute(
            select(records.c.revision, records.c.document)
            .where(records.c.tenant == tenant_id, records.c.id == KEY)
            .with_for_update()
        )).first()
        if state_row:
            state = state_row.document
            tombstones = state.get("history_tombstones", []) if isinstance(state, dict) else None
            if (
                not isinstance(state, dict)
                or type(state.get("revision")) is not int
                or state.get("revision") != state_row.revision
                or not isinstance(state.get("history"), list)
                or not isinstance(tombstones, list)
                or any(
                    not isinstance(value, str)
                    or len(value) != 64
                    or any(char not in "0123456789abcdef" for char in value)
                    for value in tombstones
                )
                or any(not isinstance(event, dict) for event in state.get("history", []))
            ):
                state_malformed = True
            else:
                candidates = []
                for event_index, event in enumerate(state["history"]):
                    try:
                        event_time = datetime.fromisoformat(
                            event["at"].replace("Z", "+00:00")
                        )
                        if event_time.tzinfo is None or event_time.utcoffset() is None:
                            raise ValueError("history timestamp lacks timezone")
                    except (KeyError, AttributeError, TypeError, ValueError):
                        invalid_metadata += 1
                        continue
                    if event_time.astimezone(timezone.utc).timestamp() > cutoff:
                        continue
                    request_id = event.get("request_id")
                    if (
                        not isinstance(request_id, str)
                        or len(request_id) != 32
                        or any(char not in "0123456789abcdef" for char in request_id)
                    ):
                        invalid_metadata += 1
                        continue
                    request_hash = hashlib.sha256(request_id.encode()).hexdigest()
                    candidates.append((event_index, request_id, request_hash))
                candidate_ids = sorted({request_hash for _index, _request_id, request_hash in candidates})
                candidate_event_count = len(candidates)
                if apply and candidates and not invalid_metadata:
                    candidate_indexes = {index for index, _request_id, _hash in candidates}
                    state["history"] = [
                        event
                        for index, event in enumerate(state["history"])
                        if index not in candidate_indexes
                    ]
                    added_tombstone_count = len(set(candidate_ids) - set(tombstones))
                    state["history_tombstones"] = sorted(set(tombstones) | set(candidate_ids))
                    state["revision"] += 1
                    result = await connection.execute(
                        update(records)
                        .where(
                            records.c.tenant == tenant_id,
                            records.c.id == KEY,
                            records.c.revision == state_row.revision,
                        )
                        .values(revision=state_row.revision + 1, document=state)
                    )
                    if result.rowcount != 1:
                        raise RuntimeError("VaultOps routing-history purge lost a state race")
                    purged_count = len(candidates)

    status = "review_required" if invalid_metadata or state_malformed else "complete"
    return {
        "status": status,
        "mode": "apply" if apply else "dry_run",
        "retention_days": retention_days,
        "cutoff": datetime.fromtimestamp(cutoff, timezone.utc).isoformat(),
        "candidate_count": candidate_event_count,
        "candidate_request_ids_sha256": hashlib.sha256(
            "\n".join(candidate_ids).encode()
        ).hexdigest(),
        "pruned_events": purged_count,
        "pruned_request_id_tombstones": added_tombstone_count,
        "invalid_or_missing_event_metadata": invalid_metadata,
        "state_malformed": state_malformed,
    }


async def scrub_release_artifacts_for_job(journal, tenant_id: str, job_id: str, reason: str) -> None:
    """Remove revoked job references from routing state and tombstone its evaluations."""
    from packages.core.database import Conflict, records, set_tenant_context

    now = clock()
    async with journal.engine.connect() as connection:
        await set_tenant_context(connection, tenant_id)
        rows = (await connection.execute(
            select(records.c.id, records.c.revision, records.c.document)
            .where(records.c.tenant == tenant_id, records.c.id.like("release-%"))
        )).all()

    invalidated_evaluations: dict[str, str] = {}
    private_identifiers = {job_id}
    release_tombstones = []
    for row in rows:
        document = row.document
        if not isinstance(document, dict):
            raise RuntimeError("vaultops release record is malformed during job revocation")
        if "payload_purged" in document:
            if type(document.get("payload_purged")) is not bool:
                raise RuntimeError("vaultops release purge marker is malformed")
            if document["payload_purged"]:
                if not valid_release_tombstone(document, record_id=row.id):
                    raise RuntimeError("vaultops release tombstone is malformed")
                continue
        reference = document.get("reference")
        incumbent = document.get("incumbent")
        refs_to_check = [reference] + ([incumbent] if incumbent is not None else [])
        if (
            "incumbent" not in document
            or not isinstance(document.get("evaluation_id"), str)
            or not document.get("evaluation_id")
            or not isinstance(reference, dict)
            or any(
                not isinstance(ref, dict)
                or not isinstance(ref.get("job_id"), str)
                or not ref.get("job_id")
                or not isinstance(ref.get("checkpoint_id"), str)
                or not ref.get("checkpoint_id")
                or not isinstance(ref.get("sources"), list)
                or any(not isinstance(source, str) or not source for source in ref["sources"])
                for ref in refs_to_check
            )
        ):
            raise RuntimeError("vaultops release lineage is malformed during job revocation")
        refs = [reference, incumbent]
        matches = [ref for ref in refs if isinstance(ref, dict) and ref.get("job_id") == job_id]
        if not matches:
            continue
        evaluation_id = document.get("evaluation_id")
        if isinstance(evaluation_id, str):
            invalidated_evaluations[evaluation_id] = row.id
            private_identifiers.add(evaluation_id)
        for ref in matches:
            sources = ref.get("sources")
            if not isinstance(sources, list):
                sources = []
            for identifier in [ref.get("checkpoint_id"), *sources]:
                if isinstance(identifier, str):
                    private_identifiers.add(identifier)
        tombstone = {
            "evaluation_id": evaluation_id,
            "tenant_id": tenant_id,
            "status": "revoked",
            "payload_purged": True,
            "payload_purged_at": now,
            "purge_reason_code": reason,
            "release_payload_sha256": digest(document),
            "job_id_sha256": digest(job_id),
            "external_checkpoint_deletion": "not_verified",
        }
        release_tombstones.append((row.id, row.revision, tombstone))

    state_key = KEY
    for _ in range(3):
        loaded = await journal.load(tenant_id, state_key)
        if loaded is None:
            break
        revision, state = loaded
        if (
            not isinstance(state, dict)
            or type(state.get("revision")) is not int
            or state.get("revision") != revision
            or not isinstance(state.get("stack"), list)
            or any(not isinstance(ref, dict) for ref in state["stack"])
            or not isinstance(state.get("history"), list)
            or any(not isinstance(event, dict) for event in state["history"])
            or not isinstance(state.get("invalidations", []), list)
            or any(
                not isinstance(item, dict)
                for item in state.get("invalidations", [])
            )
        ):
            raise RuntimeError("vaultops routing state is malformed during job revocation")
        stack = state.get("stack", [])
        matching = [ref for ref in stack if isinstance(ref, dict) and ref.get("job_id") == job_id]
        for ref in matching:
            evaluation_id = ref.get("evaluation_id")
            if isinstance(evaluation_id, str):
                invalidated_evaluations.setdefault(evaluation_id, "")
                private_identifiers.add(evaluation_id)
            sources = ref.get("sources")
            if not isinstance(sources, list):
                sources = []
            private_identifiers.update(
                identifier for identifier in [ref.get("checkpoint_id"), *sources]
                if isinstance(identifier, str)
            )
        state_changed = bool(matching)
        state["stack"] = [ref for ref in stack if ref not in matching]
        state.setdefault("invalidations", [])
        existing = {item.get("evaluation_id") for item in state["invalidations"] if isinstance(item, dict)}
        for evaluation_id in sorted(invalidated_evaluations):
            if evaluation_id in existing:
                continue
            state["invalidations"].append({
                "evaluation_id": evaluation_id,
                "reference_sha256": digest(next((ref for ref in matching if ref.get("evaluation_id") == evaluation_id), evaluation_id)),
                "reason_code": reason,
                "invalidated_at": now,
            })
            state_changed = True
        for event in state.get("history", []):
            if isinstance(event, dict) and event.get("target_id") in private_identifiers:
                event["target_id"] = "sha256:" + digest(event["target_id"])
                event["target_redacted"] = True
                event["reason"] = "revoked_source_invalidated"
                state_changed = True
        if not state_changed:
            break
        state["revision"] = int(state.get("revision", 0)) + 1
        try:
            await journal.save(tenant_id, state_key, revision, state)
            break
        except Conflict:
            continue
    else:
        raise Conflict("vaultops routing state changed during all job revocation retries")

    # Keep source identifiers available until routing history has been scrubbed.
    # If a write fails partway through, the active release rows make the next
    # pass able to reconstruct the complete private-identifier set.
    for release_key, release_revision, tombstone in release_tombstones:
        try:
            await journal.save(
                tenant_id, release_key, release_revision, tombstone
            )
        except Conflict:
            current = await journal.load(tenant_id, release_key)
            if (
                current
                and isinstance(current[1], dict)
                and current[1].get("payload_purged") is True
                and valid_release_tombstone(
                    current[1], record_id=release_key
                )
            ):
                continue
            raise


def eligible_release(ref, state):
    return ref["checkpoint_id"] not in state["revoked_checkpoints"] and not set(
        ref["sources"]
    ).intersection(state["revoked_sources"])


def grade(labels, predictions):
    return score_macro_mcc(
        ["review"],
        "review",
        [["review"] if x == "review" else [] for x in labels],
        [["review"] if x == "review" else [] for x in predictions],
    )


async def reviews_match(conn, owner, manifest):
    expected = {row["case_id"]: row["review_revision"] for row in manifest}
    rows = await conn.execute(
        select(events.c.case_id, func.max(events.c.revision))
        .where(events.c.tenant == owner, events.c.case_id.in_(expected))
        .group_by(events.c.case_id)
    )
    return dict(rows.all()) == expected


async def latest_reviews(engine, owner, manifest):
    async with engine.connect() as conn:
        await set_tenant_context(conn, owner)
        return await reviews_match(conn, owner, manifest)


def release_routes(
    journal,
    reviews,
    tenant,
    managers,
    trajectories=None,
    *,
    training_grants_active=None,
    learning_enabled=True,
):
    router = APIRouter(
        prefix="/v1/vaultops/routing",
        responses={
            401: {"model": PilotError, "description": "Tenant credential required"},
        },
    )
    manager_errors = {
        403: {
            "model": PilotError,
            "description": "Named release authority required for this tenant",
        },
        404: {"model": PilotError, "description": "Selected tenant record unavailable"},
    }
    change_errors = {
        **manager_errors,
        409: {
            "model": PilotError,
            "description": "Cohort, revision, grant or request identity conflict",
        },
        503: {
            "model": PilotError,
            "description": "Checkpoint promotion is disabled until purpose-specific consent is enforced",
        },
    }

    async def operator(request: Request, owner=Depends(tenant)):
        name = getattr(request.state, "operator", None)
        if name is None or name not in managers.get(owner, []):
            raise HTTPException(403, "A named release operator is required")
        return owner, name

    async def eligible_for_release(owner, ref, state):
        if not eligible_release(ref, state):
            return False
        if training_grants_active is not None:
            job_row = await journal.load(owner, "job-" + ref["job_id"])
            if job_row is None:
                return False
            used = [
                source
                for source in job_row[1].get("source_manifest", [])
                if source.get("used_for_update")
            ]
            if not used or not await training_grants_active(owner, used, job_row[1]):
                return False
        if trajectories is not None:
            return not await trajectories.list_revoked(owner, ref["sources"])
        return True

    async def record(owner, key):
        row = await journal.load(owner, key)
        if row is None:
            raise HTTPException(404, "Tenant record unavailable")
        return row

    async def state_for(owner):
        row = await journal.load(owner, KEY)
        state = row[1] if row else empty_state()
        state["stack"] = [
            ref
            for ref in state["stack"]
            if await eligible_for_release(owner, ref, state)
        ]
        return state

    async def run_candidate(owner, job_id, prompts):
        _, job = await record(owner, "job-" + job_id)
        if training_grants_active is not None:
            used = [
                source
                for source in job.get("source_manifest", [])
                if source.get("used_for_update")
            ]
            if not used or not await training_grants_active(owner, used, job):
                raise ValueError("Checkpoint training authorization is inactive")
        encode, scorer = await open_checkpoint(job)
        return {
            key: await routing_choice(encode, scorer, prompt)
            for key, prompt in prompts.items()
        }

    @router.get(
        "/state",
        response_model=ReleaseState,
        responses={
            503: {
                "model": PilotError,
                "description": "Hosted data-purpose operation is disabled until purpose-specific consent is enforced",
            }
        },
    )
    async def state(response: Response, owner=Depends(tenant)):
        response.headers["Cache-Control"] = "no-store"
        return await state_for(owner)

    @router.post(
        "/evaluations",
        responses={
            **change_errors,
            410: {"model": PilotError, "description": "Release evaluation payload was purged after retention expiry or source revocation"},
            503: {
                "model": PilotError,
                "description": "Sampler unavailable or hosted scoring is disabled until purpose-specific consent is enforced.",
            },
        },
        response_model=ReleaseEvaluation,
        response_model_exclude_unset=True,
    )
    async def evaluate(body: Evaluation, response: Response, auth=Depends(operator)):
        response.headers["Cache-Control"] = "no-store"
        if not learning_enabled:
            raise HTTPException(
                503,
                "Checkpoint scoring is disabled until purpose-specific consent is enforced",
            )
        owner, actor = auth
        identity = digest([actor, body.model_dump(mode="json")])
        key = "release-" + body.request_id
        existing = await journal.load(owner, key)
        if existing is None:
            _, job = await record(owner, "job-" + body.job_id)
            if job.get("payload_purged") or job.get("availability") == "revoked":
                raise HTTPException(409, "Checkpoint or training source revoked")
            sources = job.get("source_manifest") or []
            if (
                not job.get("checkpoint")
                or not any(s["used_for_update"] for s in sources)
                or any(s["product"] == "vaultops" for s in sources)
                or job.get("release_protocol") != 1
            ):
                raise HTTPException(
                    422,
                    "Release requires a tracked checkpoint trained outside VaultOps",
                )
            state = await state_for(owner)
            ref = dict(
                job_id=body.job_id,
                checkpoint_id=job["checkpoint"]["checkpoint_id"],
                sources=[s["run_id"] for s in sources if s["used_for_update"]],
                evaluation_id=body.request_id,
            )
            if not await eligible_for_release(owner, ref, state):
                raise HTTPException(409, "Checkpoint or training source revoked")
            pilot = await reviews.report(owner, body.snapshots)
            try:
                suite, prompts = freeze_routing_suite(pilot)
            except ValueError as exc:
                raise HTTPException(422, str(exc)) from exc
            manifest = suite["manifest"]
            if (
                suite["eligible"] != suite["total"]
                or {e.get("expected") for e in manifest} != {"review", "matched"}
                or any(e.get("operator_source") != "credential" for e in manifest)
            ):
                raise HTTPException(
                    422,
                    "Every release case needs a current named review and the cohort needs both routing classes",
                )
            attempt = dict(
                evaluation_id=body.request_id,
                intent=identity,
                actor=actor,
                created_at=clock(),
                revision=state["revision"],
                reference=ref,
                suite=suite,
                prompts=prompts,
                incumbent=state["stack"][-1] if state["stack"] else None,
                status="pending",
            )
            try:
                await reserve(journal.engine, owner, pilot, attempt=attempt)
            except IntegrityError:
                pass  # A retry raced the same immutable request ID.
            existing = await record(owner, key)
        version, attempt = existing
        if release_payload_is_purged(attempt, record_id=key):
            raise HTTPException(410, "Release evaluation payload was purged after retention expiry or source revocation")
        if attempt["intent"] != identity:
            raise HTTPException(409, "Evaluation ID belongs to another request")
        if attempt["status"] != "pending":
            return attempt
        state = await state_for(owner)
        if attempt["revision"] != state["revision"]:
            raise HTTPException(
                409, "Release state changed since the cohort was reserved"
            )
        if not await eligible_for_release(owner, attempt["reference"], state):
            raise HTTPException(409, "Checkpoint training authorization is inactive")
        prompts = attempt["prompts"]
        try:
            chosen = await run_candidate(owner, body.job_id, prompts)
            current = attempt["incumbent"]
            previous = (
                await run_candidate(owner, current["job_id"], prompts)
                if current
                else None
            )
        except Exception as exc:
            raise HTTPException(
                503, "Sampler unavailable. Retry the same evaluation ID."
            ) from exc
        if not await eligible_for_release(
            owner, attempt["reference"], await state_for(owner)
        ):
            raise HTTPException(409, "Checkpoint training authorization is inactive")
        manifest = attempt["suite"]["manifest"]
        labels = [e["expected"] for e in manifest]
        rules = grade(labels, [e["incumbent"] for e in manifest])
        candidate = grade(
            labels, [chosen[e["case_id"]]["disposition"] for e in manifest]
        )
        incumbent = (
            grade(labels, [previous[e["case_id"]]["disposition"] for e in manifest])
            if previous
            else rules
        )
        c = candidate["per_family"]["review"]
        passed = (
            candidate["macro_mcc"] > 0
            and not candidate["constant_predictions"]
            and all(
                candidate["macro_mcc"] > baseline["macro_mcc"]
                and c["fn"] <= baseline["per_family"]["review"]["fn"]
                and c["fp"] <= baseline["per_family"]["review"]["fp"]
                for baseline in (incumbent, rules)
            )
        )
        attempt.update(
            status="eligible" if passed else "rejected",
            candidate=candidate,
            rules=rules,
            incumbent_score=incumbent,
            decisions=chosen,
            incumbent_decisions=previous,
        )
        try:
            await journal.save(owner, key, version, attempt)
        except Conflict:
            return (await record(owner, key))[1]
        return attempt

    @router.get(
        "/evaluations/{evaluation_id}",
        responses={
            **manager_errors,
            410: {"model": PilotError, "description": "Release evaluation payload was purged after retention expiry or source revocation"},
            503: {
                "model": PilotError,
                "description": "Hosted evaluation access is disabled until purpose-specific consent is enforced",
            },
        },
        response_model=ReleaseEvaluation,
        response_model_exclude_unset=True,
    )
    async def get_evaluation(
        evaluation_id: Id, response: Response, auth=Depends(operator)
    ):
        response.headers["Cache-Control"] = "no-store"
        evaluation = (await record(auth[0], "release-" + evaluation_id))[1]
        record_id = "release-" + evaluation_id
        if release_payload_is_purged(evaluation, record_id=record_id):
            raise HTTPException(410, "Release evaluation payload was purged after retention expiry or source revocation")
        return evaluation

    @router.post("/changes", response_model=ReleaseState, responses=change_errors)
    async def change(body: Change, response: Response, auth=Depends(operator)):
        response.headers["Cache-Control"] = "no-store"
        owner, actor = auth
        if body.action == "promote" and not learning_enabled:
            raise HTTPException(
                503,
                "Checkpoint promotion is disabled until purpose-specific consent is enforced",
            )
        stored_state = await journal.load(owner, KEY)
        state = await state_for(owner)
        if stored_state is not None and stored_state[0] != state.get("revision"):
            raise HTTPException(409, "Refresh the release state before changing it")
        intent = digest([actor, body.model_dump()])
        for event in state["history"]:
            if event["request_id"] == body.request_id:
                if event["intent"] == intent:
                    return state
                raise HTTPException(409, "Release change ID belongs to another request")
        request_hash = hashlib.sha256(body.request_id.encode()).hexdigest()
        if request_hash in state.get("history_tombstones", []):
            raise HTTPException(409, "Release change ID has expired and cannot be reused")
        revision = state["revision"]
        if body.expected_revision != revision:
            raise HTTPException(409, "Refresh the release state before changing it")
        stack = state["stack"]
        if body.action == "promote":
            record_id = "release-" + body.target_id
            _, evaluation = await record(owner, record_id)
            if release_payload_is_purged(evaluation, record_id=record_id):
                raise HTTPException(410, "Release evaluation payload was purged")
            ref = evaluation["reference"]
            if (
                evaluation["status"] != "eligible"
                or evaluation["revision"] != revision
                or not await eligible_for_release(owner, ref, state)
                or not await latest_reviews(
                    journal.engine, owner, evaluation["suite"]["manifest"]
                )
            ):
                raise HTTPException(409, "Release evaluation is ineligible or stale")
            stack.append(ref)
        elif body.action == "rollback":
            if not stack or body.target_id != stack[-1]["evaluation_id"]:
                raise HTTPException(409, "Rollback must identify the current release")
            stack.pop()
        elif body.action == "revoke_checkpoint":
            _, job = await record(owner, "job-" + body.target_id)
            if job.get("payload_purged"):
                # A purged job is already ineligible; retain the release-state
                # action without requiring the erased checkpoint reference.
                pass
            elif not job.get("checkpoint"):
                raise HTTPException(422, "Job has no checkpoint")
            else:
                ident = job["checkpoint"]["checkpoint_id"]
                if ident not in state["revoked_checkpoints"]:
                    state["revoked_checkpoints"].append(ident)
        else:
            _, source = await record(owner, body.target_id)
            if source.get("run", {}).get("run_id") != body.target_id:
                raise HTTPException(422, "Expected a training run")
            if body.target_id not in state["revoked_sources"]:
                state["revoked_sources"].append(body.target_id)
        eligible_stack = []
        for ref in stack:
            if await eligible_for_release(owner, ref, state):
                eligible_stack.append(ref)
        state["stack"] = eligible_stack
        while state["stack"] and body.action != "promote":
            previous = state["stack"][-1]
            _, evaluation = await record(owner, "release-" + previous["evaluation_id"])
            if await latest_reviews(
                journal.engine, owner, evaluation["suite"]["manifest"]
            ):
                break
            state["stack"].pop()
        state["revision"] += 1
        state["history"].append(
            dict(
                **body.model_dump(),
                actor=actor,
                at=clock(),
                intent=intent,
                active=state["stack"][-1]["evaluation_id"] if state["stack"] else None,
            )
        )
        if stored_state is not None:
            await journal.save(owner, KEY, stored_state[0], state)
        else:
            try:
                await journal.create(owner, KEY, state, revision=state["revision"])
            except IntegrityError as exc:
                raise Conflict() from exc
        return state

    @router.post(
        "/predict",
        responses={
            503: {
                "model": PilotError,
                "description": "Hosted data-purpose operation is disabled until purpose-specific consent is enforced",
            },
            403: {
                "model": PilotError,
                "description": "Exports must belong to the authenticated tenant",
            }
        },
        response_model=RoutingPrediction,
        response_model_exclude_unset=True,
    )
    async def predict(body: ShadowInput, response: Response, owner=Depends(tenant)):
        response.headers["Cache-Control"] = "no-store"
        pilot = identified_report(owner, body)
        state = await state_for(owner)
        active = state["stack"][-1] if state["stack"] else None
        if active and not await eligible_for_release(owner, active, state):
            active = None
        fallback = {c["case_id"]: c["disposition"] for c in pilot["cases"]}
        if active:
            if not learning_enabled:
                return dict(
                    source="rules",
                    reason="hosted_model_scoring_disabled_until_purpose_consent",
                    decisions=fallback,
                )
            if len(fallback) > 128:
                raise HTTPException(
                    422, "Checkpoint inference accepts at most 128 cases"
                )
            _, evaluation = await record(owner, "release-" + active["evaluation_id"])
            if not await latest_reviews(
                journal.engine, owner, evaluation["suite"]["manifest"]
            ):
                return dict(
                    source="rules", reason="release_reviews_changed", decisions=fallback
                )
            await reserve(journal.engine, owner, pilot)
            try:
                choices = await run_candidate(
                    owner, active["job_id"], routing_prompts(pilot)
                )
            except Exception:
                return dict(
                    source="rules", reason="sampler_unavailable", decisions=fallback
                )
            async with journal.engine.begin() as conn:
                await set_tenant_context(conn, owner)
                # Serialize issuing a prediction receipt with rollback and revocation.
                lock = await conn.execute(
                    update(records)
                    .where(
                        records.c.tenant == owner,
                        records.c.id == KEY,
                        records.c.revision == state["revision"],
                    )
                    .values(revision=records.c.revision)
                )
                if lock.rowcount != 1:
                    return dict(
                        source="rules", reason="release_changed", decisions=fallback
                    )
                if not await reviews_match(
                    conn, owner, evaluation["suite"]["manifest"]
                ):
                    return dict(
                        source="rules",
                        reason="release_reviews_changed",
                        decisions=fallback,
                    )
                if not await eligible_for_release(owner, active, state):
                    return dict(
                        source="rules",
                        reason="checkpoint_training_authorization_inactive",
                        decisions=fallback,
                    )
                receipt = dict(
                    prediction_id=uuid4().hex,
                    at=clock(),
                    source="checkpoint",
                    revision=state["revision"],
                    release=active,
                    traces=choices,
                    evidence={c["case_id"]: c["evidence_hash"] for c in pilot["cases"]},
                    decisions={k: v["disposition"] for k, v in choices.items()},
                )
                await conn.execute(
                    insert(records).values(
                        tenant=owner,
                        id="routing-prediction-" + receipt["prediction_id"],
                        revision=0,
                        document=receipt,
                    )
                )
                return receipt
        return dict(source="rules", decisions=fallback)

    return router
