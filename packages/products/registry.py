"""Typed, fail-closed N-Product Plugin Registry backed by PluginCapabilityManifest (ADR-271/275).

Preserves the legacy `PRODUCTS` dict mapping `{product_id: (adapter, cage)}` for 100%
backwards compatibility while allowing dynamic registration of Product #5..#N without
modifying Planes 1-4.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from packages.core.scalability import BUILT_IN_PRODUCT_MANIFESTS, PluginCapabilityManifest
from .citedesk import adapter as desk, verifier_cage as cite
from .forgeproof import adapter as forge, verifier_cage as code
from .scottystudio import adapter as studio, verifier_cage as evals
from .vaultops import adapter as vault, verifier_cage as ops


@dataclass(frozen=True)
class RegisteredProduct:
    manifest: PluginCapabilityManifest
    adapter: Any
    cage: Any


class ProductRegistry:
    """Extensible vertical-product registry enforcing PluginCapabilityManifest invariants."""

    def __init__(self) -> None:
        self._entries: dict[str, RegisteredProduct] = {}

    def register(
        self,
        manifest: PluginCapabilityManifest,
        adapter: Any,
        cage: Any,
    ) -> RegisteredProduct:
        if manifest.product_id in self._entries:
            raise ValueError(f"Product {manifest.product_id!r} is already registered")
        if not hasattr(adapter, "build_action_space") or not hasattr(adapter, "clarification_questions"):
            raise TypeError(f"Adapter for {manifest.product_id!r} must implement ProductAdapter protocol")
        if not hasattr(cage, "verify"):
            raise TypeError(f"Cage for {manifest.product_id!r} must implement verify(...)")
        entry = RegisteredProduct(manifest=manifest, adapter=adapter, cage=cage)
        self._entries[manifest.product_id] = entry
        return entry

    def get(self, product_id: str) -> RegisteredProduct | None:
        return self._entries.get(product_id)

    def require(self, product_id: str) -> RegisteredProduct:
        entry = self._entries.get(product_id)
        if entry is None:
            raise KeyError(f"Unknown registered product: {product_id!r}")
        return entry

    def list_manifests(self) -> tuple[PluginCapabilityManifest, ...]:
        return tuple(entry.manifest for entry in self._entries.values())

    def as_legacy_dict(self) -> dict[str, tuple[Any, Any]]:
        return {pid: (e.adapter, e.cage) for pid, e in self._entries.items()}

    def __contains__(self, product_id: object) -> bool:
        return product_id in self._entries

    def __len__(self) -> int:
        return len(self._entries)


def build_default_registry() -> ProductRegistry:
    registry = ProductRegistry()
    manifests_by_id = {m.product_id: m for m in BUILT_IN_PRODUCT_MANIFESTS}
    built_ins = (
        ("forgeproof", forge.ForgeProof(), code.Cage()),
        ("vaultops", vault.VaultOps(), ops.Cage()),
        ("citedesk", desk.CiteDesk(), cite.Cage()),
        ("scottystudio", studio.ScottyStudio(), evals.Cage()),
    )
    for pid, adapter_inst, cage_inst in built_ins:
        registry.register(manifests_by_id[pid], adapter_inst, cage_inst)
    return registry


DEFAULT_REGISTRY = build_default_registry()
PRODUCT_MANIFESTS = {m.product_id: m for m in DEFAULT_REGISTRY.list_manifests()}
PRODUCTS = DEFAULT_REGISTRY.as_legacy_dict()
