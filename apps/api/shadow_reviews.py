"""Tenant-local operator decisions. Reconciliation and upstream records stay read-only."""

import hashlib
import json
import logging
from datetime import datetime, timezone

from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder
from sqlalchemy import (
    JSON,
    Column,
    Integer,
    String,
    Table,
    UniqueConstraint,
    delete,
    func,
    insert,
    or_,
    select,
    update,
)
from sqlalchemy.exc import IntegrityError

from packages.core.database import metadata, set_tenant_context
from packages.plane2_verification.macro_mcc import score_macro_mcc
from packages.products.vaultops.shadow import reconcile, source_export_sha256
from .service_telemetry import ServiceTelemetry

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
logger = logging.getLogger(__name__)


def digest(value):
    data = json.dumps(jsonable_encoder(value), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def public_review_entry(event):
    """Keep source-lineage internals in storage while honoring the public schema."""
    if not isinstance(event, dict):
        return event
    return {key: value for key, value in event.items() if key != "source_bindings"}


async def purge_review_events(engine, owner, *, before, apply=False):
    """Delete tenant audit events before an approved cutoff; keep malformed rows for review."""
    if before.tzinfo is None or before.utcoffset() is None:
        raise ValueError("review-event cutoff must include a timezone")
    cutoff = before.astimezone(timezone.utc)
    async with engine.connect() as conn:
        await set_tenant_context(conn, owner)
        rows = (
            await conn.execute(
                select(events.c.id, events.c.event).where(events.c.tenant == owner)
            )
        ).all()

    candidate_ids = []
    invalid_recorded_at = 0
    tombstones_skipped = 0
    for row in rows:
        event = row.event
        if isinstance(event, dict) and event.get("format") == "vaultops-review-event-tombstone/v1":
            tombstones_skipped += 1
            continue
        try:
            raw_recorded_at = event.get("recorded_at") if isinstance(event, dict) else None
            recorded_at = datetime.fromisoformat(raw_recorded_at)
            if recorded_at.tzinfo is None or recorded_at.utcoffset() is None:
                raise ValueError("recorded_at lacks timezone")
        except (TypeError, ValueError):
            invalid_recorded_at += 1
            continue
        if recorded_at.astimezone(timezone.utc) <= cutoff:
            candidate_ids.append(row.id)

    deleted_ids = []
    if apply and candidate_ids:
        async with engine.begin() as conn:
            await set_tenant_context(conn, owner)
            result = await conn.execute(
                delete(events).where(
                    events.c.tenant == owner,
                    events.c.id.in_(candidate_ids),
                ).returning(events.c.id)
            )
            deleted_ids = list(result.scalars().all())

    return {
        "status": "review_required" if invalid_recorded_at else "complete",
        "tenant_id": owner,
        "cutoff_at": cutoff.isoformat(),
        "scanned": len(rows),
        "candidate_count": len(candidate_ids),
        "candidate_ids_sha256": digest(sorted(candidate_ids)),
        "deleted": len(deleted_ids),
        "deleted_ids_sha256": digest(sorted(deleted_ids)),
        "invalid_or_missing_recorded_at": invalid_recorded_at,
        "tombstones_skipped": tombstones_skipped,
        "mode": "apply" if apply else "dry_run",
    }


async def purge_review_events_for_grant(
    engine, owner, *, grant_id, source_ref, source_sha256, now=None, apply=False
):
    """Replace exact-source review events with digest-only withdrawal tombstones."""
    if not isinstance(owner, str) or not owner.strip():
        raise ValueError("tenant ID is required")
    if not isinstance(grant_id, str) or not grant_id.strip():
        raise ValueError("grant ID is required")
    if (
        not isinstance(source_ref, str)
        or not source_ref
        or not isinstance(source_sha256, str)
        or len(source_sha256) != 64
        or any(char not in "0123456789abcdef" for char in source_sha256)
    ):
        raise ValueError("exact source binding is required")
    purged_at = now or datetime.now(timezone.utc)
    if purged_at.tzinfo is None or purged_at.utcoffset() is None:
        raise ValueError("purge time must include a timezone")
    purged_at = purged_at.astimezone(timezone.utc)

    async with engine.connect() as conn:
        await set_tenant_context(conn, owner)
        rows = (
            await conn.execute(
                select(events.c.id, events.c.case_id, events.c.revision, events.c.event)
                .where(events.c.tenant == owner)
            )
        ).all()
    candidates = []
    unbound_review = 0
    for row in rows:
        event = row.event
        if not isinstance(event, dict):
            continue
        bindings = event.get("source_bindings")
        if not isinstance(bindings, list):
            if source_ref == event.get("tickets_source") or source_ref == event.get("billing_source"):
                unbound_review += 1
            continue
        if any(
            isinstance(binding, dict)
            and binding.get("source_ref") == source_ref
            and binding.get("source_sha256") == source_sha256
            for binding in bindings
        ):
            if not isinstance(event.get("recorded_at"), str):
                unbound_review += 1
                continue
            candidates.append(row)

    purged_rows = []
    changed = 0
    if apply:
        async with engine.begin() as conn:
            await set_tenant_context(conn, owner)
            for row in candidates:
                tombstone = {
                    "format": "vaultops-review-event-tombstone/v1",
                    "event_sha256": digest(row.event),
                    "case_id_sha256": digest(["vaultops-review-case", owner, row.case_id]),
                    "revision": row.revision,
                    "grant_id_sha256": digest(["purpose-grant", owner, grant_id]),
                    "source_sha256": source_sha256,
                    "purge_reason": "purpose_grant_withdrawn",
                    "purged_at": purged_at.isoformat(),
                }
                result = await conn.execute(
                    update(events)
                    .where(
                        events.c.tenant == owner,
                        events.c.id == row.id,
                        events.c.case_id == row.case_id,
                        events.c.revision == row.revision,
                        events.c.event["recorded_at"].as_string()
                        == row.event["recorded_at"],
                        or_(
                            events.c.event["tickets_source"].as_string() == source_ref,
                            events.c.event["billing_source"].as_string() == source_ref,
                        ),
                    )
                    .values(event=tombstone)
                )
                if result.rowcount == 1:
                    purged_rows.append((row.id, row.case_id, row.revision))
                else:
                    changed += 1
    return {
        "mode": "apply" if apply else "dry_run",
        "candidate_count": len(candidates),
        "candidate_ids_sha256": digest(
            sorted((row.id, row.case_id, row.revision) for row in candidates)
        ),
        "purged_count": len(purged_rows),
        "purged_ids_sha256": digest(sorted(purged_rows)),
        "compare_and_swap_conflicts": changed,
        "unbound_legacy_review_count": unbound_review,
    }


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


def score_cases(cases):
    """Compare each current routing decision with its latest evidence-bound assessment."""
    counts = dict(agreed=0, wrong=0, needs_review=0)
    predictions, labels = [], []
    for case in cases:
        entry = case["latest_decision"]
        outcome = "needs_review"
        if not entry:
            detail = "No operator decision recorded."
        elif entry["evidence_hash"] != case["evidence_hash"]:
            detail = "Evidence changed since the operator decision."
        elif entry.get("expected_disposition") is None:
            detail = "The recorded decision has no routing assessment."
        elif entry["expected_disposition"] == "uncertain":
            detail = "The operator needs more evidence to assess routing."
        else:
            flagged = case["disposition"] == "review"
            needed_review = entry["expected_disposition"] == "review"
            predictions.append(["review"] if flagged else [])
            labels.append(["review"] if needed_review else [])
            if flagged == needed_review:
                outcome = "agreed"
                detail = "Confirmed flag." if flagged else "Confirmed match."
            else:
                outcome = "wrong"
                detail = "Unnecessary flag." if flagged else "Missed exception."
        case["assessment"] = dict(outcome=outcome, detail=detail)
        counts[outcome] += 1

    # Routing is one binary decision. There are no subordinate error families.
    routing_metrics = (
        score_macro_mcc(["review"], "review", labels, predictions) if labels else None
    )
    return dict(**counts, scored=len(labels), total=len(cases), routing_metrics=routing_metrics)


class ReviewStore:
    def __init__(self, engine, page_size=100):
        self.engine = engine
        self.page_size = page_size
        self.service_telemetry = ServiceTelemetry(engine)

    async def report(self, owner, snapshots):
        report = identified_report(owner, snapshots)
        keys = [case["case_id"] for case in report["cases"]]
        latest = {}
        async with self.engine.connect() as conn:
            await set_tenant_context(conn, owner)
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
                    select(events.c.case_id, events.c.revision, events.c.event).where(
                        events.c.id.in_(ids)
                    )
                )
                latest.update(
                    {
                        row.case_id: (row.revision, row.event)
                        for row in rows.all()
                    }
                )
        for case in report["cases"]:
            current = latest.get(case["case_id"])
            revision, last = current if current is not None else (0, None)
            if isinstance(last, dict) and last.get("format") == "vaultops-review-event-tombstone/v1":
                last = None
            else:
                last = public_review_entry(last)
            state = case["disposition"]
            if last and last["evidence_hash"] == case["evidence_hash"]:
                state = "review" if last["decision"] == "follow_up" else "reviewed"
            case.update(
                queue_state=state,
                latest_decision=last,
                revision=revision,
            )
        report["review_count"] = sum(
            c["queue_state"] == "review" for c in report["cases"]
        )
        report["scorecard"] = score_cases(report["cases"])
        await self.service_telemetry.record_import_queue_snapshot(
            owner, snapshots, report["cases"]
        )
        return report

    async def record(self, owner, case_id, body, *, authenticated):
        report = identified_report(owner, body.snapshots)
        case = next((c for c in report["cases"] if c["case_id"] == case_id), None)
        if not case:
            raise HTTPException(404, "Case unavailable in this import")
        if case["evidence_hash"] != body.evidence_hash:
            raise HTTPException(
                409, "Reconcile the current evidence before recording a decision"
            )
        if case["disposition"] == "matched" and body.expected_disposition is None:
            raise HTTPException(409, "Include a routing assessment for a matched case")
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
            source_bindings=[
                {
                    "source_ref": export.source,
                    "source_sha256": source_export_sha256(export),
                }
                for export in (body.snapshots.tickets, body.snapshots.billing)
            ],
        )
        predicate = (events.c.tenant == owner) & (events.c.case_id == case_id)
        if body.expected_disposition is not None:
            event.update(
                expected_disposition=body.expected_disposition,
                vaultops_disposition=case["disposition"],
            )

        async def previous(conn):
            row = await conn.scalar(
                select(events.c.event).where(predicate, events.c.revision == revision)
            )
            if row and {k: v for k, v in row.items() if k != "recorded_at"} == event:
                return row
            raise HTTPException(
                409,
                "Another decision was recorded. Review the latest entry before submitting again.",
            )

        try:
            async with self.engine.begin() as conn:
                await set_tenant_context(conn, owner)
                head = (
                    await conn.scalar(
                        select(func.max(events.c.revision)).where(predicate)
                    )
                    or 0
                )
                if head != body.expected_revision:
                    entry = await previous(conn)
                else:
                    entry = dict(event, recorded_at=datetime.now(timezone.utc).isoformat())
                    await conn.execute(
                        insert(events).values(
                            tenant=owner, case_id=case_id, revision=revision, event=entry
                        )
                    )
        except IntegrityError:
            # Two writers raced at the same revision. Compare after the losing transaction rolls back.
            async with self.engine.connect() as conn:
                await set_tenant_context(conn, owner)
                entry = await previous(conn)
        # A completed decision changes queue depth; refresh the same operational
        # snapshot the reconcile endpoint uses so the periodic SLO worker sees it.
        try:
            await self.report(owner, body.snapshots)
        except Exception:
            logger.exception("Failed to refresh VaultOps import and queue telemetry")
        return public_review_entry(entry)

    async def history(self, owner, case_id=None, before=None):
        query = select(events.c.id, events.c.event).where(events.c.tenant == owner)
        if case_id:
            query = query.where(events.c.case_id == case_id)
        if before is not None:
            query = query.where(events.c.id < before)
        async with self.engine.connect() as conn:
            await set_tenant_context(conn, owner)
            rows = (
                await conn.execute(
                    query.order_by(events.c.id.desc()).limit(self.page_size + 1)
                )
            ).all()
        page = rows[: self.page_size]
        entries = [
            public_review_entry(row.event)
            for row in page
            if not (
                isinstance(row.event, dict)
                and row.event.get("format") == "vaultops-review-event-tombstone/v1"
            )
        ]
        tombstones = [
            row.event
            for row in page
            if isinstance(row.event, dict)
            and row.event.get("format") == "vaultops-review-event-tombstone/v1"
        ]
        return {
            "entries": entries,
            "tombstones": tombstones,
            "next_before": rows[self.page_size - 1].id
            if len(rows) > self.page_size
            else None,
        }
