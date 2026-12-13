"""Tenant-scoped purge for expired unverified trajectory and split payloads."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
import re

from sqlalchemy import bindparam, delete, insert, select, text, update

from packages.core.database import (
    set_tenant_context,
    trajectory_integrity_receipts,
    trajectory_integrity_receipt_tombstones,
    forgeproof_bundles,
    forgeproof_bundle_tombstones,
    closed_loop_cycles,
    closed_loop_execution_intents,
    closed_loop_intent_outcome_events,
    closed_loop_intent_outcome_event_tombstones,
    fast_loop_patches,
    product_artifact_tombstones,
    records,
    vaultops_case_exposures,
    source_family_registrations,
    source_family_members,
    source_family_withdrawals,
)
from packages.products.forgeproof.pilot_cage import (
    ForgeProofPilotCage,
    PROOF_SCHEMA_VERSION,
)
from .split_store import trajectory_splits
from .trajectory_store import trajectory_manifests
from .artifact_tombstones import tombstone_digest
from packages.plane3_flywheel.purpose_consent import (
    purpose_consent_grants,
    purpose_consent_withdrawals,
    purpose_grant_intent_matches,
)
from packages.plane1_execution.tool_dispatch import digest


def product_artifact_retention_deadline(tenant_id: str, *, now: datetime | None = None) -> str | None:
    """Return an expiry only when the tenant has an explicit approved policy."""
    try:
        policies = json.loads(os.getenv("PRODUCT_ARTIFACT_RETENTION_DAYS", "{}"))
    except json.JSONDecodeError as exc:
        raise ValueError("PRODUCT_ARTIFACT_RETENTION_DAYS must be valid JSON") from exc
    if not isinstance(policies, dict) or any(
        not isinstance(key, str) or not key.strip()
        or type(days) is not int or not 1 <= days <= 36500
        for key, days in policies.items()
    ):
        raise ValueError("PRODUCT_ARTIFACT_RETENTION_DAYS must map tenants to 1..36500 days")
    days = policies.get(tenant_id)
    if days is None:
        return None
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        raise ValueError("retention time must include a timezone")
    return (current.astimezone(timezone.utc) + timedelta(days=days)).isoformat()


async def purge_purpose_bound_runs(
    engine,
    tenant_id: str,
    *,
    source_family_id: str | None = None,
    grant_id: str | None = None,
    now: datetime | None = None,
    apply: bool = False,
) -> dict:
    """Remove generic run payloads whose exact source authority is inactive or expired."""
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        raise ValueError("purge time must include a timezone")
    current = current.astimezone(timezone.utc)
    current_stamp = current.isoformat()
    async with engine.connect() as conn:
        await set_tenant_context(conn, tenant_id)
        rows = (await conn.execute(
            select(records.c.id, records.c.revision, records.c.document).where(
                records.c.tenant == tenant_id
            )
        )).all()
        registrations = set((await conn.execute(
            select(source_family_registrations.c.source_family_id).where(
                source_family_registrations.c.tenant_id == tenant_id
            )
        )).scalars().all())
        withdrawn_families = set((await conn.execute(
            select(source_family_withdrawals.c.source_family_id).where(
                source_family_withdrawals.c.tenant_id == tenant_id
            )
        )).scalars().all())
        members = (await conn.execute(
            select(
                source_family_members.c.source_family_id,
                source_family_members.c.product,
                source_family_members.c.source_ref,
                source_family_members.c.source_sha256,
            ).where(
                source_family_members.c.tenant_id == tenant_id,
                source_family_members.c.source_ref.is_not(None),
                source_family_members.c.source_sha256.is_not(None),
            )
        )).all()
        family_members = {
            (row[0], row[1], row[2], row[3]) for row in members
        }
        grants = (await conn.execute(
            select(purpose_consent_grants).where(
                purpose_consent_grants.c.tenant_id == tenant_id
            )
        )).mappings().all()
        grant_by_id = {row["grant_id"]: row for row in grants}
        withdrawn_grants = set((await conn.execute(
            select(purpose_consent_withdrawals.c.grant_id).where(
                purpose_consent_withdrawals.c.tenant_id == tenant_id
            )
        )).scalars().all())

    candidates = []
    invalid_lineage = 0
    invalid_lineage_ids = []
    for row in rows:
        document = row.document
        if isinstance(document, str):
            try:
                document = json.loads(document)
            except json.JSONDecodeError:
                invalid_lineage += 1
                invalid_lineage_ids.append(row.id)
                continue
        binding = document.get("purpose_binding") if isinstance(document, dict) else None
        if binding is None:
            continue
        run = document.get("run") if isinstance(document, dict) else None
        request = document.get("request") if isinstance(document, dict) else None
        grants_in_binding = binding.get("grant_bindings") if isinstance(binding, dict) else None
        if (
            not isinstance(binding, dict)
            or binding.get("schema_version") != "run-purpose-binding.v1"
            or binding.get("tenant_id") != tenant_id
            or not isinstance(run, dict)
            or run.get("tenant_id") != tenant_id
            or run.get("run_id") != row.id
            or run.get("product") not in {"forgeproof", "vaultops", "citedesk", "scottystudio"}
            or not isinstance(request, dict)
            or request.get("tenant_id") != tenant_id
            or request.get("product") != run.get("product")
            or not isinstance(grants_in_binding, list)
            or len(grants_in_binding) != 2
            or not isinstance(binding.get("source_family_id"), str)
            or not isinstance(binding.get("source_ref"), str)
            or not isinstance(binding.get("source_sha256"), str)
            or not isinstance(binding.get("snapshot_sha256"), str)
            or not isinstance(binding.get("retention_until"), str)
        ):
            invalid_lineage += 1
            invalid_lineage_ids.append(row.id)
            continue
        source_ref = binding["source_ref"]
        source_sha256 = binding["source_sha256"]
        family_id = binding["source_family_id"]
        try:
            snapshot_matches = digest(request) == binding["snapshot_sha256"]
            deadline = datetime.fromisoformat(binding["retention_until"])
        except (TypeError, ValueError):
            invalid_lineage += 1
            invalid_lineage_ids.append(row.id)
            continue
        if (
            not snapshot_matches
            or request.get("source_family_id") != family_id
            or request.get("source_ref") != source_ref
            or request.get("source_sha256") != source_sha256
            or not re.fullmatch(r"[a-f0-9]{64}", source_sha256)
            or not re.fullmatch(r"[a-f0-9]{64}", binding["snapshot_sha256"])
            or deadline.tzinfo is None
            or deadline.utcoffset() is None
            or family_id not in registrations
            or (family_id, run["product"], source_ref, source_sha256) not in family_members
        ):
            invalid_lineage += 1
            invalid_lineage_ids.append(row.id)
            continue
        purposes = set()
        grant_inactive = False
        grant_ids = set()
        for grant_binding in grants_in_binding:
            if (
                not isinstance(grant_binding, dict)
                or set(grant_binding) != {"grant_id", "purpose", "source_ref", "source_sha256"}
                or grant_binding.get("source_ref") != source_ref
                or grant_binding.get("source_sha256") != source_sha256
                or not isinstance(grant_binding.get("grant_id"), str)
            ):
                purposes = set()
                break
            grant_id_in_binding = grant_binding["grant_id"]
            grant = grant_by_id.get(grant_id_in_binding)
            if (
                grant is None
                or not purpose_grant_intent_matches(grant)
                or grant["purpose"] != grant_binding["purpose"]
                or grant["source_ref"] != source_ref
                or grant["source_sha256"] != source_sha256
            ):
                purposes = set()
                break
            purposes.add(grant_binding["purpose"])
            grant_ids.add(grant_id_in_binding)
            try:
                grant_expiry = datetime.fromisoformat(grant["expires_at"])
            except (TypeError, ValueError):
                purposes = set()
                break
            if grant_expiry.tzinfo is None or grant_expiry.utcoffset() is None:
                purposes = set()
                break
            grant_inactive |= (
                grant_id_in_binding in withdrawn_grants
                or grant_expiry.astimezone(timezone.utc) <= current
            )
        if purposes != {"evaluation", "retention"} or len(grant_ids) != 2:
            invalid_lineage += 1
            invalid_lineage_ids.append(row.id)
            continue
        family_inactive = family_id in withdrawn_families
        retention_expired = deadline.astimezone(timezone.utc) <= current
        if source_family_id is not None and (
            family_id != source_family_id or not family_inactive
        ):
            continue
        if grant_id is not None and (
            grant_id not in grant_ids or not grant_inactive
        ):
            continue
        if source_family_id is None and grant_id is None and not (
            family_inactive or grant_inactive or retention_expired
        ):
            continue
        if not (family_inactive or grant_inactive or retention_expired):
            continue
        record_digest = sha256(
            json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        candidates.append({
            "run_id": row.id,
            "revision": row.revision,
            "source_family_id": family_id,
            "record_digest": record_digest,
        })

    purged_ids = []
    changed = 0
    if apply:
        for candidate in candidates:
            async with engine.begin() as conn:
                await set_tenant_context(conn, tenant_id)
                current_row = (await conn.execute(
                    select(records.c.revision, records.c.document).where(
                        records.c.tenant == tenant_id,
                        records.c.id == candidate["run_id"],
                    ).with_for_update()
                )).first()
                if current_row is None or current_row.revision != candidate["revision"]:
                    changed += 1
                    continue
                current_doc = current_row.document
                current_digest = sha256(
                    json.dumps(current_doc, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
                ).hexdigest()
                if current_digest != candidate["record_digest"]:
                    changed += 1
                    continue
                await conn.execute(insert(product_artifact_tombstones).values(
                    tenant_id=tenant_id,
                    artifact_kind="purpose_bound_runs",
                    artifact_id=candidate["run_id"],
                    payload_sha256=candidate["record_digest"],
                    purged_at=current_stamp,
                ))
                deleted = await conn.execute(
                    delete(records).where(
                        records.c.tenant == tenant_id,
                        records.c.id == candidate["run_id"],
                        records.c.revision == candidate["revision"],
                    )
                )
                if deleted.rowcount == 1:
                    purged_ids.append(sha256(candidate["run_id"].encode()).hexdigest())
                else:
                    changed += 1
    return {
        "format": "purpose-bound-run-retention/v1",
        "mode": "apply" if apply else "dry_run",
        "tenant_sha256": sha256(tenant_id.encode()).hexdigest(),
        "candidate_count": len(candidates),
        "candidate_ids_sha256": sha256(
            json.dumps(
                sorted(sha256(item["run_id"].encode()).hexdigest() for item in candidates),
                separators=(",", ":"),
            ).encode()
        ).hexdigest(),
        "purged_count": len(purged_ids),
        "purged_ids_sha256": sha256(json.dumps(sorted(purged_ids), separators=(",", ":")).encode()).hexdigest(),
        "invalid_lineage_count": invalid_lineage,
        "invalid_lineage_ids_sha256": sha256(
            json.dumps(
                sorted(sha256(run_id.encode()).hexdigest() for run_id in invalid_lineage_ids),
                separators=(",", ":"),
            ).encode()
        ).hexdigest(),
        "changed_during_purge": changed,
        "status": "review_required" if invalid_lineage or changed else "complete",
    }


async def purge_closed_loop_outcome_evidence(
    engine,
    tenant_id: str,
    *,
    retention_days: int | None,
    apply: bool = False,
) -> dict:
    """Purge expired or inactive-authority Closed-Loop attestations to immutable tombstones."""
    from collections import defaultdict

    from sqlalchemy import delete, insert, select

    from packages.core.database import set_tenant_context

    if retention_days is not None and (type(retention_days) is not int or not 1 <= retention_days <= 36500):
        return {"status": "review_required", "error": "invalid_retention_days"}
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=retention_days) if retention_days is not None else None
    invalid_timestamps = 0
    lineage_review_count = 0
    expired_candidates = []
    revoked_candidates = []
    async with engine.begin() as connection:
        await set_tenant_context(connection, tenant_id)
        intent_query = select(closed_loop_execution_intents).where(
            closed_loop_execution_intents.c.tenant_id == tenant_id
        )
        if apply:
            intent_query = intent_query.with_for_update()
        intents = (await connection.execute(intent_query)).mappings().all()
        events_query = select(closed_loop_intent_outcome_events).where(
            closed_loop_intent_outcome_events.c.tenant_id == tenant_id
        )
        if apply:
            events_query = events_query.with_for_update()
        events = (await connection.execute(events_query)).mappings().all()
        if not events:
            return {
                "format": "closed-loop-outcome-evidence-retention/v1",
                "mode": "apply" if apply else "dry_run",
                "status": "not_configured" if retention_days is None else "complete",
                "retention_days": retention_days,
                "candidate_groups": 0,
                "candidate_events": 0,
                "purged_events": 0,
                "revoked_groups": 0,
                "invalid_or_missing_timestamps": 0,
                "lineage_review_groups": 0,
            }
        grants = (await connection.execute(
            select(purpose_consent_grants).where(purpose_consent_grants.c.tenant_id == tenant_id)
        )).mappings().all()
        grant_by_id = {row["grant_id"]: row for row in grants}
        withdrawn_grants = set((await connection.execute(
            select(purpose_consent_withdrawals.c.grant_id).where(
                purpose_consent_withdrawals.c.tenant_id == tenant_id
            )
        )).scalars().all())
        withdrawn_families = set((await connection.execute(
            select(source_family_withdrawals.c.source_family_id).where(
                source_family_withdrawals.c.tenant_id == tenant_id
            )
        )).scalars().all())
        registered_families = set((await connection.execute(
            select(source_family_registrations.c.source_family_id).where(
                source_family_registrations.c.tenant_id == tenant_id
            )
        )).scalars().all())

        intent_by_cycle = {row["cycle_id"]: row for row in intents}
        event_by_id = {row["event_id"]: row for row in events}
        events_by_cycle = defaultdict(list)
        for event in events:
            cycle_id = event["cycle_id"]
            if cycle_id is None and event["submission_id"]:
                parent = event_by_id.get(event["submission_id"])
                cycle_id = parent["cycle_id"] if parent else None
            if cycle_id is None:
                lineage_review_count += 1
                continue
            events_by_cycle[cycle_id].append(event)

        def grant_state(intent):
            if intent is None:
                return None
            family_id = intent["source_family_id"]
            if family_id and family_id in withdrawn_families:
                return True
            try:
                bindings = json.loads(intent["grant_bindings_json"])
                sources = json.loads(intent["source_bindings_json"])
            except (TypeError, json.JSONDecodeError):
                return None
            if not isinstance(bindings, list) or not isinstance(sources, list):
                return None
            if not family_id:
                return None
            if family_id not in registered_families or len(sources) != 2:
                return None
            if any(
                not isinstance(source, dict)
                or set(source) != {"source_ref", "source_sha256"}
                or not isinstance(source["source_ref"], str)
                or not source["source_ref"]
                or not isinstance(source["source_sha256"], str)
                or len(source["source_sha256"]) != 64
                or any(char not in "0123456789abcdef" for char in source["source_sha256"])
                for source in sources
            ):
                return None
            expected = {
                (purpose, source["source_ref"], source["source_sha256"])
                for purpose in ("evaluation", "retention") for source in sources
            }
            observed = set()
            grant_ids = []
            for binding in bindings:
                if (
                    not isinstance(binding, dict)
                    or set(binding) != {"purpose", "source_ref", "source_sha256", "grant_ids"}
                    or not isinstance(binding.get("purpose"), str)
                    or not isinstance(binding.get("source_ref"), str)
                    or not isinstance(binding.get("source_sha256"), str)
                    or not isinstance(binding.get("grant_ids"), list)
                    or not binding["grant_ids"]
                ):
                    return None
                key = (binding["purpose"], binding["source_ref"], binding["source_sha256"])
                if key not in expected or key in observed:
                    return None
                observed.add(key)
                ids = binding["grant_ids"]
                if any(
                    not isinstance(grant_id, str)
                    or len(grant_id) != 32
                    or any(char not in "0123456789abcdef" for char in grant_id)
                    for grant_id in ids
                ):
                    return None
                if ids != sorted(set(ids)):
                    return None
                grant_ids.extend((grant_id, key) for grant_id in ids)
            if observed != expected or len({item[0] for item in grant_ids}) != len(grant_ids):
                return None
            inactive = False
            for grant_id, key in grant_ids:
                if grant_id in withdrawn_grants:
                    inactive = True
                    continue
                grant = grant_by_id.get(grant_id)
                if grant is None:
                    return None
                if (grant["purpose"], grant["source_ref"], grant["source_sha256"]) != key:
                    return None
                try:
                    expires = datetime.fromisoformat(grant["expires_at"])
                except (TypeError, ValueError):
                    return None
                if expires.tzinfo is None or expires.utcoffset() is None:
                    return None
                if expires.astimezone(timezone.utc) <= now:
                    inactive = True
            return inactive

        for cycle_id, group in events_by_cycle.items():
            revoked = grant_state(intent_by_cycle.get(cycle_id))
            if revoked is True:
                revoked_candidates.append((cycle_id, group))
                continue
            if retention_days is None:
                if revoked is None:
                    lineage_review_count += 1
                continue
            timestamps = []
            for event in group:
                try:
                    recorded = datetime.fromisoformat(event["recorded_at"])
                except (TypeError, ValueError):
                    invalid_timestamps += 1
                    timestamps = []
                    break
                if recorded.tzinfo is None or recorded.utcoffset() is None:
                    invalid_timestamps += 1
                    timestamps = []
                    break
                timestamps.append(recorded.astimezone(timezone.utc))
            if timestamps and max(timestamps) <= cutoff:
                expired_candidates.append((cycle_id, group))
            elif revoked is None:
                lineage_review_count += 1

        candidates = [(cycle, group, "grant_revoked", None) for cycle, group in revoked_candidates]
        candidates += [(cycle, group, "retention_expired", retention_days) for cycle, group in expired_candidates]
        purged_event_ids = []
        for cycle_id, group, reason, days in candidates:
            if not apply:
                continue
            purge_time = now.isoformat()
            for event in group:
                payload = {
                    key: event[key]
                    for key in (
                        "event_id", "event_type", "cycle_id", "submission_id", "outcome",
                        "evidence_sha256", "actor_id", "reason_code", "recorded_at",
                    )
                }
                payload_sha256 = sha256(
                    json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
                ).hexdigest()
                await connection.execute(insert(closed_loop_intent_outcome_event_tombstones).values(
                    tenant_id=tenant_id,
                    event_id=event["event_id"],
                    payload_sha256=payload_sha256,
                    purge_reason=reason,
                    retention_days=days,
                    purged_at=purge_time,
                ))
            ordered = sorted(group, key=lambda event: event["event_type"] == "submitted")
            for event in ordered:
                result = await connection.execute(delete(closed_loop_intent_outcome_events).where(
                    closed_loop_intent_outcome_events.c.tenant_id == tenant_id,
                    closed_loop_intent_outcome_events.c.event_id == event["event_id"],
                    closed_loop_intent_outcome_events.c.recorded_at == event["recorded_at"],
                ))
                if result.rowcount != 1:
                    raise RuntimeError("Closed-Loop outcome evidence changed during purge")
                purged_event_ids.append(event["event_id"])

    candidate_event_ids = [event["event_id"] for _, group, _, _ in candidates for event in group]
    return {
        "format": "closed-loop-outcome-evidence-retention/v1",
        "mode": "apply" if apply else "dry_run",
        "status": (
            "review_required" if invalid_timestamps or lineage_review_count
            else "not_configured" if retention_days is None
            else "complete"
        ),
        "retention_days": retention_days,
        "candidate_groups": len(candidates),
        "candidate_events": len(candidate_event_ids),
        "candidate_event_ids_sha256": sha256(
            json.dumps(sorted(candidate_event_ids), separators=(",", ":")).encode()
        ).hexdigest(),
        "purged_events": len(purged_event_ids),
        "purged_event_ids_sha256": sha256(
            json.dumps(sorted(purged_event_ids), separators=(",", ":")).encode()
        ).hexdigest(),
        "revoked_groups": len(revoked_candidates),
        "expired_groups": len(expired_candidates),
        "invalid_or_missing_timestamps": invalid_timestamps,
        "lineage_review_groups": lineage_review_count,
    }


def _closed_loop_grant_state(
    payload: dict,
    family_id: str,
    family_members: set[tuple[str, str]],
    grants: dict[str, dict],
    withdrawn_grants: set[str],
    now: datetime,
) -> bool | None:
    """Validate exact family/source/grant lineage; false means known inactive authority."""
    sources = payload.get("source_bindings")
    bindings = payload.get("grant_bindings")
    if (
        not isinstance(sources, list)
        or len(sources) != 2
        or any(
            not isinstance(source, dict)
            or set(source) != {"source_ref", "source_sha256"}
            or not isinstance(source.get("source_ref"), str)
            or not source["source_ref"]
            or not isinstance(source.get("source_sha256"), str)
            or len(source["source_sha256"]) != 64
            or any(char not in "0123456789abcdef" for char in source["source_sha256"])
            for source in sources
        )
        or len({(source["source_ref"], source["source_sha256"]) for source in sources}) != 2
        or family_members != {
            (source["source_ref"], source["source_sha256"]) for source in sources
        }
        or not isinstance(bindings, list)
        or len(bindings) != 4
    ):
        return None
    expected = {
        (purpose, source["source_ref"], source["source_sha256"])
        for purpose in ("evaluation", "retention")
        for source in sources
    }
    observed = set()
    grant_ids = []
    for binding in bindings:
        if (
            not isinstance(binding, dict)
            or set(binding) != {"purpose", "source_ref", "source_sha256", "grant_ids"}
            or binding.get("purpose") not in {"evaluation", "retention"}
            or not isinstance(binding.get("source_ref"), str)
            or not isinstance(binding.get("source_sha256"), str)
            or not isinstance(binding.get("grant_ids"), list)
            or not binding["grant_ids"]
            or any(
                not isinstance(grant_id, str)
                or len(grant_id) != 32
                or any(char not in "0123456789abcdef" for char in grant_id)
                for grant_id in binding["grant_ids"]
            )
            or binding["grant_ids"] != sorted(set(binding["grant_ids"]))
        ):
            return None
        key = (binding["purpose"], binding["source_ref"], binding["source_sha256"])
        if key in observed:
            return None
        observed.add(key)
        grant_ids.extend((grant_id, *key) for grant_id in binding["grant_ids"])
    if observed != expected or len({item[0] for item in grant_ids}) != len(grant_ids):
        return None
    inactive = False
    for grant_id, purpose, source_ref, source_sha256 in grant_ids:
        grant = grants.get(grant_id)
        if (
            grant is None
            or not purpose_grant_intent_matches(grant)
            or (grant["purpose"], grant["source_ref"], grant["source_sha256"])
            != (purpose, source_ref, source_sha256)
        ):
            return None
        if grant_id in withdrawn_grants:
            inactive = True
            continue
        try:
            expires_at = datetime.fromisoformat(grant["expires_at"])
        except (TypeError, ValueError):
            return None
        if expires_at.tzinfo is None or expires_at.utcoffset() is None:
            return None
        inactive = inactive or expires_at.astimezone(timezone.utc) <= now
    return not inactive


async def purge_expired_product_artifacts(
    engine,
    tenant_id: str,
    *,
    now: datetime | None = None,
    retention_days: int | None = None,
    apply: bool = False,
) -> dict:
    """Expire Closed-Loop cycles and Fast-Loop patches to digest tombstones."""
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        raise ValueError("purge time must include a timezone")
    current = current.astimezone(timezone.utc)
    if retention_days is not None and (type(retention_days) is not int or not 1 <= retention_days <= 36500):
        raise ValueError("product artifact retention days must be between 1 and 36500")
    specs = (
        ("closed_loop_cycles", closed_loop_cycles, "cycle_id", "payload_json"),
        ("fast_loop_patches", fast_loop_patches, "patch_id", None),
    )
    candidates: list[dict] = []
    lineage_review_candidates: list[dict] = []
    missing_policy_ids: list[tuple[str, str]] = []
    invalid_deadline_ids: list[tuple[str, str]] = []
    missing_policy = invalid_created_at = 0
    for kind, table, id_column, payload_column in specs:
        columns = [table.c[id_column], table.c.created_at, table.c.retention_until]
        if payload_column:
            columns.append(table.c[payload_column])
            if kind == "closed_loop_cycles":
                columns.append(table.c.source_family_id)
        else:
            columns.extend(table.c[name] for name in (
                "proposal_id", "product", "failure_family", "base_model", "skill_rule",
                "baseline_pass_rate", "candidate_pass_rate", "baseline_mcc", "candidate_mcc",
                "regressions", "status", "pruned_on_model", "last_marginal_lift", "updated_at",
                "evaluation_source_ref", "evaluation_source_sha256",
            ))
        async with engine.connect() as conn:
            await set_tenant_context(conn, tenant_id)
            rows = (await conn.execute(
                select(*columns).where(table.c.tenant_id == tenant_id)
            )).all()
        registered_family_ids: set[str] = set()
        withdrawn_family_ids: set[str] = set()
        family_member_bindings: dict[str, set[tuple[str, str]]] = {}
        purpose_grants: dict[str, dict] = {}
        withdrawn_grant_ids: set[str] = set()
        if kind == "closed_loop_cycles":
            family_ids = {
                row._mapping["source_family_id"]
                for row in rows
                if isinstance(row._mapping["source_family_id"], str)
                and row._mapping["source_family_id"].strip()
            }
            if family_ids:
                async with engine.connect() as conn:
                    await set_tenant_context(conn, tenant_id)
                    family_id_list = sorted(family_ids)
                    for offset in range(0, len(family_id_list), 500):
                        family_id_batch = family_id_list[offset:offset + 500]
                        registered_family_ids.update((await conn.execute(
                            select(source_family_registrations.c.source_family_id).where(
                                source_family_registrations.c.tenant_id == tenant_id,
                                source_family_registrations.c.source_family_id.in_(family_id_batch),
                            )
                        )).scalars().all())
                        withdrawn_family_ids.update((await conn.execute(
                            select(source_family_withdrawals.c.source_family_id).where(
                                source_family_withdrawals.c.tenant_id == tenant_id,
                                source_family_withdrawals.c.source_family_id.in_(family_id_batch),
                            )
                        )).scalars().all())
                        member_rows = (await conn.execute(
                            select(
                                source_family_members.c.source_family_id,
                                source_family_members.c.source_ref,
                                source_family_members.c.source_sha256,
                            ).where(
                                source_family_members.c.tenant_id == tenant_id,
                                source_family_members.c.product == "vaultops",
                                source_family_members.c.source_ref.is_not(None),
                                source_family_members.c.source_sha256.is_not(None),
                                source_family_members.c.source_family_id.in_(family_id_batch),
                            )
                        )).all()
                        for member in member_rows:
                            family_member_bindings.setdefault(member[0], set()).add(
                                (member[1], member[2])
                            )
            referenced_grants = set()
            for row in rows:
                try:
                    payload = json.loads(row._mapping[payload_column])
                except (TypeError, json.JSONDecodeError):
                    continue
                bindings = payload.get("grant_bindings") if isinstance(payload, dict) else None
                if isinstance(bindings, list):
                    for binding in bindings:
                        if isinstance(binding, dict) and isinstance(binding.get("grant_ids"), list):
                            referenced_grants.update(
                                grant_id for grant_id in binding["grant_ids"]
                                if isinstance(grant_id, str)
                            )
            if referenced_grants:
                async with engine.connect() as conn:
                    await set_tenant_context(conn, tenant_id)
                    grant_ids = sorted(referenced_grants)
                    grants_query = text(
                        "SELECT grant_id, purpose, source_ref, source_sha256, expires_at, "
                        "agreement_ref, granted_by, intent_sha256, tenant_id "
                        "FROM purpose_consent_grants WHERE tenant_id = :tenant_id "
                        "AND grant_id IN :grant_ids"
                    ).bindparams(bindparam("grant_ids", expanding=True))
                    withdrawals_query = text(
                        "SELECT grant_id FROM purpose_consent_withdrawals "
                        "WHERE tenant_id = :tenant_id AND grant_id IN :grant_ids"
                    ).bindparams(bindparam("grant_ids", expanding=True))
                    for offset in range(0, len(grant_ids), 500):
                        grant_id_batch = grant_ids[offset:offset + 500]
                        grant_rows = (await conn.execute(
                            grants_query,
                            {"tenant_id": tenant_id, "grant_ids": grant_id_batch},
                        )).all()
                        purpose_grants.update({
                            grant[0]: {
                                "grant_id": grant[0],
                                "purpose": grant[1],
                                "source_ref": grant[2],
                                "source_sha256": grant[3],
                                "expires_at": grant[4],
                                "agreement_ref": grant[5],
                                "granted_by": grant[6],
                                "intent_sha256": grant[7],
                                "tenant_id": grant[8],
                            }
                            for grant in grant_rows
                        })
                        withdrawn_grant_ids.update((await conn.execute(
                            withdrawals_query,
                            {"tenant_id": tenant_id, "grant_ids": grant_id_batch},
                        )).scalars().all())
        for row in rows:
            mapping = row._mapping
            authorization_inactive = False
            if kind == "closed_loop_cycles":
                family_id = mapping["source_family_id"]
                raw_payload = mapping[payload_column]
                try:
                    cycle_payload = json.loads(raw_payload)
                except (TypeError, json.JSONDecodeError):
                    cycle_payload = None
                payload_family_id = (
                    cycle_payload.get("source_family_id")
                    if isinstance(cycle_payload, dict)
                    else None
                )
                valid_family_binding = (
                    isinstance(family_id, str)
                    and bool(family_id.strip())
                    and len(family_id) <= 256
                    and payload_family_id == family_id
                    and family_id in registered_family_ids
                    and family_id not in withdrawn_family_ids
                )
                if not valid_family_binding:
                    if cycle_payload is None:
                        review_reason = "cycle_payload_invalid"
                    elif not isinstance(family_id, str) or not family_id.strip():
                        review_reason = "source_family_binding_missing_or_invalid"
                    elif len(family_id) > 256:
                        review_reason = "source_family_binding_invalid"
                    elif payload_family_id != family_id:
                        review_reason = "source_family_binding_mismatch"
                    elif family_id not in registered_family_ids:
                        review_reason = "source_family_not_registered"
                    else:
                        review_reason = "source_family_withdrawal_unreconciled"
                    lineage_review_candidates.append({
                        "cycle_id": mapping[id_column],
                        "payload_sha256": sha256(str(raw_payload).encode()).hexdigest(),
                        "source_family_id_sha256": (
                            sha256(family_id.encode()).hexdigest()
                            if isinstance(family_id, str) and family_id
                            else None
                        ),
                        "review_reason": review_reason,
                    })
                else:
                    grant_state = _closed_loop_grant_state(
                        cycle_payload,
                        family_id,
                        family_member_bindings.get(family_id, set()),
                        purpose_grants,
                        withdrawn_grant_ids,
                        current,
                    )
                    if grant_state is None:
                        lineage_review_candidates.append({
                            "cycle_id": mapping[id_column],
                            "payload_sha256": sha256(str(raw_payload).encode()).hexdigest(),
                            "source_family_id_sha256": sha256(family_id.encode()).hexdigest(),
                            "review_reason": "purpose_binding_invalid_or_unverifiable",
                        })
                    elif grant_state is False:
                        authorization_inactive = True
            stored_deadline = mapping["retention_until"]
            deadline_text = stored_deadline
            if (
                deadline_text is None
                and retention_days is not None
                and not authorization_inactive
            ):
                try:
                    created = datetime.fromisoformat(mapping["created_at"])
                    if created.tzinfo is None or created.utcoffset() is None:
                        raise ValueError
                    deadline_text = (created.astimezone(timezone.utc) + timedelta(days=retention_days)).isoformat()
                except (TypeError, ValueError):
                    invalid_created_at += 1
                    invalid_deadline_ids.append((kind, str(mapping[id_column])))
                    continue
            elif deadline_text is None and not authorization_inactive:
                if retention_days is None:
                    missing_policy += 1
                    missing_policy_ids.append((kind, str(mapping[id_column])))
                    continue
            if deadline_text is not None:
                try:
                    deadline = datetime.fromisoformat(deadline_text)
                    if deadline.tzinfo is None or deadline.utcoffset() is None:
                        raise ValueError
                except (TypeError, ValueError):
                    invalid_created_at += 1
                    invalid_deadline_ids.append((kind, str(mapping[id_column])))
                    continue
                if deadline.astimezone(timezone.utc) > current and not authorization_inactive:
                    continue
            if payload_column:
                payload = str(mapping[payload_column])
            else:
                payload = json.dumps(
                    {name: mapping[name] for name in mapping if name != "retention_until"},
                    sort_keys=True,
                    separators=(",", ":"),
                    default=str,
                )
            candidates.append({
                "kind": kind, "table": table, "id_column": id_column,
                "columns": columns, "payload_column": payload_column,
                "artifact_id": mapping[id_column], "deadline": deadline_text,
                "stored_deadline": stored_deadline,
                "authorization_inactive": authorization_inactive,
                "payload_sha256": sha256(payload.encode()).hexdigest(),
            })

    purged = []
    purged_artifact_ids = set()
    purged_inactive_grant_ids = set()
    if apply:
        for item in candidates:
            table = item["table"]
            async with engine.begin() as conn:
                await set_tenant_context(conn, tenant_id)
                id_column = table.c[item["id_column"]]
                current_row = (await conn.execute(
                    select(*item["columns"])
                    .where(table.c.tenant_id == tenant_id, id_column == item["artifact_id"])
                    .with_for_update()
                )).first()
                if current_row is None:
                    continue
                current_deadline = current_row._mapping["retention_until"]
                if current_deadline != item["stored_deadline"]:
                    continue
                if (
                    current_deadline is None
                    and retention_days is None
                    and not item["authorization_inactive"]
                ):
                    continue
                mapping = current_row._mapping
                if item["payload_column"]:
                    current_payload = str(mapping[item["payload_column"]])
                else:
                    current_payload = json.dumps(
                        {name: mapping[name] for name in mapping if name != "retention_until"},
                        sort_keys=True,
                        separators=(",", ":"),
                        default=str,
                    )
                if sha256(current_payload.encode()).hexdigest() != item["payload_sha256"]:
                    continue
                delete_deadline = current_deadline
                if retention_days is not None and current_deadline is None and not item[
                    "authorization_inactive"
                ]:
                    assigned = await conn.execute(
                        update(table).where(
                            table.c.tenant_id == tenant_id,
                            table.c[item["id_column"]] == item["artifact_id"],
                            table.c.retention_until.is_(None),
                        ).values(retention_until=item["deadline"])
                    )
                    if assigned.rowcount != 1:
                        continue
                    delete_deadline = item["deadline"]
                await conn.execute(insert(product_artifact_tombstones).values(
                    tenant_id=tenant_id, artifact_kind=item["kind"],
                    artifact_id=item["artifact_id"], payload_sha256=item["payload_sha256"],
                    purged_at=current.isoformat(),
                ))
                result = await conn.execute(
                    delete(table).where(
                        table.c.tenant_id == tenant_id,
                        table.c[item["id_column"]] == item["artifact_id"],
                        table.c.retention_until == delete_deadline,
                    ).returning(table.c[item["id_column"]])
                )
                if result.scalar_one_or_none() is not None:
                    purged.append(sha256(item["artifact_id"].encode()).hexdigest())
                    purged_artifact_ids.add(item["artifact_id"])
                    if item["authorization_inactive"]:
                        purged_inactive_grant_ids.add(item["artifact_id"])
                        if item["kind"] == "closed_loop_cycles":
                            await conn.execute(
                                update(closed_loop_execution_intents).where(
                                    closed_loop_execution_intents.c.tenant_id == tenant_id,
                                    closed_loop_execution_intents.c.cycle_id == item["artifact_id"],
                                    closed_loop_execution_intents.c.status == "completed",
                                ).values(status="grant_revoked", updated_at=current.isoformat())
                            )
    remaining_lineage_review = [
        item
        for item in lineage_review_candidates
        if not apply or item["cycle_id"] not in purged_artifact_ids
    ]
    lineage_review_reasons: dict[str, int] = {}
    for item in remaining_lineage_review:
        reason = item["review_reason"]
        lineage_review_reasons[reason] = lineage_review_reasons.get(reason, 0) + 1
    return {
        "format": "product-artifact-retention/v1",
        "mode": "apply" if apply else "dry_run",
        "tenant_sha256": sha256(tenant_id.encode()).hexdigest(),
        "candidate_count": len(candidates),
        "purged_count": len(purged),
        "inactive_grant_candidate_count": sum(
            1 for item in candidates if item["authorization_inactive"]
        ),
        "inactive_grant_purged_count": len(purged_inactive_grant_ids),
        "inactive_grant_purged_ids_sha256": sha256(
            json.dumps(sorted(purged_inactive_grant_ids), separators=(",", ":")).encode()
        ).hexdigest(),
        "purged_id_sha256": purged,
        "missing_policy": missing_policy,
        "missing_policy_ids_sha256": sha256(
            json.dumps(
                sorted((kind, sha256(artifact_id.encode()).hexdigest())
                       for kind, artifact_id in missing_policy_ids),
                separators=(",", ":"),
            ).encode()
        ).hexdigest(),
        "invalid_deadline_or_created_at": invalid_created_at,
        "invalid_deadline_ids_sha256": sha256(
            json.dumps(
                sorted((kind, sha256(artifact_id.encode()).hexdigest())
                       for kind, artifact_id in invalid_deadline_ids),
                separators=(",", ":"),
            ).encode()
        ).hexdigest(),
        "lineage_review": {
            "status": "review_required" if remaining_lineage_review else "clear",
            "candidate_count": len(remaining_lineage_review),
            "candidate_cycle_ids_sha256": sha256(
                json.dumps(
                    sorted(item["cycle_id"] for item in remaining_lineage_review),
                    separators=(",", ":"),
                ).encode()
            ).hexdigest(),
            "reason_counts": dict(sorted(lineage_review_reasons.items())),
        },
        "candidate_kinds": {kind: sum(item["kind"] == kind for item in candidates) for kind, *_ in specs},
    }


def _tombstone_digest(kind: str, tenant_id: str, artifact_id: str, purged_at: str) -> str:
    return tombstone_digest(kind, tenant_id, artifact_id, purged_at)


async def purge_expired_forgeproof_bundles(
    engine,
    tenant_id: str,
    *,
    now: datetime | None = None,
    retention_days: int | None = None,
    apply: bool = False,
) -> dict:
    """Assign approved legacy deadlines and delete expired bundles to tombstones."""
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        raise ValueError("purge time must include a timezone")
    current = current.astimezone(timezone.utc)
    if retention_days is not None and (type(retention_days) is not int or not 1 <= retention_days <= 36500):
        raise ValueError("ForgeProof retention days must be between 1 and 36500")
    async with engine.connect() as conn:
        await set_tenant_context(conn, tenant_id)
        rows = (
            await conn.execute(
                select(
                    forgeproof_bundles.c.bundle_id,
                    forgeproof_bundles.c.task_id,
                    forgeproof_bundles.c.verified,
                    forgeproof_bundles.c.proof_sha256,
                    forgeproof_bundles.c.created_at,
                    forgeproof_bundles.c.retention_until,
                    forgeproof_bundles.c.payload_json,
                ).where(forgeproof_bundles.c.tenant_id == tenant_id)
            )
        ).all()
    family_ids = set()
    for row in rows:
        try:
            payload = json.loads(row.payload_json)
        except (TypeError, json.JSONDecodeError):
            continue
        if isinstance(payload, dict):
            family_id = payload.get("source_family_id")
            if isinstance(family_id, str) and family_id.strip():
                family_ids.add(family_id)
    registered_family_ids: set[str] = set()
    withdrawn_family_ids: set[str] = set()
    forgeproof_family_members: set[tuple[str, str, str]] = set()
    if family_ids:
        family_id_list = sorted(family_ids)
        async with engine.connect() as conn:
            await set_tenant_context(conn, tenant_id)
            for offset in range(0, len(family_id_list), 500):
                family_id_batch = family_id_list[offset:offset + 500]
                registered_family_ids.update((await conn.execute(
                    select(source_family_registrations.c.source_family_id).where(
                        source_family_registrations.c.tenant_id == tenant_id,
                        source_family_registrations.c.source_family_id.in_(family_id_batch),
                    )
                )).scalars().all())
                withdrawn_family_ids.update((await conn.execute(
                    select(source_family_withdrawals.c.source_family_id).where(
                        source_family_withdrawals.c.tenant_id == tenant_id,
                        source_family_withdrawals.c.source_family_id.in_(family_id_batch),
                    )
                )).scalars().all())
            forgeproof_family_members.update(
                (row[0], row[1], row[2])
                for row in (await conn.execute(
                    select(
                        source_family_members.c.source_family_id,
                        source_family_members.c.source_ref,
                        source_family_members.c.source_sha256,
                    ).where(
                        source_family_members.c.tenant_id == tenant_id,
                        source_family_members.c.product == "forgeproof",
                        source_family_members.c.source_family_id.in_(family_id_list),
                        source_family_members.c.source_ref.is_not(None),
                        source_family_members.c.source_sha256.is_not(None),
                    )
                )).all()
            )

    candidates = []
    invalid_deadline = 0
    missing_policy = 0
    deadline_assignments = {}
    lineage_review_candidates = []
    for row in rows:
        payload_parse_valid = True
        try:
            payload = json.loads(row.payload_json)
        except (TypeError, json.JSONDecodeError):
            payload_parse_valid = False
            payload = {}
        if not isinstance(payload, dict):
            payload_parse_valid = False
            payload = {}
        source_family_id = payload.get("source_family_id")
        source_ref = payload.get("source_ref")
        source_sha256 = payload.get("source_sha256")
        bindings = payload.get("purpose_grant_bindings")
        has_linkage_fields = not payload_parse_valid or source_family_id is not None or any(
            (source_ref, source_sha256, bindings)
        )
        row_integrity_valid = payload_parse_valid and ForgeProofPilotCage._persisted_bundle_row_is_consistent(
            {
                "bundle_id": row.bundle_id,
                "task_id": row.task_id,
                "verified": row.verified,
                "proof_sha256": row.proof_sha256,
                "retention_until": row.retention_until,
            },
            payload,
            tenant_id,
        )
        binding_shape_valid = (
            isinstance(source_ref, str)
            and bool(source_ref)
            and isinstance(source_sha256, str)
            and len(source_sha256) == 64
            and all(char in "0123456789abcdef" for char in source_sha256)
            and isinstance(bindings, list)
            and len(bindings) == 2
            and {binding.get("purpose") for binding in bindings if isinstance(binding, dict)}
            == {"evaluation", "retention"}
            and all(
                isinstance(binding, dict)
                and binding.get("source_ref") == source_ref
                and binding.get("source_sha256") == source_sha256
                and isinstance(binding.get("grant_id"), str)
                and bool(binding["grant_id"])
                for binding in bindings
            )
        )
        family_binding_valid = (
            isinstance(source_family_id, str)
            and bool(source_family_id.strip())
            and len(source_family_id) <= 256
            and source_family_id in registered_family_ids
            and source_family_id not in withdrawn_family_ids
            and isinstance(source_ref, str)
            and isinstance(source_sha256, str)
            and (source_family_id, source_ref, source_sha256) in forgeproof_family_members
        )
        if has_linkage_fields and (
            not row_integrity_valid
            or payload.get("proof_schema_version") != PROOF_SCHEMA_VERSION
            or not binding_shape_valid
            or not family_binding_valid
        ):
            if not payload_parse_valid:
                review_reason = "payload_invalid_or_exact_source_grant_binding_missing_or_unsupported"
            elif not row_integrity_valid:
                review_reason = "proof_row_integrity_mismatch"
            elif not isinstance(source_family_id, str) or not source_family_id.strip():
                review_reason = "source_family_binding_missing_or_invalid"
            elif len(source_family_id) > 256:
                review_reason = "source_family_binding_invalid"
            elif source_family_id not in registered_family_ids:
                review_reason = "source_family_unregistered"
            elif source_family_id in withdrawn_family_ids:
                review_reason = "source_family_withdrawal_unreconciled"
            elif (
                isinstance(source_family_id, str)
                and source_family_id in registered_family_ids
                and isinstance(source_ref, str)
                and isinstance(source_sha256, str)
                and (source_family_id, source_ref, source_sha256) not in forgeproof_family_members
            ):
                review_reason = "source_family_member_mismatch"
            else:
                review_reason = "exact_source_grant_binding_missing_or_unsupported"
            lineage_review_candidates.append({
                "bundle_id": row.bundle_id,
                "proof_sha256": row.proof_sha256,
                "proof_schema_version": payload.get("proof_schema_version"),
                "created_at": row.created_at,
                "source_family_id_sha256": (
                    sha256(source_family_id.encode()).hexdigest()
                    if isinstance(source_family_id, str) and source_family_id
                    else None
                ),
                "review_reason": review_reason,
            })
        if row.retention_until is None:
            if retention_days is None:
                missing_policy += 1
                continue
            try:
                created_at = datetime.fromisoformat(row.created_at)
                if created_at.tzinfo is None or created_at.utcoffset() is None:
                    raise ValueError("ForgeProof creation time has no timezone")
                deadline = created_at.astimezone(timezone.utc) + timedelta(days=retention_days)
            except (TypeError, ValueError):
                invalid_deadline += 1
                continue
            deadline_assignments[row.bundle_id] = deadline.isoformat()
        else:
            try:
                deadline = datetime.fromisoformat(row.retention_until)
                if deadline.tzinfo is None or deadline.utcoffset() is None:
                    raise ValueError("ForgeProof deadline has no timezone")
            except (TypeError, ValueError):
                invalid_deadline += 1
                continue
        if deadline.astimezone(timezone.utc) <= current:
            candidates.append({
                "bundle_id": row.bundle_id,
                "proof_sha256": row.proof_sha256,
                "retention_until": deadline_assignments.get(
                    row.bundle_id, row.retention_until
                ),
            })

    purged_ids = []
    changed = 0
    assigned_count = 0
    assignment_failed = set()
    if apply:
        for bundle_id, deadline in deadline_assignments.items():
            async with engine.begin() as conn:
                await set_tenant_context(conn, tenant_id)
                assigned = await conn.execute(
                    update(forgeproof_bundles)
                    .where(
                        forgeproof_bundles.c.tenant_id == tenant_id,
                        forgeproof_bundles.c.bundle_id == bundle_id,
                        forgeproof_bundles.c.retention_until.is_(None),
                    )
                    .values(retention_until=deadline)
                )
                if assigned.rowcount != 1:
                    changed += 1
                    assignment_failed.add(bundle_id)
                else:
                    assigned_count += 1
        for row in candidates:
            if row["bundle_id"] in assignment_failed:
                continue
            async with engine.begin() as conn:
                await set_tenant_context(conn, tenant_id)
                deleted = await conn.execute(
                    delete(forgeproof_bundles)
                    .where(
                        forgeproof_bundles.c.tenant_id == tenant_id,
                        forgeproof_bundles.c.bundle_id == row["bundle_id"],
                        forgeproof_bundles.c.proof_sha256 == row["proof_sha256"],
                        forgeproof_bundles.c.retention_until == row["retention_until"],
                    )
                    .returning(forgeproof_bundles.c.bundle_id)
                )
                if deleted.scalar_one_or_none() is None:
                    changed += 1
                else:
                    purged_ids.append(row["bundle_id"])

    async with engine.connect() as conn:
        await set_tenant_context(conn, tenant_id)
        tombstones = (
            await conn.execute(
                select(forgeproof_bundle_tombstones.c.bundle_id).where(
                    forgeproof_bundle_tombstones.c.tenant_id == tenant_id,
                    forgeproof_bundle_tombstones.c.bundle_id.in_(purged_ids),
                )
            )
        ).scalars().all() if purged_ids else []

    missing_tombstones = len(set(purged_ids) - set(tombstones))
    lineage_review_reasons: dict[str, int] = {}
    for item in lineage_review_candidates:
        reason = item["review_reason"]
        lineage_review_reasons[reason] = lineage_review_reasons.get(reason, 0) + 1
    return {
        "status": "review_required"
        if invalid_deadline or missing_policy or changed or missing_tombstones or lineage_review_candidates
        else "complete",
        "tenant_id": tenant_id,
        "mode": "apply" if apply else "dry_run",
        "scanned": len(rows),
        "expired_candidates": len(candidates),
        "legacy_deadlines_to_assign": len(deadline_assignments),
        "legacy_deadline_assignment_ids_sha256": sha256(
            json.dumps(sorted(deadline_assignments)).encode()
        ).hexdigest(),
        "legacy_deadlines_assigned": (
            assigned_count
        ),
        "purged": len(purged_ids),
        "candidate_bundle_ids_sha256": sha256(
            json.dumps(sorted(row["bundle_id"] for row in candidates)).encode()
        ).hexdigest(),
        "purged_bundle_ids_sha256": sha256(
            json.dumps(sorted(purged_ids)).encode()
        ).hexdigest(),
        "invalid_or_missing_deadline": invalid_deadline + missing_policy,
        "lineage_review": {
            "status": "review_required" if lineage_review_candidates else "clear",
            "candidate_count": len(lineage_review_candidates),
            "candidate_bundle_ids_sha256": sha256(
                json.dumps(sorted(item["bundle_id"] for item in lineage_review_candidates)).encode()
            ).hexdigest(),
            "reason_counts": dict(sorted(lineage_review_reasons.items())),
        },
        "changed_during_purge": changed,
        "missing_tombstones": missing_tombstones,
    }


async def purge_expired_integrity_receipts(
    engine, tenant_id: str, *, now: datetime | None = None, apply: bool = False
) -> dict:
    """Delete only expired immutable receipts; the DB trigger records hash tombstones."""
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        raise ValueError("purge time must include a timezone")
    current = current.astimezone(timezone.utc)
    async with engine.connect() as conn:
        await set_tenant_context(conn, tenant_id)
        rows = (
            await conn.execute(
                select(
                    trajectory_integrity_receipts.c.receipt_id,
                    trajectory_integrity_receipts.c.receipt_sha256,
                    trajectory_integrity_receipts.c.retention_until,
                ).where(trajectory_integrity_receipts.c.tenant_id == tenant_id)
            )
        ).all()

    candidates = []
    invalid_deadline = 0
    for row in rows:
        try:
            deadline = datetime.fromisoformat(row.retention_until)
            if deadline.tzinfo is None or deadline.utcoffset() is None:
                raise ValueError("receipt deadline lacks timezone")
        except (TypeError, ValueError):
            invalid_deadline += 1
            continue
        if deadline.astimezone(timezone.utc) <= current:
            candidates.append(row)

    purged_ids = []
    changed = 0
    if apply:
        for row in candidates:
            async with engine.begin() as conn:
                await set_tenant_context(conn, tenant_id)
                deleted = await conn.execute(
                    delete(trajectory_integrity_receipts)
                    .where(
                        trajectory_integrity_receipts.c.tenant_id == tenant_id,
                        trajectory_integrity_receipts.c.receipt_id == row.receipt_id,
                        trajectory_integrity_receipts.c.receipt_sha256
                        == row.receipt_sha256,
                        trajectory_integrity_receipts.c.retention_until
                        == row.retention_until,
                    )
                    .returning(trajectory_integrity_receipts.c.receipt_id)
                )
                receipt_id = deleted.scalar_one_or_none()
                if receipt_id is None:
                    changed += 1
                else:
                    purged_ids.append(receipt_id)

    async with engine.connect() as conn:
        await set_tenant_context(conn, tenant_id)
        tombstones = (
            await conn.execute(
                select(trajectory_integrity_receipt_tombstones.c.receipt_id).where(
                    trajectory_integrity_receipt_tombstones.c.tenant_id == tenant_id,
                    trajectory_integrity_receipt_tombstones.c.receipt_id.in_(purged_ids),
                )
            )
        ).scalars().all() if purged_ids else []

    missing_tombstones = len(set(purged_ids) - set(tombstones))
    return {
        "status": "review_required"
        if invalid_deadline or changed or missing_tombstones
        else "complete",
        "tenant_id": tenant_id,
        "mode": "apply" if apply else "dry_run",
        "scanned": len(rows),
        "expired_candidates": len(candidates),
        "purged": len(purged_ids),
        "candidate_receipt_ids_sha256": sha256(
            json.dumps(sorted(row.receipt_id for row in candidates)).encode()
        ).hexdigest(),
        "purged_receipt_ids_sha256": sha256(
            json.dumps(sorted(purged_ids)).encode()
        ).hexdigest(),
        "invalid_or_missing_deadline": invalid_deadline,
        "changed_during_purge": changed,
        "missing_tombstones": missing_tombstones,
    }


async def purge_expired_trajectory_artifacts(
    engine, tenant_id: str, *, now: datetime | None = None, apply: bool = False
) -> dict:
    """Scrub expired manifest/split payloads and retain opaque no-reuse tombstones."""
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        raise ValueError("purge time must include a timezone")
    current = current.astimezone(timezone.utc)

    async with engine.connect() as conn:
        await set_tenant_context(conn, tenant_id)
        manifest_rows = (
            await conn.execute(
                select(
                    trajectory_manifests.c.trajectory_id,
                    trajectory_manifests.c.manifest_sha256,
                    trajectory_manifests.c.manifest_json,
                    trajectory_manifests.c.purged_at,
                ).where(trajectory_manifests.c.tenant_id == tenant_id)
            )
        ).all()

    manifest_candidates: dict[str, str] = {}
    invalid_deadline = 0
    expired_count = 0
    for row in manifest_rows:
        if row.purged_at is not None:
            continue
        document = row.manifest_json
        try:
            deadline = datetime.fromisoformat(document.get("retention_until"))
            if deadline.tzinfo is None or deadline.utcoffset() is None:
                raise ValueError("retention deadline lacks timezone")
        except (AttributeError, TypeError, ValueError):
            invalid_deadline += 1
            continue
        if deadline.astimezone(timezone.utc) <= current:
            manifest_candidates[row.trajectory_id] = row.manifest_sha256
            expired_count += 1

    # Retainable manifest IDs survive payload scrubbing. Include prior
    # tombstones so a rerun can finish cleaning a split after an interrupted
    # earlier attempt committed the manifest before its dependent split.
    expired_ids = {
        row.trajectory_id for row in manifest_rows if row.purged_at is not None
    } | set(manifest_candidates)
    split_rows = []
    if expired_ids:
        async with engine.connect() as conn:
            await set_tenant_context(conn, tenant_id)
            split_rows = (
                await conn.execute(
                    select(
                        trajectory_splits.c.split_id,
                        trajectory_splits.c.manifest_sha256,
                        trajectory_splits.c.split_json,
                        trajectory_splits.c.purged_at,
                    ).where(trajectory_splits.c.tenant_id == tenant_id)
                )
            ).all()

    split_candidates: dict[str, str] = {}
    invalid_split = 0
    for row in split_rows:
        if row.purged_at is not None:
            continue
        try:
            train_ids = row.split_json["train_trajectory_ids"]
            holdout_ids = row.split_json["holdout_trajectory_ids"]
            if not isinstance(train_ids, list) or not isinstance(holdout_ids, list):
                raise ValueError("split trajectory IDs are malformed")
        except (KeyError, TypeError, ValueError):
            invalid_split += 1
            continue
        if expired_ids.intersection(train_ids + holdout_ids):
            split_candidates[row.split_id] = row.manifest_sha256

    purged_at = current.isoformat()
    deleted_manifests: list[str] = []
    deleted_splits: list[str] = []
    changed = 0
    if apply:
        for trajectory_id, previous_digest in manifest_candidates.items():
            async with engine.begin() as conn:
                await set_tenant_context(conn, tenant_id)
                result = await conn.execute(
                    update(trajectory_manifests)
                    .where(
                        trajectory_manifests.c.tenant_id == tenant_id,
                        trajectory_manifests.c.trajectory_id == trajectory_id,
                        trajectory_manifests.c.manifest_sha256 == previous_digest,
                        trajectory_manifests.c.purged_at.is_(None),
                    )
                    .values(
                        manifest_json={},
                        manifest_sha256=_tombstone_digest(
                            "trajectory", tenant_id, trajectory_id, purged_at
                        ),
                        purged_at=purged_at,
                    )
                    .returning(trajectory_manifests.c.trajectory_id)
                )
                if result.scalar_one_or_none() is not None:
                    deleted_manifests.append(trajectory_id)
                else:
                    changed += 1
        for split_id, previous_digest in split_candidates.items():
            async with engine.begin() as conn:
                await set_tenant_context(conn, tenant_id)
                result = await conn.execute(
                    update(trajectory_splits)
                    .where(
                        trajectory_splits.c.tenant_id == tenant_id,
                        trajectory_splits.c.split_id == split_id,
                        trajectory_splits.c.manifest_sha256 == previous_digest,
                        trajectory_splits.c.purged_at.is_(None),
                    )
                    .values(
                        split_json={},
                        manifest_sha256=_tombstone_digest(
                            "split", tenant_id, split_id, purged_at
                        ),
                        purged_at=purged_at,
                    )
                    .returning(trajectory_splits.c.split_id)
                )
                if result.scalar_one_or_none() is not None:
                    deleted_splits.append(split_id)
                else:
                    changed += 1

    review_required = bool(invalid_deadline or invalid_split or changed)
    return {
        "status": "review_required" if review_required else "complete",
        "tenant_id": tenant_id,
        "scanned_trajectories": len(manifest_rows),
        "expired_trajectory_candidates": expired_count,
        "candidate_trajectory_ids_sha256": sha256(
            json.dumps(sorted(manifest_candidates), separators=(",", ":")).encode()
        ).hexdigest(),
        "purged_trajectories": len(deleted_manifests),
        "purged_trajectory_ids_sha256": sha256(
            json.dumps(sorted(deleted_manifests), separators=(",", ":")).encode()
        ).hexdigest(),
        "dependent_split_candidates": len(split_candidates),
        "purged_splits": len(deleted_splits),
        "purged_split_ids_sha256": sha256(
            json.dumps(sorted(deleted_splits), separators=(",", ":")).encode()
        ).hexdigest(),
        "invalid_or_missing_deadline": invalid_deadline,
        "invalid_or_missing_split_lineage": invalid_split,
        "changed_during_purge": changed,
        "mode": "apply" if apply else "dry_run",
    }


async def purge_expired_vaultops_case_exposures(
    engine,
    tenant_id: str,
    *,
    retention_days: int | None = None,
    now: datetime | None = None,
    apply: bool = False,
) -> dict:
    """Expire tenant-local no-resample reservations under an approved horizon."""
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        raise ValueError("purge time must include a timezone")
    current = current.astimezone(timezone.utc)
    if retention_days is not None and (
        type(retention_days) is not int or not 1 <= retention_days <= 36500
    ):
        raise ValueError("VaultOps case-exposure retention days must be between 1 and 36500")

    async with engine.connect() as conn:
        await set_tenant_context(conn, tenant_id)
        rows = (await conn.execute(
            select(
                vaultops_case_exposures.c.family,
                vaultops_case_exposures.c.created_at,
            ).where(vaultops_case_exposures.c.tenant == tenant_id)
        )).all()

    candidates: list[tuple[str, str]] = []
    invalid_created_at = 0
    missing_policy = len(rows) if retention_days is None else 0
    if retention_days is not None:
        for row in rows:
            try:
                created_at = datetime.fromisoformat(row.created_at)
                if created_at.tzinfo is None or created_at.utcoffset() is None:
                    raise ValueError("exposure creation time has no timezone")
            except (TypeError, ValueError):
                invalid_created_at += 1
                continue
            deadline = created_at.astimezone(timezone.utc) + timedelta(days=retention_days)
            if deadline <= current:
                candidates.append((row.family, row.created_at))

    purged: list[str] = []
    changed = 0
    if apply:
        for family, created_at in candidates:
            async with engine.begin() as conn:
                await set_tenant_context(conn, tenant_id)
                deleted = await conn.execute(
                    delete(vaultops_case_exposures).where(
                        vaultops_case_exposures.c.tenant == tenant_id,
                        vaultops_case_exposures.c.family == family,
                        vaultops_case_exposures.c.created_at == created_at,
                    ).returning(vaultops_case_exposures.c.family)
                )
                if deleted.scalar_one_or_none() is None:
                    changed += 1
                else:
                    purged.append(family)

    hash_ids = lambda values: sha256(
        json.dumps(sorted(values), separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "status": (
            "review_required"
            if invalid_created_at or changed
            else "not_configured"
            if missing_policy
            else "complete"
        ),
        "tenant_id": tenant_id,
        "mode": "apply" if apply else "dry_run",
        "scanned": len(rows),
        "retention_days": retention_days,
        "expired_candidates": len(candidates),
        "candidate_family_ids_sha256": hash_ids([family for family, _ in candidates]),
        "purged": len(purged),
        "purged_family_ids_sha256": hash_ids(purged),
        "missing_policy": missing_policy,
        "invalid_created_at": invalid_created_at,
        "changed_during_purge": changed,
    }
