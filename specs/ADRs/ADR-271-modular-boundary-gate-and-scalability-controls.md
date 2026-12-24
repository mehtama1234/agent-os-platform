# ADR-271: Modular 4-Plane Boundary Gate, Tenant Concurrency Bulkhead, Horizontal Pool Budget & Production Readiness Preflight

- **Status:** Accepted (Implemented on `feat/adr-271-modularity-scalability-readiness`)
- **Date:** 2026-12-13
- **Extends:** ADR-266 (Single-Writer / Dual-Ledger), ADR-270 (Guide Platform Blueprint)

## Context
Achieving the Platform North Star requires not only individual plane controls and vertical products, but durable **modularity** (preventing architectural drift across Planes 1–4), **multi-tenant horizontal scalability** (preventing noisy-neighbor starvation and PostgreSQL connection exhaustion), **N-product extensibility** (adding new vertical products without modifying Planes 1–4), and a **single honest readiness gate** separating repository-owned checks from external operator/partner M4/M5 proof.

## Decision
1. **Permanent CI Modularity Gate (`tests/unit/test_architecture_boundaries.py`):**
   - Parses Python ASTs across `packages/` to enforce strict acyclic layering (`core → plane1_execution → plane2_verification → plane3_flywheel → plane4_surface`) with zero upward plane imports, plus a frozen ratchet preventing any new `packages/* -> apps.*` coupling.
2. **Scalability & Plugin Primitives (`packages/core/scalability.py`):**
   - `TenantConcurrencyBulkhead`: fail-closed per-tenant + global concurrency cap and 60s sliding-window rate limiter isolating noisy tenants.
   - `PoolScaleProfile`: enforces `worker_count * (pool_size + max_overflow) <= db_max_connections - reserved_admin_connections` before multi-worker horizontal scale-out.
   - `PluginCapabilityManifest`: typed N-product registration contract declaring required planes, egress profile, verifier kind, sandbox, and TITO requirements.
3. **Production Readiness Preflight CLI (`scripts/check_production_readiness.py`):**
   - Deterministically verifies IaC (`Dockerfile`, `compose.yaml`, `render.yaml`, `infra/cloudrun-postgres17/`), OpenAPI contract, pool budget, 4-plane modularity, and frontend artifacts, while explicitly reporting `external_m4_m5_acceptance: "not_established"` until real operator/partner field evidence exists.

## Consequences & Honesty Boundaries
- **Zero new API routes:** Hosted 101-op / 69-held / 32-non-held matrix remains untouched.
- **Honesty preserved:** Passing `check_production_readiness.py` proves repository-owned readiness only, never external M4/M5 partner qualification.
