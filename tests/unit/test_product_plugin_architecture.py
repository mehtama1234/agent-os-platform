"""Unit tests for ADR-275 N-Product ProductRegistry, MissionSpecHandoff bridge, and plugin scaffolder."""

from __future__ import annotations

import importlib.util
import sys

import pytest

from packages.core.mission_bridge import (
    DriftProposalReceipt,
    MissionSpecHandoff,
    canonical_sha256,
)
from packages.core.scalability import PluginCapabilityManifest
from packages.products.registry import DEFAULT_REGISTRY, PRODUCTS, build_default_registry
from scripts.scaffold_product_plugin import scaffold_plugin


def test_default_registry_loads_four_built_in_products_and_preserves_legacy_dict():
    assert len(DEFAULT_REGISTRY) == 4
    assert set(PRODUCTS.keys()) == {"forgeproof", "vaultops", "citedesk", "scottystudio"}
    for pid in PRODUCTS:
        entry = DEFAULT_REGISTRY.require(pid)
        assert entry.manifest.product_id == pid


def test_scaffold_and_dynamically_register_fifth_vertical_product(tmp_path):
    created = scaffold_plugin(
        out_root=tmp_path,
        product_id="authorityfabric",
        display_name="AuthorityFabric",
        egress_profile="strict_redacted",
        verifier_kind="deterministic_cage",
    )
    assert len(created) == 4

    def _load(mod_name: str, file_path):
        spec = importlib.util.spec_from_file_location(mod_name, file_path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[mod_name] = mod
        spec.loader.exec_module(mod)
        return mod

    m_mod = _load("test_af_manifest", tmp_path / "authorityfabric" / "manifest.py")
    a_mod = _load("test_af_adapter", tmp_path / "authorityfabric" / "adapter.py")
    c_mod = _load("test_af_cage", tmp_path / "authorityfabric" / "verifier_cage.py")

    reg = build_default_registry()
    entry = reg.register(m_mod.MANIFEST, a_mod.Authorityfabric(), c_mod.Cage())
    assert entry.manifest.product_id == "authorityfabric"
    assert len(reg) == 5
    report = entry.cage.verify({"adr_id": "ADR-0009"})
    assert report.verified is True

    # Duplicate registration fails closed
    with pytest.raises(ValueError, match="already registered"):
        reg.register(m_mod.MANIFEST, a_mod.Authorityfabric(), c_mod.Cage())


def test_missionspec_handoff_roundtrip_tamper_detection_and_drift_receipt():
    source_hash = canonical_sha256({"paper": "cs146s-w1"})
    handoff = MissionSpecHandoff.create_signed(
        mission_id="mission-forgeos-001",
        source_repo="stanford-cs146s-modern-software-dev-concepts-research",
        source_path="papers/findings-ledger.json",
        source_sha256=source_hash,
        target_product="forgeproof",
        fundamental_limit="information",
        objective="Verify Authority Map precedence on contradictory AGENTS.md vs ADR-0009.",
        max_budget_usd=25.0,
        max_latency_ms=5000,
    )
    assert handoff.verify_integrity() is True
    assert handoff.target_product in DEFAULT_REGISTRY

    token = handoff.to_b64()
    decoded = MissionSpecHandoff.from_b64(token)
    assert decoded == handoff

    # Tampered payload fails closed
    tampered = handoff.model_copy(update={"max_budget_usd": 9999.0})
    assert tampered.verify_integrity() is False
    with pytest.raises(ValueError, match="integrity mismatch"):
        MissionSpecHandoff.from_b64(tampered.to_b64())

    # Drift receipt is always review-gated (claims_allowed: False)
    receipt = DriftProposalReceipt.create_signed(
        handoff=decoded,
        verified=True,
        observed_delta="Authority Map lifted pass rate 12.6% -> 89.7% in deterministic Lab 03.",
    )
    assert receipt.verify_integrity() is True
    assert receipt.review_status == "draft_awaiting_meaning_review"
    assert receipt.claims_allowed is False
    assert len(receipt.to_b64()) > 20
