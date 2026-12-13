"""Production scalability controls: tenant concurrency bulkhead, DB pool sizing, and product plugin contract (ADR-271)."""
from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from threading import Lock
import time
from typing import Literal

VALID_PLANES = frozenset(
    {
        "plane1_execution",
        "plane2_verification",
        "plane3_flywheel",
        "plane4_surface",
    }
)


@dataclass(frozen=True)
class BulkheadDecision:
    allowed: bool
    tenant_id: str
    reason: str
    retry_after_seconds: float
    active_tenant_inflight: int
    active_global_inflight: int


class TenantConcurrencyBulkhead:
    """Fail-closed per-tenant and global concurrency + sliding-window rate bulkhead.

    Prevents noisy-neighbor starvation across shared API workers without adding external
    dependencies. Each worker enforces its local budget; multi-worker deployments combine
    this with PoolScaleProfile and ingress rate limits.
    """

    def __init__(
        self,
        *,
        max_inflight_per_tenant: int = 8,
        max_global_inflight: int = 64,
        max_requests_per_minute_per_tenant: int = 120,
    ) -> None:
        if max_inflight_per_tenant < 1:
            raise ValueError("max_inflight_per_tenant must be >= 1")
        if max_global_inflight < max_inflight_per_tenant:
            raise ValueError("max_global_inflight must be >= max_inflight_per_tenant")
        if max_requests_per_minute_per_tenant < 1:
            raise ValueError("max_requests_per_minute_per_tenant must be >= 1")

        self.max_inflight_per_tenant = max_inflight_per_tenant
        self.max_global_inflight = max_global_inflight
        self.max_requests_per_minute_per_tenant = max_requests_per_minute_per_tenant
        self._lock = Lock()
        self._inflight: dict[str, int] = defaultdict(int)
        self._global_inflight = 0
        self._window_hits: dict[str, deque[float]] = defaultdict(deque)
        self._rejected_total = 0

    def try_acquire(self, tenant_id: str, *, now: float | None = None) -> BulkheadDecision:
        if not tenant_id or not tenant_id.strip():
            raise ValueError("tenant_id must be non-empty")
        ts = time.monotonic() if now is None else float(now)
        with self._lock:
            hits = self._window_hits[tenant_id]
            cutoff = ts - 60.0
            while hits and hits[0] <= cutoff:
                hits.popleft()

            if len(hits) >= self.max_requests_per_minute_per_tenant:
                self._rejected_total += 1
                retry_after = max(0.1, round(60.0 - (ts - hits[0]), 2))
                return BulkheadDecision(
                    allowed=False,
                    tenant_id=tenant_id,
                    reason="tenant_rate_limit_exceeded",
                    retry_after_seconds=retry_after,
                    active_tenant_inflight=self._inflight[tenant_id],
                    active_global_inflight=self._global_inflight,
                )

            if self._inflight[tenant_id] >= self.max_inflight_per_tenant:
                self._rejected_total += 1
                return BulkheadDecision(
                    allowed=False,
                    tenant_id=tenant_id,
                    reason="tenant_concurrency_cap_reached",
                    retry_after_seconds=1.0,
                    active_tenant_inflight=self._inflight[tenant_id],
                    active_global_inflight=self._global_inflight,
                )

            if self._global_inflight >= self.max_global_inflight:
                self._rejected_total += 1
                return BulkheadDecision(
                    allowed=False,
                    tenant_id=tenant_id,
                    reason="global_concurrency_cap_reached",
                    retry_after_seconds=1.0,
                    active_tenant_inflight=self._inflight[tenant_id],
                    active_global_inflight=self._global_inflight,
                )

            hits.append(ts)
            self._inflight[tenant_id] += 1
            self._global_inflight += 1
            return BulkheadDecision(
                allowed=True,
                tenant_id=tenant_id,
                reason="admitted",
                retry_after_seconds=0.0,
                active_tenant_inflight=self._inflight[tenant_id],
                active_global_inflight=self._global_inflight,
            )

    def release(self, tenant_id: str) -> None:
        with self._lock:
            if self._inflight[tenant_id] > 0:
                self._inflight[tenant_id] -= 1
                self._global_inflight = max(0, self._global_inflight - 1)

    def snapshot(self) -> dict[str, object]:
        with self._lock:
            return {
                "evidence_class": "repository_local_only",
                "active_global_inflight": self._global_inflight,
                "active_tenants": sum(1 for v in self._inflight.values() if v > 0),
                "rejected_total": self._rejected_total,
                "max_inflight_per_tenant": self.max_inflight_per_tenant,
                "max_global_inflight": self.max_global_inflight,
                "max_requests_per_minute_per_tenant": self.max_requests_per_minute_per_tenant,
            }


