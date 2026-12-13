"""Unit tests for ADR-271 scalability bulkhead, DB pool sizing, plugin manifest, and readiness CLI."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import pytest

from packages.core.scalability import (
    BUILT_IN_PRODUCT_MANIFESTS,
    PluginCapabilityManifest,
    PoolScaleProfile,
    TenantConcurrencyBulkhead,
)

ROOT = Path(__file__).resolve().parents[2]


def test_tenant_bulkhead_isolates_noisy_neighbor_and_enforces_caps() -> None:
    bh = TenantConcurrencyBulkhead(
        max_inflight_per_tenant=2,
        max_global_inflight=3,
        max_requests_per_minute_per_tenant=5,
    )
    assert bh.try_acquire("tenant-a", now=100.0).allowed is True
    assert bh.try_acquire("tenant-a", now=101.0).allowed is True

    # 3rd concurrent request for tenant-a is rejected while tenant-b is still admitted
    blocked_a = bh.try_acquire("tenant-a", now=102.0)
    assert blocked_a.allowed is False
    assert blocked_a.reason == "tenant_concurrency_cap_reached"

    admitted_b = bh.try_acquire("tenant-b", now=102.0)
    assert admitted_b.allowed is True

    # Global cap (3) now blocks tenant-c
    blocked_c = bh.try_acquire("tenant-c", now=103.0)
    assert blocked_c.allowed is False
    assert blocked_c.reason == "global_concurrency_cap_reached"

    # Releasing tenant-a frees a slot
    bh.release("tenant-a")
    assert bh.try_acquire("tenant-c", now=104.0).allowed is True
    snap = bh.snapshot()
    assert snap["evidence_class"] == "repository_local_only"
    assert snap["rejected_total"] == 2


def test_tenant_bulkhead_sliding_window_rate_limit() -> None:
    bh = TenantConcurrencyBulkhead(
        max_inflight_per_tenant=5,
        max_global_inflight=10,
        max_requests_per_minute_per_tenant=2,
    )
    for t in (10.0, 20.0):
        assert bh.try_acquire("tenant-r", now=t).allowed is True
        bh.release("tenant-r")

    limited = bh.try_acquire("tenant-r", now=30.0)
    assert limited.allowed is False
    assert limited.reason == "tenant_rate_limit_exceeded"
    assert limited.retry_after_seconds > 0

    # After 60s window expires, tenant-r is admitted again
    assert bh.try_acquire("tenant-r", now=71.0).allowed is True


def test_pool_scale_profile_prevents_connection_exhaustion() -> None:
    ok = PoolScaleProfile(worker_count=4, pool_size=10, max_overflow=10, db_max_connections=100)
    assert ok.peak_connections == 80
    assert ok.available_connections == 90

    with pytest.raises(ValueError, match="Pool exhaustion risk"):
        PoolScaleProfile(worker_count=8, pool_size=10, max_overflow=10, db_max_connections=100)


def test_plugin_capability_manifest_validates_fifth_product_and_rejects_bad_planes() -> None:
    assert len(BUILT_IN_PRODUCT_MANIFESTS) == 4
    fifth = PluginCapabilityManifest(
        product_id="finops-audit",
        display_name="FinOps Audit",
        plane_dependencies=("plane1_execution", "plane2_verification", "plane4_surface"),
        egress_profile="read_only_connectors",
        verifier_kind="policy_reconciler",
        requires_tito=False,
        requires_sandbox=False,
    )
    assert fifth.product_id == "finops-audit"

    with pytest.raises(ValueError, match="Unknown plane dependencies"):
        PluginCapabilityManifest(
            product_id="bad",
            display_name="Bad",
            plane_dependencies=("plane99_magic",),
            egress_profile="strict_redacted",
            verifier_kind="deterministic_cage",
        )

    with pytest.raises(ValueError, match="requires_sandbox=True"):
        PluginCapabilityManifest(
            product_id="no-p1",
            display_name="No Plane 1",
            plane_dependencies=("plane2_verification",),
            egress_profile="airgapped_sandbox",
            verifier_kind="deterministic_cage",
            requires_sandbox=True,
        )


def test_production_readiness_preflight_cli_passes_repo_checks_honestly() -> None:
    spec = importlib.util.spec_from_file_location(
        "check_production_readiness",
        ROOT / "scripts" / "check_production_readiness.py",
    )
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    report = mod.evaluate_production_readiness()
    assert report["repo_owned_readiness"] == "PASS"
    assert report["evidence_class"] == "repository_local_only"
    assert report["external_m4_m5_acceptance"] == "not_established"
    assert len(report["external_operator_blockers"]) >= 4
