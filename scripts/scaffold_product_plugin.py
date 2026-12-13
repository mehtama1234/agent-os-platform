"""Scaffold a new AST-clean vertical product plugin (Product #5..#N) without touching Planes 1-4 (ADR-275)."""

from __future__ import annotations

import argparse
from pathlib import Path


def scaffold_plugin(
    *,
    out_root: Path,
    product_id: str,
    display_name: str,
    egress_profile: str = "strict_redacted",
    verifier_kind: str = "deterministic_cage",
    requires_tito: bool = False,
    requires_sandbox: bool = False,
) -> list[Path]:
    slug = product_id.strip().lower().replace("-", "_")
    if not slug or not slug.replace("_", "").isalnum():
        raise ValueError(f"Invalid product_id: {product_id!r}")
    class_name = "".join(part.capitalize() for part in slug.split("_"))
    pkg_dir = out_root / slug
    pkg_dir.mkdir(parents=True, exist_ok=True)

    manifest_py = pkg_dir / "manifest.py"
    adapter_py = pkg_dir / "adapter.py"
    cage_py = pkg_dir / "verifier_cage.py"
    init_py = pkg_dir / "__init__.py"

    manifest_py.write_text(
        f'''"""PluginCapabilityManifest for {display_name}."""

from packages.core.scalability import PluginCapabilityManifest

MANIFEST = PluginCapabilityManifest(
    product_id={slug!r},
    display_name={display_name!r},
    plane_dependencies=("plane1_execution", "plane2_verification", "plane4_surface"),
    egress_profile={egress_profile!r},
    verifier_kind={verifier_kind!r},
    requires_tito={requires_tito!r},
    requires_sandbox={requires_sandbox!r},
)
''',
        encoding="utf-8",
    )

    adapter_py.write_text(
        f'''"""Vertical product adapter for {display_name}."""

from packages.products.base import ProductAdapter, Question, ToolSpec


class {class_name}(ProductAdapter):
    fixture_name = "{slug}.json"
    action = ToolSpec(
        name="{slug}_execute",
        risk="read_only",
        description="Execute bounded, verified {display_name} workflow.",
    )
    question = Question(
        id="scope",
        prompt="Confirm bounded scope for {display_name} run.",
        recommended="Bounded single-cohort rehearsal",
    )
''',
        encoding="utf-8",
    )

    cage_py.write_text(
        f'''"""Deterministic verification cage for {display_name}."""

from dataclasses import dataclass, field


@dataclass
class VerificationReport:
    verified: bool
    findings: list[str] = field(default_factory=list)
    evidence: dict = field(default_factory=dict)
    limits: list[str] = field(default_factory=lambda: ["Local deterministic fixture only; no hosted partner proof."])


class Cage:
    def verify(self, payload: dict) -> VerificationReport:
        ok = bool(payload) and isinstance(payload, dict)
        return VerificationReport(
            verified=ok,
            findings=["Deterministic plugin cage check passed." if ok else "Empty or invalid payload."],
            evidence={{"checked_keys": sorted(payload.keys()) if isinstance(payload, dict) else []}},
        )
''',
        encoding="utf-8",
    )

    init_py.write_text(
        f'"""Vertical product plugin: {display_name}."""\n',
        encoding="utf-8",
    )

    return [init_py, manifest_py, adapter_py, cage_py]


def main() -> int:
    ap = argparse.ArgumentParser(description="Scaffold a new Agent OS vertical product plugin.")
    ap.add_argument("--id", required=True, help="Product slug (e.g. authorityfabric)")
    ap.add_argument("--name", required=True, help="Display name (e.g. AuthorityFabric)")
    ap.add_argument("--egress", default="strict_redacted", choices=["strict_redacted", "read_only_connectors", "airgapped_sandbox"])
    ap.add_argument("--verifier", default="deterministic_cage", choices=["deterministic_cage", "policy_reconciler", "source_citation_check", "macro_mcc_judge"])
    ap.add_argument("--requires-tito", action="store_true")
    ap.add_argument("--requires-sandbox", action="store_true")
    ap.add_argument("--out-root", default="packages/products")
    args = ap.parse_args()
    created = scaffold_plugin(
        out_root=Path(args.out_root),
        product_id=args.id,
        display_name=args.name,
        egress_profile=args.egress,
        verifier_kind=args.verifier,
        requires_tito=args.requires_tito,
        requires_sandbox=args.requires_sandbox,
    )
    for p in created:
        print(f"CREATED {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
