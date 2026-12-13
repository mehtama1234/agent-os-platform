"""Transaction-bound ForgeProof outcome resolution for governed training."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from sqlalchemy import select

from packages.plane3_flywheel.purpose_consent import (
    purpose_consent_grants,
    purpose_consent_withdrawals,
    purpose_grant_intent_matches,
)
from packages.core.database import (
    forgeproof_bundle_tombstones,
    forgeproof_bundles,
    source_family_members,
    source_family_registrations,
    source_family_withdrawals,
)
from packages.products.forgeproof.pilot_cage import derive_persisted_bundle_outcome


def resolve_current_forgeproof_training_outcome(
    connection,
    *,
    tenant_id: str,
    bundle_id: str,
    expected_source_family_id: str,
    expected_registration_sha256: str,
    expected_source_family_member,
) -> dict | None:
    """Resolve one verified outcome and its active lineage in a caller transaction."""
    # Read an initial candidate without locking it: authority writers acquire
    # family/grant locks before touching dependent bundles, so taking the
    # bundle lock here would invert their lock order.
    proof_query = select(forgeproof_bundles).where(
        forgeproof_bundles.c.tenant_id == tenant_id,
        forgeproof_bundles.c.bundle_id == bundle_id,
    )
    row = connection.execute(proof_query).mappings().one_or_none()
    if row is None:
        return None
    try:
        payload = json.loads(row["payload_json"])
    except (TypeError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None
    derived = derive_persisted_bundle_outcome(
        payload,
        tenant_id=tenant_id,
        row_bundle_id=row["bundle_id"],
        row_verified=row["verified"],
        row_proof_sha256=row["proof_sha256"],
    )
    if (
        derived is None
        or row["task_id"] != payload.get("task_id")
        or row["retention_until"] != payload.get("retention_until")
    ):
        return None
    family_id = payload.get("source_family_id")
    source_ref = payload.get("source_ref")
    source_sha256 = payload.get("source_sha256")
    bindings = payload.get("purpose_grant_bindings")
    if (
        not isinstance(family_id, str)
        or not family_id
        or family_id != expected_source_family_id
        or not isinstance(source_ref, str)
        or not isinstance(source_sha256, str)
        or not isinstance(bindings, list)
        or len(bindings) != 2
    ):
        return None

    registration_query = select(
        source_family_registrations.c.registration_sha256
    ).where(
        source_family_registrations.c.tenant_id == tenant_id,
        source_family_registrations.c.source_family_id == family_id,
    )
    if connection.dialect.name == "postgresql":
        registration_query = registration_query.with_for_update()
    registration = connection.execute(registration_query).scalar_one_or_none()
    family_withdrawn = connection.execute(
        select(source_family_withdrawals.c.source_family_id).where(
            source_family_withdrawals.c.tenant_id == tenant_id,
            source_family_withdrawals.c.source_family_id == family_id,
        )
    ).scalar_one_or_none()
    member_query = select(source_family_members).where(
        source_family_members.c.tenant_id == tenant_id,
        source_family_members.c.source_family_id == family_id,
        source_family_members.c.product == "forgeproof",
        source_family_members.c.source_ref == source_ref,
        source_family_members.c.source_sha256 == source_sha256,
    )
    if connection.dialect.name == "postgresql":
        member_query = member_query.with_for_update()
    members = connection.execute(member_query).mappings().all()
    if (
        registration is None
        or registration != expected_registration_sha256
        or family_withdrawn is not None
        or len(members) != 1
    ):
        return None
    member = dict(members[0])
    expected_member = (
        expected_source_family_member.model_dump()
        if hasattr(expected_source_family_member, "model_dump")
        else expected_source_family_member
    )
    member_fields = {
        "product", "record_id", "record_digest", "record_version",
        "source_ref", "source_sha256",
    }
    if (
        not isinstance(expected_member, dict)
        or set(expected_member) != member_fields
        or any(member.get(field) != expected_member.get(field) for field in member_fields)
    ):
        return None

    ordered_bindings = sorted(bindings, key=lambda item: item["purpose"])
    if [item["purpose"] for item in ordered_bindings] != ["evaluation", "retention"]:
        return None
    grant_ids = [item["grant_id"] for item in ordered_bindings]
    if len(set(grant_ids)) != 2:
        return None
    grant_query = select(purpose_consent_grants).where(
        purpose_consent_grants.c.tenant_id == tenant_id,
        purpose_consent_grants.c.grant_id.in_(grant_ids),
    )
    if connection.dialect.name == "postgresql":
        grant_query = grant_query.order_by(
            purpose_consent_grants.c.grant_id
        ).with_for_update()
    grants = {
        grant["grant_id"]: grant
        for grant in connection.execute(grant_query).mappings().all()
    }
    withdrawals = set(
        connection.execute(
            select(purpose_consent_withdrawals.c.grant_id).where(
                purpose_consent_withdrawals.c.tenant_id == tenant_id,
                purpose_consent_withdrawals.c.grant_id.in_(grant_ids),
            )
        ).scalars().all()
    )
    for binding in ordered_bindings:
        grant_id = binding["grant_id"]
        grant = grants.get(grant_id)
        if (
            grant is None
            or grant_id in withdrawals
            or not purpose_grant_intent_matches(grant)
            or grant["purpose"] != binding["purpose"]
            or grant["source_ref"] != source_ref
            or grant["source_sha256"] != source_sha256
        ):
            return None
        try:
            expiry = datetime.fromisoformat(grant["expires_at"])
        except (TypeError, ValueError):
            return None
        if (
            expiry.tzinfo is None
            or expiry.utcoffset() is None
        ):
            return None
        if binding["purpose"] == "retention":
            try:
                bundle_deadline = datetime.fromisoformat(payload["retention_until"])
            except (KeyError, TypeError, ValueError):
                return None
            if (
                bundle_deadline.tzinfo is None
                or bundle_deadline.utcoffset() is None
                or expiry.astimezone(timezone.utc)
                < bundle_deadline.astimezone(timezone.utc)
            ):
                return None

    # Lock and re-read the dependent bundle last, after family and grant rows
    # have been locked in the same order as withdrawal and purge writers.
    current_query = select(forgeproof_bundles).where(
        forgeproof_bundles.c.tenant_id == tenant_id,
        forgeproof_bundles.c.bundle_id == bundle_id,
    )
    if connection.dialect.name == "postgresql":
        current_query = current_query.with_for_update()
    current = connection.execute(current_query).mappings().one_or_none()
    if (
        current is None
        or current["task_id"] != row["task_id"]
        or current["verified"] != row["verified"]
        or current["proof_sha256"] != row["proof_sha256"]
        or current["payload_json"] != row["payload_json"]
        or current["retention_until"] != row["retention_until"]
    ):
        return None
    tombstone = connection.execute(
        select(forgeproof_bundle_tombstones.c.bundle_id).where(
            forgeproof_bundle_tombstones.c.tenant_id == tenant_id,
            forgeproof_bundle_tombstones.c.bundle_id == bundle_id,
        )
    ).scalar_one_or_none()
    if tombstone is not None:
        return None

    # Verification and lock acquisition can take time. Make the final expiry
    # decision only after every authority row and the bundle have been locked.
    authorized_at = datetime.now(timezone.utc)
    try:
        bundle_deadline = datetime.fromisoformat(payload["retention_until"])
    except (KeyError, TypeError, ValueError):
        return None
    if (
        bundle_deadline.tzinfo is None
        or bundle_deadline.utcoffset() is None
        or bundle_deadline.astimezone(timezone.utc) <= authorized_at
    ):
        return None
    for binding in ordered_bindings:
        try:
            expiry = datetime.fromisoformat(
                grants[binding["grant_id"]]["expires_at"]
            )
        except (KeyError, TypeError, ValueError):
            return None
        if (
            expiry.tzinfo is None
            or expiry.utcoffset() is None
            or expiry.astimezone(timezone.utc) <= authorized_at
        ):
            return None
        if (
            binding["purpose"] == "retention"
            and expiry.astimezone(timezone.utc)
            < bundle_deadline.astimezone(timezone.utc)
        ):
            return None

    return {
        **derived,
        "source_family_registration_sha256": registration,
        "source_family_member": member,
        "source_ref": source_ref,
        "source_sha256": source_sha256,
        "evaluation_grant_id": next(
            item["grant_id"] for item in ordered_bindings
            if item["purpose"] == "evaluation"
        ),
        "retention_grant_id": next(
            item["grant_id"] for item in ordered_bindings
            if item["purpose"] == "retention"
        ),
    }
