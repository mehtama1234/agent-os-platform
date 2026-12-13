"""Exact source contracts and point-in-time preparation checks for TITO training.

Preparation validation does not create a training-use receipt or replace
request-time checks at dispatch, checkpoint, evaluation, and prediction.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import json
import re
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import delete, insert, select

from packages.core.database import (
    source_family_members,
    source_family_registrations,
    source_family_withdrawals,
    records,
    tito_turns,
    tito_training_source_ids,
    tito_training_source_tombstones,
    tito_training_sources,
    tito_training_job_bindings,
)
from packages.core.schemas import TITOTurn


class TitoTrainingManifestIntegrityError(ValueError):
    """A stored TITO manifest disagrees with its immutable indexed identity."""


def _canonical(value: object) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def _manifest_ids_digest(tenant_id: str, manifest_ids) -> str:
    identities = sorted((tenant_id, manifest_id) for manifest_id in manifest_ids)
    return hashlib.sha256(_canonical(identities)).hexdigest()


def valid_tito_training_job_binding(job: object) -> bool:
    """Check the persisted TITO use marker against the job's source entries."""
    if not isinstance(job, dict):
        return False
    sources = job.get("source_manifest", [])
    if not isinstance(sources, list) or any(not isinstance(source, dict) for source in sources):
        return False
    tito_sources = [
        source for source in sources if source.get("source_kind") == "tito_manifest"
    ]
    has_binding = "tito_training_binding_sha256" in job
    has_use = "tito_training_use" in job
    if (bool(tito_sources) != has_binding or has_use != has_binding):
        return False
    if not has_binding:
        return True

    binding_sha = job.get("tito_training_binding_sha256")
    use_record = job.get("tito_training_use")
    marker_sources = use_record.get("sources") if isinstance(use_record, dict) else None
    if (
        not isinstance(binding_sha, str)
        or len(binding_sha) != 64
        or any(char not in "0123456789abcdef" for char in binding_sha)
        or not isinstance(use_record, dict)
        or use_record.get("format") != "tito-training-job-use.v1"
        or use_record.get("binding_sha256") != binding_sha
        or not isinstance(marker_sources, list)
        or not marker_sources
        or any(not isinstance(source, dict) for source in marker_sources)
    ):
        return False
    required_marker_fields = {
        "source_kind", "source_id", "run_id", "manifest_id",
        "authorization_sha256", "source_sha256", "source_family_id",
        "source_family_registration_sha256", "turns", "capture_grant_ids",
        "outcome_receipt_sha256", "training_grant_id", "retention_grant_id",
        "training_use_snapshot_sha256", "purpose_use_receipt_ids",
    }
    if any(set(source) != required_marker_fields for source in marker_sources):
        return False
    marker_ids = [source.get("manifest_id") for source in marker_sources]
    source_ids = [source.get("manifest_id") for source in tito_sources]
    if (
        any(not isinstance(value, str) or not value for value in marker_ids + source_ids)
        or len(marker_ids) != len(set(marker_ids))
        or sorted(marker_ids) != sorted(source_ids)
    ):
        return False
    by_id = {source["manifest_id"]: source for source in tito_sources}
    return all(
        all(by_id[marker["manifest_id"]].get(key) == value
            for key, value in marker.items())
        for marker in marker_sources
    )


def tito_training_job_binding_metadata(job: object) -> dict | None:
    """Return hash-only admission identity for a structurally valid TITO job."""
    if not valid_tito_training_job_binding(job):
        return None
    marker = job.get("tito_training_use")
    if not isinstance(marker, dict):
        return None
    sources = [
        {
            key: value for key, value in source.items()
            if key != "used_for_update"
        }
        for source in job.get("source_manifest", [])
        if source.get("source_kind") == "tito_manifest"
    ]
    return {
        "binding_sha256": job["tito_training_binding_sha256"],
        "use_record_sha256": hashlib.sha256(_canonical(marker)).hexdigest(),
        "source_manifest_sha256": hashlib.sha256(_canonical(sources)).hexdigest(),
        "source_count": len(sources),
    }


class TitoTurnTrainingReference(BaseModel):
    """One tenant-local exact capture identity; no payload is copied here."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    run_id: str = Field(min_length=1, max_length=256)
    turn_index: int = Field(ge=0)
    capture_schema_version: Literal["tito-turn.v1"] = "tito-turn.v1"
    payload_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    capture_grant_ids: tuple[str, ...] = Field(min_length=3, max_length=3)

    @model_validator(mode="after")
    def validate_capture_grants(self):
        if (
            len(set(self.capture_grant_ids)) != 3
            or any(not re.fullmatch(r"[a-f0-9]{32}", grant_id) for grant_id in self.capture_grant_ids)
        ):
            raise ValueError("each TITO turn must bind three unique capture grant IDs")
        return self


class TitoSourceFamilyMemberReference(BaseModel):
    """Exact registered product record that authorizes the outcome lineage."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    product: Literal["forgeproof", "vaultops", "citedesk", "scottystudio"]
    record_id: str = Field(min_length=1, max_length=256)
    record_digest: str = Field(pattern=r"^[a-f0-9]{64}$")
    record_version: str = Field(min_length=1, max_length=128)
    source_ref: str | None = Field(default=None, min_length=1, max_length=256)
    source_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")

    @model_validator(mode="after")
    def validate_source_binding(self):
        if (self.source_ref is None) != (self.source_sha256 is None):
            raise ValueError("family member source reference and digest must be paired")
        return self


class TitoTrainingOutcomeReference(BaseModel):
    """A verifier-backed label receipt, separate from its family source record."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    source_ref: str = Field(
        pattern=r"^vaultops-finance-outcome/[a-f0-9]{32}/[a-f0-9]{64}$"
    )
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    product: Literal["vaultops"]
    record_id: str = Field(pattern=r"^[a-f0-9]{32}/[a-f0-9]{64}$")
    record_digest: str = Field(pattern=r"^[a-f0-9]{64}$")
    record_version: Literal["vaultops-finance-outcome.v1"]
    verifier_receipt_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    verifier_version: Literal["vaultops-finance-outcome.v1"]
    source_family_member: TitoSourceFamilyMemberReference

    @model_validator(mode="after")
    def validate_receipt_identity(self):
        study_id, case_id = self.record_id.split("/", maxsplit=1)
        if self.source_ref != f"vaultops-finance-outcome/{study_id}/{case_id}":
            raise ValueError("VaultOps outcome source reference does not match its record ID")
        if not (
            self.source_sha256
            == self.record_digest
            == self.verifier_receipt_sha256
        ):
            raise ValueError("VaultOps outcome digests must bind the same receipt")
        if self.source_family_member.record_id != study_id:
            raise ValueError("VaultOps family member must identify the outcome study")
        return self


def tito_training_authorization_sha256(
    *,
    tenant_id: str,
    manifest_id: str,
    source_family_id: str,
    source_family_registration_sha256: str,
    turns: list[TitoTurnTrainingReference] | tuple[TitoTurnTrainingReference, ...],
    outcome: TitoTrainingOutcomeReference,
    retention_until: datetime,
) -> str:
    """Digest the exact training/retention purpose snapshot before grant IDs exist."""
    if not tenant_id or len(tenant_id) > 256:
        raise ValueError("tenant_id must be non-empty and at most 256 chars")
    if not manifest_id or len(manifest_id) > 128:
        raise ValueError("manifest_id must be non-empty and at most 128 chars")
    if not source_family_id or len(source_family_id) > 256:
        raise ValueError("source_family_id must be non-empty and at most 256 chars")
    if not re.fullmatch(
        r"[a-f0-9]{64}", source_family_registration_sha256
    ):
        raise ValueError("source family registration digest must be lowercase SHA-256")
    if retention_until.utcoffset() is None:
        raise ValueError("retention_until must include a timezone")
    references = list(turns)
    identities = [(row.run_id, row.turn_index) for row in references]
    if not references or len(identities) != len(set(identities)):
        raise ValueError("at least one unique TITO turn reference is required")
    snapshot = {
        "format": "tito-training-source.v1",
        "operation": "training.tito_source",
        "tenant_id": tenant_id,
        "manifest_id": manifest_id,
        "source_family_id": source_family_id,
        "source_family_registration_sha256": source_family_registration_sha256,
        # Preserve caller order: turn order is part of the training input.
        "turns": [row.model_dump(mode="json") for row in references],
        "outcome": outcome.model_dump(mode="json"),
        "retention_until": retention_until.isoformat(),
    }
    return hashlib.sha256(_canonical(snapshot)).hexdigest()


class TitoTrainingSourceManifest(BaseModel):
    """Immutable, digest-bound manifest; not proof that referenced data is valid."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["tito-training-source.v1"] = "tito-training-source.v1"
    tenant_id: str = Field(min_length=1, max_length=256)
    manifest_id: str = Field(min_length=1, max_length=128)
    source_family_id: str = Field(min_length=1, max_length=256)
    source_family_registration_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    turns: tuple[TitoTurnTrainingReference, ...] = Field(min_length=1, max_length=1000)
    outcome: TitoTrainingOutcomeReference
    training_grant_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    retention_grant_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    authorization_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    retention_until: datetime

    @model_validator(mode="after")
    def validate_binding(self):
        if self.retention_until.utcoffset() is None:
            raise ValueError("retention_until must include a timezone")
        if self.training_grant_id == self.retention_grant_id:
            raise ValueError("training and retention require distinct grant identities")
        if self.outcome.source_family_member.product != self.outcome.product:
            raise ValueError(
                "outcome and source-family parent must belong to the same product"
            )
        expected = tito_training_authorization_sha256(
            tenant_id=self.tenant_id,
            manifest_id=self.manifest_id,
            source_family_id=self.source_family_id,
            source_family_registration_sha256=self.source_family_registration_sha256,
            turns=self.turns,
            outcome=self.outcome,
            retention_until=self.retention_until,
        )
        if self.authorization_sha256 != expected:
            raise ValueError("TITO training authorization digest mismatch")
        return self