@dataclass(frozen=True)
class PoolScaleProfile:
    """Validated horizontal PostgreSQL connection-pool budget across API workers."""

    worker_count: int
    pool_size: int
    max_overflow: int
    pool_timeout_seconds: int = 30
    pool_recycle_seconds: int = 1800
    db_max_connections: int = 100
    reserved_admin_connections: int = 10

    def __post_init__(self) -> None:
        if self.worker_count < 1:
            raise ValueError("worker_count must be >= 1")
        if self.pool_size < 1:
            raise ValueError("pool_size must be >= 1")
        if self.max_overflow < 0:
            raise ValueError("max_overflow must be >= 0")
        if self.db_max_connections <= self.reserved_admin_connections:
            raise ValueError("db_max_connections must exceed reserved_admin_connections")
        if self.peak_connections > self.available_connections:
            raise ValueError(
                f"Pool exhaustion risk: peak_connections={self.peak_connections} exceeds "
                f"available_connections={self.available_connections} "
                f"(db_max_connections={self.db_max_connections} - reserved={self.reserved_admin_connections})"
            )

    @property
    def peak_connections(self) -> int:
        return self.worker_count * (self.pool_size + self.max_overflow)

    @property
    def available_connections(self) -> int:
        return self.db_max_connections - self.reserved_admin_connections

    def to_dict(self) -> dict[str, int]:
        return {
            "worker_count": self.worker_count,
            "pool_size": self.pool_size,
            "max_overflow": self.max_overflow,
            "peak_connections": self.peak_connections,
            "available_connections": self.available_connections,
            "pool_timeout_seconds": self.pool_timeout_seconds,
            "pool_recycle_seconds": self.pool_recycle_seconds,
        }


@dataclass(frozen=True)
class PluginCapabilityManifest:
    """Typed contract for registering vertical products without modifying Planes 1–4."""

    product_id: str
    display_name: str
    plane_dependencies: tuple[str, ...]
    egress_profile: Literal["strict_redacted", "read_only_connectors", "airgapped_sandbox"]
    verifier_kind: Literal["deterministic_cage", "policy_reconciler", "source_citation_check", "macro_mcc_judge"]
    requires_tito: bool = False
    requires_sandbox: bool = False

    def __post_init__(self) -> None:
        if not self.product_id or not self.product_id.replace("_", "").replace("-", "").isalnum():
            raise ValueError(f"Invalid product_id: {self.product_id!r}")
        if not self.display_name.strip():
            raise ValueError("display_name must be non-empty")
        if not self.plane_dependencies:
            raise ValueError("plane_dependencies must declare at least one plane")
        invalid = set(self.plane_dependencies) - VALID_PLANES
        if invalid:
            raise ValueError(f"Unknown plane dependencies: {sorted(invalid)}")
        if self.requires_sandbox and "plane1_execution" not in self.plane_dependencies:
            raise ValueError("requires_sandbox=True requires plane1_execution dependency")
        if self.requires_tito and "plane2_verification" not in self.plane_dependencies:
            raise ValueError("requires_tito=True requires plane2_verification dependency")


BUILT_IN_PRODUCT_MANIFESTS: tuple[PluginCapabilityManifest, ...] = (
    PluginCapabilityManifest(
        product_id="forgeproof",
        display_name="ForgeProof",
        plane_dependencies=("plane1_execution", "plane2_verification", "plane3_flywheel", "plane4_surface"),
        egress_profile="airgapped_sandbox",
        verifier_kind="deterministic_cage",
        requires_tito=False,
        requires_sandbox=True,
    ),
    PluginCapabilityManifest(
        product_id="vaultops",
        display_name="VaultOps",
        plane_dependencies=("plane1_execution", "plane2_verification", "plane3_flywheel", "plane4_surface"),
        egress_profile="read_only_connectors",
        verifier_kind="policy_reconciler",
        requires_tito=False,
        requires_sandbox=False,
    ),
    PluginCapabilityManifest(
        product_id="citedesk",
        display_name="CiteDesk",
        plane_dependencies=("plane1_execution", "plane2_verification", "plane4_surface"),
        egress_profile="strict_redacted",
        verifier_kind="source_citation_check",
        requires_tito=False,
        requires_sandbox=False,
    ),
    PluginCapabilityManifest(
        product_id="scottystudio",
        display_name="ScottyStudio",
        plane_dependencies=("plane1_execution", "plane2_verification", "plane3_flywheel", "plane4_surface"),
        egress_profile="strict_redacted",
        verifier_kind="macro_mcc_judge",
        requires_tito=True,
        requires_sandbox=False,
    ),
)
