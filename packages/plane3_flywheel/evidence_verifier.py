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

from packages.core.database import records, set_tenant_context
from .trajectory_manifest import ProductEvidenceReference, TrajectoryManifest
from .vaultops_receipts import (
    VaultOpsReceiptStore,
    receipt_digest,
    vaultops_adjudication_receipts,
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
    ):
        self.engine = engine
        self.receipt_store = receipt_store
        self.purpose_consents = purpose_consents
        self.reviewers = reviewers or {}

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
        return {
            "trajectory_id": manifest.trajectory_id,
            "record_integrity_checks": checks,
            "vaultops_adjudication_verified": vaultops_verified,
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
        if not result["digest_matches"] or not result["version_matches"]:
            result["record_integrity_status"] = "mismatch"
            result["independent_adjudication_status"] = "mismatch"
            result["reason"] = "vaultops_receipt_digest_or_version_mismatch"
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
        return result
