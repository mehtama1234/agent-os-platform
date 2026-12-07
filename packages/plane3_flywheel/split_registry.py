"""Deterministic, source-family grouped split manifests for flywheel studies."""

from __future__ import annotations

from hashlib import sha256
import json
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .trajectory_manifest import TrajectoryManifest


class GroupedSplit(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["grouped-split.v2"] = "grouped-split.v2"
    tenant_id: str = Field(min_length=1, max_length=256)
    split_id: str = Field(min_length=1, max_length=256)
    train_trajectory_ids: tuple[str, ...] = Field(min_length=1)
    holdout_trajectory_ids: tuple[str, ...] = Field(min_length=1)
    train_source_families: tuple[str, ...] = Field(min_length=1)
    holdout_source_families: tuple[str, ...] = Field(min_length=1)
    trajectory_manifest_sha256: dict[str, str] = Field(min_length=2, max_length=500)
    manifest_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")

    @model_validator(mode="after")
    def disjoint_assignments(self):
        if set(self.train_trajectory_ids) & set(self.holdout_trajectory_ids):
            raise ValueError("trajectory cannot appear in both split partitions")
        if set(self.train_source_families) & set(self.holdout_source_families):
            raise ValueError("source family cannot appear in both split partitions")
        if len(set(self.train_trajectory_ids)) != len(self.train_trajectory_ids):
            raise ValueError("train trajectory IDs must be unique")
        if len(set(self.holdout_trajectory_ids)) != len(self.holdout_trajectory_ids):
            raise ValueError("holdout trajectory IDs must be unique")
        expected_ids = set(self.train_trajectory_ids) | set(self.holdout_trajectory_ids)
        if set(self.trajectory_manifest_sha256) != expected_ids:
            raise ValueError("split must bind every trajectory to its manifest digest")
        if any(
            not isinstance(value, str) or len(value) != 64
            or any(char not in "0123456789abcdef" for char in value)
            for value in self.trajectory_manifest_sha256.values()
        ):
            raise ValueError("trajectory manifest digests must be lowercase SHA-256 values")
        return self


class FreezeSplitRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tenant_id: str = Field(min_length=1, max_length=256)
    split_id: str = Field(min_length=1, max_length=256)
    trajectory_ids: list[str] = Field(min_length=2, max_length=500)
    holdout_source_families: list[str] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def require_unique_inputs(self):
        if len(set(self.trajectory_ids)) != len(self.trajectory_ids):
            raise ValueError("trajectory IDs must be unique")
        if len(set(self.holdout_source_families)) != len(self.holdout_source_families):
            raise ValueError("holdout source families must be unique")
        return self


def _split_manifest_checksum(
    *,
    tenant_id: str,
    split_id: str,
    assignments: dict[str, str],
    source_families: set[str],
    trajectory_manifest_sha256: dict[str, str],
) -> str:
    canonical = json.dumps(
        {
            "schema_version": "grouped-split.v2",
            "tenant_id": tenant_id,
            "split_id": split_id,
            "assignments": dict(sorted(assignments.items())),
            "source_families": sorted(source_families),
            "trajectory_manifest_sha256": dict(sorted(trajectory_manifest_sha256.items())),
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode()
    return sha256(canonical).hexdigest()


def grouped_split_manifest_checksum(split: GroupedSplit) -> str:
    """Recompute the frozen split digest from its persisted assignments."""
    assignments = {
        **{trajectory_id: "train" for trajectory_id in split.train_trajectory_ids},
        **{trajectory_id: "holdout" for trajectory_id in split.holdout_trajectory_ids},
    }
    families = set(split.train_source_families) | set(split.holdout_source_families)
    return _split_manifest_checksum(
        tenant_id=split.tenant_id,
        split_id=split.split_id,
        assignments=assignments,
        source_families=families,
        trajectory_manifest_sha256=split.trajectory_manifest_sha256,
    )


def freeze_grouped_split(
    *,
    tenant_id: str,
    split_id: str,
    manifests: list[TrajectoryManifest],
    holdout_source_families: set[str],
) -> GroupedSplit:
    """Freeze all trajectories from each source family into exactly one side."""
    if not manifests:
        raise ValueError("cannot freeze an empty cohort")
    if not holdout_source_families:
        raise ValueError("at least one source family must be held out")
    if any(manifest.tenant_id != tenant_id for manifest in manifests):
        raise ValueError("all trajectories must belong to the split tenant")
    trajectory_ids = [manifest.trajectory_id for manifest in manifests]
    if len(set(trajectory_ids)) != len(trajectory_ids):
        raise ValueError("trajectory IDs must be unique in a split cohort")

    families = {manifest.source_family_id for manifest in manifests}
    unknown_holdouts = holdout_source_families - families
    if unknown_holdouts:
        raise ValueError("held-out source family is absent from the cohort")
    train_families = families - holdout_source_families
    if not train_families:
        raise ValueError("split must retain at least one training source family")

    train_ids = sorted(
        manifest.trajectory_id
        for manifest in manifests
        if manifest.source_family_id in train_families
    )
    holdout_ids = sorted(
        manifest.trajectory_id
        for manifest in manifests
        if manifest.source_family_id in holdout_source_families
    )
    assignments = {
        manifest.trajectory_id: (
            "holdout"
            if manifest.source_family_id in holdout_source_families
            else "train"
        )
        for manifest in manifests
    }
    trajectory_manifest_sha256 = {
        manifest.trajectory_id: sha256(
            json.dumps(
                manifest.model_dump(mode="json"),
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest()
        for manifest in manifests
    }
    return GroupedSplit(
        schema_version="grouped-split.v2",
        tenant_id=tenant_id,
        split_id=split_id,
        train_trajectory_ids=tuple(train_ids),
        holdout_trajectory_ids=tuple(holdout_ids),
        train_source_families=tuple(sorted(train_families)),
        holdout_source_families=tuple(sorted(holdout_source_families)),
        trajectory_manifest_sha256=trajectory_manifest_sha256,
        manifest_sha256=_split_manifest_checksum(
            tenant_id=tenant_id,
            split_id=split_id,
            assignments=assignments,
            source_families=families,
            trajectory_manifest_sha256=trajectory_manifest_sha256,
        ),
    )
