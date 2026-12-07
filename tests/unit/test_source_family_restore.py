"""Restored source-family lineage is checked before database release."""

from hashlib import sha256

from packages.plane3_flywheel.source_family_registry import (
    _canonical,
    _membership_digest,
    normalize_members,
)
from packages.plane3_flywheel.source_family_restore import validate_restored_source_family


def _registration():
    row = {
        "tenant_id": "tenant-a",
        "source_family_id": "family-a",
        "authority_ref": "owner-approval",
        "authority_sha256": "e" * 64,
        "initial_members_json": [],
        "registered_by": "owner",
        "registered_at": "2026-12-07T00:00:00+00:00",
    }
    payload = {key: row[key] for key in (
        "tenant_id", "source_family_id", "authority_ref", "authority_sha256"
    )}
    payload["members"] = []
    row["registration_sha256"] = sha256(_canonical(payload).encode()).hexdigest()
    return row


def _member(product, index):
    return {
        "product": product,
        "record_id": f"{product}-{index}",
        "record_digest": f"{index:x}" * 64,
        "record_version": "v1",
        "source_ref": None,
        "source_sha256": None,
    }


def test_restored_family_extension_and_withdrawal_digests_are_bound():
    registration = _registration()
    members = normalize_members([
        _member("forgeproof", 1),
        _member("vaultops", 2),
        _member("citedesk", 3),
        _member("scottystudio", 4),
    ])
    added_digest = sha256(_canonical({"members": members}).encode()).hexdigest()
    extension = {
        "tenant_id": registration["tenant_id"],
        "source_family_id": registration["source_family_id"],
        "sequence": 1,
        "previous_membership_sha256": _membership_digest([]),
        "added_members_sha256": added_digest,
        "added_members_json": members,
        "added_by": "owner",
        "added_at": "2026-12-07T00:01:00+00:00",
    }
    extension["extension_sha256"] = sha256(_canonical(extension).encode()).hexdigest()
    membership_digest = _membership_digest(members)
    withdrawal = {
        "tenant_id": registration["tenant_id"],
        "source_family_id": registration["source_family_id"],
        "withdrawn_by": "owner",
        "withdrawn_at": "2026-12-07T00:02:00+00:00",
        "reason": "owner request",
        "registration_sha256": registration["registration_sha256"],
        "membership_sha256": membership_digest,
    }
    withdrawal["withdrawal_sha256"] = sha256(_canonical(withdrawal).encode()).hexdigest()

    assert validate_restored_source_family(
        registration, members, [extension], [], withdrawal
    ) == (True, True)
    damaged_extension = {**extension, "previous_membership_sha256": "a" * 64}
    assert validate_restored_source_family(
        registration, members, [damaged_extension], [], withdrawal
    ) == (False, False)
    damaged_withdrawal = {**withdrawal, "membership_sha256": "b" * 64}
    assert validate_restored_source_family(
        registration, members, [extension], [], damaged_withdrawal
    ) == (False, False)
