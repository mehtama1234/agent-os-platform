# ADR-275: Open N-Product Plugin Registry & Cross-Platform `MissionSpec` Contract Bridge

- **Status:** Accepted
- **Date:** 2026-12-13
- **Extends:** ADR-271 (PluginCapabilityManifest), ADR-274 (Pure Composition Root)

## Context
With Planes 1–4 strictly acyclic (`test_architecture_boundaries.py`), `apps/api/main.py` reduced to zero inline routes (ADR-274), and Signal-Desk Studio (`frontier-signal-atlas`) publishing digest-pinned `MissionSpec` handoffs across 43 course & frontier repositories, `agent-os-platform` needed two structural bridges to become a true **N-Product Governed Agent OS**:
1. Replace the hardcoded 4-entry `PRODUCTS` dict with a typed, fail-closed `ProductRegistry` validated by `PluginCapabilityManifest`.
2. Provide a tamper-evident `MissionSpecHandoff` ↔ `DriftProposalReceipt` contract bridge connecting Signal-Desk Studio / 11 Course OSes directly into Agent OS while preserving `review_status: "draft_awaiting_meaning_review"` and `claims_allowed: false`.

## Decision
1. **Typed `ProductRegistry` (`packages/products/registry.py`):**
   - Registers all 4 built-in products (`forgeproof`, `vaultops`, `citedesk`, `scottystudio`) against `BUILT_IN_PRODUCT_MANIFESTS`, preserves `PRODUCTS` for 100% backwards compatibility, and supports dynamic registration of Product #5..#N with protocol & duplicate-ID validation and zero edits to Planes 1–4.
2. **Cross-Platform Contract Bridge (`packages/core/mission_bridge.py`):**
   - Implements `MissionSpecHandoff` (canonical SHA-256 signing, URL-safe base64 round-trip, tamper rejection) and `DriftProposalReceipt` (hard-coded `review_status="draft_awaiting_meaning_review"`, `claims_allowed=False`).
3. **Plugin Scaffolder CLI (`scripts/scaffold_product_plugin.py`):**
   - Deterministically scaffolds a new vertical product plugin (`manifest.py`, `adapter.py`, `verifier_cage.py`) conforming to AST boundary rules and `PluginCapabilityManifest`.

## Consequences
- Zero new public API routes; all 101 OpenAPI operations, hosted fail-closed boundaries, and AST 4-plane modularity invariants remain green.
- Any course platform product (e.g. ForgeOS `AuthorityFabric`, VeriLoopOS `HorizonMeter`, MIT 6.5940 `RooflineOS`) can plug into Agent OS in minutes with deterministic verification.
