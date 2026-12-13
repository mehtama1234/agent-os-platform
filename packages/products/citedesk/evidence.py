"""Encrypted tenant-scoped CiteDesk source evidence and retention controls."""
from __future__ import annotations

import base64
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import secrets
from typing import Any, Mapping, Sequence

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sqlalchemy import insert, select, text, update

from packages.core.database import (
    PilotDatabase,
    citedesk_evidence,
    source_family_registrations,
    source_family_withdrawals,
)
from packages.plane3_flywheel.source_family_registry import source_family_source_authorized
from packages.products.citedesk.corpus import VersionedCorpus, compute_sha256, parse_iso_timestamp
from packages.products.citedesk.provenance import verify_claim_grounding
from packages.plane3_flywheel.purpose_consent import purpose_consent_grants as _purpose_consent_grants


CITEDESK_EVIDENCE_VERSION = "citedesk-evidence.v2"
MAX_CITEDESK_EVIDENCE_CLAIMS = 1000
MAX_CITEDESK_EVIDENCE_CLAIM_TEXT_BYTES = 16_000
MAX_CITEDESK_EVIDENCE_CITATIONS_PER_CLAIM = 50
MAX_CITEDESK_EVIDENCE_CLAIMS_BYTES = 2_000_000


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _identity_set_digest(values: Sequence[str]) -> str:
    return hashlib.sha256(_canonical(sorted(values))).hexdigest()


