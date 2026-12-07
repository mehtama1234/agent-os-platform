"""Multi-product TITO verifier outcome adapters for ForgeProof and CiteDesk (ADR-254).

Repository-owned verifier adapters that normalize ForgeProof verification
bundles and CiteDesk provenance dossiers into deterministic, fail-closed
``VerifiedProductOutcome`` records aligned with the Plane 3 TITO manifest
contract.

These adapters are strictly ``repository_local_only``: they do NOT unhold
hosted TITO/RL routes and do NOT establish external provider qualification.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import re
from typing import Any, Literal

SUPPORTED_PRODUCTS: frozenset[str] = frozenset({"forgeproof", "citedesk"})
_SHA256_HEX_RE = re.compile(r"^[a-f0-9]{64}$")


class UnsupportedProductError(ValueError):
    """Raised fail-closed when an unknown product is dispatched."""


@dataclass(frozen=True)
class VerifiedProductOutcome:
    """Normalized, deterministic outcome from a product-specific verifier adapter."""

    product: Literal["forgeproof", "citedesk"]
    tenant_id: str
    record_id: str
    source_family_id: str
    verified: bool
    outcome_digest: str
    reason: str
    evidence_class: str = "repository_local_only"
    external_qualification: str = "not_established"


def _canonical(value: object) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def _is_non_empty_str(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_sha256_hex(value: object) -> bool:
    return isinstance(value, str) and bool(_SHA256_HEX_RE.fullmatch(value))


def _safe_str(value: object) -> str:
    return value if isinstance(value, str) else ""


def _compute_outcome_digest(
    product: Literal["forgeproof", "citedesk"],
    tenant_id: str,
    record_id: str,
    source_family_id: str,
    artifact_sha256: str,
) -> str:
    return hashlib.sha256(
        _canonical([product, tenant_id, record_id, source_family_id, artifact_sha256])
    ).hexdigest()


def _rejected(
    product: Literal["forgeproof", "citedesk"],
    tenant_id: object,
    record_id: object,
    source_family_id: object,
    reason: str,
) -> VerifiedProductOutcome:
    return VerifiedProductOutcome(
        product=product,
        tenant_id=_safe_str(tenant_id),
        record_id=_safe_str(record_id),
        source_family_id=_safe_str(source_family_id),
        verified=False,
        outcome_digest="",
        reason=reason,
    )


def resolve_forgeproof_outcome(
    bundle: dict[str, Any],
    *,
    expected_tenant_id: str,
    expected_source_family_id: str,
    withdrawn_family_ids: set[str] | frozenset[str] | None = None,
) -> VerifiedProductOutcome:
    """Resolve a ForgeProof verification bundle fail-closed into a TITO outcome."""
    if not _is_non_empty_str(expected_tenant_id):
        return _rejected("forgeproof", "", "", "", "invalid_expected_tenant_id")
    if not _is_non_empty_str(expected_source_family_id):
        return _rejected("forgeproof", "", "", "", "invalid_expected_source_family_id")
    if not isinstance(bundle, dict):
        return _rejected("forgeproof", "", "", "", "invalid_bundle_payload")

    tenant_id = bundle.get("tenant_id")
    bundle_id = bundle.get("bundle_id")
    source_family_id = bundle.get("source_family_id")
    proof_sha256 = bundle.get("proof_sha256")

    if not _is_non_empty_str(tenant_id) or tenant_id != expected_tenant_id:
        return _rejected(
            "forgeproof", tenant_id, bundle_id, source_family_id, "tenant_mismatch"
        )
    if not _is_non_empty_str(bundle_id):
        return _rejected(
            "forgeproof", tenant_id, bundle_id, source_family_id, "invalid_bundle_id"
        )
    if not _is_sha256_hex(proof_sha256):
        return _rejected(
            "forgeproof", tenant_id, bundle_id, source_family_id, "invalid_proof_sha256"
        )
    if (
        not _is_non_empty_str(source_family_id)
        or source_family_id != expected_source_family_id
    ):
        return _rejected(
            "forgeproof",
            tenant_id,
            bundle_id,
            source_family_id,
            "source_family_mismatch",
        )
    if withdrawn_family_ids and source_family_id in withdrawn_family_ids:
        return _rejected(
            "forgeproof",
            tenant_id,
            bundle_id,
            source_family_id,
            "source_family_withdrawn",
        )
    if bundle.get("tamper_detected") is not False:
        return _rejected(
            "forgeproof", tenant_id, bundle_id, source_family_id, "tamper_detected"
        )
    if bundle.get("verified") is not True:
        return _rejected(
            "forgeproof", tenant_id, bundle_id, source_family_id, "bundle_not_verified"
        )
    if bundle.get("reproduced") is not True:
        return _rejected(
            "forgeproof", tenant_id, bundle_id, source_family_id, "bug_not_reproduced"
        )
    if bundle.get("locked_tests_passed") is not True:
        return _rejected(
            "forgeproof", tenant_id, bundle_id, source_family_id, "locked_tests_failed"
        )

    diff_lines = bundle.get("diff_lines")
    max_diff_lines = bundle.get("max_diff_lines")
    if (
        type(diff_lines) is not int
        or type(max_diff_lines) is not int
        or diff_lines < 0
        or max_diff_lines < 0
        or diff_lines > max_diff_lines
    ):
        return _rejected(
            "forgeproof", tenant_id, bundle_id, source_family_id, "diff_budget_exceeded"
        )

    digest = _compute_outcome_digest(
        "forgeproof", tenant_id, bundle_id, source_family_id, proof_sha256
    )
    return VerifiedProductOutcome(
        product="forgeproof",
        tenant_id=tenant_id,
        record_id=bundle_id,
        source_family_id=source_family_id,
        verified=True,
        outcome_digest=digest,
        reason="verified",
    )


def resolve_citedesk_outcome(
    dossier: dict[str, Any],
    *,
    expected_tenant_id: str,
    expected_source_family_id: str,
    withdrawn_family_ids: set[str] | frozenset[str] | None = None,
) -> VerifiedProductOutcome:
    """Resolve a CiteDesk provenance dossier fail-closed into a TITO outcome."""
    if not _is_non_empty_str(expected_tenant_id):
        return _rejected("citedesk", "", "", "", "invalid_expected_tenant_id")
    if not _is_non_empty_str(expected_source_family_id):
        return _rejected("citedesk", "", "", "", "invalid_expected_source_family_id")
    if not isinstance(dossier, dict):
        return _rejected("citedesk", "", "", "", "invalid_dossier_payload")

    tenant_id = dossier.get("tenant_id")
    dossier_id = dossier.get("dossier_id")
    source_family_id = dossier.get("source_family_id")
    policy_sha256 = dossier.get("policy_sha256")

    if not _is_non_empty_str(tenant_id) or tenant_id != expected_tenant_id:
        return _rejected(
            "citedesk", tenant_id, dossier_id, source_family_id, "tenant_mismatch"
        )
    if not _is_non_empty_str(dossier_id):
        return _rejected(
            "citedesk", tenant_id, dossier_id, source_family_id, "invalid_dossier_id"
        )
    if not _is_sha256_hex(policy_sha256):
        return _rejected(
            "citedesk", tenant_id, dossier_id, source_family_id, "invalid_policy_sha256"
        )
    if (
        not _is_non_empty_str(source_family_id)
        or source_family_id != expected_source_family_id
    ):
        return _rejected(
            "citedesk",
            tenant_id,
            dossier_id,
            source_family_id,
            "source_family_mismatch",
        )
    if withdrawn_family_ids and source_family_id in withdrawn_family_ids:
        return _rejected(
            "citedesk",
            tenant_id,
            dossier_id,
            source_family_id,
            "source_family_withdrawn",
        )

    unsupported_claims = dossier.get("unsupported_claims")
    if type(unsupported_claims) is not int or unsupported_claims != 0:
        return _rejected(
            "citedesk",
            tenant_id,
            dossier_id,
            source_family_id,
            "unsupported_claims_present",
        )
    if dossier.get("all_claims_grounded") is not True:
        return _rejected(
            "citedesk",
            tenant_id,
            dossier_id,
            source_family_id,
            "claims_not_grounded",
        )

    digest = _compute_outcome_digest(
        "citedesk", tenant_id, dossier_id, source_family_id, policy_sha256
    )
    return VerifiedProductOutcome(
        product="citedesk",
        tenant_id=tenant_id,
        record_id=dossier_id,
        source_family_id=source_family_id,
        verified=True,
        outcome_digest=digest,
        reason="verified",
    )


class MultiProductOutcomeResolver:
    """Fail-closed dispatcher for ForgeProof and CiteDesk TITO outcome adapters."""

    def __init__(
        self,
        *,
        withdrawn_family_ids: set[str] | frozenset[str] | None = None,
    ) -> None:
        self._default_withdrawn_family_ids: frozenset[str] = frozenset(
            withdrawn_family_ids or ()
        )

    def resolve(
        self,
        product: str,
        artifact: dict[str, Any],
        *,
        expected_tenant_id: str,
        expected_source_family_id: str,
        withdrawn_family_ids: set[str] | frozenset[str] | None = None,
    ) -> VerifiedProductOutcome:
        """Dispatch outcome resolution by product and reject unknown products fail-closed."""
        effective_withdrawn: set[str] = set(self._default_withdrawn_family_ids)
        if withdrawn_family_ids is not None:
            effective_withdrawn.update(withdrawn_family_ids)

        if product == "forgeproof":
            return resolve_forgeproof_outcome(
                artifact,
                expected_tenant_id=expected_tenant_id,
                expected_source_family_id=expected_source_family_id,
                withdrawn_family_ids=effective_withdrawn,
            )
        if product == "citedesk":
            return resolve_citedesk_outcome(
                artifact,
                expected_tenant_id=expected_tenant_id,
                expected_source_family_id=expected_source_family_id,
                withdrawn_family_ids=effective_withdrawn,
            )
        raise UnsupportedProductError(
            f"Unsupported TITO outcome adapter product: {product!r}"
        )
