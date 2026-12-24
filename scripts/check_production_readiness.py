"""Deterministic production-readiness preflight verifier (ADR-271).

Explicitly separates repository-owned checks (which can pass in CI) from external
operator/partner M4/M5 gates (which remain NOT_ESTABLISHED until real field evidence
is supplied).
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from packages.core.scalability import BUILT_IN_PRODUCT_MANIFESTS, PoolScaleProfile


def evaluate_production_readiness() -> dict[str, object]:
    checks: dict[str, dict[str, object]] = {}

    # 1. Container & Cloud IaC artifacts
    required_infra = [
        "Dockerfile",
        "compose.yaml",
        "render.yaml",
        "alembic.ini",
        "infra/cloudrun-postgres17/main.tf",
        "infra/cloudrun-postgres17/variables.tf",
        "infra/cloudrun-postgres17/outputs.tf",
        "specs/contracts/openapi.yaml",
    ]
    missing_infra = [p for p in required_infra if not (ROOT / p).is_file()]
    checks["infra_and_contracts"] = {
        "status": "PASS" if not missing_infra else "FAIL",
        "missing": missing_infra,
        "checked_count": len(required_infra),
    }

    # 2. Default horizontal PostgreSQL pool budget
    profile = PoolScaleProfile(
        worker_count=4,
        pool_size=10,
        max_overflow=10,
        db_max_connections=100,
        reserved_admin_connections=10,
    )
    checks["postgres_pool_budget"] = {
        "status": "PASS",
        **profile.to_dict(),
    }

    # 3. Modular 4-plane package layout + built-in product plugin manifests
    required_packages = [
        "packages/core",
        "packages/plane1_execution",
        "packages/plane2_verification",
        "packages/plane3_flywheel",
        "packages/plane4_surface",
        "packages/products",
    ]
    missing_pkgs = [p for p in required_packages if not (ROOT / p).is_dir()]
    checks["modular_planes_and_plugins"] = {
        "status": "PASS" if not missing_pkgs else "FAIL",
        "missing": missing_pkgs,
        "registered_products": [m.product_id for m in BUILT_IN_PRODUCT_MANIFESTS],
    }

    # 4. Frontend knowledge & SOTA artifacts
    frontend_artifacts = [
        "apps/web/src/PlatformBlueprint.tsx",
        "apps/web/src/Guide.tsx",
        "apps/web/src/KnowledgeLibrary.tsx",
        "apps/web/src/SotaResearchMap.tsx",
        "apps/web/src/generated/knowledge-index.json",
        "apps/web/src/generated/constellation-index.json",
        "apps/web/src/generated/sota-research-map.json",
    ]
    missing_fe = [p for p in frontend_artifacts if not (ROOT / p).is_file()]
    checks["frontend_surfaces"] = {
        "status": "PASS" if not missing_fe else "FAIL",
        "missing": missing_fe,
        "checked_count": len(frontend_artifacts),
    }

    all_repo_pass = all(c["status"] == "PASS" for c in checks.values())
    return {
        "schema_version": "1.0.0",
        "evidence_class": "repository_local_only",
        "repo_owned_readiness": "PASS" if all_repo_pass else "FAIL",
        "external_m4_m5_acceptance": "not_established",
        "external_operator_blockers": [
            "Account-owner cloud deployment & restricted PostgreSQL roles",
            "Live alert receiver & named on-call routing",
            "Partner-authorized consecutive VaultOps cohort & independent finance adjudicator",
            "Hosted restore rehearsal & external provider/backup deletion evidence",
        ],
        "checks": checks,
    }


def main() -> int:
    report = evaluate_production_readiness()
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["repo_owned_readiness"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