def normalize_source_documents(documents: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    if not documents:
        raise ValueError("at least one source document is required")
    if len(documents) > 100:
        raise ValueError("a source snapshot may contain at most 100 documents")
    normalized = []
    seen_ids = set()
    total_text_bytes = 0
    for item in documents:
        doc_id = item.get("doc_id")
        content = item.get("text")
        if not isinstance(doc_id, str) or not doc_id.strip() or len(doc_id) > 256:
            raise ValueError("source document IDs must be non-empty strings of at most 256 chars")
        if doc_id in seen_ids:
            raise ValueError("source document IDs must be unique within a snapshot")
        seen_ids.add(doc_id)
        if not isinstance(content, str) or not content:
            raise ValueError("source document text must be non-empty")
        content_bytes = len(content.encode("utf-8"))
        if content_bytes > 1_000_000:
            raise ValueError("each source document must be at most 1 MB")
        total_text_bytes += content_bytes
        if total_text_bytes > 10_000_000:
            raise ValueError("a source snapshot must be at most 10 MB")
        digest = compute_sha256(content)
        declared = item.get("sha256")
        if declared is not None and declared != digest:
            raise ValueError(f"source document digest mismatch: {doc_id}")
        doc = {"doc_id": doc_id, "text": content, "sha256": digest}
        for key in ("effective_from", "effective_until", "topic", "title", "metadata"):
            if key in item and item[key] is not None:
                doc[key] = item[key]
        for key in ("effective_from", "effective_until"):
            if doc.get(key) is not None:
                parse_iso_timestamp(doc[key])
        normalized.append(doc)
    normalized.sort(key=lambda item: item["doc_id"])
    if len(_canonical(normalized)) > 10_500_000:
        raise ValueError("a canonical source snapshot must be at most 10.5 MB")
    return normalized


def source_snapshot_digest(documents: Sequence[Mapping[str, Any]]) -> str:
    return hashlib.sha256(_canonical(normalize_source_documents(documents))).hexdigest()


def normalize_evidence_claims(
    claims: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    """Validate and normalize the claims accepted by prepare and persist paths."""
    if not isinstance(claims, Sequence) or isinstance(claims, (str, bytes)):
        raise ValueError("CiteDesk claims must be a sequence of objects")
    if len(claims) > MAX_CITEDESK_EVIDENCE_CLAIMS:
        raise ValueError(
            f"a CiteDesk receipt may contain at most {MAX_CITEDESK_EVIDENCE_CLAIMS} claims"
        )
    normalized: list[dict[str, Any]] = []
    for claim in claims:
        if not isinstance(claim, Mapping):
            raise ValueError("CiteDesk claims must be objects")
        claim_text = claim.get("claim", "")
        citations = claim.get("citations") or []
        if (
            not isinstance(claim_text, str)
            or len(claim_text.encode("utf-8"))
            > MAX_CITEDESK_EVIDENCE_CLAIM_TEXT_BYTES
        ):
            raise ValueError(
                "each claim must contain at most 16 KB of text"
            )
        if (
            not isinstance(citations, list)
            or len(citations) > MAX_CITEDESK_EVIDENCE_CITATIONS_PER_CLAIM
        ):
            raise ValueError("each claim may contain at most 50 citations")
        normalized.append(dict(claim))
    if len(_canonical(normalized)) > MAX_CITEDESK_EVIDENCE_CLAIMS_BYTES:
        raise ValueError("claim and citation evidence must be at most 2 MB")
    return normalized


def evidence_authorization_digest(
    *, source_ref: str, source_family_id: str, as_of: str,
    documents: Sequence[Mapping[str, Any]], claims: Sequence[Mapping[str, Any]],
    retention_until: str,
) -> str:
    """Digest every caller input that affects a persisted evidence artifact."""
    normalized_claims = normalize_evidence_claims(claims)
    return hashlib.sha256(_canonical({
        "format": "citedesk-evidence-authorization.v1",
        "operation": "citedesk.evidence.persist",
        "source_ref": source_ref,
        "source_family_id": source_family_id,
        "as_of": parse_iso_timestamp(as_of).isoformat(),
        "documents": normalize_source_documents(documents),
        "claims": normalized_claims,
        "retention_until": parse_iso_timestamp(retention_until).isoformat(),
    })).hexdigest()


def verify_temporal_claim_grounding(claims, documents, as_of: str) -> dict[str, Any]:
    """Verify grounding and ensure every cited revision was effective at the case time."""
    target = parse_iso_timestamp(as_of)
    normalized = normalize_source_documents(documents)
    corpus = VersionedCorpus(normalized)
    result = verify_claim_grounding(claims, corpus)
    kept = []
    added = []
    for claim in result["verified_claims"]:
        invalid = []
        for citation in claim["citations"]:
            doc_id = citation.get("doc_id") or citation.get("source_id")
            doc = corpus.get(str(doc_id)) if doc_id is not None else None
            if doc is None or not doc.is_active_at(target):
                invalid.append(str(doc_id))
        if invalid:
            added.append({
                "index": claim["index"],
                "claim": claim["claim"],
                "reason": "source_revision_not_effective_at_as_of:" + ",".join(invalid),
            })
        else:
            kept.append(claim)
    result["verified_claims"] = kept
    result["ungrounded_claims"].extend(added)
    result["verified"] = not result["ungrounded_claims"] and result["total_claims"] > 0
    result["ungrounded_rate"] = (
        len(result["ungrounded_claims"]) / result["total_claims"]
        if result["total_claims"] else 0.0
    )
    return result


class CiteDeskEvidenceStore:
    """Store encrypted evidence; keyless instances support purge and tombstones."""

    def __init__(self, url: str, key: str | bytes | None, purpose_consents):
        if key == "":
            key = None
        if isinstance(key, str):
            try:
                key = base64.urlsafe_b64decode(key.encode("ascii"))
            except (ValueError, UnicodeError) as exc:
                raise ValueError("CITEDESK_ARTIFACT_KEY must be URL-safe base64 for 32 key bytes") from exc
        if key is not None and (not isinstance(key, bytes) or len(key) != 32):
            raise ValueError("CITEDESK_ARTIFACT_KEY must encode exactly 32 key bytes")
        self._cipher = AESGCM(key) if key is not None else None
        self.database = PilotDatabase(url)
        self.purpose_consents = purpose_consents

    @property
    def encryption_ready(self) -> bool:
        return self._cipher is not None

    @contextmanager
    def _transaction(self, tenant_id: str):
        with self.database.engine.begin() as connection:
            if connection.dialect.name == "postgresql":
                connection.execute(
                    text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
                    {"tenant_id": tenant_id},
                )
            yield connection

    @staticmethod
    def source_digest(documents: Sequence[Mapping[str, Any]]) -> str:
        return source_snapshot_digest(documents)

    @staticmethod
    def _active_grant(ledger, tenant, grant_id, purpose, source_ref, digest):
        grant = ledger.get(tenant, grant_id)
        if (
            grant is None
            or grant["purpose"] != purpose
            or grant["source_ref"] != source_ref
            or grant["source_sha256"] != digest
            or grant["status"] != "active"
        ):
            return None
        return grant

    @staticmethod
    def _grant_inactive_reason(grant, purpose):
        if grant is None:
            return "purpose_grant_missing"
        if grant.get("status") == "withdrawn":
            return "consent_withdrawn"
        if grant.get("status") == "expired":
            return f"{purpose}_grant_expired"
        if grant.get("status") == "invalid":
            return f"{purpose}_grant_invalid"
        return "purpose_grant_mismatch"

    def put(
        self,
        tenant_id: str,
        *,
        source_ref: str,
        source_family_id: str,
        documents: Sequence[Mapping[str, Any]],
        claims: Sequence[Mapping[str, Any]],
        as_of: str,
        evaluation_grant_id: str,
        retention_grant_id: str,
        retention_until: str,
        authorization_sha256: str | None = None,
    ) -> dict[str, Any]:
        if self._cipher is None:
            raise RuntimeError("CiteDesk evidence encryption is not configured")
        if not source_ref or len(source_ref) > 256:
            raise ValueError("source_ref must be non-empty and at most 256 chars")
        if not source_family_id or len(source_family_id) > 256:
            raise ValueError("source_family_id must be non-empty and at most 256 chars")
        normalized_docs = normalize_source_documents(documents)
        normalized_claims = normalize_evidence_claims(claims)
        digest = hashlib.sha256(_canonical(normalized_docs)).hexdigest()
        expected_authorization_digest = evidence_authorization_digest(
            source_ref=source_ref,
            source_family_id=source_family_id,
            as_of=as_of,
            documents=normalized_docs,
            claims=normalized_claims,
            retention_until=retention_until,
        )
        if authorization_sha256 != expected_authorization_digest:
            raise PermissionError("exact CiteDesk evidence operation digest is required")
        # Avoid consuming grant-use receipts for a family that already has a
        # durable withdrawal. The later locked check still closes the race
        # where withdrawal commits after this early rejection check.
        with self._transaction(tenant_id) as connection:
            withdrawn = connection.execute(
                select(source_family_withdrawals.c.withdrawal_sha256).where(
                    source_family_withdrawals.c.tenant_id == tenant_id,
                    source_family_withdrawals.c.source_family_id == source_family_id,
                )
            ).scalar_one_or_none()
        if withdrawn is not None:
            raise PermissionError("source family has been withdrawn")
        eval_grant = self._active_grant(
            self.purpose_consents, tenant_id, evaluation_grant_id,
            "evaluation", source_ref, expected_authorization_digest,
        )
        retention_grant = self._active_grant(
            self.purpose_consents, tenant_id, retention_grant_id,
            "retention", source_ref, expected_authorization_digest,
        )
        if eval_grant is None or retention_grant is None:
            raise PermissionError("active exact-source evaluation and retention grants are required")
        expires = parse_iso_timestamp(retention_until)
        retention_expiry = parse_iso_timestamp(retention_grant["expires_at"])
        if expires <= datetime.now(timezone.utc) or expires > retention_expiry:
            raise ValueError("evidence retention must be future-dated and within the grant expiry")

        if not self.purpose_consents.authorize_and_record_use_bundle(
            tenant_id,
            [
                {
                    "grant_id": evaluation_grant_id,
                    "purpose": "evaluation",
                    "source_ref": source_ref,
                    "source_sha256": expected_authorization_digest,
                },
                {
                    "grant_id": retention_grant_id,
                    "purpose": "retention",
                    "source_ref": source_ref,
                    "source_sha256": expected_authorization_digest,
                },
            ],
            source_family_id=source_family_id,
            product="citedesk",
            operation="citedesk.evidence.persist",
            snapshot_sha256=expected_authorization_digest,
            source_family_member_sha256=digest,
        ):
            raise PermissionError("active exact-purpose grants and audit retention are required")

        as_of_utc = parse_iso_timestamp(as_of).isoformat()
        verification = verify_temporal_claim_grounding(
            normalized_claims, normalized_docs, as_of_utc
        )
        evidence_id = secrets.token_hex(16)
        payload = {
            "schema_version": CITEDESK_EVIDENCE_VERSION,
            "tenant_id": tenant_id,
            "evidence_id": evidence_id,
            "source_ref": source_ref,
            "source_family_id": source_family_id,
            "source_sha256": digest,
            "authorization_sha256": expected_authorization_digest,
            "as_of": as_of_utc,
            "evaluation_grant_id": evaluation_grant_id,
            "retention_grant_id": retention_grant_id,
            "documents": normalized_docs,
            "claims": normalized_claims,
            "verification": verification,
        }
        receipt_digest = hashlib.sha256(_canonical(payload)).hexdigest()
        created_at = datetime.now(timezone.utc).isoformat()
        aad = f"{tenant_id}:{evidence_id}:{CITEDESK_EVIDENCE_VERSION}".encode()
        nonce = secrets.token_bytes(12)
        encrypted = base64.urlsafe_b64encode(
            nonce + self._cipher.encrypt(nonce, _canonical(payload), aad)
        ).decode("ascii")
        with self._transaction(tenant_id) as connection:
            # Serialize writes against owner withdrawal. If this write wins,
            # the withdrawal handler's subsequent purge sees it; if withdrawal
            # wins, the tombstone prevents any later write under this family ID.
            registration = connection.execute(
                select(source_family_registrations.c.registration_sha256)
                .where(
                    source_family_registrations.c.tenant_id == tenant_id,
                    source_family_registrations.c.source_family_id == source_family_id,
                )
                .with_for_update()
            ).scalar_one_or_none()
            if registration is None:
                raise PermissionError("source family must be registered before evidence storage")
            withdrawn = connection.execute(
                select(source_family_withdrawals.c.withdrawal_sha256).where(
                    source_family_withdrawals.c.tenant_id == tenant_id,
                    source_family_withdrawals.c.source_family_id == source_family_id,
                )
            ).scalar_one_or_none()
            if withdrawn is not None:
                raise PermissionError("source family has been withdrawn")
            if not source_family_source_authorized(
                connection, tenant_id, source_family_id, source_ref, digest
            ):
                raise PermissionError(
                    "source snapshot does not match the authorized exact family source"
                )
            connection.execute(insert(citedesk_evidence).values(
                tenant_id=tenant_id,
                evidence_id=evidence_id,
                schema_version=CITEDESK_EVIDENCE_VERSION,
                source_ref=source_ref,
                source_family_id=source_family_id,
                source_sha256=digest,
                authorization_sha256=expected_authorization_digest,
                receipt_sha256=receipt_digest,
                evaluation_grant_id=evaluation_grant_id,
                retention_grant_id=retention_grant_id,
                payload_ciphertext=encrypted,
                created_at=created_at,
                retention_until=expires.isoformat(),
                purged_at=None,
                purged_reason=None,
            ))
        # Close the withdrawal window between the pre-write authorization and
        # artifact commit. A concurrent withdrawal either observes and purges
        # this row after its commit, or this recheck tombstones it before return.
        for grant_id, purpose in (
            (evaluation_grant_id, "evaluation"),
            (retention_grant_id, "retention"),
        ):
            if self._active_grant(
                self.purpose_consents,
                tenant_id,
                grant_id,
                purpose,
                source_ref,
                expected_authorization_digest,
            ) is None:
                current_grant = self.purpose_consents.get(tenant_id, grant_id)
                reason = self._grant_inactive_reason(current_grant, purpose)
                self.purge(tenant_id, evidence_id, reason)
                raise PermissionError("purpose grant was withdrawn or expired during evidence storage")
        if expires <= datetime.now(timezone.utc):
            self.purge(tenant_id, evidence_id, "retention_expired")
            raise PermissionError("evidence retention expired during evidence storage")
        return {
            "evidence_id": evidence_id,
            "schema_version": CITEDESK_EVIDENCE_VERSION,
            "source_sha256": digest,
            "authorization_sha256": expected_authorization_digest,
            "receipt_sha256": receipt_digest,
            "source_family_id": source_family_id,
            "verified": verification["verified"],
            "verified_claim_count": len(verification["verified_claims"]),
            "ungrounded_claim_count": len(verification["ungrounded_claims"]),
            "retention_until": expires.isoformat(),
        }

    def load(self, tenant_id: str, evidence_id: str) -> dict[str, Any] | None:
        if self._cipher is None:
            raise RuntimeError("CiteDesk evidence decryption is not configured")
        with self._transaction(tenant_id) as connection:
            row = connection.execute(
                select(citedesk_evidence).where(
                    citedesk_evidence.c.tenant_id == tenant_id,
                    citedesk_evidence.c.evidence_id == evidence_id,
                )
            ).mappings().one_or_none()
        if row is None:
            return None
        record = dict(row)
        if record["payload_ciphertext"] is None:
            record["unavailable_reason"] = record["purged_reason"] or "artifact_purged"
            return record
        if not record.get("authorization_sha256"):
            self.purge(tenant_id, evidence_id, "legacy_snapshot_unbound")
            record["payload_ciphertext"] = None
            record["purged_reason"] = "legacy_snapshot_unbound"
            record["unavailable_reason"] = "legacy_snapshot_unbound"
            return record
        grants = (
            (record["evaluation_grant_id"], "evaluation"),
            (record["retention_grant_id"], "retention"),
        )
        for grant_id, purpose in grants:
            grant = self.purpose_consents.get(tenant_id, grant_id)
            if self._active_grant(
                self.purpose_consents, tenant_id, grant_id, purpose,
                record["source_ref"], record["authorization_sha256"],
            ) is None:
                reason = self._grant_inactive_reason(grant, purpose)
                self.purge(tenant_id, evidence_id, reason)
                record["payload_ciphertext"] = None
                record["purged_reason"] = reason
                record["unavailable_reason"] = "purpose_grant_inactive"
                return record
        if parse_iso_timestamp(record["retention_until"]) <= datetime.now(timezone.utc):
            self.purge(tenant_id, evidence_id, "retention_expired")
            record["payload_ciphertext"] = None
            record["purged_reason"] = "retention_expired"
            record["unavailable_reason"] = "retention_expired"
            return record
        aad = f"{tenant_id}:{evidence_id}:{record['schema_version']}".encode()
        try:
            encrypted = base64.urlsafe_b64decode(record["payload_ciphertext"].encode("ascii"))
            payload = json.loads(self._cipher.decrypt(encrypted[:12], encrypted[12:], aad))
        except Exception:
            record["unavailable_reason"] = "artifact_decryption_failed"
            return record
        if (
            not isinstance(payload, dict)
            or payload.get("tenant_id") != tenant_id
            or payload.get("evidence_id") != evidence_id
            or payload.get("schema_version") != record["schema_version"]
            or payload.get("source_ref") != record["source_ref"]
            or payload.get("source_family_id") != record["source_family_id"]
            or payload.get("source_sha256") != record["source_sha256"]
        ):
            record["payload_ciphertext"] = None
            record["unavailable_reason"] = "artifact_metadata_mismatch"
            return record
        with self._transaction(tenant_id) as connection:
            registered_family = connection.execute(
                select(source_family_registrations.c.registration_sha256).where(
                    source_family_registrations.c.tenant_id == tenant_id,
                    source_family_registrations.c.source_family_id == record["source_family_id"],
                )
            ).scalar_one_or_none()
            withdrawn_family = connection.execute(
                select(source_family_withdrawals.c.withdrawal_sha256).where(
                    source_family_withdrawals.c.tenant_id == tenant_id,
                    source_family_withdrawals.c.source_family_id == record["source_family_id"],
                )
            ).scalar_one_or_none()
            exact_member = source_family_source_authorized(
                connection,
                tenant_id,
                record["source_family_id"],
                record["source_ref"],
                record["source_sha256"],
            )
        if registered_family is None:
            self.purge(tenant_id, evidence_id, "source_family_unregistered")
            record["payload_ciphertext"] = None
            record["purged_reason"] = "source_family_unregistered"
            record["unavailable_reason"] = "source_family_unregistered"
            return record
        if withdrawn_family is not None:
            self.purge(tenant_id, evidence_id, "source_family_withdrawn")
            record["payload_ciphertext"] = None
            record["purged_reason"] = "source_family_withdrawn"
            record["unavailable_reason"] = "source_family_withdrawn"
            return record
        if not exact_member:
            record["payload_ciphertext"] = None
            record["unavailable_reason"] = "source_family_member_mismatch"
            return record
        record["payload"] = payload
        return record

    def purge(self, tenant_id: str, evidence_id: str, reason: str = "operator_purge") -> bool:
        if reason not in {
            "operator_purge", "evaluation_grant_inactive", "retention_grant_inactive",
            "retention_expired", "consent_withdrawn", "evaluation_grant_expired",
            "retention_grant_expired", "purpose_grant_missing", "purpose_grant_mismatch",
            "source_family_withdrawn", "source_family_unregistered",
            "legacy_snapshot_unbound",
        }:
            raise ValueError("invalid CiteDesk purge reason")
        now = datetime.now(timezone.utc).isoformat()
        with self._transaction(tenant_id) as connection:
            result = connection.execute(
                update(citedesk_evidence)
                .where(
                    citedesk_evidence.c.tenant_id == tenant_id,
                    citedesk_evidence.c.evidence_id == evidence_id,
                    citedesk_evidence.c.payload_ciphertext.is_not(None),
                )
                .values(payload_ciphertext=None, purged_at=now, purged_reason=reason)
            )
        return result.rowcount == 1

    def purge_expired(
        self,
        tenant_id: str,
        now: datetime | None = None,
        *,
        apply: bool = True,
    ) -> dict[str, Any]:
        now = now or datetime.now(timezone.utc)
        with self._transaction(tenant_id) as connection:
            rows = connection.execute(
                select(citedesk_evidence.c.evidence_id).where(
                    citedesk_evidence.c.tenant_id == tenant_id,
                    citedesk_evidence.c.payload_ciphertext.is_not(None),
                    citedesk_evidence.c.retention_until <= now.isoformat(),
                )
            ).mappings().all()
        candidates = sorted(row["evidence_id"] for row in rows)
        purged = (
            [
                evidence_id
                for evidence_id in candidates
                if self.purge(tenant_id, evidence_id, "retention_expired")
            ]
            if apply
            else []
        )
        return {
            "tenant_id": tenant_id,
            "mode": "apply" if apply else "dry_run",
            "candidate_count": len(candidates),
            "candidate_ids_sha256": _identity_set_digest(candidates),
            "purged_count": len(purged),
            "purged_ids_sha256": _identity_set_digest(purged),
        }

    def purge_inactive_grants(
        self, tenant_id: str, *, apply: bool = True
    ) -> dict[str, Any]:
        with self._transaction(tenant_id) as connection:
            rows = connection.execute(
                select(
                    citedesk_evidence.c.evidence_id,
                    citedesk_evidence.c.source_ref,
                    citedesk_evidence.c.source_sha256,
                    citedesk_evidence.c.authorization_sha256,
                    citedesk_evidence.c.evaluation_grant_id,
                    citedesk_evidence.c.retention_grant_id,
                ).where(
                    citedesk_evidence.c.tenant_id == tenant_id,
                    citedesk_evidence.c.payload_ciphertext.is_not(None),
                )
            ).mappings().all()
        candidates = []
        for row in rows:
            reason = None
            if not row["authorization_sha256"]:
                reason = "legacy_snapshot_unbound"
            for grant_id, purpose in (
                (row["evaluation_grant_id"], "evaluation"),
                (row["retention_grant_id"], "retention"),
            ):
                if reason:
                    break
                grant = self.purpose_consents.get(tenant_id, grant_id)
                if self._active_grant(
                    self.purpose_consents, tenant_id, grant_id, purpose,
                    row["source_ref"], row["authorization_sha256"],
                ) is None:
                    reason = self._grant_inactive_reason(grant, purpose)
                    break
            if reason:
                candidates.append((row["evidence_id"], reason))
        candidate_ids = sorted(evidence_id for evidence_id, _reason in candidates)
        purged = (
            [
                evidence_id
                for evidence_id, reason in candidates
                if self.purge(tenant_id, evidence_id, reason)
            ]
            if apply
            else []
        )
        return {
            "tenant_id": tenant_id,
            "mode": "apply" if apply else "dry_run",
            "candidate_count": len(candidate_ids),
            "candidate_ids_sha256": _identity_set_digest(candidate_ids),
            "purged_count": len(purged),
            "purged_ids_sha256": _identity_set_digest(purged),
        }

    def purge_for_grant(self, tenant_id: str, grant_id: str) -> int:
        with self._transaction(tenant_id) as connection:
            rows = connection.execute(
                select(citedesk_evidence.c.evidence_id).where(
                    citedesk_evidence.c.tenant_id == tenant_id,
                    citedesk_evidence.c.payload_ciphertext.is_not(None),
                    (
                        (citedesk_evidence.c.evaluation_grant_id == grant_id)
                        | (citedesk_evidence.c.retention_grant_id == grant_id)
                    ),
                )
            ).mappings().all()
        return sum(
            1 for row in rows
            if self.purge(tenant_id, row["evidence_id"], "consent_withdrawn")
        )

    def purge_for_source_family(self, tenant_id: str, source_family_id: str) -> int:
        """Erase encrypted evidence payloads linked to a withdrawn source family."""
        with self._transaction(tenant_id) as connection:
            rows = connection.execute(
                select(citedesk_evidence.c.evidence_id).where(
                    citedesk_evidence.c.tenant_id == tenant_id,
                    citedesk_evidence.c.source_family_id == source_family_id,
                    citedesk_evidence.c.payload_ciphertext.is_not(None),
                )
            ).mappings().all()
        return sum(
            1 for row in rows
            if self.purge(tenant_id, row["evidence_id"], "source_family_withdrawn")
        )
