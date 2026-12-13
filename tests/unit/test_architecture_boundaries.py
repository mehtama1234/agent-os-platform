"""Permanent CI modularity gate enforcing strict acyclic 4-plane boundaries (ADR-271)."""
from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGES_DIR = ROOT / "packages"

# Strict acyclic dependency policy: lower planes may never import higher planes.
FORBIDDEN_PLANE_IMPORTS: dict[str, set[str]] = {
    "core": {
        "plane1_execution",
        "plane2_verification",
        "plane3_flywheel",
        "plane4_surface",
        "products",
    },
    "plane1_execution": {
        "plane2_verification",
        "plane3_flywheel",
        "plane4_surface",
        "products",
    },
    "plane2_verification": {
        "plane3_flywheel",
        "plane4_surface",
        "products",
    },
    "plane3_flywheel": {
        "plane4_surface",
    },
}

# Frozen legacy ratchet: existing packages/* -> apps.* imports may shrink, never grow.
# ADR-272: All legacy packages/* -> apps.api.* imports have been eliminated (0 remaining).
LEGACY_APP_IMPORT_ALLOWLIST: frozenset[str] = frozenset()


def _iter_imported_modules(py_file: Path) -> list[str]:
    tree = ast.parse(py_file.read_text(encoding="utf-8"))
    modules: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.append(node.module)
    return modules


def test_four_plane_architecture_is_strictly_acyclic() -> None:
    violations: list[str] = []
    for py_file in sorted(PACKAGES_DIR.rglob("*.py")):
        rel = py_file.relative_to(ROOT).as_posix()
        layer = py_file.relative_to(PACKAGES_DIR).parts[0]
        forbidden = FORBIDDEN_PLANE_IMPORTS.get(layer, set())
        if not forbidden:
            continue
        for mod in _iter_imported_modules(py_file):
            parts = mod.split(".")
            if parts[0] == "packages" and len(parts) > 1 and parts[1] in forbidden:
                violations.append(f"{rel} imports forbidden higher layer {mod}")
    assert not violations, "Plane layering violations:\n" + "\n".join(violations)


def test_no_new_packages_to_apps_coupling() -> None:
    new_coupling: list[str] = []
    for py_file in sorted(PACKAGES_DIR.rglob("*.py")):
        rel = py_file.relative_to(ROOT).as_posix()
        if rel in LEGACY_APP_IMPORT_ALLOWLIST:
            continue
        for mod in _iter_imported_modules(py_file):
            if mod == "apps" or mod.startswith("apps."):
                new_coupling.append(f"{rel} -> {mod}")
    assert not new_coupling, (
        "New packages -> apps coupling detected (extract shared contract to packages/core instead):\n"
        + "\n".join(new_coupling)
    )


def test_main_py_has_zero_inline_http_routes() -> None:
    """Permanent ADR-274 modularity gate: apps/api/main.py is a pure composition root."""
    main_py = ROOT / "apps" / "api" / "main.py"
    tree = ast.parse(main_py.read_text(encoding="utf-8"))
    http_methods = {"get", "post", "put", "patch", "delete"}
    inline_routes: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for dec in node.decorator_list:
                if (
                    isinstance(dec, ast.Call)
                    and isinstance(dec.func, ast.Attribute)
                    and isinstance(dec.func.value, ast.Name)
                    and dec.func.value.id == "app"
                    and dec.func.attr in http_methods
                ):
                    inline_routes.append(f"L{node.lineno}: @app.{dec.func.attr} {node.name}")
    assert not inline_routes, (
        "Inline HTTP routes found in apps/api/main.py (mount via apps/api/routers/ instead):\n"
        + "\n".join(inline_routes)
    )