def build_tito_training_source_manifest(
    *,
    tenant_id: str,
    manifest_id: str,
    source_family_id: str,
    source_family_registration_sha256: str,
    turns: list[TitoTurnTrainingReference] | tuple[TitoTurnTrainingReference, ...],
    outcome: TitoTrainingOutcomeReference,
    training_grant_id: str,
    retention_grant_id: str,
    retention_until: datetime,
) -> TitoTrainingSourceManifest:
    """Construct the immutable contract after separate grant IDs are issued."""
    authorization_sha256 = tito_training_authorization_sha256(
        tenant_id=tenant_id,
        manifest_id=manifest_id,
        source_family_id=source_family_id,
        source_family_registration_sha256=source_family_registration_sha256,
        turns=turns,
        outcome=outcome,
        retention_until=retention_until,
    )
    return TitoTrainingSourceManifest(
        tenant_id=tenant_id,
        manifest_id=manifest_id,
        source_family_id=source_family_id,
        source_family_registration_sha256=source_family_registration_sha256,
        turns=tuple(turns),
        outcome=outcome,
        training_grant_id=training_grant_id,
        retention_grant_id=retention_grant_id,
        authorization_sha256=authorization_sha256,
        retention_until=retention_until,
    )


def vaultops_finance_sft_reward(outcome: dict) -> float | None:
    """Map only an independently verified VaultOps result to positive SFT.

    Unresolved, reversed, and not-verified outcomes are excluded rather than
    treated as negative demonstrations. This mapping is deliberately limited
    to supervised fitting; it is not a GRPO reward scale.
    """
    if (not isinstance(outcome, dict)
            or outcome.get("receipt_version") != "vaultops-finance-outcome.v1"):
        raise ValueError("TITO SFT requires a VaultOps finance-outcome receipt")
    value = outcome.get("outcome")
    if not isinstance(value, str) or value not in {
        "verified", "unresolved", "reversed", "not_verified"
    }:
        raise ValueError("VaultOps finance outcome is unsupported")
    return 1.0 if value == "verified" else None


def build_tito_sft_episodes(
    manifest: TitoTrainingSourceManifest,
    payloads: dict[tuple[str, int], dict],
    *,
    resolved_outcome: dict,
    preserve_thinking: bool = True,
) -> list[dict]:
    """Group one manifest's exact turns into source-run-local verified examples."""
    study_id, separator, case_id = manifest.outcome.record_id.partition("/")
    receipt_sha256 = (
        resolved_outcome.get("digest") if isinstance(resolved_outcome, dict) else None
    )
    receipt_version = (
        resolved_outcome.get("version") if isinstance(resolved_outcome, dict) else None
    )
    if (manifest.outcome.product != "vaultops"
            or manifest.outcome.verifier_version != "vaultops-finance-outcome.v1"
            or not isinstance(resolved_outcome, dict)
            or not separator or not study_id or not case_id or "/" in case_id
            or resolved_outcome.get("record_id") != manifest.outcome.record_id
            or receipt_sha256 != manifest.outcome.verifier_receipt_sha256
            or manifest.outcome.record_digest != manifest.outcome.verifier_receipt_sha256
            or manifest.outcome.source_ref
            != f"vaultops-finance-outcome/{study_id}/{case_id}"
            or manifest.outcome.source_sha256 != receipt_sha256
            or receipt_version != manifest.outcome.verifier_version
            or resolved_outcome.get("source_family_id") != manifest.source_family_id):
        raise ValueError("VaultOps outcome receipt does not match the TITO manifest")
    reward = vaultops_finance_sft_reward({
        "receipt_version": receipt_version,
        "outcome": resolved_outcome.get("outcome"),
    })
    if reward is None:
        return []

    from packages.plane3_flywheel.lineage import episode_origin
    from packages.plane3_flywheel.sequence_stitcher import stitch_trajectory

    episodes: dict[str, list[TITOTurn]] = {}
    last_turn_index: dict[str, int] = {}
    for reference in manifest.turns:
        payload = payloads.get((reference.run_id, reference.turn_index))
        if (not isinstance(payload, dict)
                or hashlib.sha256(_canonical(payload)).hexdigest() != reference.payload_sha256
                or payload.get("run_id") != reference.run_id
                or type(payload.get("turn_index")) is not int
                or payload.get("turn_index") != reference.turn_index):
            raise ValueError("TITO turn changed before SFT episode construction")
        if reference.turn_index <= last_turn_index.get(reference.run_id, -1):
            raise ValueError("TITO turns must be ordered by turn index within each source run")
        last_turn_index[reference.run_id] = reference.turn_index
        bindings = payload.get("purpose_grant_bindings")
        if (not isinstance(bindings, list) or len(bindings) != 3
                or any(not isinstance(item, dict)
                       or not isinstance(item.get("purpose"), str)
                       or not isinstance(item.get("grant_id"), str)
                       or not isinstance(item.get("source_ref"), str)
                       or not isinstance(item.get("source_sha256"), str)
                       for item in bindings)
                or {item["purpose"] for item in bindings} != {
                    "inference", "provider_processing", "retention"
                }
                or {item["grant_id"] for item in bindings}
                != set(reference.capture_grant_ids)
                or any(item["source_ref"] != payload.get("source_ref")
                       or item["source_sha256"] != payload.get("source_sha256")
                       for item in bindings)):
            raise ValueError("TITO capture grants do not match the authorized turn")
        expected_family = (
            {
                "source_family_id": manifest.source_family_id,
                "family_registration_sha256": manifest.source_family_registration_sha256,
            }
            if manifest.source_family_id is not None
            else None
        )
        if payload.get("source_family_binding") != expected_family:
            raise ValueError("TITO capture family binding does not match its manifest")
        try:
            turn = TITOTurn.model_validate(payload)
        except (TypeError, ValueError) as exc:
            raise ValueError("TITO turn failed schema validation") from exc
        episodes.setdefault(reference.run_id, []).append(turn)

    result = []
    for run_id, turns in episodes.items():
        lineage, policy_version = episode_origin(turns)
        sequence = stitch_trajectory(turns, preserve_thinking)
        if not sequence or not any(
            any(item.action_loss_mask) for item in sequence
        ):
            raise ValueError("TITO SFT episode has no trainable action tokens")
        result.append({
            "source_kind": "tito_manifest",
            "source_id": manifest.manifest_id,
            "run_id": run_id,
            "reward": reward,
            "trajectory": sequence,
            "lineage": lineage,
            "policy_version": policy_version,
        })
    return result


