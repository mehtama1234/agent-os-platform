"""Read-only integrity checks for persisted trajectory evidence references.

This verifier only establishes that a tenant-owned ScottyStudio run record exists
and that its submitted digest/version identify the stored journal revision. It
does not establish semantic truth, authorization, consent, adjudication, or
independent verification.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from sqlalchemy import select

from packages.core.database import records, set_tenant_context
from .trajectory_manifest import ProductEvidenceReference, TrajectoryManifest


class TrajectoryEvidenceVerifier:
    """Verify immutable identity material for evidence types with trusted stores."""

    def __init__(self, engine):
        self.engine = engine

    async def verify(self, tenant_id: str, manifest: TrajectoryManifest) -> dict[str, Any]:
        checks = []
        async with self.engine.connect() as connection:
            async with connection.begin():
                await set_tenant_context(connection, tenant_id)
                for reference in manifest.evidence:
                    checks.append(await self._check_reference(connection, tenant_id, reference))

        return {
            "trajectory_id": manifest.trajectory_id,
            "record_integrity_checks": checks,
            # These are deliberately never derived from submitted metadata.
            "independently_verified": False,
            "evaluation_eligible": False,
            "training_eligible": False,
        }

    async def _check_reference(self, connection, tenant_id: str,
                               reference: ProductEvidenceReference) -> dict[str, Any]:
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

        row = (await connection.execute(
            select(records.c.revision, records.c.document).where(
                records.c.tenant == tenant_id,
                records.c.id == reference.record_id,
            )
        )).mappings().one_or_none()
        if row is None:
            result["reason"] = "tenant_record_not_found"
            return result

        document = row["document"]
        run = document.get("run") if isinstance(document, dict) else None
        if not isinstance(run, dict) or run.get("product") != "scottystudio" or run.get("run_id") != reference.record_id:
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
