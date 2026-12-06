"""Reserve tenant-local case families before a model sees evaluation inputs."""

from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import insert, select
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from packages.core.database import (
    records,
    set_tenant_context,
    vaultops_case_exposures as exposures,
)
from packages.plane1_execution.tool_dispatch import digest
from .shadow_reviews import events

def families(report, *, require_independent):
    keys = set()
    for case in report["cases"]:
        merchant = case["merchant_id"]
        case_keys = {
            case["case_id"],
            digest(["evidence", case["case_id"], case["evidence_hash"]]),
        }
        for kind, value in [
            ("charge", case["charge_id"]),
            *(("ticket", r.ticket_id) for r in case["tickets"]),
            *(("refund", r.refund_id) for r in case["refunds"]),
            *(("claim", r.claim_id) for r in [*case["tickets"], *case["refunds"]]),
        ]:
            if value is not None:
                case_keys.add(digest([merchant, kind, value]))
        if require_independent and keys.intersection(case_keys):
            raise HTTPException(
                422, "Release cases must represent independent obligations"
            )
        keys.update(case_keys)
    return sorted(keys)


async def reserve(engine, owner, report, *, attempt=None):
    now = datetime.now(timezone.utc)
    keys = families(report, require_independent=attempt is not None)
    constructor = sqlite_insert if engine.dialect.name == "sqlite" else postgres_insert
    async with engine.begin() as conn:
        await set_tenant_context(conn, owner)
        if attempt is not None:
            # The identifier and frozen inputs survive a process exit during inference.
            await conn.execute(
                insert(records).values(
                    tenant=owner,
                    id="release-" + attempt["evaluation_id"],
                    revision=0,
                    document=attempt,
                )
            )
            # Pre-registry jobs recorded case IDs and review revisions but no claim IDs.
            # Exclude previously scored merchants for those legacy jobs only.
            legacy = await conn.execute(
                select(records.c.document["vaultops_evaluation"]).where(
                    records.c.tenant == owner,
                    records.c.id.startswith("job-"),
                    records.c.document["vaultops_evaluation"]["status"]
                    .as_string()
                    .is_not(None),
                    records.c.document["evaluation_families_reserved"]
                    .as_boolean()
                    .is_(None),
                )
            )
            legacy_evidence = sorted(
                {
                    (
                        entry["case_id"],
                        digest(["evidence", entry["case_id"], entry["evidence_hash"]]),
                    )
                    for suite in legacy.scalars()
                    for entry in suite["manifest"]
                    if "expected" in entry
                }
            )
            unresolved = set()
            for start in range(0, len(legacy_evidence), 400):
                chunk = legacy_evidence[start : start + 400]
                known = set(
                    await conn.scalars(
                        select(exposures.c.family).where(
                            exposures.c.tenant == owner,
                            exposures.c.family.in_([key for _, key in chunk]),
                        )
                    )
                )
                unresolved.update(case for case, key in chunk if key not in known)
            legacy_cases = sorted(unresolved)
            if legacy_cases:
                merchants = {c["merchant_id"] for c in report["cases"]}
                for start in range(0, len(legacy_cases), 400):
                    chunk = legacy_cases[start : start + 400]
                    rows = (
                        await conn.execute(
                            select(
                                events.c.case_id,
                                events.c.event["merchant_id"].as_string(),
                            )
                            .distinct()
                            .where(
                                events.c.tenant == owner,
                                events.c.case_id.in_(chunk),
                            )
                        )
                    ).all()
                    if set(chunk) != {case for case, _ in rows}:
                        raise HTTPException(
                            409, "Prior evaluation has unresolved review lineage"
                        )
                    if merchants.intersection(merchant for _, merchant in rows):
                        raise HTTPException(
                            409,
                            "Release merchant overlaps an evaluation recorded before family tracking",
                        )
        for start in range(0, len(keys), 200):
            chunk = keys[start : start + 200]
            stmt = constructor(exposures).values(
                [
                    dict(tenant=owner, family=k, created_at=now.isoformat())
                    for k in chunk
                ]
            )
            added = await conn.scalars(
                stmt.on_conflict_do_nothing().returning(exposures.c.family)
            )
            if attempt is not None and len(added.all()) != len(chunk):
                raise HTTPException(
                    409,
                    "A case, claim or source record has already entered an evaluation",
                )