def resolve_vaultops_finance_outcome(
    connection,
    manifest: TitoTrainingSourceManifest,
    *,
    finance_adjudicators: dict[str, list[str]],
    blind_reviewers: dict[str, list[str]],
) -> dict | None:
    """Resolve a current independent VaultOps receipt inside a caller transaction."""
    from packages.plane3_flywheel.purpose_consent import (
        purpose_consent_grants,
        purpose_consent_withdrawals,
        purpose_grant_intent_matches,
    )
    from packages.plane3_flywheel.vaultops_receipts import (
        _receipt_grant_bindings,
        _receipt_grant_sources_match,
        receipt_digest,
        vaultops_finance_outcome_receipts,
    )

    reference = manifest.outcome
    if (reference.product != "vaultops"
            or reference.verifier_version != "vaultops-finance-outcome.v1"
            or manifest.source_family_id is None):
        return None
    study_id, separator, case_id = reference.record_id.partition("/")
    if not separator or not study_id or not case_id or "/" in case_id:
        return None
    receipt_query = select(
        vaultops_finance_outcome_receipts.c.receipt_sha256,
        vaultops_finance_outcome_receipts.c.receipt_json,
    ).where(
        vaultops_finance_outcome_receipts.c.tenant_id == manifest.tenant_id,
        vaultops_finance_outcome_receipts.c.study_id == study_id,
        vaultops_finance_outcome_receipts.c.case_id == case_id,
    )
    study_query = select(records.c.revision, records.c.document).where(
        records.c.tenant == manifest.tenant_id,
        records.c.id == "blind-study-" + study_id,
    )
    if connection.dialect.name == "postgresql":
        receipt_query = receipt_query.with_for_update()
        study_query = study_query.with_for_update()
    study_row = connection.execute(study_query).fetchone()
    receipt_row = connection.execute(receipt_query).fetchone()
    if receipt_row is None or study_row is None:
        return None
    receipt_sha256, receipt = receipt_row[0], receipt_row[1]
    study_revision, study = study_row[0], study_row[1]
    if not isinstance(receipt, dict) or not isinstance(study, dict):
        return None
    cases = study.get("cases")
    protocol = study.get("protocol")
    case = cases.get(case_id) if isinstance(cases, dict) else None
    if not isinstance(protocol, dict) or not isinstance(case, dict):
        return None
    adjudicator = receipt.get("adjudicator")
    independent_histories = bool(cases) and all(
        isinstance(enrolled_case, dict)
        and isinstance(enrolled_case.get("history"), list)
        and all(
            isinstance(entry, dict) and entry.get("actor") != adjudicator
            for entry in enrolled_case["history"]
        )
        for enrolled_case in cases.values()
    )
    if not (
        receipt_digest(receipt) == receipt_sha256
        and receipt_sha256 == reference.record_digest
        and receipt_sha256 == reference.verifier_receipt_sha256
        and reference.source_ref == f"vaultops-finance-outcome/{study_id}/{case_id}"
        and reference.source_sha256 == receipt_sha256
        and reference.record_version == "vaultops-finance-outcome.v1"
        and receipt.get("receipt_version") == reference.verifier_version
        and receipt.get("tenant_id") == manifest.tenant_id
        and receipt.get("study_id") == study_id
        and receipt.get("case_id") == case_id
        and receipt.get("source_family_id") == manifest.source_family_id
        and receipt.get("study_revision") == study_revision
        and study.get("status") == "sealed"
        and study.get("sealed_revision") == study_revision
        and receipt.get("snapshot_sha256") == study.get("snapshot_sha256")
        and protocol.get("cohort_ref") == manifest.source_family_id
        and case.get("evidence_hash") == receipt.get("case_evidence_sha256")
        and adjudicator in finance_adjudicators.get(manifest.tenant_id, [])
        and adjudicator not in blind_reviewers.get(manifest.tenant_id, [])
        and adjudicator not in {study.get("enrolled_by"), study.get("sealed_by")}
        and independent_histories
        and manifest.outcome.source_family_member is not None
        and manifest.outcome.source_family_member.product == "vaultops"
        and manifest.outcome.source_family_member.record_id == study_id
    ):
        return None

    bindings = _receipt_grant_bindings(receipt)
    if (
        not bindings
        or not _receipt_grant_sources_match(receipt, study.get("source_bindings"))
    ):
        return None
    locked_grants = {}
    withdrawn_grant_ids = set()
    for grant_id, purpose, source_ref, source_sha256 in sorted(bindings):
        grant_query = select(purpose_consent_grants).where(
            purpose_consent_grants.c.tenant_id == manifest.tenant_id,
            purpose_consent_grants.c.grant_id == grant_id,
        )
        if connection.dialect.name == "postgresql":
            grant_query = grant_query.with_for_update()
        grant = connection.execute(grant_query).fetchone()
        if grant is not None:
            locked_grants[grant_id] = grant
        withdrawn = connection.execute(
            select(purpose_consent_withdrawals.c.grant_id).where(
                purpose_consent_withdrawals.c.tenant_id == manifest.tenant_id,
                purpose_consent_withdrawals.c.grant_id == grant_id,
            )
        ).fetchone()
        if withdrawn is not None:
            withdrawn_grant_ids.add(grant_id)

    now = datetime.now(timezone.utc)
    try:
        study_retention = datetime.fromisoformat(study["retention_until"])
    except (KeyError, TypeError, ValueError):
        return None
    if (
        study_retention.tzinfo is None
        or study_retention.utcoffset() is None
        or study_retention.astimezone(timezone.utc) <= now
    ):
        return None
    for grant_id, purpose, source_ref, source_sha256 in sorted(bindings):
        grant = locked_grants.get(grant_id)
        if (grant is None or grant_id in withdrawn_grant_ids
                or not purpose_grant_intent_matches(grant)
                or grant["purpose"] != purpose
                or grant["source_ref"] != source_ref
                or grant["source_sha256"] != source_sha256):
            return None
        try:
            expiry = datetime.fromisoformat(grant["expires_at"])
        except (TypeError, ValueError):
            return None
        if expiry.tzinfo is None or expiry.utcoffset() is None or expiry.astimezone(timezone.utc) <= now:
            return None
        if purpose == "retention":
            if expiry.astimezone(timezone.utc) < study_retention.astimezone(timezone.utc):
                return None
    return {
        "record_id": reference.record_id,
        "digest": receipt_sha256,
        "version": reference.verifier_version,
        "source_family_id": manifest.source_family_id,
        "outcome": receipt.get("outcome"),
        "adjudicator": adjudicator,
        "study_revision": study_revision,
        "snapshot_sha256": study.get("snapshot_sha256"),
        "case_evidence_sha256": case.get("evidence_hash"),
    }


