"""Read-only identity and authority checks for persisted trajectory evidence.

VaultOps checks bind a receipt to a sealed study, an independent configured reviewer,
and still-active exact-source evaluation/retention grants. A matched receipt does not
make the overall multi-product trajectory eligible while other product verifiers are
unavailable.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select

from packages.core.database import (
    citedesk_evidence,
    forgeproof_bundles,
    forgeproof_bundle_tombstones,
    records,
    set_tenant_context,
    source_family_members,
    scottystudio_run_tombstones,
)
from apps.api.citedesk_evidence import (
    CITEDESK_EVIDENCE_VERSION,
    CiteDeskEvidenceStore,
    evidence_authorization_digest,
    source_snapshot_digest,
    verify_temporal_claim_grounding,
)
from packages.products.forgeproof.pilot_cage import (
    CURATED_TASKS,
    ForgeProofPilotCage,
    PROOF_SCHEMA_VERSION,
)
from .trajectory_manifest import PRODUCTS, ProductEvidenceReference, TrajectoryManifest
from .vaultops_receipts import (
    VaultOpsReceiptStore,
    receipt_digest,
    vaultops_adjudication_receipts,
    vaultops_adjudication_tombstones,
)


STUDY_PREFIX = "blind-study-"
RECEIPT_ID = re.compile(r"^([a-f0-9]{32})/([a-f0-9]{64})$")


class TrajectoryEvidenceVerifier:
    """Verify immutable identity material for evidence types with trusted stores."""

    def __init__(
        self,
        engine,
        receipt_store: VaultOpsReceiptStore | None = None,
        purpose_consents=None,
        reviewers=None,
        citedesk_store: CiteDeskEvidenceStore | None = None,
        source_family_registry=None,
    ):
        self.engine = engine
        self.receipt_store = receipt_store
        self.purpose_consents = purpose_consents
        self.reviewers = reviewers or {}
        self.citedesk_store = citedesk_store
        self.source_family_registry = source_family_registry

    async def verify(self, tenant_id: str, manifest: TrajectoryManifest) -> dict[str, Any]:
        checks = []
        async with self.engine.connect() as connection:
            async with connection.begin():
                await set_tenant_context(connection, tenant_id)
                for reference in manifest.evidence:
                    if reference.product == "vaultops":
                        checks.append(
                            await self._check_vaultops(connection, tenant_id, reference)
                        )
                    else:
                        checks.append(
                            await self._check_reference(connection, tenant_id, reference)
                        )

        vaultops_verified = any(
            check["product"] == "vaultops"
            and check["record_integrity_status"] == "matched"
            and check.get("independent_adjudication_status") == "verified"
            for check in checks
        )
        forgeproof_bundle_integrity_verified = any(
            check["product"] == "forgeproof"
            and check["record_integrity_status"] == "matched"
            and check["digest_matches"]
            and check["version_matches"]
            for check in checks
        )
        citedesk_evidence_integrity_verified = any(
            check["product"] == "citedesk"
            and check["record_integrity_status"] == "matched"
            and check["digest_matches"]
            and check["version_matches"]
            for check in checks
        )
        source_family_resolution = (
            await self.source_family_registry.resolve_verified_records(
                tenant_id, manifest.source_family_id, checks
            )
            if self.source_family_registry is not None
            else {"status": "unavailable", "reason": "source_family_registry_unavailable"}
        )
        four_product_identities_match = (
            len(checks) == len(PRODUCTS)
            and {check.get("product") for check in checks} == PRODUCTS
            and all(
                check.get("record_integrity_status") == "matched"
                and check.get("digest_matches") is True
                and check.get("version_matches") is True
                for check in checks
            )
        )
        registered_family_members_match = (
            source_family_resolution.get("status") == "verified_records_match"
        )
        return {
            "trajectory_id": manifest.trajectory_id,
            "record_integrity_checks": checks,
            "vaultops_adjudication_verified": vaultops_verified,
            "forgeproof_bundle_integrity_verified": forgeproof_bundle_integrity_verified,
            "citedesk_evidence_integrity_verified": citedesk_evidence_integrity_verified,
            "source_family_resolution": source_family_resolution,
            "four_product_record_identities_match": four_product_identities_match,
            "registered_source_family_members_match": registered_family_members_match,
            "cross_product_record_identity_match": (
                four_product_identities_match and registered_family_members_match
            ),
            # A single verified product record cannot admit a four-product trajectory.
            "independently_verified": False,
            "evaluation_eligible": False,
            "training_eligible": False,
            "eligibility_reasons": ["complete_multi_product_verification_unavailable"],
        }

    async def _check_reference(
        self, connection, tenant_id: str, reference: ProductEvidenceReference
    ) -> dict[str, Any]:
        result = {
            "product": reference.product,
            "record_id": reference.record_id,
            "record_integrity_status": "unavailable",
            "digest_matches": False,
            "version_matches": False,
        }
        if reference.product == "forgeproof":
            return await self._check_forgeproof(connection, tenant_id, reference)
        if reference.product == "citedesk":
            return await self._check_citedesk(connection, tenant_id, reference)
        if reference.product != "scottystudio":
            result["reason"] = "product_verifier_unavailable"
            return result

        row = (
            await connection.execute(
                select(records.c.revision, records.c.document).where(
                    records.c.tenant == tenant_id,
                    records.c.id == reference.record_id,
                )
            )
        ).mappings().one_or_none()
        if row is None:
            tombstone = (
                await connection.execute(
                    select(
                        scottystudio_run_tombstones.c.source_family_id,
                        scottystudio_run_tombstones.c.record_sha256,
                        scottystudio_run_tombstones.c.record_version,
                    ).where(
                        scottystudio_run_tombstones.c.tenant_id == tenant_id,
                        scottystudio_run_tombstones.c.run_id == reference.record_id,
                    )
                )
            ).mappings().one_or_none()
            if tombstone is not None:
                exact = (
                    tombstone["source_family_id"] == reference.source_family_id
                    and tombstone["record_sha256"] == reference.digest
                    and tombstone["record_version"] == reference.version
                )
                result["record_integrity_status"] = "revoked" if exact else "mismatch"
                result["digest_matches"] = exact
                result["version_matches"] = exact
                if exact:
                    result["record_digest"] = tombstone["record_sha256"]
                    result["record_version"] = tombstone["record_version"]
                    result["reason"] = "scottystudio_source_family_withdrawn"
                else:
                    result["reason"] = "scottystudio_tombstone_lineage_mismatch"
                return result
            result["reason"] = "tenant_record_not_found"
            return result

        document = row["document"]
        run = document.get("run") if isinstance(document, dict) else None
        if (
            not isinstance(run, dict)
            or run.get("product") != "scottystudio"
            or run.get("run_id") != reference.record_id
        ):
            result["reason"] = "record_type_mismatch"
            return result

        canonical = json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        actual_digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        actual_version = f"run_journal:{row['revision']}"
        result["record_digest"] = actual_digest
        result["record_version"] = actual_version
        result["digest_matches"] = actual_digest == reference.digest
        result["version_matches"] = actual_version == reference.version
        result["record_integrity_status"] = (
            "matched" if result["digest_matches"] and result["version_matches"] else "mismatch"
        )
        if result["record_integrity_status"] == "mismatch":
            result["reason"] = "digest_or_version_mismatch"
        return result

    async def _check_citedesk(self, connection, tenant_id, reference):
        result = {
            "product": "citedesk",
            "record_id": reference.record_id,
            "record_integrity_status": "unavailable",
            "digest_matches": False,
            "version_matches": False,
            "claim_verification_status": "unavailable",
        }
        if self.citedesk_store is None:
            result["reason"] = "citedesk_artifact_store_unavailable"
            return result
        if not re.fullmatch(r"[a-f0-9]{32}", reference.record_id):
            result["reason"] = "invalid_citedesk_evidence_reference"
            return result
        row = (
            await connection.execute(
                select(citedesk_evidence.c.tenant_id).where(
                    citedesk_evidence.c.tenant_id == tenant_id,
                    citedesk_evidence.c.evidence_id == reference.record_id,
                )
            )
        ).one_or_none()
        if row is None:
            result["reason"] = "citedesk_evidence_not_found"
            return result
        record = self.citedesk_store.load(tenant_id, reference.record_id)
        if record is None:
            result["reason"] = "citedesk_evidence_not_found"
            return result
        if "payload" not in record:
            if self._citedesk_purge_is_revocation(tenant_id, reference, record):
                result["record_integrity_status"] = "revoked"
                result["reason"] = "citedesk_exact_source_grant_unavailable"
            else:
                result["record_integrity_status"] = "unavailable"
                result["reason"] = record.get(
                    "unavailable_reason", "citedesk_evidence_unavailable"
                )
            return result
        payload = record["payload"]
        try:
            version_matches = (
                reference.version == CITEDESK_EVIDENCE_VERSION
                and record["schema_version"] == CITEDESK_EVIDENCE_VERSION
                and payload["schema_version"] == CITEDESK_EVIDENCE_VERSION
            )
            result["version_matches"] = version_matches
            if not version_matches:
                result["record_integrity_status"] = "mismatch"
                result["reason"] = "citedesk_evidence_version_unsupported"
                return result
            actual_source_digest = source_snapshot_digest(payload["documents"])
            actual_authorization_digest = evidence_authorization_digest(
                source_ref=payload["source_ref"],
                source_family_id=payload["source_family_id"],
                as_of=payload["as_of"],
                documents=payload["documents"],
                claims=payload["claims"],
                retention_until=record["retention_until"],
            )
            actual_verification = verify_temporal_claim_grounding(
                payload["claims"], payload["documents"], payload["as_of"]
            )
            actual_receipt = hashlib.sha256(
                json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
            ).hexdigest()
        except (KeyError, TypeError, ValueError):
            result["record_integrity_status"] = "mismatch"
            result["reason"] = "citedesk_evidence_payload_invalid"
            return result
        expected_fields_match = (
            payload.get("tenant_id") == tenant_id
            and payload.get("evidence_id") == reference.record_id
            and payload.get("source_ref") == record["source_ref"]
            and payload.get("source_family_id") == record["source_family_id"] == reference.source_family_id
            and payload.get("source_sha256") == record["source_sha256"] == actual_source_digest
            and payload.get("authorization_sha256")
            == record.get("authorization_sha256") == actual_authorization_digest
            and payload.get("evaluation_grant_id") == record["evaluation_grant_id"]
            and payload.get("retention_grant_id") == record["retention_grant_id"]
            and payload.get("verification") == actual_verification
            and record["receipt_sha256"] == reference.digest == actual_receipt
        )
        if not expected_fields_match:
            result["record_integrity_status"] = "mismatch"
            result["reason"] = "citedesk_evidence_digest_or_metadata_mismatch"
            return result
        result["record_integrity_status"] = "matched"
        result["digest_matches"] = True
        result["record_digest"] = actual_receipt
        result["record_version"] = CITEDESK_EVIDENCE_VERSION
        result["source_ref"] = record["source_ref"]
        result["source_sha256"] = actual_source_digest
        result["claim_verification_status"] = (
            "verified" if actual_verification["verified"] else "failed"
        )
        if not actual_verification["verified"]:
            result["reason"] = "citedesk_claim_grounding_failed"
        return result

    def _citedesk_purge_is_revocation(self, tenant_id, reference, record):
        """Recognize withdrawn exact grants from digest-bound purge metadata only."""
        if self.purpose_consents is None:
            return False
        if (
            record.get("schema_version") != reference.version
            or reference.version != CITEDESK_EVIDENCE_VERSION
        ):
            return False
        if (
            record.get("source_family_id") != reference.source_family_id
            or record.get("receipt_sha256") != reference.digest
            or not isinstance(record.get("source_ref"), str)
            or not record["source_ref"]
            or not isinstance(record.get("source_sha256"), str)
            or not re.fullmatch(r"[a-f0-9]{64}", record["source_sha256"])
            or not isinstance(record.get("authorization_sha256"), str)
            or not re.fullmatch(r"[a-f0-9]{64}", record["authorization_sha256"])
        ):
            return False
        saw_inactive = False
        for grant_id, purpose in (
            (record.get("evaluation_grant_id"), "evaluation"),
            (record.get("retention_grant_id"), "retention"),
        ):
            grant = self.purpose_consents.get(tenant_id, grant_id or "")
            if grant is None:
                saw_inactive = True
                continue
            if (
                grant.get("purpose") != purpose
                or grant.get("source_ref") != record["source_ref"]
                or grant.get("source_sha256") != record["authorization_sha256"]
            ):
                return False
            if grant.get("status") != "active":
                saw_inactive = True
        return saw_inactive

    async def _check_forgeproof(self, connection, tenant_id, reference):
        result = {
            "product": "forgeproof",
            "record_id": reference.record_id,
            "record_integrity_status": "unavailable",
            "digest_matches": False,
            "version_matches": False,
            "sandbox_outcome_status": "unavailable",
            "purpose_authority_status": "unavailable",
        }
        row = (
            await connection.execute(
                select(
                    forgeproof_bundles.c.tenant_id,
                    forgeproof_bundles.c.bundle_id,
                    forgeproof_bundles.c.task_id,
                    forgeproof_bundles.c.verified,
                    forgeproof_bundles.c.proof_sha256,
                    forgeproof_bundles.c.retention_until,
                    forgeproof_bundles.c.payload_json,
                ).where(
                    forgeproof_bundles.c.tenant_id == tenant_id,
                    forgeproof_bundles.c.bundle_id == reference.record_id,
                )
            )
        ).mappings().one_or_none()
        if row is None:
            tombstone = (
                await connection.execute(
                    select(
                        forgeproof_bundle_tombstones.c.proof_sha256,
                        forgeproof_bundle_tombstones.c.source_family_id,
                        forgeproof_bundle_tombstones.c.purge_reason,
                    ).where(
                        forgeproof_bundle_tombstones.c.tenant_id == tenant_id,
                        forgeproof_bundle_tombstones.c.bundle_id == reference.record_id,
                    )
                )
            ).mappings().one_or_none()
            if tombstone is not None:
                if tombstone["source_family_id"] is None:
                    result["reason"] = "forgeproof_tombstone_lineage_unavailable"
                    return result
                if tombstone["source_family_id"] != reference.source_family_id:
                    result["record_integrity_status"] = "mismatch"
                    result["reason"] = "forgeproof_source_family_mismatch"
                    return result
                if (
                    tombstone["proof_sha256"] != reference.digest
                    or reference.version != PROOF_SCHEMA_VERSION
                ):
                    result["record_integrity_status"] = "mismatch"
                    result["reason"] = "forgeproof_tombstone_lineage_mismatch"
                    return result
                revoked = tombstone["purge_reason"] in {
                    "purpose_grant_withdrawn", "source_family_withdrawn"
                }
                result["record_integrity_status"] = "revoked" if revoked else "expired"
                result["digest_matches"] = True
                result["version_matches"] = True
                result["record_digest"] = tombstone["proof_sha256"]
                result["record_version"] = PROOF_SCHEMA_VERSION
                result["sandbox_outcome_status"] = "revoked" if revoked else "expired"
                result["purpose_authority_status"] = "inactive" if revoked else "unavailable"
                result["reason"] = (
                    (
                        "forgeproof_source_family_withdrawn"
                        if tombstone["purge_reason"] == "source_family_withdrawn"
                        else "forgeproof_exact_source_grant_withdrawn"
                    )
                    if revoked else "forgeproof_bundle_retention_expired"
                )
                return result
            result["reason"] = "forgeproof_bundle_not_found"
            return result

        try:
            retention_until = datetime.fromisoformat(row["retention_until"])
            if retention_until.tzinfo is None or retention_until.utcoffset() is None:
                raise ValueError("ForgeProof retention deadline has no timezone")
        except (TypeError, ValueError):
            result["reason"] = "forgeproof_bundle_retention_missing_or_invalid"
            return result
        if retention_until.astimezone(timezone.utc) <= datetime.now(timezone.utc):
            result["reason"] = "forgeproof_bundle_retention_expired"
            return result

        try:
            bundle = json.loads(row["payload_json"])
        except (TypeError, json.JSONDecodeError):
            result["record_integrity_status"] = "mismatch"
            result["reason"] = "forgeproof_bundle_payload_invalid"
            return result
        if not isinstance(bundle, dict):
            result["record_integrity_status"] = "mismatch"
            result["reason"] = "forgeproof_bundle_payload_invalid"
            return result

        version_matches = (
            reference.version == PROOF_SCHEMA_VERSION
            and bundle.get("proof_schema_version") == PROOF_SCHEMA_VERSION
        )
        result["version_matches"] = version_matches
        if not version_matches:
            result["record_integrity_status"] = "mismatch"
            result["reason"] = "forgeproof_proof_version_unsupported"
            return result

        task_id = bundle.get("task_id")
        task = CURATED_TASKS.get(task_id) if isinstance(task_id, str) else None
        if task is None:
            result["record_integrity_status"] = "mismatch"
            result["reason"] = "forgeproof_task_unavailable"
            return result
        if bundle.get("test_sha256") != task["test_sha256"]:
            result["record_integrity_status"] = "stale"
            result["reason"] = "forgeproof_locked_test_changed"
            return result

        source_family_id = bundle.get("source_family_id")
        if (
            not isinstance(source_family_id, str)
            or not source_family_id
            or source_family_id != reference.source_family_id
        ):
            result["record_integrity_status"] = "mismatch"
            result["reason"] = "forgeproof_source_family_mismatch"
            return result

        source_ref = bundle.get("source_ref")
        source_sha256 = bundle.get("source_sha256")
        source_member = (
            await connection.execute(
                select(source_family_members.c.record_id).where(
                    source_family_members.c.tenant_id == tenant_id,
                    source_family_members.c.source_family_id == source_family_id,
                    source_family_members.c.product == "forgeproof",
                    source_family_members.c.source_ref == source_ref,
                    source_family_members.c.source_sha256 == source_sha256,
                )
            )
        ).first()
        if source_member is None:
            result["record_integrity_status"] = "mismatch"
            result["reason"] = "forgeproof_source_family_member_mismatch"
            return result
        grant_bindings = bundle.get("purpose_grant_bindings")
        if not isinstance(grant_bindings, list):
            grant_bindings = []

        required_booleans = (
            bundle.get("verified"),
            bundle.get("reproduced"),
            bundle.get("locked_tests_passed"),
            bundle.get("tamper_detected"),
        )
        if any(type(value) is not bool for value in required_booleans):
            result["record_integrity_status"] = "mismatch"
            result["reason"] = "forgeproof_outcome_invalid"
            return result
        try:
            diff = bundle["diff"]
            diff_lines = bundle["diff_lines"]
            max_diff_lines = bundle["max_diff_lines"]
            if not isinstance(diff, str):
                raise TypeError("diff must be a string")
            if type(diff_lines) is not int or type(max_diff_lines) is not int:
                raise TypeError("diff limits must be integers")
            expected_digest = ForgeProofPilotCage._compute_proof_sha256(
                tenant_id=tenant_id,
                task_id=task_id,
                test_sha256=bundle["test_sha256"],
                diff=diff,
                diff_lines=diff_lines,
                max_diff_lines=max_diff_lines,
                reproduced=bundle["reproduced"],
                locked_tests_passed=bundle["locked_tests_passed"],
                tamper_detected=bundle["tamper_detected"],
                source_family_id=source_family_id,
                purpose_grant_bindings=grant_bindings,
                proof_schema_version=PROOF_SCHEMA_VERSION,
            )
        except (KeyError, TypeError):
            result["record_integrity_status"] = "mismatch"
            result["reason"] = "forgeproof_bundle_payload_invalid"
            return result

        actual_diff_lines = sum(
            1
            for line in diff.splitlines()[2:]
            if (line.startswith("+") and not line.startswith("+++"))
            or (line.startswith("-") and not line.startswith("---"))
        )
        derived_verified = bool(
            bundle["reproduced"]
            and bundle["locked_tests_passed"]
            and not bundle["tamper_detected"]
            and diff_lines == actual_diff_lines
            and 0 < diff_lines <= task["max_diff_lines"]
        )
        expected_fields_match = (
            row["tenant_id"] == tenant_id
            and row["bundle_id"] == reference.record_id == bundle.get("bundle_id")
            and row["task_id"] == task_id
            and bool(row["verified"]) == bundle["verified"] == derived_verified
            and max_diff_lines == task["max_diff_lines"]
            and row["proof_sha256"] == bundle.get("proof_sha256") == expected_digest
            and bundle.get("retention_until") in (None, row["retention_until"])
            and reference.digest == expected_digest
        )
        if not expected_fields_match:
            result["record_integrity_status"] = "mismatch"
            result["reason"] = "forgeproof_bundle_digest_or_metadata_mismatch"
            return result

        linked_authority_valid = (
            isinstance(source_ref, str)
            and bool(source_ref)
            and isinstance(source_sha256, str)
            and re.fullmatch(r"[a-f0-9]{64}", source_sha256) is not None
            and len(grant_bindings) == 2
            and {binding.get("purpose") for binding in grant_bindings if isinstance(binding, dict)}
            == {"evaluation", "retention"}
            and all(
                isinstance(binding, dict)
                and binding.get("source_ref") == source_ref
                and binding.get("source_sha256") == source_sha256
                and isinstance(binding.get("grant_id"), str)
                and bool(binding["grant_id"])
                for binding in grant_bindings
            )
        )
        if linked_authority_valid and self.purpose_consents is not None:
            grants_active = True
            for binding in grant_bindings:
                grant = self.purpose_consents.get(tenant_id, binding["grant_id"])
                if (
                    grant is None
                    or grant["status"] != "active"
                    or grant["purpose"] != binding["purpose"]
                    or grant["source_ref"] != source_ref
                    or grant["source_sha256"] != source_sha256
                ):
                    grants_active = False
                    break
            if not grants_active:
                result["record_integrity_status"] = "revoked"
                result["purpose_authority_status"] = "inactive"
                result["digest_matches"] = True
                result["record_digest"] = expected_digest
                result["record_version"] = PROOF_SCHEMA_VERSION
                result["sandbox_outcome_status"] = "verified" if derived_verified else "failed"
                result["reason"] = "forgeproof_exact_source_grant_unavailable"
                return result
            result["purpose_authority_status"] = "active"

        result["record_integrity_status"] = "matched"
        result["digest_matches"] = True
        result["record_digest"] = expected_digest
        result["record_version"] = PROOF_SCHEMA_VERSION
        result["source_ref"] = source_ref
        result["source_sha256"] = source_sha256
        result["sandbox_outcome_status"] = "verified" if derived_verified else "failed"
        if source_family_id and result["purpose_authority_status"] != "active":
            result["reason"] = "forgeproof_exact_source_grant_lineage_unavailable"
        if not derived_verified:
            result["reason"] = "forgeproof_sandbox_did_not_verify_candidate"
        return result

    async def _check_vaultops(self, connection, tenant_id, reference):
        result = {
            "product": "vaultops",
            "record_id": reference.record_id,
            "record_integrity_status": "unavailable",
            "digest_matches": False,
            "version_matches": False,
            "independent_adjudication_status": "unavailable",
        }
        match = RECEIPT_ID.fullmatch(reference.record_id)
        if match is None:
            result["reason"] = "invalid_vaultops_receipt_reference"
            return result
        if self.receipt_store is None or self.purpose_consents is None:
            result["reason"] = "vaultops_receipt_verifier_unavailable"
            return result
        study_id, case_id = match.groups()
        receipt_row = (
            await connection.execute(
                select(
                    vaultops_adjudication_receipts.c.receipt_sha256,
                    vaultops_adjudication_receipts.c.receipt_json,
                ).where(
                    vaultops_adjudication_receipts.c.tenant_id == tenant_id,
                    vaultops_adjudication_receipts.c.study_id == study_id,
                    vaultops_adjudication_receipts.c.case_id == case_id,
                )
            )
        ).mappings().one_or_none()
        if receipt_row is None:
            tombstone = (
                await connection.execute(
                    select(
                        vaultops_adjudication_tombstones.c.receipt_sha256,
                        vaultops_adjudication_tombstones.c.source_family_id,
                        vaultops_adjudication_tombstones.c.receipt_version,
                        vaultops_adjudication_tombstones.c.purge_reason,
                    ).where(
                        vaultops_adjudication_tombstones.c.tenant_id == tenant_id,
                        vaultops_adjudication_tombstones.c.study_id == study_id,
                        vaultops_adjudication_tombstones.c.case_id == case_id,
                    )
                )
            ).mappings().one_or_none()
            if tombstone is not None:
                exact = (
                    tombstone["receipt_sha256"] == reference.digest
                    and tombstone["source_family_id"] == reference.source_family_id
                    and tombstone["receipt_version"] == reference.version
                    == "vaultops-adjudication.v1"
                )
                if not exact:
                    result["record_integrity_status"] = "mismatch"
                    result["independent_adjudication_status"] = "mismatch"
                    result["reason"] = "vaultops_receipt_tombstone_lineage_mismatch"
                    return result
                result["record_digest"] = tombstone["receipt_sha256"]
                result["record_version"] = tombstone["receipt_version"]
                result["digest_matches"] = True
                result["version_matches"] = True
                if tombstone["purge_reason"] in {
                    "consent_invalid", "source_family_withdrawn"
                }:
                    result["record_integrity_status"] = "revoked"
                    result["independent_adjudication_status"] = "revoked"
                    result["reason"] = (
                        "vaultops_source_family_withdrawn"
                        if tombstone["purge_reason"] == "source_family_withdrawn"
                        else "vaultops_exact_source_grant_unavailable"
                    )
                elif tombstone["purge_reason"] == "retention_expired":
                    result["record_integrity_status"] = "expired"
                    result["independent_adjudication_status"] = "expired"
                    result["reason"] = "vaultops_receipt_retention_expired"
                else:
                    result["reason"] = "vaultops_receipt_payload_purged"
                return result
            result["reason"] = "vaultops_receipt_not_found"
            return result
        receipt = receipt_row["receipt_json"]
        if not isinstance(receipt, dict):
            result["record_integrity_status"] = "mismatch"
            result["reason"] = "vaultops_receipt_invalid"
            return result
        actual_digest = receipt_digest(receipt)
        result["record_digest"] = actual_digest
        result["digest_matches"] = (
            actual_digest == receipt_row["receipt_sha256"] == reference.digest
        )
        result["version_matches"] = (
            receipt.get("receipt_version") == reference.version == "vaultops-adjudication.v1"
        )
        result["record_version"] = receipt.get("receipt_version")
        if not result["digest_matches"] or not result["version_matches"]:
            result["record_integrity_status"] = "mismatch"
            result["independent_adjudication_status"] = "mismatch"
            result["reason"] = "vaultops_receipt_digest_or_version_mismatch"
            return result

        # Revocation cleanup removes the study payload immediately but retains its
        # digest-bound receipt as the minimal proof that this lineage was revoked.
        # Check the receipt's exact grants before requiring the deleted study row.
        receipt_grants = receipt.get("grant_bindings")
        if not isinstance(receipt_grants, list) or not receipt_grants:
            result["record_integrity_status"] = "mismatch"
            result["independent_adjudication_status"] = "mismatch"
            result["reason"] = "vaultops_receipt_grant_bindings_invalid"
            return result
        for binding in receipt_grants:
            if not isinstance(binding, dict):
                result["record_integrity_status"] = "mismatch"
                result["independent_adjudication_status"] = "mismatch"
                result["reason"] = "vaultops_receipt_grant_bindings_invalid"
                return result
            grant_ids = binding.get("grant_ids")
            if not isinstance(grant_ids, list) or not grant_ids:
                result["record_integrity_status"] = "mismatch"
                result["independent_adjudication_status"] = "mismatch"
                result["reason"] = "vaultops_receipt_grant_bindings_invalid"
                return result
            if not any(
                (grant := self.purpose_consents.get(tenant_id, grant_id))
                and grant["status"] == "active"
                and grant["purpose"] == binding.get("purpose")
                and grant["source_ref"] == binding.get("source_ref")
                and grant["source_sha256"] == binding.get("source_sha256")
                for grant_id in grant_ids
            ):
                result["record_integrity_status"] = "revoked"
                result["independent_adjudication_status"] = "revoked"
                result["reason"] = "vaultops_exact_source_grant_unavailable"
                return result

        study_row = (
            await connection.execute(
                select(records.c.revision, records.c.document).where(
                    records.c.tenant == tenant_id,
                    records.c.id == STUDY_PREFIX + study_id,
                )
            )
        ).mappings().one_or_none()
        if study_row is None:
            result["reason"] = "vaultops_study_unavailable"
            return result
        study = study_row["document"]
        if (
            not isinstance(study, dict)
            or receipt.get("tenant_id") != tenant_id
            or receipt.get("study_id") != study_id
            or receipt.get("case_id") != case_id
            or study.get("status") != "sealed"
            or study_row["revision"] != receipt.get("study_revision")
            or study.get("snapshot_sha256") != receipt.get("snapshot_sha256")
            or study.get("sealed_at") != receipt.get("sealed_at")
            or study.get("sealed_by") != receipt.get("sealed_by")
            or study.get("retention_until") != receipt.get("retention_until")
            or study.get("protocol", {}).get("cohort_ref") != reference.source_family_id
            or receipt.get("source_family_id") != reference.source_family_id
        ):
            result["record_integrity_status"] = "mismatch"
            result["reason"] = "vaultops_sealed_study_lineage_mismatch"
            return result

        case = study.get("cases", {}).get(case_id)
        history = case.get("history") if isinstance(case, dict) else None
        judgment = history[-1] if isinstance(history, list) and history else None
        adjudication = {
            "actor": (judgment or {}).get("actor"),
            "routing": (judgment or {}).get("routing"),
            "revision": (judgment or {}).get("revision"),
            "at": (judgment or {}).get("at"),
            "reason_sha256": receipt_digest({"reason": (judgment or {}).get("reason", "")}),
        }
        reviewer = receipt.get("reviewer")
        configured_reviewers = self.reviewers.get(tenant_id, [])
        if (
            not isinstance(case, dict)
            or case.get("evidence_hash") != receipt.get("evidence_hash")
            or not judgment
            or adjudication["actor"] != reviewer
            or reviewer not in configured_reviewers
            or reviewer in {study.get("enrolled_by"), study.get("sealed_by")}
            or receipt.get("enrolled_by") != study.get("enrolled_by")
            or receipt.get("judgment") != adjudication["routing"]
            or receipt.get("adjudication_sha256") != receipt_digest(adjudication)
        ):
            result["record_integrity_status"] = "mismatch"
            result["independent_adjudication_status"] = "mismatch"
            result["reason"] = "vaultops_adjudication_lineage_mismatch"
            return result

        try:
            retention_until = datetime.fromisoformat(receipt["retention_until"])
            if retention_until.tzinfo is None or retention_until.utcoffset() is None:
                raise ValueError("retention timestamp has no timezone")
        except (KeyError, TypeError, ValueError):
            result["record_integrity_status"] = "mismatch"
            result["independent_adjudication_status"] = "mismatch"
            result["reason"] = "vaultops_receipt_retention_invalid"
            return result
        if retention_until <= datetime.now(timezone.utc):
            result["record_integrity_status"] = "expired"
            result["independent_adjudication_status"] = "expired"
            result["reason"] = "vaultops_receipt_retention_expired"
            return result

        grant_bindings = receipt.get("grant_bindings")
        study_bindings = study.get("source_bindings")
        if not isinstance(study_bindings, list) or len(study_bindings) != 2:
            result["record_integrity_status"] = "mismatch"
            result["independent_adjudication_status"] = "mismatch"
            result["reason"] = "vaultops_source_bindings_invalid"
            return result
        sources = set()
        for binding in study_bindings:
            if (
                not isinstance(binding, dict)
                or not isinstance(binding.get("source_ref"), str)
                or not isinstance(binding.get("source_sha256"), str)
                or not re.fullmatch(r"[a-f0-9]{64}", binding["source_sha256"])
            ):
                result["record_integrity_status"] = "mismatch"
                result["independent_adjudication_status"] = "mismatch"
                result["reason"] = "vaultops_source_bindings_invalid"
                return result
            sources.add((binding["source_ref"], binding["source_sha256"]))
        if len(sources) != 2:
            result["record_integrity_status"] = "mismatch"
            result["independent_adjudication_status"] = "mismatch"
            result["reason"] = "vaultops_source_bindings_invalid"
            return result
        expected = {
            (purpose, source_ref, source_sha256)
            for purpose in ("evaluation", "retention")
            for source_ref, source_sha256 in sources
        }
        observed = set()
        if not isinstance(grant_bindings, list):
            grant_bindings = []
        grants_valid = self.purpose_consents is not None
        for binding in grant_bindings:
            if not isinstance(binding, dict):
                grants_valid = False
                break
            key = (binding.get("purpose"), binding.get("source_ref"), binding.get("source_sha256"))
            observed.add(key)
            active = False
            grant_ids = binding.get("grant_ids")
            if not isinstance(grant_ids, list) or not grant_ids:
                grants_valid = False
                break
            for grant_id in grant_ids:
                grant = self.purpose_consents.get(tenant_id, grant_id)
                if (
                    grant
                    and grant["status"] == "active"
                    and grant["purpose"] == key[0]
                    and grant["source_ref"] == key[1]
                    and grant["source_sha256"] == key[2]
                ):
                    active = True
                    break
            grants_valid = grants_valid and active
        if not grants_valid or observed != expected:
            result["record_integrity_status"] = "revoked"
            result["independent_adjudication_status"] = "revoked"
            result["reason"] = "vaultops_exact_source_grant_unavailable"
            return result

        result["record_integrity_status"] = "matched"
        result["independent_adjudication_status"] = "verified"
        result["digest_matches"] = True
        result["version_matches"] = True
        result["source_snapshot_sha256"] = receipt["snapshot_sha256"]
        result["study_revision"] = receipt["study_revision"]
        result["source_family_id"] = receipt["source_family_id"]
        result["source_bindings"] = [
            {"source_ref": source_ref, "source_sha256": source_sha256}
            for source_ref, source_sha256 in sorted(sources)
        ]
        return result
