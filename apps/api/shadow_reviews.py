"""Tenant-local operator decisions. Reconciliation and upstream records stay read-only."""

import hashlib
import json
from datetime import datetime, timezone
from typing import Annotated, Literal

from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder
from pydantic import Field, StringConstraints
from sqlalchemy import (
    JSON,
    Column,
    Integer,
    String,
    Table,
    UniqueConstraint,
    func,
    insert,
    select,
)
from sqlalchemy.exc import IntegrityError

from packages.core.database import metadata
from packages.products.vaultops.shadow import Identifier, ShadowInput, Source, reconcile

events = Table(
    "vaultops_review_events",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("tenant", String, nullable=False),
    Column("case_id", String(64), nullable=False),
    Column("revision", Integer, nullable=False),
    Column("event", JSON, nullable=False),
    UniqueConstraint("tenant", "case_id", "revision"),
)


class Decision(Source):
    snapshots: ShadowInput
    evidence_hash: str = Field(pattern=r"^[a-f0-9]{64}$")
    expected_revision: int = Field(ge=0, strict=True)
    operator: Identifier
    decision: Literal["review_complete", "follow_up"]
    reason: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
    ]


def digest(value):
    data = json.dumps(jsonable_encoder(value), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def identified_report(owner, snapshots):
    if snapshots.tickets.tenant_id != owner or snapshots.billing.tenant_id != owner:
        raise HTTPException(403, "Both exports must belong to the authenticated tenant")
    report = reconcile(snapshots)
    for case in report["cases"]:
        # Source labels identify the two export systems; export times alone do not invalidate a review.
        fingerprint = digest([case, snapshots.tickets.source, snapshots.billing.source])
        identity = (
            ["charge", case["charge_id"]]
            if case["charge_id"]
            else ["ticket", case["tickets"][0].ticket_id]
        )
        case["case_id"] = digest([owner, case["merchant_id"], identity])
        case["evidence_hash"] = fingerprint
    return report


class ReviewStore:
    def __init__(self, engine):
        self.engine = engine

    async def report(self, owner, snapshots):
        report = identified_report(owner, snapshots)
        keys = [case["case_id"] for case in report["cases"]]
        latest = {}
        async with self.engine.connect() as conn:
            for i in range(0, len(keys), 500):
                ids = (
                    select(func.max(events.c.id))
                    .where(
                        events.c.tenant == owner,
                        events.c.case_id.in_(keys[i : i + 500]),
                    )
                    .group_by(events.c.case_id)
                )
                rows = await conn.execute(
                    select(events.c.case_id, events.c.event).where(events.c.id.in_(ids))
                )
                latest.update(rows.all())
        for case in report["cases"]:
            last = latest.get(case["case_id"])
            state = case["disposition"]
            if (
                state == "review"
                and last
                and last["decision"] == "review_complete"
                and last["evidence_hash"] == case["evidence_hash"]
            ):
                state = "reviewed"
            case.update(
                queue_state=state,
                latest_decision=last,
                revision=last["revision"] if last else 0,
            )
        report["review_count"] = sum(
            c["queue_state"] == "review" for c in report["cases"]
        )
        return report

    async def record(self, owner, case_id, body, *, authenticated):
        report = identified_report(owner, body.snapshots)
        case = next((c for c in report["cases"] if c["case_id"] == case_id), None)
        if not case:
            raise HTTPException(404, "Case unavailable in this import")
        if (
            case["disposition"] != "review"
            or case["evidence_hash"] != body.evidence_hash
        ):
            raise HTTPException(
                409,
                "Reconcile the current flagged evidence before recording a decision",
            )
        revision = body.expected_revision + 1
        event = dict(
            case_id=case_id,
            revision=revision,
            merchant_id=case["merchant_id"],
            charge_id=case["charge_id"],
            evidence_hash=case["evidence_hash"],
            flags=case["reasons"],
            ticket_ids=[t.ticket_id for t in case["tickets"]],
            refund_ids=[r.refund_id for r in case["refunds"]],
            operator=body.operator,
            operator_source="credential" if authenticated else "self_reported",
            decision=body.decision,
            reason=body.reason,
            tickets_source=report["tickets_source"],
            billing_source=report["billing_source"],
            tickets_as_of=report["tickets_as_of"].isoformat(),
            billing_as_of=report["billing_as_of"].isoformat(),
        )
        predicate = (events.c.tenant == owner) & (events.c.case_id == case_id)

        async def previous(conn):
            row = await conn.scalar(
                select(events.c.event).where(predicate, events.c.revision == revision)
            )
            if row and all(row[k] == v for k, v in event.items()):
                return row
            raise HTTPException(
                409,
                "Another decision was recorded. Review the latest entry before submitting again.",
            )

        try:
            async with self.engine.begin() as conn:
                head = (
                    await conn.scalar(
                        select(func.max(events.c.revision)).where(predicate)
                    )
                    or 0
                )
                if head != body.expected_revision:
                    return await previous(conn)
                entry = dict(event, recorded_at=datetime.now(timezone.utc).isoformat())
                await conn.execute(
                    insert(events).values(
                        tenant=owner, case_id=case_id, revision=revision, event=entry
                    )
                )
                return entry
        except IntegrityError:
            # Two writers raced at the same revision. Compare after the losing transaction rolls back.
            async with self.engine.connect() as conn:
                return await previous(conn)

    async def history(self, owner, case_id=None, before=None):
        query = select(events.c.id, events.c.event).where(events.c.tenant == owner)
        if case_id:
            query = query.where(events.c.case_id == case_id)
        if before is not None:
            query = query.where(events.c.id < before)
        async with self.engine.connect() as conn:
            rows = (
                await conn.execute(query.order_by(events.c.id.desc()).limit(51))
            ).all()
        return {
            "entries": [row.event for row in rows[:50]],
            "next_before": rows[49].id if len(rows) > 50 else None,
        }
