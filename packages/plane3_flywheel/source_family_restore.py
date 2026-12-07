"""Pure integrity checks for restored staged source-family lineage."""

from hashlib import sha256

from packages.plane3_flywheel.source_family_registry import (
    _canonical,
    _member_projection,
    _membership_digest,
    normalize_members,
    source_family_source_authorization_valid,
)


def validate_restored_source_family(registration, members, extensions, authorizations, withdrawal):
    """Return lineage and authorization validity without mutating restored rows."""
    try:
        initial_payload = registration["initial_members_json"]
        initial = normalize_members(initial_payload) if initial_payload else []
        registration_payload = {
            "tenant_id": registration["tenant_id"],
            "source_family_id": registration["source_family_id"],
            "authority_ref": registration["authority_ref"],
            "authority_sha256": registration["authority_sha256"],
            "members": initial,
        }
        if sha256(_canonical(registration_payload).encode("utf-8")).hexdigest() != registration["registration_sha256"]:
            raise ValueError("source-family registration digest mismatch")

        chain = list(initial)
        chain_digest = _membership_digest(chain)
        for sequence, extension in enumerate(extensions, start=1):
            additions = extension["added_members_json"]
            if (
                extension["sequence"] != sequence
                or extension["tenant_id"] != registration["tenant_id"]
                or extension["source_family_id"] != registration["source_family_id"]
                or extension["previous_membership_sha256"] != chain_digest
                or not isinstance(additions, list)
                or not additions
                or sha256(_canonical({"members": additions}).encode("utf-8")).hexdigest()
                != extension["added_members_sha256"]
            ):
                raise ValueError("source-family extension chain mismatch")
            extension_payload = {
                key: extension[key]
                for key in (
                    "tenant_id", "source_family_id", "sequence",
                    "previous_membership_sha256", "added_members_sha256",
                    "added_members_json", "added_by", "added_at",
                )
            }
            if sha256(_canonical(extension_payload).encode("utf-8")).hexdigest() != extension["extension_sha256"]:
                raise ValueError("source-family extension digest mismatch")
            chain = normalize_members(chain + additions)
            chain_digest = _membership_digest(chain)

        actual = normalize_members([_member_projection(member) for member in members]) if members else []
        if actual != chain:
            raise ValueError("source-family member rows do not match the lineage chain")
        if withdrawal is not None:
            withdrawal_payload = {
                key: withdrawal[key]
                for key in (
                    "tenant_id", "source_family_id", "withdrawn_by", "withdrawn_at",
                    "reason", "registration_sha256", "membership_sha256",
                )
            }
            if (
                withdrawal["registration_sha256"] != registration["registration_sha256"]
                or withdrawal["membership_sha256"] != chain_digest
                or sha256(_canonical(withdrawal_payload).encode("utf-8")).hexdigest()
                != withdrawal["withdrawal_sha256"]
            ):
                raise ValueError("source-family withdrawal digest mismatch")
    except (KeyError, TypeError, ValueError, RecursionError):
        return False, bool(authorizations)

    return True, (
        not authorizations
        or source_family_source_authorization_valid(registration, authorizations)
    )
