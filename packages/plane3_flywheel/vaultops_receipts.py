"""Tenant-scoped, immutable references to sealed VaultOps adjudications."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    ForeignKeyConstraint,
    JSON,
    PrimaryKeyConstraint,
    String,
    Table,
    delete,
    insert,
    select,
)
from sqlalchemy.exc import IntegrityError

from packages.core.database import (
    Conflict,
    metadata,
    records,
    set_tenant_context,
    source_family_registrations,
    source_family_withdrawals,
)
from packages.plane3_flywheel.source_family_registry import async_source_family_source_authorized


vaultops_adjudication_receipts = Table(
    "vaultops_adjudication_receipts",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("study_id", String(32), nullable=False),
    Column("case_id", String(64), nullable=False),
    Column("study_key", String, nullable=False),
    Column("receipt_sha256", String(64), nullable=False),
    Column("receipt_json", JSON, nullable=False),
    Column("created_at", String, nullable=False),
    ForeignKeyConstraint(
        ["tenant_id", "study_key"],
        [records.c.tenant, records.c.id],
        ondelete="CASCADE",
    ),
    PrimaryKeyConstraint("tenant_id", "study_id", "case_id"),
)

vaultops_adjudication_tombstones = Table(
    "vaultops_adjudication_tombstones",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("study_id", String(32), nullable=False),
    Column("case_id", String(64), nullable=False),
    Column("receipt_sha256", String(64), nullable=False),
    Column("source_family_id", String(256), nullable=False),
    Column("receipt_version", String(128), nullable=False),
    Column("purge_reason", String(32), nullable=False),
    Column("purged_at", String, nullable=False),
    PrimaryKeyConstraint("tenant_id", "study_id", "case_id"),
)

# Finance truth is separate from the routing judgment receipts above.
vaultops_finance_outcome_receipts = Table(
    "vaultops_finance_outcome_receipts",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("study_id", String(32), nullable=False),
    Column("case_id", String(64), nullable=False),
    Column("study_key", String, nullable=False),
    Column("receipt_sha256", String(64), nullable=False),
    Column("receipt_json", JSON, nullable=False),
    Column("created_at", String, nullable=False),
    ForeignKeyConstraint(
        ["tenant_id", "study_key"],
        [records.c.tenant, records.c.id],
        ondelete="CASCADE",
    ),
    PrimaryKeyConstraint("tenant_id", "study_id", "case_id"),
)

vaultops_finance_outcome_tombstones = Table(
    "vaultops_finance_outcome_tombstones",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("study_id", String(32), nullable=False),
    Column("case_id", String(64), nullable=False),
    Column("receipt_sha256", String(64), nullable=False),
    Column("source_family_id", String(256), nullable=False),
    Column("receipt_version", String(128), nullable=False),
    Column("purge_reason", String(32), nullable=False),
    Column("purged_at", String, nullable=False),
    PrimaryKeyConstraint("tenant_id", "study_id", "case_id"),
)


def canonical_json(value: dict) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def receipt_digest(value: dict) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def _canonical_receipt_digest(payload: dict) -> str:
    try:
        return receipt_digest(payload)
    except (TypeError, ValueError, UnicodeError, RecursionError) as exc:
        raise ValueError("receipt payload is not canonical JSON") from exc


def _receipt_digest_matches(payload, expected) -> bool:
    """Compare a stored digest without leaking malformed JSON encoding errors."""
    if not isinstance(payload, dict) or not isinstance(expected, str):
        return False
    try:
        return receipt_digest(payload) == expected
    except (TypeError, ValueError, UnicodeError, RecursionError):
        return False


def _valid_source_family_id(value) -> bool:
    if (
        not isinstance(value, str)
        or not value
        or value != value.strip()
        or len(value) > 256
        or "\x00" in value
    ):
        return False
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def _tombstone_lineage(payload) -> tuple[str, str, bool]:
    """Return bounded receipt lineage fields and flag malformed payload metadata."""
    if not isinstance(payload, dict):
        return "", "", True
    source_family_id = payload.get("source_family_id")
    receipt_version = payload.get("receipt_version")
    valid_family = _valid_source_family_id(source_family_id)
    valid_version = receipt_version in (
        "vaultops-adjudication.v1",
        "vaultops-finance-outcome.v1",
    )
    return (
        source_family_id if valid_family else "",
        receipt_version if valid_version else "",
        not (valid_family and valid_version),
    )


def _tombstone_digest(payload, stored_digest) -> str:
    """Keep a digest only if it verifies; otherwise hash the stored payload."""
    stored_digest_is_well_formed = (
        isinstance(stored_digest, str)
        and len(stored_digest) == 64
        and all(char in "0123456789abcdef" for char in stored_digest)
    )
    if stored_digest_is_well_formed and _receipt_digest_matches(payload, stored_digest):
        return stored_digest
    try:
        encoded = canonical_json(payload)
    except (TypeError, ValueError, UnicodeError, RecursionError):
        encoded = repr(payload)
    return hashlib.sha256(encoded.encode("utf-8", errors="replace")).hexdigest()


def _retention_deadline_active(value) -> bool:
    try:
        deadline = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return False
    return (
        deadline.tzinfo is not None
        and deadline.utcoffset() is not None
        and deadline.astimezone(timezone.utc) > datetime.now(timezone.utc)
    )


def _aware_timestamp(value) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


async def _purge_finance_outcome_receipts(connection, tenant_id, study_id, reason):
    rows = (
        await connection.execute(
            select(
                vaultops_finance_outcome_receipts.c.case_id,
                vaultops_finance_outcome_receipts.c.receipt_sha256,
                vaultops_finance_outcome_receipts.c.receipt_json,
            ).where(
                vaultops_finance_outcome_receipts.c.tenant_id == tenant_id,
                vaultops_finance_outcome_receipts.c.study_id == study_id,
            )
        )
    ).mappings().all()
    for row in rows:
        payload = row["receipt_json"]
        source_family_id, receipt_version, _malformed = _tombstone_lineage(payload)
        tombstone_digest = _tombstone_digest(payload, row["receipt_sha256"])
        await connection.execute(
            insert(vaultops_finance_outcome_tombstones).values(
                tenant_id=tenant_id,
                study_id=study_id,
                case_id=row["case_id"],
                receipt_sha256=tombstone_digest,
                source_family_id=source_family_id,
                receipt_version=receipt_version,
                purge_reason=reason,
                purged_at=datetime.now(timezone.utc).isoformat(),
            )
        )
    result = await connection.execute(
        delete(vaultops_finance_outcome_receipts).where(
            vaultops_finance_outcome_receipts.c.tenant_id == tenant_id,
            vaultops_finance_outcome_receipts.c.study_id == study_id,
        )
    )
    return result.rowcount


def _receipt_grant_bindings(payload):
    """Return normalized grant bindings, or None for malformed receipt lineage."""
    if not isinstance(payload, dict):
        return None
    bindings = payload.get("grant_bindings")
    if not isinstance(bindings, list) or not bindings:
        return None
    normalized = []
    for binding in bindings:
        if (
            not isinstance(binding, dict)
            or set(binding) != {"purpose", "source_ref", "source_sha256", "grant_ids"}
            or binding.get("purpose") not in ("evaluation", "retention")
            or not isinstance(binding.get("source_ref"), str)
            or not binding["source_ref"]
            or not isinstance(binding.get("source_sha256"), str)
            or len(binding["source_sha256"]) != 64
            or any(char not in "0123456789abcdef" for char in binding["source_sha256"])
            or not isinstance(binding.get("grant_ids"), list)
            or not binding["grant_ids"]
            or any(
                not isinstance(value, str)
                or len(value) != 32
                or any(char not in "0123456789abcdef" for char in value)
                for value in binding["grant_ids"]
            )
            or binding["grant_ids"] != sorted(set(binding["grant_ids"]))
        ):
            return None
        normalized.extend(
            (grant_id, binding["purpose"], binding["source_ref"], binding["source_sha256"])
            for grant_id in binding["grant_ids"]
        )
    if len({item[0] for item in normalized}) != len(normalized):
        return None
    # Every source snapshot in a finance outcome receipt must have both exact
    # purposes. A syntactically valid evaluation-only (or retention-only)
    # receipt is incomplete authorization and must not survive reads, training,
    # or restore reconciliation.
    purpose_sources = [
        (purpose, source_ref, source_sha256)
        for _grant_id, purpose, source_ref, source_sha256 in normalized
    ]
    if len(purpose_sources) != len(set(purpose_sources)):
        return None
    purpose_source_set = set(purpose_sources)
    source_pairs = {
        (source_ref, source_sha256)
        for _purpose, source_ref, source_sha256 in purpose_sources
    }
    if not source_pairs or any(
        (purpose, source_ref, source_sha256) not in purpose_source_set
        for source_ref, source_sha256 in source_pairs
        for purpose in ("evaluation", "retention")
    ):
        return None
    return normalized


def _receipt_grant_sources_match(payload, source_bindings):
    """Require receipt grant purposes to cover exactly the study snapshots."""
    normalized = _receipt_grant_bindings(payload)
    if normalized is None or not isinstance(source_bindings, list):
        return False
    expected = set()
    for binding in source_bindings:
        if (
            not isinstance(binding, dict)
            or set(binding) != {"source_ref", "source_sha256"}
            or not isinstance(binding.get("source_ref"), str)
            or not binding["source_ref"]
            or not isinstance(binding.get("source_sha256"), str)
            or len(binding["source_sha256"]) != 64
            or any(char not in "0123456789abcdef" for char in binding["source_sha256"])
        ):
            return False
        expected.add((binding["source_ref"], binding["source_sha256"]))
    if len(expected) != 2 or len(source_bindings) != 2:
        return False
    observed = {
        (source_ref, source_sha256)
        for _grant_id, _purpose, source_ref, source_sha256 in normalized
    }
    return observed == expected


async def _receipt_grants_active(connection, tenant_id, payload):
    bindings = _receipt_grant_bindings(payload)
    if bindings is None:
        return None
    from packages.plane3_flywheel.purpose_consent import (
        purpose_consent_grants,
        purpose_consent_withdrawals,
        purpose_grant_intent_matches,
    )

    grant_ids = sorted({binding[0] for binding in bindings})
    grants = (
        await connection.execute(
            select(
                purpose_consent_grants.c.tenant_id,
                purpose_consent_grants.c.grant_id,
                purpose_consent_grants.c.purpose,
                purpose_consent_grants.c.source_ref,
                purpose_consent_grants.c.source_sha256,
                purpose_consent_grants.c.expires_at,
                purpose_consent_grants.c.agreement_ref,
                purpose_consent_grants.c.granted_by,
                purpose_consent_grants.c.intent_sha256,
            ).where(
                purpose_consent_grants.c.tenant_id == tenant_id,
                purpose_consent_grants.c.grant_id.in_(grant_ids),
            )
        )
    ).mappings().all()
    by_id = {grant["grant_id"]: grant for grant in grants}
    withdrawn = set(
        (
            await connection.execute(
                select(purpose_consent_withdrawals.c.grant_id).where(
                    purpose_consent_withdrawals.c.tenant_id == tenant_id,
                    purpose_consent_withdrawals.c.grant_id.in_(grant_ids),
                )
            )
        ).scalars().all()
    )
    now = datetime.now(timezone.utc)
    try:
        retention_deadline = datetime.fromisoformat(payload["retention_until"])
    except (KeyError, TypeError, ValueError):
        return None
    if retention_deadline.tzinfo is None or retention_deadline.utcoffset() is None:
        return None
    retention_deadline = retention_deadline.astimezone(timezone.utc)
    for grant_id, purpose, source_ref, source_sha256 in bindings:
        grant = by_id.get(grant_id)
        if (
            grant is None
            or not purpose_grant_intent_matches(grant)
        ):
            return None
        if grant_id in withdrawn:
            return False
        if (
            grant["purpose"] != purpose
            or grant["source_ref"] != source_ref
            or grant["source_sha256"] != source_sha256
        ):
            return None
        try:
            expires_at = datetime.fromisoformat(grant["expires_at"])
        except (TypeError, ValueError):
            return None
        if (
            expires_at.tzinfo is None
            or expires_at.utcoffset() is None
        ):
            return None
        if expires_at.astimezone(timezone.utc) <= now:
            return False
        if (
            purpose == "retention"
            and expires_at.astimezone(timezone.utc) < retention_deadline
        ):
            return None
    return True


async def _receipt_study_binding_current(
    connection, tenant_id: str, study_id: str, case_id: str, payload: dict,
    *, require_source_family_registration: bool = True,
) -> bool:
    """Recheck receipt revision, snapshot, case, and active source-family lineage."""
    if not isinstance(payload, dict):
        return False
    if (
        payload.get("tenant_id") != tenant_id
        or payload.get("study_id") != study_id
        or payload.get("case_id") != case_id
        or payload.get("receipt_version") not in (
            "vaultops-adjudication.v1",
            "vaultops-finance-outcome.v1",
        )
    ):
        return False
    source_family_id = payload.get("source_family_id")
    expected_evidence_sha256 = payload.get(
        "case_evidence_sha256", payload.get("evidence_hash")
    )
    for value in (payload.get("snapshot_sha256"), expected_evidence_sha256):
        if (
            not isinstance(value, str)
            or len(value) != 64
            or any(char not in "0123456789abcdef" for char in value)
        ):
            return False
    if (
        not isinstance(source_family_id, str)
        or not source_family_id
        or len(source_family_id) > 256
    ):
        return False
    study_row = (
        await connection.execute(
            select(records.c.revision, records.c.document).where(
                records.c.tenant == tenant_id,
                records.c.id == f"blind-study-{study_id}",
            )
        )
    ).mappings().one_or_none()
    document = study_row["document"] if study_row else None
    protocol = document.get("protocol") if isinstance(document, dict) else None
    cases = document.get("cases") if isinstance(document, dict) else None
    case = (
        cases.get(case_id) if isinstance(cases, dict) else None
    )
    if (
        study_row is None
        or not isinstance(document, dict)
        or not isinstance(protocol, dict)
        or document.get("status") != "sealed"
        or type(payload.get("study_revision")) is not int
        or study_row["revision"] != payload.get("study_revision")
        or document.get("sealed_revision") != payload.get("study_revision")
        or document.get("snapshot_sha256") != payload.get("snapshot_sha256")
        or payload.get("retention_until") != document.get("retention_until")
        or protocol.get("cohort_ref") != source_family_id
        or not isinstance(case, dict)
        or case.get("evidence_hash") != expected_evidence_sha256
    ):
        return False
    if payload.get("receipt_version") == "vaultops-adjudication.v1":
        if not _adjudication_receipt_matches_study(document, case, payload):
            return False
    elif not _finance_receipt_matches_study(document, payload):
        return False
    if not _retention_deadline_active(payload.get("retention_until")):
        return False
    source_bindings = document.get("source_bindings")
    if (
        not isinstance(source_bindings, list)
        or len(source_bindings) != 2
        or any(
            not isinstance(binding, dict)
            or set(binding) != {"source_ref", "source_sha256"}
            or not isinstance(binding.get("source_ref"), str)
            or not binding["source_ref"]
            or not isinstance(binding.get("source_sha256"), str)
            or len(binding["source_sha256"]) != 64
            or any(char not in "0123456789abcdef" for char in binding["source_sha256"])
            for binding in source_bindings
        )
    ):
        return False
    expected_sources = {
        (binding["source_ref"], binding["source_sha256"])
        for binding in source_bindings
    }
    if len(expected_sources) != 2:
        return False
    receipt_bindings = _receipt_grant_bindings(payload)
    if receipt_bindings is None or {
        (source_ref, source_sha256)
        for _grant_id, purpose, source_ref, source_sha256 in receipt_bindings
        if purpose in ("evaluation", "retention")
    } != expected_sources:
        return False
    registration = None
    if require_source_family_registration:
        registration = await connection.scalar(
            select(source_family_registrations.c.registration_sha256).where(
                source_family_registrations.c.tenant_id == tenant_id,
                source_family_registrations.c.source_family_id == source_family_id,
            )
        )
    withdrawal = await connection.scalar(
        select(source_family_withdrawals.c.withdrawal_sha256).where(
            source_family_withdrawals.c.tenant_id == tenant_id,
            source_family_withdrawals.c.source_family_id == source_family_id,
        )
    )
    if (require_source_family_registration and registration is None) or withdrawal is not None:
        return False
    if require_source_family_registration:
        for source_ref, source_sha256 in expected_sources:
            if not await async_source_family_source_authorized(
                connection, tenant_id, source_family_id, source_ref, source_sha256
            ):
                return False
    return True


def _adjudication_receipt_matches_study(document: dict, case: dict, payload: dict) -> bool:
    """Bind a routing receipt to the exact latest judgment and a separate reviewer."""
    history = case.get("history")
    if not isinstance(history, list) or not history or not isinstance(history[-1], dict):
        return False
    judgment = history[-1]
    actor = judgment.get("actor")
    if (
        not isinstance(actor, str)
        or not actor
        or len(actor) > 160
        or actor != actor.strip()
        or payload.get("reviewer") != actor
        or payload.get("judgment") != judgment.get("routing")
        or payload.get("enrolled_by") != document.get("enrolled_by")
        or payload.get("sealed_by") != document.get("sealed_by")
        or payload.get("sealed_at") != document.get("sealed_at")
        or type(judgment.get("revision")) is not int
        or judgment["revision"] < 1
        or judgment.get("routing") not in ("matched", "review", "uncertain")
        or not _aware_timestamp(judgment.get("at"))
        or not isinstance(judgment.get("reason"), str)
    ):
        return False
    for identity in (document.get("enrolled_by"), document.get("sealed_by")):
        if (
            not isinstance(identity, str)
            or not identity
            or len(identity) > 160
            or identity != identity.strip()
            or actor == identity
        ):
            return False
    if not _aware_timestamp(document.get("sealed_at")):
        return False
    try:
        reason_sha256 = receipt_digest({"reason": judgment.get("reason", "")})
    except (TypeError, ValueError, UnicodeError, RecursionError):
        return False
    judgment_payload = {
        "actor": actor,
        "routing": judgment.get("routing"),
        "revision": judgment.get("revision"),
        "at": judgment.get("at"),
        "reason_sha256": reason_sha256,
    }
    if not _receipt_digest_matches(judgment_payload, payload.get("adjudication_sha256")):
        return False
    coverage_history = document.get("source_coverage_history", [])
    if not isinstance(coverage_history, list):
        return False
    coverage_owners = set()
    for entry in coverage_history:
        if not isinstance(entry, dict):
            return False
        owner = entry.get("attested_by")
        if not isinstance(owner, str) or not owner or owner != owner.strip() or len(owner) > 160:
            return False
        coverage_owners.add(owner)
    current_coverage = document.get("source_coverage")
    if current_coverage is not None:
        if not isinstance(current_coverage, dict):
            return False
        owner = current_coverage.get("attested_by")
        if not isinstance(owner, str) or not owner or owner != owner.strip() or len(owner) > 160:
            return False
        coverage_owners.add(owner)
    return actor not in coverage_owners


def _finance_receipt_matches_study(document: dict, payload: dict) -> bool:
    """Recheck finance outcome shape and role separation against the sealed study."""
    if (
        not isinstance(payload.get("outcome"), str)
        or payload["outcome"] not in ("verified", "unresolved", "reversed", "not_verified")
        or not _aware_timestamp(payload.get("adjudicated_at"))
    ):
        return False
    for field in ("authoritative_source_ref_sha256", "authoritative_evidence_sha256"):
        value = payload.get(field)
        if (
            not isinstance(value, str)
            or len(value) != 64
            or any(char not in "0123456789abcdef" for char in value)
        ):
            return False
    adjudicator = payload.get("adjudicator")
    if (
        not isinstance(adjudicator, str)
        or not adjudicator
        or len(adjudicator) > 160
        or adjudicator != adjudicator.strip()
    ):
        return False
    roles = set()
    for field in ("enrolled_by", "sealed_by"):
        actor = document.get(field)
        if (
            not isinstance(actor, str)
            or not actor
            or len(actor) > 160
            or actor != actor.strip()
        ):
            return False
        roles.add(actor)
    coverage_history = document.get("source_coverage_history", [])
    if not isinstance(coverage_history, list):
        return False
    for entry in coverage_history:
        if (
            not isinstance(entry, dict)
            or set(entry) != {"submission_sha256", "attestation_sha256", "attested_by", "attested_at"}
        ):
            return False
        actor = entry.get("attested_by")
        if (
            not isinstance(actor, str)
            or not actor
            or len(actor) > 160
            or actor != actor.strip()
            or any(
                not isinstance(entry.get(field), str)
                or len(entry[field]) != 64
                or any(char not in "0123456789abcdef" for char in entry[field])
                for field in ("submission_sha256", "attestation_sha256")
            )
            or not isinstance(entry.get("attested_at"), str)
        ):
            return False
        roles.add(actor)
    coverage = document.get("source_coverage")
    if coverage is not None:
        if not isinstance(coverage, dict):
            return False
        coverage_digest = coverage.get("attestation_sha256")
        unsigned_coverage = {
            key: value for key, value in coverage.items() if key != "attestation_sha256"
        }
        actor = coverage.get("attested_by")
        if (
            not isinstance(actor, str)
            or not actor
            or len(actor) > 160
            or actor != actor.strip()
            or coverage.get("snapshot_sha256") != document.get("snapshot_sha256")
            or not isinstance(coverage_digest, str)
            or len(coverage_digest) != 64
            or any(char not in "0123456789abcdef" for char in coverage_digest)
            or receipt_digest(unsigned_coverage) != coverage_digest
        ):
            return False
        roles.add(actor)
    cases = document.get("cases")
    if not isinstance(cases, dict):
        return False
    for case in cases.values():
        history = case.get("history") if isinstance(case, dict) else None
        if not isinstance(history, list):
            return False
        for entry in history:
            actor = entry.get("actor") if isinstance(entry, dict) else None
            if (
                not isinstance(actor, str)
                or not actor
                or len(actor) > 160
                or actor != actor.strip()
            ):
                return False
            roles.add(actor)
    return adjudicator not in roles


async def _lock_active_receipt_grants(
    connection, tenant_id, payload, source_bindings,
    *, require_source_family_registration: bool = True,
):
    """Validate and lock the exact study grants before minting a receipt."""
    from packages.plane3_flywheel.purpose_consent import (
        purpose_consent_grants,
        purpose_consent_withdrawals,
        purpose_grant_intent_matches,
    )

    if (
        not isinstance(source_bindings, list)
        or len(source_bindings) != 2
        or any(
            not isinstance(binding, dict)
            or set(binding) != {"source_ref", "source_sha256"}
            or not isinstance(binding.get("source_ref"), str)
            or not binding["source_ref"]
            or not isinstance(binding.get("source_sha256"), str)
            or len(binding["source_sha256"]) != 64
            or any(char not in "0123456789abcdef" for char in binding["source_sha256"])
            for binding in source_bindings
        )
    ):
        raise PermissionError("study source bindings are malformed")
    expected = {
        (purpose, binding["source_ref"], binding["source_sha256"])
        for purpose in ("evaluation", "retention")
        for binding in source_bindings
    }
    if len({(binding["source_ref"], binding["source_sha256"]) for binding in source_bindings}) != 2:
        raise PermissionError("study source bindings must identify two distinct exports")
    source_family_id = payload.get("source_family_id")
    if not isinstance(source_family_id, str) or not source_family_id or len(source_family_id) > 256:
        raise PermissionError("receipt source family is malformed")
    if require_source_family_registration:
        for source_binding in source_bindings:
            if not await async_source_family_source_authorized(
                connection,
                tenant_id,
                source_family_id,
                source_binding["source_ref"],
                source_binding["source_sha256"],
            ):
                raise PermissionError("receipt source is not an authorized exact VaultOps source")
    grant_bindings = payload.get("grant_bindings")
    if not isinstance(grant_bindings, list) or not grant_bindings:
        raise PermissionError("receipt requires exact purpose grant bindings")
    ids_by_binding = {}
    grant_ids = []
    for binding in grant_bindings:
        if (
            not isinstance(binding, dict)
            or set(binding) != {"purpose", "source_ref", "source_sha256", "grant_ids"}
            or binding.get("purpose") not in ("evaluation", "retention")
            or not isinstance(binding.get("source_ref"), str)
            or not isinstance(binding.get("source_sha256"), str)
            or not isinstance(binding.get("grant_ids"), list)
            or not binding["grant_ids"]
            or any(not isinstance(grant_id, str) for grant_id in binding["grant_ids"])
            or binding["grant_ids"] != sorted(set(binding["grant_ids"]))
        ):
            raise PermissionError("receipt grant binding is malformed")
        key = (binding["purpose"], binding["source_ref"], binding["source_sha256"])
        if key in ids_by_binding:
            raise PermissionError("receipt grant binding is duplicated")
        ids_by_binding[key] = set(binding["grant_ids"])
        grant_ids.extend(binding["grant_ids"])
    if set(ids_by_binding) != expected or len(grant_ids) != len(set(grant_ids)):
        raise PermissionError("receipt grants do not cover exact study sources")
    try:
        retention_deadline = datetime.fromisoformat(payload["retention_until"])
    except (KeyError, TypeError, ValueError) as exc:
        raise PermissionError("receipt retention deadline is malformed") from exc
    if retention_deadline.tzinfo is None or retention_deadline.utcoffset() is None:
        raise PermissionError("receipt retention deadline is malformed")
    retention_deadline = retention_deadline.astimezone(timezone.utc)
    now = datetime.now(timezone.utc)
    for grant_id in sorted(grant_ids):
        grant = (
            await connection.execute(
                select(
                    purpose_consent_grants.c.tenant_id,
                    purpose_consent_grants.c.grant_id,
                    purpose_consent_grants.c.purpose,
                    purpose_consent_grants.c.source_ref,
                    purpose_consent_grants.c.source_sha256,
                    purpose_consent_grants.c.expires_at,
                    purpose_consent_grants.c.agreement_ref,
                    purpose_consent_grants.c.granted_by,
                    purpose_consent_grants.c.intent_sha256,
                )
                .where(
                    purpose_consent_grants.c.tenant_id == tenant_id,
                    purpose_consent_grants.c.grant_id == grant_id,
                )
                .with_for_update()
            )
        ).mappings().one_or_none()
        withdrawal = await connection.scalar(
            select(purpose_consent_withdrawals.c.grant_id).where(
                purpose_consent_withdrawals.c.tenant_id == tenant_id,
                purpose_consent_withdrawals.c.grant_id == grant_id,
            )
        )
        if grant is None or withdrawal is not None or not purpose_grant_intent_matches(grant):
            raise PermissionError("receipt purpose grant is unavailable")
        try:
            expires_at = datetime.fromisoformat(grant["expires_at"])
        except (TypeError, ValueError) as exc:
            raise PermissionError("receipt purpose grant expiry is invalid") from exc
        if (
            expires_at.tzinfo is None
            or expires_at.utcoffset() is None
            or expires_at.astimezone(timezone.utc) <= now
        ):
            raise PermissionError("receipt purpose grant is not active")
        if (
            grant["purpose"] == "retention"
            and expires_at.astimezone(timezone.utc) < retention_deadline
        ):
            raise PermissionError("receipt retention grant does not cover its retention deadline")
        key = (grant["purpose"], grant["source_ref"], grant["source_sha256"])
        if grant_id not in ids_by_binding.get(key, set()):
            raise PermissionError("receipt purpose grant does not match its exact source")


class VaultOpsReceiptStore:
    """Stores server-issued receipt digests and opaque adjudication metadata."""

    def __init__(self, engine, *, require_source_family_registration: bool = True):
        self.engine = engine
        self.require_source_family_registration = require_source_family_registration

    async def issue(self, tenant_id: str, study_id: str, case_id: str, payload: dict) -> dict:
        if not isinstance(payload, dict):
            raise PermissionError("receipt payload must be an object")
        study_key = f"blind-study-{study_id}"
        if (
            payload.get("tenant_id") != tenant_id
            or payload.get("study_id") != study_id
            or payload.get("case_id") != case_id
        ):
            raise PermissionError("receipt tenant, study, and case must match the authenticated source")
        if payload.get("receipt_version") != "vaultops-adjudication.v1":
            raise PermissionError("routing receipt version is unsupported")
        if type(payload.get("study_revision")) is not int or payload["study_revision"] < 0:
            raise PermissionError("routing receipt study revision is malformed")
        for digest_field in ("snapshot_sha256", "evidence_hash"):
            digest_value = payload.get(digest_field)
            if (
                not isinstance(digest_value, str)
                or len(digest_value) != 64
                or any(char not in "0123456789abcdef" for char in digest_value)
            ):
                raise PermissionError(f"routing receipt {digest_field} is malformed")
        source_family_id = payload.get("source_family_id")
        if not _valid_source_family_id(source_family_id):
            raise PermissionError("routing receipt source family is malformed")
        receipt_id = f"{study_id}/{case_id}"
        checksum = _canonical_receipt_digest(payload)
        values = {
            "tenant_id": tenant_id,
            "study_id": study_id,
            "case_id": case_id,
            "study_key": study_key,
            "receipt_sha256": checksum,
            "receipt_json": payload,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        try:
            async with self.engine.begin() as connection:
                await set_tenant_context(connection, tenant_id)
                registration = await connection.scalar(
                    select(source_family_registrations.c.registration_sha256)
                    .where(
                        source_family_registrations.c.tenant_id == tenant_id,
                        source_family_registrations.c.source_family_id == source_family_id,
                    ).with_for_update()
                )
                if self.require_source_family_registration and registration is None:
                    raise PermissionError("receipt source family is not registered")
                withdrawn = await connection.execute(
                    select(source_family_withdrawals.c.withdrawal_sha256).where(
                        source_family_withdrawals.c.tenant_id == tenant_id,
                        source_family_withdrawals.c.source_family_id == source_family_id,
                    )
                )
                if withdrawn.first() is not None:
                    raise PermissionError("source family has been withdrawn")
                study_result = await connection.execute(
                    select(records.c.revision, records.c.document)
                    .where(
                        records.c.tenant == tenant_id,
                        records.c.id == study_key,
                    )
                    .with_for_update()
                )
                study_row = study_result.mappings().one_or_none()
                document = study_row["document"] if study_row else None
                protocol = document.get("protocol") if isinstance(document, dict) else None
                cases = document.get("cases") if isinstance(document, dict) else None
                case = cases.get(case_id) if isinstance(cases, dict) else None
                if (
                    study_row is None
                    or not isinstance(document, dict)
                    or not isinstance(protocol, dict)
                    or document.get("status") != "sealed"
                    or study_row["revision"] != payload.get("study_revision")
                    or document.get("sealed_revision") != payload.get("study_revision")
                    or document.get("snapshot_sha256") != payload.get("snapshot_sha256")
                    or payload.get("retention_until") != document.get("retention_until")
                    or protocol.get("cohort_ref") != source_family_id
                    or not isinstance(case, dict)
                    or case.get("evidence_hash") != payload.get("evidence_hash")
                ):
                    raise Conflict("adjudication receipt study binding is no longer current")
                if (
                    payload.get("receipt_version") != "vaultops-adjudication.v1"
                    or not _adjudication_receipt_matches_study(document, case, payload)
                ):
                    raise Conflict("adjudication receipt does not match the latest independent judgment")
                if not _retention_deadline_active(document.get("retention_until")):
                    raise Conflict("adjudication receipt study retention has expired")
                await _lock_active_receipt_grants(
                    connection,
                    tenant_id,
                    payload,
                    document.get("source_bindings"),
                    require_source_family_registration=self.require_source_family_registration,
                )
                existing = await connection.execute(
                    select(
                        vaultops_adjudication_receipts.c.receipt_sha256,
                        vaultops_adjudication_receipts.c.receipt_json,
                    ).where(
                        vaultops_adjudication_receipts.c.tenant_id == tenant_id,
                        vaultops_adjudication_receipts.c.study_id == study_id,
                        vaultops_adjudication_receipts.c.case_id == case_id,
                    )
                )
                row = existing.mappings().one_or_none()
                tombstone = await connection.execute(
                    select(vaultops_adjudication_tombstones.c.study_id).where(
                        vaultops_adjudication_tombstones.c.tenant_id == tenant_id,
                        vaultops_adjudication_tombstones.c.study_id == study_id,
                        vaultops_adjudication_tombstones.c.case_id == case_id,
                    )
                )
                if tombstone.first() is not None:
                    raise Conflict("a purged VaultOps receipt cannot be reissued")
                if row is not None:
                    if row["receipt_sha256"] != checksum or row["receipt_json"] != payload:
                        raise Conflict("sealed adjudication receipt is immutable")
                else:
                    await connection.execute(insert(vaultops_adjudication_receipts).values(**values))
        except IntegrityError as exc:
            existing = await self.get(tenant_id, study_id, case_id)
            if existing is None or existing["receipt_sha256"] != checksum:
                raise Conflict("adjudication receipt already exists") from exc
        return {
            "record_id": receipt_id,
            "digest": checksum,
            "version": payload["receipt_version"],
            "source_family_id": payload["source_family_id"],
        }

    async def get(self, tenant_id: str, study_id: str, case_id: str) -> dict | None:
        async with self.engine.connect() as connection:
            await set_tenant_context(connection, tenant_id)
            result = await connection.execute(
                select(
                    vaultops_adjudication_receipts.c.receipt_sha256,
                    vaultops_adjudication_receipts.c.receipt_json,
                    vaultops_adjudication_receipts.c.created_at,
                ).where(
                    vaultops_adjudication_receipts.c.tenant_id == tenant_id,
                    vaultops_adjudication_receipts.c.study_id == study_id,
                    vaultops_adjudication_receipts.c.case_id == case_id,
                )
            )
            row = result.mappings().one_or_none()
            if row is None:
                return None
            payload = row["receipt_json"]
            if (
                not _receipt_digest_matches(payload, row["receipt_sha256"])
            ):
                raise Conflict("stored VaultOps receipt failed digest verification")
            if not await _receipt_study_binding_current(
                connection, tenant_id, study_id, case_id, payload,
                require_source_family_registration=self.require_source_family_registration,
            ):
                raise Conflict("stored VaultOps receipt no longer matches its sealed study")
            if await _receipt_grants_active(connection, tenant_id, payload) is not True:
                raise Conflict("stored VaultOps receipt purpose grants are no longer active")
            return {
                "receipt_sha256": row["receipt_sha256"],
                "receipt": payload,
                "created_at": row["created_at"],
            }

    async def list_for_study(self, tenant_id: str, study_id: str) -> dict[str, dict]:
        async with self.engine.connect() as connection:
            await set_tenant_context(connection, tenant_id)
            rows = await connection.execute(
                select(
                    vaultops_adjudication_receipts.c.case_id,
                    vaultops_adjudication_receipts.c.receipt_sha256,
                    vaultops_adjudication_receipts.c.receipt_json,
                ).where(
                    vaultops_adjudication_receipts.c.tenant_id == tenant_id,
                    vaultops_adjudication_receipts.c.study_id == study_id,
                ).order_by(vaultops_adjudication_receipts.c.case_id)
            )
            result = {}
            for row in rows.mappings():
                payload = row["receipt_json"]
                if (
                    not _receipt_digest_matches(payload, row["receipt_sha256"])
                ):
                    raise Conflict("stored VaultOps receipt failed digest verification")
                if not await _receipt_study_binding_current(
                    connection, tenant_id, study_id, row["case_id"], payload,
                    require_source_family_registration=self.require_source_family_registration,
                ):
                    raise Conflict("stored VaultOps receipt no longer matches its sealed study")
                grants_active = await _receipt_grants_active(connection, tenant_id, payload)
                if grants_active is None:
                    raise Conflict("stored VaultOps receipt purpose grant lineage is malformed")
                if not grants_active:
                    continue
                result[row["case_id"]] = {
                    "record_id": f"{study_id}/{row['case_id']}",
                    "digest": row["receipt_sha256"],
                    "version": payload.get("receipt_version"),
                    "source_family_id": payload.get("source_family_id"),
                }
            return result

    async def issue_finance_outcome(
        self, tenant_id: str, study_id: str, case_id: str, payload: dict
    ) -> dict:
        """Persist one immutable, digest-bound independent finance outcome."""
        if not isinstance(payload, dict):
            raise PermissionError("finance outcome payload must be an object")
        if (
            payload.get("tenant_id") != tenant_id
            or payload.get("study_id") != study_id
            or payload.get("case_id") != case_id
            or payload.get("receipt_version") != "vaultops-finance-outcome.v1"
        ):
            raise PermissionError("finance outcome identity must match its study and case")
        outcome = payload.get("outcome")
        if not isinstance(outcome, str) or outcome not in (
            "verified", "unresolved", "reversed", "not_verified"
        ):
            raise ValueError("finance outcome is unsupported")
        adjudicator = payload.get("adjudicator")
        if (
            not isinstance(adjudicator, str)
            or not adjudicator
            or len(adjudicator) > 160
            or adjudicator != adjudicator.strip()
        ):
            raise PermissionError("finance adjudicator identity is malformed")
        source_family_id = payload.get("source_family_id")
        if not _valid_source_family_id(source_family_id):
            raise PermissionError("finance outcome source family is malformed")
        if type(payload.get("study_revision")) is not int or payload["study_revision"] < 0:
            raise PermissionError("finance outcome study revision is malformed")
        if not _aware_timestamp(payload.get("adjudicated_at")):
            raise PermissionError("finance adjudication timestamp is malformed")
        for digest_field in (
            "snapshot_sha256",
            "case_evidence_sha256",
            "authoritative_source_ref_sha256",
            "authoritative_evidence_sha256",
        ):
            digest_value = payload.get(digest_field)
            if (
                not isinstance(digest_value, str)
                or len(digest_value) != 64
                or any(char not in "0123456789abcdef" for char in digest_value)
            ):
                raise ValueError(f"{digest_field} must be a lowercase SHA-256 digest")
        if not isinstance(payload.get("grant_bindings"), list) or not payload["grant_bindings"]:
            raise PermissionError("finance outcome requires exact purpose grant bindings")
        checksum = _canonical_receipt_digest(payload)
        values = {
            "tenant_id": tenant_id,
            "study_id": study_id,
            "case_id": case_id,
            "study_key": f"blind-study-{study_id}",
            "receipt_sha256": checksum,
            "receipt_json": payload,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        async with self.engine.begin() as connection:
            await set_tenant_context(connection, tenant_id)
            registration = await connection.scalar(
                select(source_family_registrations.c.registration_sha256)
                .where(
                    source_family_registrations.c.tenant_id == tenant_id,
                    source_family_registrations.c.source_family_id == source_family_id,
                )
                .with_for_update()
            )
            if self.require_source_family_registration and registration is None:
                raise PermissionError("finance outcome source family is not registered")
            withdrawn = await connection.execute(
                select(source_family_withdrawals.c.withdrawal_sha256).where(
                    source_family_withdrawals.c.tenant_id == tenant_id,
                    source_family_withdrawals.c.source_family_id == source_family_id,
                )
            )
            if withdrawn.first() is not None:
                raise PermissionError("study source family has been withdrawn")
            study = await connection.execute(
                select(records.c.revision, records.c.document)
                .where(
                    records.c.tenant == tenant_id,
                    records.c.id == values["study_key"],
                )
                .with_for_update()
            )
            study_row = study.mappings().one_or_none()
            document = study_row["document"] if study_row else None
            protocol = document.get("protocol") if isinstance(document, dict) else None
            cases = document.get("cases") if isinstance(document, dict) else None
            case = (
                cases.get(case_id) if isinstance(cases, dict) else None
            )
            if (
                study_row is None
                or not isinstance(document, dict)
                or not isinstance(protocol, dict)
                or not isinstance(cases, dict)
                or document.get("status") != "sealed"
                or study_row["revision"] != payload.get("study_revision")
                or document.get("sealed_revision") != payload.get("study_revision")
                or document.get("snapshot_sha256") != payload.get("snapshot_sha256")
                or payload.get("retention_until") != document.get("retention_until")
                or protocol.get("cohort_ref") != source_family_id
                or not isinstance(case, dict)
                or case.get("evidence_hash") != payload.get("case_evidence_sha256")
            ):
                raise Conflict("finance outcome study binding is no longer current")
            if not _retention_deadline_active(document.get("retention_until")):
                raise Conflict("finance outcome study retention has expired")
            coverage = document.get("source_coverage")
            if coverage is not None:
                if not isinstance(coverage, dict):
                    raise Conflict("finance outcome source-coverage record is malformed")
                coverage_sha256 = coverage.get("attestation_sha256")
                unsigned_coverage = {
                    key: value
                    for key, value in coverage.items()
                    if key != "attestation_sha256"
                }
                if coverage.get("snapshot_sha256") != document.get("snapshot_sha256") or (
                    not isinstance(coverage_sha256, str)
                    or len(coverage_sha256) != 64
                    or any(char not in "0123456789abcdef" for char in coverage_sha256)
                    or receipt_digest(unsigned_coverage) != coverage_sha256
                ):
                    raise Conflict("finance outcome source-coverage binding is no longer current")
            role_identities = set()
            for value in (document.get("enrolled_by"), document.get("sealed_by")):
                if (
                    not isinstance(value, str)
                    or not value
                    or len(value) > 160
                    or value != value.strip()
                ):
                    raise Conflict("finance outcome study role identity is malformed")
                role_identities.add(value)
            coverage_history = document.get("source_coverage_history", [])
            if not isinstance(coverage_history, list):
                raise Conflict("finance outcome source-coverage history is malformed")
            for entry in coverage_history:
                owner = entry.get("attested_by") if isinstance(entry, dict) else None
                if (
                    not isinstance(entry, dict)
                    or set(entry) != {
                        "submission_sha256", "attestation_sha256", "attested_by", "attested_at"
                    }
                    or not isinstance(owner, str)
                    or not owner
                    or len(owner) > 160
                    or owner != owner.strip()
                    or any(
                        not isinstance(entry[key], str)
                        or len(entry[key]) != 64
                        or any(char not in "0123456789abcdef" for char in entry[key])
                        for key in ("submission_sha256", "attestation_sha256")
                    )
                ):
                    raise Conflict("finance outcome source-coverage history is malformed")
                role_identities.add(owner)
            if isinstance(coverage, dict):
                owner = coverage.get("attested_by")
                if (
                    not isinstance(owner, str)
                    or not owner
                    or len(owner) > 160
                    or owner != owner.strip()
                ):
                    raise Conflict("finance outcome source-coverage record is malformed")
                role_identities.add(owner)
            for study_case in cases.values():
                history = study_case.get("history") if isinstance(study_case, dict) else None
                if not isinstance(history, list):
                    raise Conflict("finance outcome routing history is malformed")
                for entry in history:
                    reviewer = entry.get("actor") if isinstance(entry, dict) else None
                    if (
                        not isinstance(reviewer, str)
                        or not reviewer
                        or len(reviewer) > 160
                        or reviewer != reviewer.strip()
                    ):
                        raise Conflict("finance outcome routing history is malformed")
                    role_identities.add(reviewer)
            if adjudicator in role_identities:
                raise PermissionError("finance adjudicator overlaps another study role")
            await _lock_active_receipt_grants(
                connection,
                tenant_id,
                payload,
                document.get("source_bindings"),
                require_source_family_registration=self.require_source_family_registration,
            )
            existing = (
                await connection.execute(
                    select(
                        vaultops_finance_outcome_receipts.c.receipt_sha256,
                        vaultops_finance_outcome_receipts.c.receipt_json,
                    ).where(
                        vaultops_finance_outcome_receipts.c.tenant_id == tenant_id,
                        vaultops_finance_outcome_receipts.c.study_id == study_id,
                        vaultops_finance_outcome_receipts.c.case_id == case_id,
                    )
                )
            ).mappings().one_or_none()
            tombstone = await connection.execute(
                select(vaultops_finance_outcome_tombstones.c.study_id).where(
                    vaultops_finance_outcome_tombstones.c.tenant_id == tenant_id,
                    vaultops_finance_outcome_tombstones.c.study_id == study_id,
                    vaultops_finance_outcome_tombstones.c.case_id == case_id,
                )
            )
            if tombstone.first() is not None:
                raise Conflict("a purged finance outcome cannot be reissued")
            if existing is not None:
                prior = existing["receipt_json"]
                comparable_prior = {k: v for k, v in prior.items() if k != "adjudicated_at"}
                comparable_new = {k: v for k, v in payload.items() if k != "adjudicated_at"}
                if comparable_prior != comparable_new:
                    raise Conflict("finance outcome receipt is immutable")
                checksum = existing["receipt_sha256"]
                payload = prior
            else:
                await connection.execute(
                    insert(vaultops_finance_outcome_receipts).values(**values)
                )
        return {
            "record_id": f"{study_id}/{case_id}",
            "digest": checksum,
            "version": payload["receipt_version"],
            "source_family_id": payload["source_family_id"],
            "outcome": payload["outcome"],
            "adjudicated_at": payload["adjudicated_at"],
            "adjudicator": payload["adjudicator"],
        }

    async def list_finance_outcomes_for_study(
        self, tenant_id: str, study_id: str
    ) -> dict[str, dict]:
        async with self.engine.connect() as connection:
            await set_tenant_context(connection, tenant_id)
            rows = await connection.execute(
                select(
                    vaultops_finance_outcome_receipts.c.case_id,
                    vaultops_finance_outcome_receipts.c.receipt_sha256,
                    vaultops_finance_outcome_receipts.c.receipt_json,
                ).where(
                    vaultops_finance_outcome_receipts.c.tenant_id == tenant_id,
                    vaultops_finance_outcome_receipts.c.study_id == study_id,
                ).order_by(vaultops_finance_outcome_receipts.c.case_id)
            )
            result = {}
            for row in rows.mappings():
                payload = row["receipt_json"]
                if (
                    not _receipt_digest_matches(payload, row["receipt_sha256"])
                ):
                    raise Conflict("stored finance outcome receipt failed digest verification")
                if not await _receipt_study_binding_current(
                    connection, tenant_id, study_id, row["case_id"], payload,
                    require_source_family_registration=self.require_source_family_registration,
                ):
                    raise Conflict("stored finance outcome no longer matches its sealed study")
                grants_active = await _receipt_grants_active(connection, tenant_id, payload)
                if grants_active is None:
                    raise Conflict("stored finance outcome purpose grant lineage is malformed")
                if not grants_active:
                    continue
                result[row["case_id"]] = {
                    "record_id": f"{study_id}/{row['case_id']}",
                    "digest": row["receipt_sha256"],
                    "version": payload.get("receipt_version"),
                    "source_family_id": payload.get("source_family_id"),
                    "outcome": payload.get("outcome"),
                    "adjudicator": payload.get("adjudicator"),
                    "adjudicated_at": payload.get("adjudicated_at"),
                    "study_revision": payload.get("study_revision"),
                    "snapshot_sha256": payload.get("snapshot_sha256"),
                    "case_evidence_sha256": payload.get("case_evidence_sha256"),
                    "authoritative_source_ref_sha256": payload.get(
                        "authoritative_source_ref_sha256"
                    ),
                    "authoritative_evidence_sha256": payload.get(
                        "authoritative_evidence_sha256"
                    ),
                }
            return result

    async def purge_inactive_grant_receipts(
        self, tenant_id: str, *, apply: bool
    ) -> dict[str, int | str]:
        """Tombstone receipts bound to expired, withdrawn, or malformed grants."""
        receipt_families = (
            (
                vaultops_adjudication_receipts,
                vaultops_adjudication_tombstones,
            ),
            (
                vaultops_finance_outcome_receipts,
                vaultops_finance_outcome_tombstones,
            ),
        )
        purged = 0
        review_candidate_keys = set()
        candidate_keys = set()
        async with self.engine.begin() as connection:
            await set_tenant_context(connection, tenant_id)
            for receipts, tombstones in receipt_families:
                rows = (
                    await connection.execute(
                        select(
                            receipts.c.study_id,
                            receipts.c.case_id,
                            receipts.c.receipt_sha256,
                            receipts.c.receipt_json,
                        ).where(receipts.c.tenant_id == tenant_id)
                    )
                ).mappings().all()
                for row in rows:
                    payload = row["receipt_json"]
                    receipt_integrity_ok = _receipt_digest_matches(
                        payload, row["receipt_sha256"]
                    )
                    tombstone_digest = _tombstone_digest(payload, row["receipt_sha256"])
                    grant_state = await _receipt_grants_active(connection, tenant_id, payload)
                    key = (row["study_id"], row["case_id"])
                    if not receipt_integrity_ok:
                        candidate_keys.add(key)
                        review_candidate_keys.add(key)
                    if grant_state is True:
                        # An active grant does not authorize erasing a receipt
                        # outside its retention horizon, but corrupted content
                        # must be visible to owner review.
                        continue
                    candidate_keys.add(key)
                    if grant_state is None:
                        review_candidate_keys.add(key)
                    source_family_id, receipt_version, malformed_lineage = (
                        _tombstone_lineage(payload)
                    )
                    if malformed_lineage:
                        review_candidate_keys.add(key)
                    if apply:
                        await connection.execute(
                            insert(tombstones).values(
                                tenant_id=tenant_id,
                                study_id=row["study_id"],
                                case_id=row["case_id"],
                                receipt_sha256=tombstone_digest,
                                source_family_id=source_family_id,
                                receipt_version=receipt_version,
                                purge_reason="consent_invalid",
                                purged_at=datetime.now(timezone.utc).isoformat(),
                            )
                        )
                        deleted = await connection.execute(
                            delete(receipts).where(
                                receipts.c.tenant_id == tenant_id,
                                receipts.c.study_id == row["study_id"],
                                receipts.c.case_id == row["case_id"],
                                receipts.c.receipt_sha256 == row["receipt_sha256"],
                            )
                        )
                        if deleted.rowcount != 1:
                            raise Conflict("VaultOps receipt changed during grant purge")
                        tombstone = await connection.execute(
                            select(
                                tombstones.c.receipt_sha256,
                                tombstones.c.source_family_id,
                                tombstones.c.receipt_version,
                                tombstones.c.purge_reason,
                            ).where(
                                tombstones.c.tenant_id == tenant_id,
                                tombstones.c.study_id == row["study_id"],
                                tombstones.c.case_id == row["case_id"],
                            )
                        )
                        if tombstone.one_or_none() != (
                                tombstone_digest,
                            source_family_id,
                            receipt_version,
                            "consent_invalid",
                        ):
                            raise Conflict("VaultOps grant tombstone was not preserved")
                        purged += 1
        return {
            "purged": purged,
            "candidates": len(candidate_keys),
            "review_required": len(review_candidate_keys),
            "candidate_ids_sha256": hashlib.sha256(
                json.dumps(sorted(candidate_keys), separators=(",", ":")).encode()
            ).hexdigest(),
            "review_candidate_ids_sha256": hashlib.sha256(
                json.dumps(
                    sorted(review_candidate_keys), separators=(",", ":")
                ).encode()
            ).hexdigest(),
        }

    async def purge_study(
        self, tenant_id: str, study_id: str, *, reason: str = "study_deleted"
    ) -> int:
        """Replace receipt payloads with immutable, minimized lineage tombstones."""
        if reason not in {
            "retention_expired", "consent_invalid", "study_deleted",
            "source_family_withdrawn",
        }:
            raise ValueError("unsupported VaultOps receipt purge reason")
        async with self.engine.begin() as connection:
            await set_tenant_context(connection, tenant_id)
            rows = (
                await connection.execute(
                    select(
                        vaultops_adjudication_receipts.c.case_id,
                        vaultops_adjudication_receipts.c.receipt_sha256,
                        vaultops_adjudication_receipts.c.receipt_json,
                    ).where(
                        vaultops_adjudication_receipts.c.tenant_id == tenant_id,
                        vaultops_adjudication_receipts.c.study_id == study_id,
                    )
                )
            ).mappings().all()
            for row in rows:
                receipt = row["receipt_json"]
                source_family_id, receipt_version, _malformed = _tombstone_lineage(receipt)
                tombstone_digest = _tombstone_digest(receipt, row["receipt_sha256"])
                await connection.execute(
                    insert(vaultops_adjudication_tombstones).values(
                        tenant_id=tenant_id,
                        study_id=study_id,
                        case_id=row["case_id"],
                        receipt_sha256=tombstone_digest,
                        source_family_id=source_family_id,
                        receipt_version=receipt_version,
                        purge_reason=reason,
                        purged_at=datetime.now(timezone.utc).isoformat(),
                    )
                )
            result = await connection.execute(
                delete(vaultops_adjudication_receipts).where(
                    vaultops_adjudication_receipts.c.tenant_id == tenant_id,
                    vaultops_adjudication_receipts.c.study_id == study_id,
                )
            )
            outcomes_deleted = await _purge_finance_outcome_receipts(
                connection, tenant_id, study_id, reason
            )
            return result.rowcount + outcomes_deleted

    async def purge_study_and_delete(
        self, tenant_id: str, study_id: str, revision: int, *, reason: str
    ) -> bool:
        """Atomically tombstone receipts and compare-and-delete their study row."""
        if reason not in {
            "retention_expired", "consent_invalid", "source_family_withdrawn",
        }:
            raise ValueError("unsupported VaultOps study purge reason")
        study_key = f"blind-study-{study_id}"
        async with self.engine.begin() as connection:
            await set_tenant_context(connection, tenant_id)
            study = (
                await connection.execute(
                    select(records.c.revision).where(
                        records.c.tenant == tenant_id,
                        records.c.id == study_key,
                        records.c.revision == revision,
                    ).with_for_update()
                )
            ).one_or_none()
            if study is None:
                return False
            rows = (
                await connection.execute(
                    select(
                        vaultops_adjudication_receipts.c.case_id,
                        vaultops_adjudication_receipts.c.receipt_sha256,
                        vaultops_adjudication_receipts.c.receipt_json,
                    ).where(
                        vaultops_adjudication_receipts.c.tenant_id == tenant_id,
                        vaultops_adjudication_receipts.c.study_id == study_id,
                    )
                )
            ).mappings().all()
            for row in rows:
                receipt = row["receipt_json"]
                source_family_id, receipt_version, _malformed = _tombstone_lineage(receipt)
                tombstone_digest = _tombstone_digest(receipt, row["receipt_sha256"])
                await connection.execute(
                    insert(vaultops_adjudication_tombstones).values(
                        tenant_id=tenant_id,
                        study_id=study_id,
                        case_id=row["case_id"],
                        receipt_sha256=tombstone_digest,
                        source_family_id=source_family_id,
                        receipt_version=receipt_version,
                        purge_reason=reason,
                        purged_at=datetime.now(timezone.utc).isoformat(),
                    )
                )
            await _purge_finance_outcome_receipts(
                connection, tenant_id, study_id, reason
            )
            deleted = await connection.execute(
                delete(records).where(
                    records.c.tenant == tenant_id,
                    records.c.id == study_key,
                    records.c.revision == revision,
                ).returning(records.c.id)
            )
            if deleted.scalar_one_or_none() is None:
                return False
            await connection.execute(
                delete(vaultops_adjudication_receipts).where(
                    vaultops_adjudication_receipts.c.tenant_id == tenant_id,
                    vaultops_adjudication_receipts.c.study_id == study_id,
                )
            )
            return True

    async def purge_source_family(self, tenant_id: str, source_family_id: str) -> dict[str, int]:
        """Tombstone receipts and delete VaultOps studies linked to a withdrawn family."""
        async with self.engine.connect() as connection:
            await set_tenant_context(connection, tenant_id)
            withdrawal = await connection.execute(
                select(source_family_withdrawals.c.withdrawal_sha256).where(
                    source_family_withdrawals.c.tenant_id == tenant_id,
                    source_family_withdrawals.c.source_family_id == source_family_id,
                )
            )
            if withdrawal.first() is None:
                raise ValueError("VaultOps family purge requires a withdrawn source family")
            study_rows = await connection.execute(
                select(records.c.id, records.c.revision, records.c.document).where(
                    records.c.tenant == tenant_id,
                    records.c.id.like("blind-study-%"),
                )
            )
            study_revisions = {}
            for row in study_rows.mappings():
                document = row["document"]
                protocol = document.get("protocol") if isinstance(document, dict) else None
                if (
                    isinstance(protocol, dict)
                    and protocol.get("cohort_ref") == source_family_id
                ):
                    study_revisions[row["id"].removeprefix("blind-study-")] = row["revision"]
            receipt_rows = await connection.execute(
                select(
                    vaultops_adjudication_receipts.c.study_id,
                    vaultops_adjudication_receipts.c.receipt_json,
                ).where(vaultops_adjudication_receipts.c.tenant_id == tenant_id)
            )
            receipt_counts = {}
            receipt_family_studies = set()
            for row in receipt_rows.mappings():
                receipt_counts[row["study_id"]] = receipt_counts.get(row["study_id"], 0) + 1
                receipt = row["receipt_json"]
                if isinstance(receipt, dict) and receipt.get("source_family_id") == source_family_id:
                    receipt_family_studies.add(row["study_id"])

            outcome_rows = await connection.execute(
                select(
                    vaultops_finance_outcome_receipts.c.study_id,
                    vaultops_finance_outcome_receipts.c.receipt_json,
                ).where(vaultops_finance_outcome_receipts.c.tenant_id == tenant_id)
            )
            outcome_counts = {}
            outcome_family_studies = set()
            for row in outcome_rows.mappings():
                outcome_counts[row["study_id"]] = outcome_counts.get(row["study_id"], 0) + 1
                payload = row["receipt_json"]
                if isinstance(payload, dict) and payload.get("source_family_id") == source_family_id:
                    outcome_family_studies.add(row["study_id"])

        study_ids = (
            set(study_revisions) | receipt_family_studies | outcome_family_studies
        )
        deleted_studies = 0
        purged_receipts = 0
        for study_id in sorted(study_ids):
            revision = study_revisions.get(study_id)
            if revision is None:
                purged_receipts += await self.purge_study(
                    tenant_id, study_id, reason="source_family_withdrawn"
                )
                continue
            if await self.purge_study_and_delete(
                tenant_id, study_id, revision, reason="source_family_withdrawn"
            ):
                deleted_studies += 1
                purged_receipts += receipt_counts.get(study_id, 0)
                purged_receipts += outcome_counts.get(study_id, 0)
        return {
            "studies_purged": deleted_studies,
            "receipts_purged": purged_receipts,
        }