class TitoTrainingSourceStore:
    """Tenant-scoped TITO sources and their durable first-use admission."""

    def __init__(self, database):
        self.database = database

    def job_binding_matches(
        self, *, tenant_id: str, job_id: str, job_document: object
    ) -> bool:
        """Compare a mutable job payload with its immutable admission digests."""
        if not isinstance(job_document, dict):
            return False
        metadata = tito_training_job_binding_metadata(job_document)
        if metadata is not None and job_document.get("job_id") != job_id:
            return False
        with self.database.connect(tenant_id) as connection:
            row = connection.execute(
                select(tito_training_job_bindings).where(
                    tito_training_job_bindings.c.tenant_id == tenant_id,
                    tito_training_job_bindings.c.job_id == job_id,
                )
            ).mappings().one_or_none()
        if metadata is None:
            return row is None
        return bool(
            row is not None
            and all(row[key] == value for key, value in metadata.items())
        )

    def register(
        self,
        manifest: TitoTrainingSourceManifest,
        *,
        created_at: datetime,
        ledger,
        verify_outcome,
        verify_outcome_in_transaction,
    ) -> None:
        """Persist a source-resolved manifest without authorizing training use.

        ``verify_outcome_in_transaction`` must resolve the exact outcome using
        the supplied write connection; preparation verification alone is not
        sufficient for persistence.
        """
        if created_at.utcoffset() is None:
            raise ValueError("created_at must include a timezone")
        if not callable(verify_outcome_in_transaction):
            raise ValueError("TITO registration requires a transaction-bound outcome verifier")
        if not self.validate_for_preparation(
            manifest,
            ledger=ledger,
            verify_outcome=verify_outcome,
            require_persisted=False,
        ):
            raise ValueError("TITO training source manifest failed preparation validation")
        tenant_id = manifest.tenant_id
        with self.database.connect(tenant_id) as connection:
            # Repeat the revocation-sensitive checks in the manifest write
            # transaction. Grant withdrawal and family withdrawal lock these
            # same identity rows, so either registration commits first and the
            # withdrawal cleanup sees it, or registration observes withdrawal.
            from packages.plane3_flywheel.purpose_consent import (
                purpose_consent_grants,
                purpose_consent_withdrawals,
                purpose_grant_intent_matches,
            )

            if manifest.source_family_id is not None:
                registration_query = select(
                    source_family_registrations.c.registration_sha256
                ).where(
                    source_family_registrations.c.tenant_id == tenant_id,
                    source_family_registrations.c.source_family_id
                    == manifest.source_family_id,
                )
                if connection.dialect.name == "postgresql":
                    registration_query = registration_query.with_for_update()
                registration_row = connection.execute(registration_query).fetchone()
                registration = registration_row[0] if registration_row else None
                withdrawal_row = connection.execute(
                    select(source_family_withdrawals.c.source_family_id).where(
                        source_family_withdrawals.c.tenant_id == tenant_id,
                        source_family_withdrawals.c.source_family_id
                        == manifest.source_family_id,
                    )
                ).fetchone()
                withdrawn = withdrawal_row[0] if withdrawal_row else None
                family_member = manifest.outcome.source_family_member
                member = connection.execute(
                    select(source_family_members).where(
                        source_family_members.c.tenant_id == tenant_id,
                        source_family_members.c.source_family_id
                        == manifest.source_family_id,
                        source_family_members.c.product == family_member.product,
                        source_family_members.c.record_id == family_member.record_id,
                    )
                ).fetchone()
                if (
                    registration != manifest.source_family_registration_sha256
                    or withdrawn is not None
                    or member is None
                    or member["record_digest"] != family_member.record_digest
                    or member["record_version"] != family_member.record_version
                    or member["source_ref"] != family_member.source_ref
                    or member["source_sha256"] != family_member.source_sha256
                ):
                    raise ValueError("TITO source family changed before manifest persistence")

            grant_requirements = {
                manifest.training_grant_id: (
                    "training",
                    manifest.manifest_id,
                    manifest.authorization_sha256,
                ),
                manifest.retention_grant_id: (
                    "retention",
                    manifest.manifest_id,
                    manifest.authorization_sha256,
                ),
            }
            for turn in manifest.turns:
                turn_query = select(tito_turns).where(
                    tito_turns.c.tenant_id == tenant_id,
                    tito_turns.c.run_id == turn.run_id,
                    tito_turns.c.turn_index == turn.turn_index,
                    tito_turns.c.purged_at.is_(None),
                )
                if connection.dialect.name == "postgresql":
                    turn_query = turn_query.with_for_update()
                turn_row = connection.execute(turn_query).fetchone()
                if (
                    turn_row is None
                    or hashlib.sha256(_canonical(turn_row["payload"])).hexdigest()
                    != turn.payload_sha256
                ):
                    raise ValueError("TITO capture changed before manifest persistence")
                payload = turn_row["payload"]
                if not isinstance(payload, dict):
                    raise ValueError("TITO capture payload is malformed")
                bindings = payload.get("purpose_grant_bindings")
                if (
                    not isinstance(bindings, list)
                    or len(bindings) != 3
                    or any(
                        not isinstance(binding, dict)
                        or not isinstance(binding.get("purpose"), str)
                        or not isinstance(binding.get("grant_id"), str)
                        for binding in bindings
                    )
                    or {
                        binding.get("purpose")
                        for binding in bindings
                        if isinstance(binding, dict)
                    }
                    != {"inference", "provider_processing", "retention"}
                    or {
                        binding.get("grant_id")
                        for binding in bindings
                        if isinstance(binding, dict)
                    }
                    != set(turn.capture_grant_ids)
                ):
                    raise ValueError(
                        "TITO capture grant bindings changed before manifest persistence"
                    )
                expected_family = (
                    {
                        "source_family_id": manifest.source_family_id,
                        "family_registration_sha256": manifest.source_family_registration_sha256,
                    }
                    if manifest.source_family_id is not None
                    else None
                )
                if payload.get("source_family_binding") != expected_family:
                    raise ValueError(
                        "TITO capture family binding changed before manifest persistence"
                    )
                for binding in bindings:
                    purpose = binding["purpose"]
                    grant_id = binding["grant_id"]
                    requirement = (
                        purpose,
                        binding.get("source_ref"),
                        binding.get("source_sha256"),
                    )
                    if (
                        grant_id in grant_requirements
                        and grant_requirements[grant_id] != requirement
                    ):
                        raise ValueError("A purpose grant cannot authorize multiple TITO bindings")
                    grant_requirements[grant_id] = requirement

            if verify_outcome_in_transaction(connection, manifest) is not True:
                raise ValueError("TITO verifier receipt changed before manifest persistence")

            grant_ids = sorted(grant_requirements)
            grant_query = select(purpose_consent_grants).where(
                purpose_consent_grants.c.tenant_id == tenant_id,
                purpose_consent_grants.c.grant_id.in_(grant_ids),
            ).order_by(purpose_consent_grants.c.grant_id)
            if connection.dialect.name == "postgresql":
                grant_query = grant_query.with_for_update()
            grants = {
                row["grant_id"]: row
                for row in connection.execute(grant_query).fetchall()
            }
            withdrawals = set(
                row[0]
                for row in connection.execute(
                    select(purpose_consent_withdrawals.c.grant_id).where(
                        purpose_consent_withdrawals.c.tenant_id == tenant_id,
                        purpose_consent_withdrawals.c.grant_id.in_(grant_ids),
                    )
                ).fetchall()
            )
            # Preparation, family/capture locking, and grant-lock waits can
            # consume time. Make the final authorization decision only after
            # all exact grants are locked, independent of created_at.
            now = datetime.now(timezone.utc)
            if manifest.retention_until.astimezone(timezone.utc) <= now:
                raise ValueError("TITO manifest retention expired before persistence")
            for grant_id, (purpose, source_ref, source_sha256) in grant_requirements.items():
                grant = grants.get(grant_id)
                if grant is None:
                    raise ValueError("TITO purpose grant is missing")
                try:
                    expires_at = datetime.fromisoformat(grant["expires_at"])
                except (KeyError, TypeError, ValueError):
                    raise ValueError("TITO purpose grant expiry is malformed") from None
                if (
                    grant_id in withdrawals
                    or not purpose_grant_intent_matches(grant)
                    or grant["purpose"] != purpose
                    or grant["source_ref"] != source_ref
                    or grant["source_sha256"] != source_sha256
                    or expires_at.tzinfo is None
                    or expires_at.utcoffset() is None
                    or expires_at.astimezone(timezone.utc) <= now
                ):
                    raise ValueError("TITO purpose grant changed before manifest persistence")
                if (
                    purpose == "retention"
                    and expires_at.astimezone(timezone.utc)
                    < manifest.retention_until.astimezone(timezone.utc)
                ):
                    raise ValueError(
                        "TITO retention grant ends before the manifest retention deadline"
                    )

            connection.execute(
                insert(tito_training_source_ids).values(
                    tenant_id=tenant_id,
                    manifest_id=manifest.manifest_id,
                    authorization_sha256=manifest.authorization_sha256,
                    created_at=created_at.isoformat(),
                )
            )
            connection.execute(
                insert(tito_training_sources).values(
                    tenant_id=tenant_id,
                    manifest_id=manifest.manifest_id,
                    authorization_sha256=manifest.authorization_sha256,
                    manifest_json=manifest.model_dump_json(),
                    training_grant_id=manifest.training_grant_id,
                    retention_grant_id=manifest.retention_grant_id,
                    retention_until=manifest.retention_until.isoformat(),
                    created_at=created_at.isoformat(),
                )
            )

    def admit_job(
        self,
        *,
        tenant_id: str,
        job_id: str,
        job_document: dict,
        manifests: tuple[TitoTrainingSourceManifest, ...] | list[TitoTrainingSourceManifest],
        receipt_retention_days: int,
        verify_outcome,
    ) -> tuple[dict, bool]:
        """Atomically bind exact TITO grants/use receipts to a first durable job row.

        The caller must pass an initial `training` or `sampling` job. The
        `verify_outcome` callback receives this transaction's connection and
        each immutable manifest, and must resolve the current verifier receipt
        from that same database transaction while locking the receipt and its
        parent study rows until commit.
        """
        if not re.fullmatch(r"[a-f0-9]{32}", job_id):
            raise ValueError("job_id must be a 32-character lowercase hex identity")
        if (not isinstance(job_document, dict)
                or job_document.get("job_id") != job_id
                or job_document.get("tenant_id") != tenant_id
                or job_document.get("status") not in {"training", "sampling"}):
            raise ValueError("initial job document has an invalid tenant, identity, or status")
        if (type(receipt_retention_days) is not int
                or not 1 <= receipt_retention_days <= 36500):
            raise ValueError("receipt retention must be between 1 and 36500 days")
        manifests = tuple(manifests)
        if (not manifests or any(manifest.tenant_id != tenant_id for manifest in manifests)
                or len({manifest.manifest_id for manifest in manifests}) != len(manifests)):
            raise ValueError("job admission requires unique manifests from this tenant")
        # Manifest-row and family locks must follow one tenant-wide order even
        # when callers present the same sources in different list order.
        manifests = tuple(sorted(
            manifests,
            key=lambda manifest: (
                manifest.source_family_id,
                manifest.manifest_id,
            ),
        ))

        # This digest is stable across retries and binds the exact initial job
        # intent to every source authorization supplied at admission.
        binding_sha256 = hashlib.sha256(_canonical({
            "format": "tito-training-job-use.v1",
            "tenant_id": tenant_id,
            "job_id": job_id,
            "job_intent": job_document,
            "manifests": [
                {
                    "manifest_id": manifest.manifest_id,
                    "authorization_sha256": manifest.authorization_sha256,
                    "training_grant_id": manifest.training_grant_id,
                    "retention_grant_id": manifest.retention_grant_id,
                    "source_family_id": manifest.source_family_id,
                    "source_family_registration_sha256": manifest.source_family_registration_sha256,
                    "turns": [
                        {
                            "run_id": turn.run_id,
                            "turn_index": turn.turn_index,
                            "payload_sha256": turn.payload_sha256,
                            "capture_grant_ids": list(turn.capture_grant_ids),
                        }
                        for turn in manifest.turns
                    ],
                    "outcome_receipt_sha256": manifest.outcome.verifier_receipt_sha256,
                }
                for manifest in manifests
            ],
        })).hexdigest()

        from packages.plane3_flywheel.purpose_consent import (
            purpose_consent_grants,
            purpose_consent_uses,
            purpose_consent_withdrawals,
            purpose_grant_intent_matches,
        )

        admitted_sources = []
        with self.database.connect(tenant_id) as connection:
            now = datetime.now(timezone.utc)
            existing = connection.execute(
                select(records.c.document).where(
                    records.c.tenant == tenant_id,
                    records.c.id == "job-" + job_id,
                )
            ).fetchone()
            if existing is not None:
                document = existing[0]
                if (not isinstance(document, dict)
                        or document.get("tito_training_binding_sha256") != binding_sha256):
                    raise ValueError("job identity is already bound to different training sources")
                registered = connection.execute(
                    select(tito_training_job_bindings).where(
                        tito_training_job_bindings.c.tenant_id == tenant_id,
                        tito_training_job_bindings.c.job_id == job_id,
                    )
                ).mappings().one_or_none()
                metadata = tito_training_job_binding_metadata(document)
                if (
                    registered is None
                    or metadata is None
                    or any(registered[key] != value for key, value in metadata.items())
                ):
                    raise ValueError("job admission identity requires owner review")
                return document, False

            for manifest in manifests:
                if manifest.retention_until.astimezone(timezone.utc) <= now:
                    raise ValueError("TITO source retention expired before job admission")
                stored_query = select(tito_training_sources).where(
                    tito_training_sources.c.tenant_id == tenant_id,
                    tito_training_sources.c.manifest_id == manifest.manifest_id,
                    tito_training_sources.c.authorization_sha256
                    == manifest.authorization_sha256,
                )
                if connection.dialect.name == "postgresql":
                    stored_query = stored_query.with_for_update()
                stored = connection.execute(stored_query).fetchone()
                if stored is None:
                    raise ValueError("TITO training manifest is missing or changed")
                current = TitoTrainingSourceManifest.model_validate_json(
                    stored["manifest_json"]
                )
                if (current != manifest
                        or stored["training_grant_id"] != manifest.training_grant_id
                        or stored["retention_grant_id"] != manifest.retention_grant_id
                        or stored["retention_until"] != manifest.retention_until.isoformat()):
                    raise ValueError("TITO training manifest differs from its registered identity")

                grant_requirements: dict[str, tuple[str, str, str]] = {}

                def bind_grant(grant_id, requirement):
                    if grant_id in grant_requirements and grant_requirements[grant_id] != requirement:
                        raise ValueError("TITO grant cannot authorize multiple bindings in one job source")
                    grant_requirements[grant_id] = requirement

                bind_grant(manifest.training_grant_id, (
                    "training", manifest.manifest_id, manifest.authorization_sha256
                ))
                bind_grant(manifest.retention_grant_id, (
                    "retention", manifest.manifest_id, manifest.authorization_sha256
                ))
                if manifest.source_family_id is not None:
                    family_query = select(
                        source_family_registrations.c.registration_sha256
                    ).where(
                        source_family_registrations.c.tenant_id == tenant_id,
                        source_family_registrations.c.source_family_id
                        == manifest.source_family_id,
                    )
                    if connection.dialect.name == "postgresql":
                        family_query = family_query.with_for_update()
                    registration = connection.execute(family_query).fetchone()
                    withdrawal = connection.execute(
                        select(source_family_withdrawals.c.source_family_id).where(
                            source_family_withdrawals.c.tenant_id == tenant_id,
                            source_family_withdrawals.c.source_family_id
                            == manifest.source_family_id,
                        )
                    ).fetchone()
                    parent = manifest.outcome.source_family_member
                    member_query = select(source_family_members).where(
                        source_family_members.c.tenant_id == tenant_id,
                        source_family_members.c.source_family_id
                        == manifest.source_family_id,
                        source_family_members.c.product == parent.product,
                        source_family_members.c.record_id == parent.record_id,
                    )
                    if connection.dialect.name == "postgresql":
                        member_query = member_query.with_for_update()
                    member = connection.execute(member_query).fetchone()
                    if (registration is None
                            or registration[0] != manifest.source_family_registration_sha256
                            or withdrawal is not None
                            or member is None
                            or member["record_digest"] != parent.record_digest
                            or member["record_version"] != parent.record_version
                            or member["source_ref"] != parent.source_ref
                            or member["source_sha256"] != parent.source_sha256):
                        raise ValueError("TITO source family changed before job admission")

                use_ids = []
                turn_digests = []
                for turn in manifest.turns:
                    turn_query = select(tito_turns).where(
                        tito_turns.c.tenant_id == tenant_id,
                        tito_turns.c.run_id == turn.run_id,
                        tito_turns.c.turn_index == turn.turn_index,
                        tito_turns.c.purged_at.is_(None),
                    )
                    if connection.dialect.name == "postgresql":
                        turn_query = turn_query.with_for_update()
                    row = connection.execute(turn_query).fetchone()
                    payload = row["payload"] if row is not None else None
                    if (not isinstance(payload, dict)
                            or hashlib.sha256(_canonical(payload)).hexdigest()
                            != turn.payload_sha256
                            or payload.get("run_id") != turn.run_id
                            or type(payload.get("turn_index")) is not int
                            or payload.get("turn_index") != turn.turn_index):
                        raise ValueError("TITO capture changed before job admission")
                    try:
                        TITOTurn.model_validate(payload)
                    except (TypeError, ValueError) as exc:
                        raise ValueError("TITO capture failed schema validation") from exc
                    bindings = payload.get("purpose_grant_bindings")
                    if (not isinstance(bindings, list) or len(bindings) != 3
                            or any(not isinstance(item, dict) for item in bindings)
                            or any(not isinstance(item.get("purpose"), str)
                                   or not isinstance(item.get("grant_id"), str)
                                   or not isinstance(item.get("source_ref"), str)
                                   or not isinstance(item.get("source_sha256"), str)
                                   for item in bindings)
                            or {item.get("purpose") for item in bindings} != {
                                "inference", "provider_processing", "retention"
                            }
                            or {item.get("grant_id") for item in bindings}
                            != set(turn.capture_grant_ids)):
                        raise ValueError("TITO capture grant binding changed before job admission")
                    expected_family = (
                        {
                            "source_family_id": manifest.source_family_id,
                            "family_registration_sha256": manifest.source_family_registration_sha256,
                        }
                        if manifest.source_family_id is not None
                        else None
                    )
                    if payload.get("source_family_binding") != expected_family:
                        raise ValueError("TITO capture family binding changed before job admission")
                    for item in bindings:
                        grant_id = item.get("grant_id")
                        requirement = (
                            item.get("purpose"), item.get("source_ref"), item.get("source_sha256")
                        )
                        if not isinstance(grant_id, str) or any(
                            not isinstance(part, str) for part in requirement
                        ) or (payload.get("source_ref") != requirement[1]
                              or payload.get("source_sha256") != requirement[2]):
                            raise ValueError("TITO capture grant cannot authorize this job binding")
                        bind_grant(grant_id, requirement)
                    turn_digests.append({
                        "run_id": turn.run_id,
                        "turn_index": turn.turn_index,
                        "payload_sha256": turn.payload_sha256,
                        "capture_grant_ids": list(turn.capture_grant_ids),
                    })

                if verify_outcome(connection, manifest) is not True:
                    raise ValueError("TITO verifier receipt changed before job admission")
                source_snapshot = hashlib.sha256(_canonical({
                    "job_binding_sha256": binding_sha256,
                    "manifest_id": manifest.manifest_id,
                    "authorization_sha256": manifest.authorization_sha256,
                    "turns": turn_digests,
                    "purpose_grants": sorted(
                        (grant_id, *requirement)
                        for grant_id, requirement in grant_requirements.items()
                    ),
                    "outcome": manifest.outcome.model_dump(mode="json"),
                    "source_family_id": manifest.source_family_id,
                    "family_registration_sha256": manifest.source_family_registration_sha256,
                })).hexdigest()
                locked_grants = {}
                withdrawn_grant_ids = set()
                for grant_id in sorted(grant_requirements):
                    grant_query = select(purpose_consent_grants).where(
                        purpose_consent_grants.c.tenant_id == tenant_id,
                        purpose_consent_grants.c.grant_id == grant_id,
                    )
                    if connection.dialect.name == "postgresql":
                        grant_query = grant_query.with_for_update()
                    grant = connection.execute(grant_query).fetchone()
                    if grant is not None:
                        locked_grants[grant_id] = grant
                    withdrawn = connection.execute(
                        select(purpose_consent_withdrawals.c.grant_id).where(
                            purpose_consent_withdrawals.c.tenant_id == tenant_id,
                            purpose_consent_withdrawals.c.grant_id == grant_id,
                        )
                    ).fetchone()
                    if withdrawn is not None:
                        withdrawn_grant_ids.add(grant_id)

                # Outcome verification and grant-lock waits may have consumed
                # time. Use one current timestamp after all grant rows are
                # locked for both expiry decisions and durable use receipts.
                now = datetime.now(timezone.utc)
                if manifest.retention_until.astimezone(timezone.utc) <= now:
                    raise ValueError("TITO source retention expired before job admission")
                use_deadline = now + timedelta(days=receipt_retention_days)
                for grant_id in sorted(grant_requirements):
                    requirement = grant_requirements[grant_id]
                    grant = locked_grants.get(grant_id)
                    if grant is None:
                        raise ValueError("TITO purpose grant is missing before job admission")
                    try:
                        expiry = datetime.fromisoformat(grant["expires_at"])
                    except (TypeError, ValueError) as exc:
                        raise ValueError("TITO purpose grant expiry is malformed") from exc
                    if (grant_id in withdrawn_grant_ids
                            or not purpose_grant_intent_matches(grant)
                            or (grant["purpose"], grant["source_ref"], grant["source_sha256"])
                            != requirement
                            or expiry.tzinfo is None or expiry.utcoffset() is None
                            or expiry.astimezone(timezone.utc) <= now):
                        raise ValueError("TITO purpose grant is inactive or changed before job admission")
                    if (requirement[0] == "retention"
                            and expiry.astimezone(timezone.utc)
                            < manifest.retention_until.astimezone(timezone.utc)):
                        raise ValueError("TITO retention grant ends before the source retention deadline")
                    receipt_until = min(
                        use_deadline, manifest.retention_until.astimezone(timezone.utc)
                    )
                    use_id = uuid4().hex
                    connection.execute(
                        insert(purpose_consent_uses).values(
                            tenant_id=tenant_id,
                            use_id=use_id,
                            grant_id=grant_id,
                            source_family_id=manifest.source_family_id,
                            operation="training.tito_manifest",
                            snapshot_sha256=source_snapshot,
                            authorized_at=now.isoformat(),
                            retention_until=receipt_until.isoformat(),
                        )
                    )
                    use_ids.append(use_id)
                admitted_sources.append({
                    "source_kind": "tito_manifest",
                    "source_id": manifest.manifest_id,
                    "run_id": manifest.manifest_id,
                    "manifest_id": manifest.manifest_id,
                    "authorization_sha256": manifest.authorization_sha256,
                    "source_sha256": manifest.authorization_sha256,
                    "source_family_id": manifest.source_family_id,
                    "source_family_registration_sha256": manifest.source_family_registration_sha256,
                    "turns": turn_digests,
                    "capture_grant_ids": sorted({
                        grant_id
                        for turn in turn_digests
                        for grant_id in turn["capture_grant_ids"]
                    }),
                    "outcome_receipt_sha256": manifest.outcome.verifier_receipt_sha256,
                    "training_grant_id": manifest.training_grant_id,
                    "retention_grant_id": manifest.retention_grant_id,
                    "training_use_snapshot_sha256": source_snapshot,
                    "purpose_use_receipt_ids": use_ids,
                })

            document = dict(job_document)
            document["training_use_authorized_at"] = now.isoformat()
            document["tito_training_binding_sha256"] = binding_sha256
            document["tito_training_use"] = {
                "format": "tito-training-job-use.v1",
                "binding_sha256": binding_sha256,
                "sources": admitted_sources,
            }
            original_sources = document.get("source_manifest")
            if not isinstance(original_sources, list):
                raise ValueError("initial job must contain its exact source manifest")
            source_entries = [dict(source) for source in original_sources]
            for admitted in admitted_sources:
                matches = [
                    source for source in source_entries
                    if source.get("source_kind") == "tito_manifest"
                    and source.get("manifest_id") == admitted["manifest_id"]
                    and source.get("source_sha256") == admitted["authorization_sha256"]
                ]
                if len(matches) != 1:
                    raise ValueError("initial job source manifest differs from TITO admission")
                matches[0].update({
                    "training_use_snapshot_sha256": admitted["training_use_snapshot_sha256"],
                    "purpose_use_receipt_ids": admitted["purpose_use_receipt_ids"],
                })
            document["source_manifest"] = source_entries
            metadata = tito_training_job_binding_metadata(document)
            if metadata is None:
                raise ValueError("TITO training job binding could not be sealed")
            connection.execute(
                insert(tito_training_job_bindings).values(
                    tenant_id=tenant_id,
                    job_id=job_id,
                    **metadata,
                    created_at=now.isoformat(),
                )
            )
            connection.execute(
                insert(records).values(
                    tenant=tenant_id,
                    id="job-" + job_id,
                    revision=0,
                    document=document,
                )
            )
        return document, True

    def get(self, *, tenant_id: str, manifest_id: str) -> TitoTrainingSourceManifest | None:
        """Read an immutable manifest by exact tenant identity; callers must reauthorize use."""
        with self.database.connect(tenant_id) as connection:
            row = connection.execute(
                select(*self._storage_row_columns()).where(
                    tito_training_sources.c.tenant_id == tenant_id,
                    tito_training_sources.c.manifest_id == manifest_id,
                )
            ).fetchone()
        if row is None:
            return None
        manifest = self._validated_storage_row(row, tenant_id=tenant_id)
        if manifest is None:
            raise TitoTrainingManifestIntegrityError(
                "stored TITO manifest does not match its immutable row identity"
            )
        return manifest

    def validate_for_preparation(
        self,
        manifest: TitoTrainingSourceManifest,
        *,
        ledger,
        verify_outcome,
        verify_outcome_in_transaction=None,
        require_persisted: bool = True,
    ) -> bool:
        """Resolve exact local sources and grants before a caller prepares a job.

        This is a point-in-time preparation check only. Training dispatch and
        checkpoint publication must repeat the checks in their own transaction.
        ``verify_outcome`` validates the referenced verifier receipt. When
        supplied, ``verify_outcome_in_transaction`` repeats that check on the
        same connection as turn and family validation.
        """
        now = datetime.now(timezone.utc)
        retention_deadline = manifest.retention_until.astimezone(timezone.utc)
        if retention_deadline <= now:
            return False

        def grant_expiry_is_current(grant, *, must_cover_retention=False):
            try:
                expiry = datetime.fromisoformat(grant["expires_at"])
            except (KeyError, TypeError, ValueError):
                return False
            if expiry.tzinfo is None or expiry.utcoffset() is None:
                return False
            expiry = expiry.astimezone(timezone.utc)
            return expiry > now and (
                not must_cover_retention or expiry >= retention_deadline
            )

        if require_persisted:
            try:
                persisted = self.get(
                    tenant_id=manifest.tenant_id, manifest_id=manifest.manifest_id
                )
            except Exception:
                return False
            if persisted != manifest:
                return False
        for purpose, grant_id in (
            ("training", manifest.training_grant_id),
            ("retention", manifest.retention_grant_id),
        ):
            try:
                grant = ledger.get(manifest.tenant_id, grant_id)
            except Exception:
                return False
            if (
                not isinstance(grant, dict)
                or grant.get("status") != "active"
                or grant.get("purpose") != purpose
                or grant.get("source_ref") != manifest.manifest_id
                or grant.get("source_sha256") != manifest.authorization_sha256
                or not grant_expiry_is_current(
                    grant, must_cover_retention=purpose == "retention"
                )
            ):
                return False
        with self.database.connect(manifest.tenant_id) as connection:
            if verify_outcome_in_transaction is not None:
                from packages.plane3_flywheel.purpose_consent import (
                    purpose_consent_grants,
                    purpose_consent_withdrawals,
                    purpose_grant_intent_matches,
                )

            if require_persisted and verify_outcome_in_transaction is not None:
                persisted_query = select(*self._storage_row_columns()).where(
                    tito_training_sources.c.tenant_id == manifest.tenant_id,
                    tito_training_sources.c.manifest_id == manifest.manifest_id,
                )
                if connection.dialect.name == "postgresql":
                    persisted_query = persisted_query.with_for_update()
                persisted_row = connection.execute(persisted_query).fetchone()
                persisted = (
                    self._validated_storage_row(
                        persisted_row, tenant_id=manifest.tenant_id
                    )
                    if persisted_row is not None
                    else None
                )
                if persisted != manifest:
                    return False
            grant_requirements = {
                manifest.training_grant_id: (
                    "training", manifest.manifest_id, manifest.authorization_sha256
                ),
                manifest.retention_grant_id: (
                    "retention", manifest.manifest_id, manifest.authorization_sha256
                ),
            }
            for turn in manifest.turns:
                turn_query = select(tito_turns.c.payload).where(
                        tito_turns.c.tenant_id == manifest.tenant_id,
                        tito_turns.c.run_id == turn.run_id,
                        tito_turns.c.turn_index == turn.turn_index,
                        tito_turns.c.purged_at.is_(None),
                    )
                if (
                    verify_outcome_in_transaction is not None
                    and connection.dialect.name == "postgresql"
                ):
                    turn_query = turn_query.with_for_update()
                row = connection.execute(turn_query).fetchone()
                if row is None or hashlib.sha256(_canonical(row[0])).hexdigest() != turn.payload_sha256:
                    return False
                payload = row[0]
                if not isinstance(payload, dict):
                    return False
                if (
                    payload.get("run_id") != turn.run_id
                    or type(payload.get("turn_index")) is not int
                    or payload.get("turn_index") != turn.turn_index
                ):
                    return False
                try:
                    TITOTurn.model_validate(payload)
                except (TypeError, ValueError):
                    return False
                bindings = payload.get("purpose_grant_bindings")
                if not isinstance(bindings, list) or len(bindings) != 3:
                    return False
                if any(
                    not isinstance(binding, dict)
                    or not isinstance(binding.get("purpose"), str)
                    or not isinstance(binding.get("grant_id"), str)
                    for binding in bindings
                ):
                    return False
                if {binding.get("purpose") for binding in bindings if isinstance(binding, dict)} != {
                    "inference", "provider_processing", "retention"
                }:
                    return False
                if {
                    binding.get("grant_id")
                    for binding in bindings
                    if isinstance(binding, dict)
                } != set(turn.capture_grant_ids):
                    return False
                for capture_binding in bindings:
                    if not isinstance(capture_binding, dict):
                        return False
                    capture_grant_id = capture_binding.get("grant_id")
                    capture_requirement = (
                        capture_binding.get("purpose"),
                        capture_binding.get("source_ref"),
                        capture_binding.get("source_sha256"),
                    )
                    if (
                        not isinstance(capture_grant_id, str)
                        or any(not isinstance(value, str) for value in capture_requirement)
                        or (
                            capture_grant_id in grant_requirements
                            and grant_requirements[capture_grant_id] != capture_requirement
                        )
                    ):
                        return False
                    grant_requirements[capture_grant_id] = capture_requirement
                    try:
                        capture_grant = ledger.get(
                            manifest.tenant_id, capture_binding.get("grant_id", "")
                        )
                    except Exception:
                        return False
                    if (
                        capture_grant is None
                        or capture_grant.get("status") != "active"
                        or capture_grant.get("purpose") != capture_binding.get("purpose")
                        or capture_grant.get("source_ref") != capture_binding.get("source_ref")
                        or capture_grant.get("source_sha256") != capture_binding.get("source_sha256")
                        or not grant_expiry_is_current(
                            capture_grant,
                            must_cover_retention=(
                                capture_binding.get("purpose") == "retention"
                            ),
                        )
                        or payload.get("source_ref") != capture_binding.get("source_ref")
                        or payload.get("source_sha256") != capture_binding.get("source_sha256")
                    ):
                        return False
                family_binding = payload.get("source_family_binding")
                expected_family = (
                    {
                        "source_family_id": manifest.source_family_id,
                        "family_registration_sha256": manifest.source_family_registration_sha256,
                    }
                    if manifest.source_family_id is not None
                    else None
                )
                if family_binding != expected_family:
                    return False
            if manifest.source_family_id is not None:
                outcome = manifest.outcome
                family_member = outcome.source_family_member
                if family_member is None:
                    return False
                registration_query = select(
                    source_family_registrations.c.registration_sha256
                ).where(
                        source_family_registrations.c.tenant_id == manifest.tenant_id,
                        source_family_registrations.c.source_family_id == manifest.source_family_id,
                    )
                if (
                    verify_outcome_in_transaction is not None
                    and connection.dialect.name == "postgresql"
                ):
                    registration_query = registration_query.with_for_update()
                registration = connection.execute(registration_query).fetchone()
                withdrawn = connection.execute(
                    select(source_family_withdrawals.c.source_family_id).where(
                        source_family_withdrawals.c.tenant_id == manifest.tenant_id,
                        source_family_withdrawals.c.source_family_id == manifest.source_family_id,
                    )
                ).fetchone()
                member_query = select(source_family_members).where(
                        source_family_members.c.tenant_id == manifest.tenant_id,
                        source_family_members.c.source_family_id == manifest.source_family_id,
                        source_family_members.c.product == family_member.product,
                        source_family_members.c.record_id == family_member.record_id,
                    )
                if (
                    verify_outcome_in_transaction is not None
                    and connection.dialect.name == "postgresql"
                ):
                    member_query = member_query.with_for_update()
                member = connection.execute(member_query).fetchone()
                if (
                    registration is None
                    or registration[0] != manifest.source_family_registration_sha256
                    or withdrawn is not None
                    or member is None
                    or member["record_digest"] != family_member.record_digest
                    or member["record_version"] != family_member.record_version
                    or member["source_ref"] != family_member.source_ref
                    or member["source_sha256"] != family_member.source_sha256
                ):
                    return False
            if verify_outcome_in_transaction is not None:
                try:
                    if verify_outcome_in_transaction(connection, manifest) is not True:
                        return False
                except Exception:
                    return False
                grant_ids = sorted(grant_requirements)
                grant_query = select(purpose_consent_grants).where(
                    purpose_consent_grants.c.tenant_id == manifest.tenant_id,
                    purpose_consent_grants.c.grant_id.in_(grant_ids),
                ).order_by(purpose_consent_grants.c.grant_id)
                if connection.dialect.name == "postgresql":
                    grant_query = grant_query.with_for_update()
                grants = {
                    row["grant_id"]: row
                    for row in connection.execute(grant_query).fetchall()
                }
                withdrawals = set(
                    row[0]
                    for row in connection.execute(
                        select(purpose_consent_withdrawals.c.grant_id).where(
                            purpose_consent_withdrawals.c.tenant_id == manifest.tenant_id,
                            purpose_consent_withdrawals.c.grant_id.in_(grant_ids),
                        )
                    ).fetchall()
                )
                # Outcome grants were locked before the manifest grants to
                # preserve the product-adapter lock order. Recheck outcome
                # currentness after any wait on manifest-grant locks.
                try:
                    if verify_outcome_in_transaction(connection, manifest) is not True:
                        return False
                except Exception:
                    return False
                authorized_at = datetime.now(timezone.utc)
                if retention_deadline <= authorized_at:
                    return False
                for grant_id, requirement in grant_requirements.items():
                    grant = grants.get(grant_id)
                    if (
                        grant is None
                        or grant_id in withdrawals
                        or not purpose_grant_intent_matches(grant)
                        or (grant["purpose"], grant["source_ref"], grant["source_sha256"])
                        != requirement
                    ):
                        return False
                    try:
                        expiry = datetime.fromisoformat(grant["expires_at"])
                    except (KeyError, TypeError, ValueError):
                        return False
                    if (
                        expiry.tzinfo is None
                        or expiry.utcoffset() is None
                        or expiry.astimezone(timezone.utc) <= authorized_at
                        or (
                            requirement[0] == "retention"
                            and expiry.astimezone(timezone.utc) < retention_deadline
                        )
                    ):
                        return False
                return True
        try:
            return bool(verify_outcome(manifest.outcome))
        except Exception:
            return False

    def purge(
        self,
        *,
        tenant_id: str,
        manifest_id: str,
        reason: str,
        purged_at: datetime,
    ) -> bool:
        """Atomically remove manifest payload and retain a digest-only tombstone."""
        if not reason or len(reason) > 64:
            raise ValueError("reason must be non-empty and at most 64 chars")
        if purged_at.utcoffset() is None:
            raise ValueError("purged_at must include a timezone")
        with self.database.connect(tenant_id) as connection:
            query = select(*self._storage_row_columns()).where(
                tito_training_sources.c.tenant_id == tenant_id,
                tito_training_sources.c.manifest_id == manifest_id,
            )
            if connection.dialect.name == "postgresql":
                query = query.with_for_update()
            row = connection.execute(query).fetchone()
            if row is None:
                return False
            if self._validated_storage_row(row, tenant_id=tenant_id) is None:
                raise TitoTrainingManifestIntegrityError(
                    "stored TITO manifest does not match its immutable row identity"
                )
            digest = row[1]
            connection.execute(
                insert(tito_training_source_tombstones).values(
                    tenant_id=tenant_id,
                    manifest_id=manifest_id,
                    authorization_sha256=digest,
                    purge_reason=reason,
                    purged_at=purged_at.isoformat(),
                )
            )
            connection.execute(
                delete(tito_training_sources).where(
                    tito_training_sources.c.tenant_id == tenant_id,
                    tito_training_sources.c.manifest_id == manifest_id,
                )
            )
        return True

    def purge_for_grant(self, *, tenant_id: str, grant_id: str, purged_at: datetime) -> dict:
        """Purge manifests that name a grant directly or through an exact TITO turn."""
        return self._purge_matching(
            tenant_id=tenant_id,
            purged_at=purged_at,
            reason="purpose_grant_withdrawn",
            grant_id=grant_id,
        )

    def purge_for_source_family(
        self, *, tenant_id: str, source_family_id: str, purged_at: datetime
    ) -> dict:
        """Purge manifests bound to a withdrawn family, including their turns."""
        return self._purge_matching(
            tenant_id=tenant_id,
            purged_at=purged_at,
            reason="source_family_withdrawn",
            source_family_id=source_family_id,
        )

    @staticmethod
    def _validated_storage_row(row, *, tenant_id: str):
        """Parse a stored manifest only when its payload matches indexed identity."""
        try:
            manifest = TitoTrainingSourceManifest.model_validate_json(row[2])
        except Exception:
            return None
        if (
            manifest.tenant_id != tenant_id
            or manifest.manifest_id != row[0]
            or manifest.authorization_sha256 != row[1]
            or manifest.training_grant_id != row[3]
            or manifest.retention_grant_id != row[4]
            or manifest.retention_until.isoformat() != row[5]
        ):
            return None
        return manifest

    @staticmethod
    def _storage_row_columns():
        return (
            tito_training_sources.c.manifest_id,
            tito_training_sources.c.authorization_sha256,
            tito_training_sources.c.manifest_json,
            tito_training_sources.c.training_grant_id,
            tito_training_sources.c.retention_grant_id,
            tito_training_sources.c.retention_until,
        )

    def purge_expired(self, *, tenant_id: str, now: datetime, apply: bool) -> dict:
        """Dry-run or purge manifests whose approved retention deadline elapsed."""
        if now.utcoffset() is None:
            raise ValueError("now must include a timezone")
        now = now.astimezone(timezone.utc)
        matched = []
        needs_review = 0
        review_ids = []
        purged_ids = []
        with self.database.connect(tenant_id) as connection:
            rows = connection.execute(
                select(
                    *self._storage_row_columns(),
                ).where(tito_training_sources.c.tenant_id == tenant_id)
            ).fetchall()
            for row in rows:
                manifest = self._validated_storage_row(row, tenant_id=tenant_id)
                if manifest is None:
                    needs_review += 1
                    review_ids.append(row[0])
                    continue
                if manifest.retention_until.astimezone(timezone.utc) <= now:
                    matched.append((row[0], row[1]))
            if apply:
                for manifest_id, authorization_sha256 in matched:
                    connection.execute(
                        insert(tito_training_source_tombstones).values(
                            tenant_id=tenant_id,
                            manifest_id=manifest_id,
                            authorization_sha256=authorization_sha256,
                            purge_reason="retention_expired",
                            purged_at=now.isoformat(),
                        )
                    )
                    result = connection.execute(
                        delete(tito_training_sources).where(
                            tito_training_sources.c.tenant_id == tenant_id,
                            tito_training_sources.c.manifest_id == manifest_id,
                            tito_training_sources.c.authorization_sha256
                            == authorization_sha256,
                        )
                    )
                    if result.rowcount != 1:
                        raise RuntimeError(
                            "TITO manifest changed during retention purge"
                        )
                    purged_ids.append(manifest_id)
        return {
            "status": "review_required" if needs_review else "complete",
            "purged_count": len(purged_ids),
            "eligible_count": len(matched),
            "needs_review_count": needs_review,
            "candidate_manifest_ids_sha256": _manifest_ids_digest(
                tenant_id, (manifest_id for manifest_id, _digest in matched)
            ),
            "purged_manifest_ids_sha256": _manifest_ids_digest(
                tenant_id, purged_ids
            ),
            "review_manifest_ids_sha256": _manifest_ids_digest(
                tenant_id, review_ids
            ),
            "mode": "apply" if apply else "dry_run",
        }

    def purge_for_inactive_grants(
        self, *, tenant_id: str, ledger, now: datetime, apply: bool
    ) -> dict:
        """Purge a manifest when any capture, training, or retention grant is inactive."""
        if now.utcoffset() is None:
            raise ValueError("now must include a timezone")
        now = now.astimezone(timezone.utc)
        with self.database.connect(tenant_id) as connection:
            rows = connection.execute(
                select(
                    *self._storage_row_columns(),
                ).where(tito_training_sources.c.tenant_id == tenant_id)
            ).fetchall()
        matches = []
        needs_review = 0
        review_ids = []
        purged_ids = []
        for row in rows:
            manifest = self._validated_storage_row(row, tenant_id=tenant_id)
            if manifest is None:
                needs_review += 1
                review_ids.append(row[0])
                continue
            expected_manifest_grants = {
                manifest.training_grant_id: (
                    "training", manifest.manifest_id, manifest.authorization_sha256
                ),
                manifest.retention_grant_id: (
                    "retention", manifest.manifest_id, manifest.authorization_sha256
                ),
            }
            if len(expected_manifest_grants) != 2:
                needs_review += 1
                continue
            expected_capture_grants = {}
            capture_binding_unavailable = False
            binding_inconsistent = False
            for turn in manifest.turns:
                with self.database.connect(tenant_id) as connection:
                    turn_row = connection.execute(
                        select(tito_turns.c.payload, tito_turns.c.purged_at).where(
                            tito_turns.c.tenant_id == tenant_id,
                            tito_turns.c.run_id == turn.run_id,
                            tito_turns.c.turn_index == turn.turn_index,
                        )
                    ).fetchone()
                if turn_row is None:
                    capture_binding_unavailable = True
                    continue
                if turn_row[1] is not None:
                    # A tombstoned capture is an expected retention state. Its
                    # exact source tuple was bound before payload deletion and
                    # the immutable manifest still names its capture grants.
                    continue
                payload = turn_row[0]
                if (
                    not isinstance(payload, dict)
                    or payload.get("run_id") != turn.run_id
                    or type(payload.get("turn_index")) is not int
                    or payload.get("turn_index") != turn.turn_index
                    or hashlib.sha256(_canonical(payload)).hexdigest()
                    != turn.payload_sha256
                ):
                    binding_inconsistent = True
                    continue
                try:
                    TITOTurn.model_validate(payload)
                except (TypeError, ValueError):
                    binding_inconsistent = True
                    continue
                bindings = payload.get("purpose_grant_bindings")
                base_fields = {"purpose", "grant_id", "source_ref", "source_sha256"}
                family_fields = base_fields | {
                    "source_family_id", "family_registration_sha256"
                }
                shapes = (
                    {frozenset(item) for item in bindings if isinstance(item, dict)}
                    if isinstance(bindings, list)
                    else set()
                )
                if (
                    not isinstance(bindings, list)
                    or len(bindings) != 3
                    or any(
                        not isinstance(item, dict)
                        or not isinstance(item.get("purpose"), str)
                        or not isinstance(item.get("grant_id"), str)
                        or not isinstance(item.get("source_ref"), str)
                        or not isinstance(item.get("source_sha256"), str)
                        for item in bindings
                    )
                    or shapes not in (
                        {frozenset(base_fields)},
                        {frozenset(family_fields)},
                    )
                    or {item.get("purpose") for item in bindings
                        if isinstance(item, dict)}
                    != {"inference", "provider_processing", "retention"}
                    or {item.get("grant_id") for item in bindings
                        if isinstance(item, dict)}
                    != set(turn.capture_grant_ids)
                    or any(
                        not isinstance(item, dict)
                        or not isinstance(item.get("source_ref"), str)
                        or not item.get("source_ref")
                        or not isinstance(item.get("source_sha256"), str)
                        or len(item.get("source_sha256", "")) != 64
                        or any(
                            char not in "0123456789abcdef"
                            for char in item.get("source_sha256", "")
                        )
                        or item.get("source_ref") != payload.get("source_ref")
                        or item.get("source_sha256") != payload.get("source_sha256")
                        or (
                            shapes == {frozenset(family_fields)}
                            and (
                                not isinstance(item.get("source_family_id"), str)
                                or not item.get("source_family_id")
                                or not isinstance(
                                    item.get("family_registration_sha256"), str
                                )
                                or len(item.get("family_registration_sha256", "")) != 64
                                or any(
                                    char not in "0123456789abcdef"
                                    for char in item.get(
                                        "family_registration_sha256", ""
                                    )
                                )
                                or manifest.source_family_id is None
                                or item.get("source_family_id")
                                != manifest.source_family_id
                                or item.get("family_registration_sha256")
                                != manifest.source_family_registration_sha256
                            )
                        )
                        for item in bindings
                    )
                ):
                    binding_inconsistent = True
                    continue
                expected_family = (
                    {
                        "source_family_id": manifest.source_family_id,
                        "family_registration_sha256": manifest.source_family_registration_sha256,
                    }
                    if manifest.source_family_id is not None
                    else None
                )
                if payload.get("source_family_binding") != expected_family:
                    binding_inconsistent = True
                    continue
                for binding in bindings:
                    grant_id = binding["grant_id"]
                    expected = (
                        binding["purpose"],
                        binding["source_ref"],
                        binding["source_sha256"],
                    )
                    if (grant_id in expected_capture_grants
                            and expected_capture_grants[grant_id] != expected):
                        binding_inconsistent = True
                    expected_capture_grants[grant_id] = expected
            all_capture_grant_ids = {
                grant_id for turn in manifest.turns for grant_id in turn.capture_grant_ids
            }
            for grant_id, expected in expected_capture_grants.items():
                if (grant_id in expected_manifest_grants
                        and expected_manifest_grants[grant_id] != expected):
                    binding_inconsistent = True
            grant_ids = set(expected_manifest_grants) | all_capture_grant_ids
            inactive = False
            if not set(expected_capture_grants).issubset(all_capture_grant_ids):
                binding_inconsistent = True
            for grant_id in sorted(grant_ids):
                grant = ledger.get(tenant_id, grant_id)
                if grant is None or grant.get("status") != "active":
                    inactive = True
                    continue
                expected_binding = expected_manifest_grants.get(
                    grant_id, expected_capture_grants.get(grant_id)
                )
                if expected_binding is not None and (
                    grant.get("purpose"), grant.get("source_ref"),
                    grant.get("source_sha256"),
                ) != expected_binding:
                    binding_inconsistent = True
                    continue
                try:
                    expiry = datetime.fromisoformat(grant["expires_at"])
                    if expiry.utcoffset() is None or expiry.astimezone(timezone.utc) <= now:
                        inactive = True
                        continue
                    if (grant_id == manifest.retention_grant_id
                            and expiry.astimezone(timezone.utc)
                            < manifest.retention_until.astimezone(timezone.utc)):
                        inactive = True
                except (KeyError, TypeError, ValueError):
                    inactive = True
            if binding_inconsistent:
                needs_review += 1
                review_ids.append(row[0])
                continue
            if capture_binding_unavailable and not inactive:
                needs_review += 1
                review_ids.append(row[0])
                continue
            if inactive:
                matches.append((row[0], row[1]))
        purged = 0
        if apply:
            with self.database.connect(tenant_id) as connection:
                for manifest_id, authorization_sha256 in matches:
                    connection.execute(
                        insert(tito_training_source_tombstones).values(
                            tenant_id=tenant_id,
                            manifest_id=manifest_id,
                            authorization_sha256=authorization_sha256,
                            purge_reason="purpose_grant_inactive",
                            purged_at=now.isoformat(),
                        )
                    )
                    result = connection.execute(
                        delete(tito_training_sources).where(
                            tito_training_sources.c.tenant_id == tenant_id,
                            tito_training_sources.c.manifest_id == manifest_id,
                            tito_training_sources.c.authorization_sha256 == authorization_sha256,
                        )
                    )
                    if result.rowcount != 1:
                        raise RuntimeError(
                            "TITO manifest changed during inactive-grant purge"
                        )
                    purged += 1
                    purged_ids.append(manifest_id)
        return {
            "status": "review_required" if needs_review else "complete",
            "purged_count": purged,
            "eligible_count": len(matches),
            "needs_review_count": needs_review,
            "candidate_manifest_ids_sha256": _manifest_ids_digest(
                tenant_id, (manifest_id for manifest_id, _digest in matches)
            ),
            "purged_manifest_ids_sha256": _manifest_ids_digest(
                tenant_id, purged_ids
            ),
            "review_manifest_ids_sha256": _manifest_ids_digest(
                tenant_id, review_ids
            ),
            "mode": "apply" if apply else "dry_run",
        }

    def _purge_matching(
        self,
        *,
        tenant_id: str,
        purged_at: datetime,
        reason: str,
        grant_id: str | None = None,
        source_family_id: str | None = None,
    ) -> dict:
        if purged_at.utcoffset() is None:
            raise ValueError("purged_at must include a timezone")
        if (grant_id is None) == (source_family_id is None):
            raise ValueError("provide exactly one grant or source-family selector")
        with self.database.connect(tenant_id) as connection:
            rows = connection.execute(
                select(
                    *self._storage_row_columns(),
                ).where(tito_training_sources.c.tenant_id == tenant_id)
            ).fetchall()
            matched = []
            needs_review = 0
            review_ids = []
            purged_ids = []
            for row in rows:
                manifest = self._validated_storage_row(row, tenant_id=tenant_id)
                if manifest is None:
                    needs_review += 1
                    review_ids.append(row[0])
                    continue
                is_match = (
                    manifest.training_grant_id == grant_id
                    or manifest.retention_grant_id == grant_id
                    if grant_id is not None
                    else manifest.source_family_id == source_family_id
                )
                if not is_match and grant_id is not None:
                    is_match = any(
                        grant_id in turn.capture_grant_ids for turn in manifest.turns
                    )
                if is_match:
                    matched.append((row[0], row[1]))
            for manifest_id, authorization_sha256 in matched:
                connection.execute(
                    insert(tito_training_source_tombstones).values(
                        tenant_id=tenant_id,
                        manifest_id=manifest_id,
                        authorization_sha256=authorization_sha256,
                        purge_reason=reason,
                        purged_at=purged_at.isoformat(),
                    )
                )
                result = connection.execute(
                    delete(tito_training_sources).where(
                        tito_training_sources.c.tenant_id == tenant_id,
                        tito_training_sources.c.manifest_id == manifest_id,
                        tito_training_sources.c.authorization_sha256
                        == authorization_sha256,
                    )
                )
                if result.rowcount != 1:
                    raise RuntimeError("TITO manifest changed during withdrawal purge")
                purged_ids.append(manifest_id)
        return {
            "purged_count": len(purged_ids),
            "needs_review_count": needs_review,
            "candidate_manifest_ids_sha256": _manifest_ids_digest(
                tenant_id, (manifest_id for manifest_id, _digest in matched)
            ),
            "purged_manifest_ids_sha256": _manifest_ids_digest(
                tenant_id, purged_ids
            ),
            "review_manifest_ids_sha256": _manifest_ids_digest(
                tenant_id, review_ids
            ),
        }
