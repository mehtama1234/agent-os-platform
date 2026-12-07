"""Hardened MicroVM/container sandbox specification, Docker isolation CLI builder, and static red-team audit."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any


class SandboxPolicyError(ValueError):
    """Raised when a sandbox specification or command violates fail-closed hardening invariants."""


MAX_MEMORY_MB = 4096
MAX_PIDS_LIMIT = 256
MAX_CPUS = 8.0
MAX_TIMEOUT_SECONDS = 300


def _is_root_user(user: str) -> bool:
    if not isinstance(user, str) or not user.strip():
        return True
    cleaned = user.strip().lower()
    if cleaned in {"root", "0", "0:0", "root:root"}:
        return True
    parts = cleaned.split(":")
    if len(parts) > 2 or any(not p for p in parts):
        return True
    return any(part in {"0", "root"} for part in parts)


def _validate_spec_invariants(spec: MicroVMSpec) -> None:
    if not isinstance(spec.image, str) or not spec.image.strip():
        raise SandboxPolicyError("image must be a non-empty container image reference")
    image = spec.image.strip()
    if image.startswith("-") or any(ch.isspace() or ord(ch) < 32 for ch in image):
        raise SandboxPolicyError("image must not start with '-' or contain whitespace/control chars")

    if spec.network_mode != "none":
        raise SandboxPolicyError("network_mode must be 'none' (egress must be blocked fail-closed)")

    if not isinstance(spec.user, str) or not spec.user.strip():
        raise SandboxPolicyError("user must be a non-empty non-root uid:gid")
    user = spec.user.strip()
    if user.startswith("-") or any(ch.isspace() or ord(ch) < 32 for ch in user):
        raise SandboxPolicyError("user must not start with '-' or contain whitespace/control chars")
    if _is_root_user(user):
        raise SandboxPolicyError("root or UID/GID 0 execution is forbidden")

    if spec.read_only_root is not True:
        raise SandboxPolicyError("read_only_root must be True")

    if spec.drop_all_caps is not True:
        raise SandboxPolicyError("drop_all_caps must be True")

    if spec.allow_env_passthrough is not False:
        raise SandboxPolicyError("allow_env_passthrough must be False (zero host secret env passthrough)")

    if (
        isinstance(spec.memory_mb, bool)
        or not isinstance(spec.memory_mb, int)
        or spec.memory_mb <= 0
        or spec.memory_mb > MAX_MEMORY_MB
    ):
        raise SandboxPolicyError(f"memory_mb must be an integer in [1, {MAX_MEMORY_MB}]")

    if (
        isinstance(spec.pids_limit, bool)
        or not isinstance(spec.pids_limit, int)
        or spec.pids_limit <= 0
        or spec.pids_limit > MAX_PIDS_LIMIT
    ):
        raise SandboxPolicyError(f"pids_limit must be an integer in [1, {MAX_PIDS_LIMIT}]")

    if (
        isinstance(spec.cpus, bool)
        or not isinstance(spec.cpus, (int, float))
        or not math.isfinite(float(spec.cpus))
        or float(spec.cpus) <= 0.0
        or float(spec.cpus) > MAX_CPUS
    ):
        raise SandboxPolicyError(f"cpus must be a finite number in (0, {MAX_CPUS}]")

    if (
        isinstance(spec.timeout_seconds, bool)
        or not isinstance(spec.timeout_seconds, int)
        or spec.timeout_seconds <= 0
        or spec.timeout_seconds > MAX_TIMEOUT_SECONDS
    ):
        raise SandboxPolicyError(
            f"timeout_seconds must be an integer in [1, {MAX_TIMEOUT_SECONDS}]"
        )


@dataclass(frozen=True)
class MicroVMSpec:
    """Fail-closed resource and isolation specification for untrusted code execution."""

    image: str
    memory_mb: int = 256
    cpus: float = 1.0
    pids_limit: int = 64
    timeout_seconds: int = 10
    user: str = "10001:10001"
    network_mode: str = "none"
    read_only_root: bool = True
    drop_all_caps: bool = True
    allow_env_passthrough: bool = False

    def __post_init__(self) -> None:
        _validate_spec_invariants(self)
        object.__setattr__(self, "image", self.image.strip())
        object.__setattr__(self, "user", self.user.strip())
        object.__setattr__(self, "cpus", float(self.cpus))


def build_docker_isolation_command(
    spec: MicroVMSpec,
    *,
    workspace_dir: str,
    entrypoint_cmd: list[str],
) -> list[str]:
    """Construct a hardened ``docker run`` CLI array with zero host environment passthrough."""
    if not isinstance(spec, MicroVMSpec):
        raise SandboxPolicyError("spec must be a MicroVMSpec instance")
    _validate_spec_invariants(spec)

    if not isinstance(workspace_dir, str) or not workspace_dir.strip():
        raise SandboxPolicyError("workspace_dir must be a non-empty path string")
    clean_workspace = workspace_dir.strip()
    if ":" in clean_workspace or any(ord(ch) < 32 for ch in clean_workspace):
        raise SandboxPolicyError("workspace_dir must not contain ':' or control characters")

    if (
        not isinstance(entrypoint_cmd, list)
        or len(entrypoint_cmd) == 0
        or not all(isinstance(arg, str) and len(arg) > 0 for arg in entrypoint_cmd)
    ):
        raise SandboxPolicyError("entrypoint_cmd must be a non-empty list of non-empty strings")

    return [
        "docker",
        "run",
        "--rm",
        f"--network={spec.network_mode}",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        f"--pids-limit={spec.pids_limit}",
        f"--memory={spec.memory_mb}m",
        f"--cpus={spec.cpus}",
        f"--user={spec.user}",
        "--tmpfs",
        "/tmp:rw,noexec,nosuid,size=64m",
        "--workdir=/workspace",
        "-v",
        f"{clean_workspace}:/workspace:ro",
        spec.image,
        *entrypoint_cmd,
    ]


def evaluate_redteam_policy_matrix(spec: MicroVMSpec) -> dict[str, Any]:
    """Statically audit all 6 hostile-code threat vectors for a MicroVMSpec.

    Explicitly pins ``live_hostile_qualification: False`` because static policy verification
    does not substitute for live hostile-code red-team execution against a real MicroVM/runtime.
    """
    if not isinstance(spec, MicroVMSpec):
        raise SandboxPolicyError("spec must be a MicroVMSpec instance")

    vectors: dict[str, dict[str, Any]] = {
        "egress_blocked": {
            "passed": spec.network_mode == "none",
            "control": f"--network={spec.network_mode}",
            "threat": "Data exfiltration or C2 callback over outbound network",
        },
        "non_root_user": {
            "passed": not _is_root_user(spec.user),
            "control": f"--user={spec.user}",
            "threat": "Privilege escalation or host UID 0 breakout",
        },
        "capabilities_dropped": {
            "passed": spec.drop_all_caps is True,
            "control": "--cap-drop=ALL + --security-opt=no-new-privileges",
            "threat": "Linux capability abuse (CAP_SYS_ADMIN, CAP_NET_RAW, etc.)",
        },
        "read_only_rootfs": {
            "passed": spec.read_only_root is True,
            "control": "--read-only + noexec/nosuid tmpfs /tmp",
            "threat": "Filesystem tampering or persistent dropper write",
        },
        "zero_secret_env": {
            "passed": spec.allow_env_passthrough is False,
            "control": "zero -e/--env/--env-file flags emitted",
            "threat": "Host API key or credential harvesting from process environment",
        },
        "bounded_resources": {
            "passed": (
                0 < spec.memory_mb <= MAX_MEMORY_MB
                and 0 < spec.pids_limit <= MAX_PIDS_LIMIT
                and 0.0 < spec.cpus <= MAX_CPUS
                and 0 < spec.timeout_seconds <= MAX_TIMEOUT_SECONDS
            ),
            "control": (
                f"--memory={spec.memory_mb}m --cpus={spec.cpus} "
                f"--pids-limit={spec.pids_limit} timeout={spec.timeout_seconds}s"
            ),
            "threat": "Fork bomb, memory exhaustion, or unbounded CPU denial-of-service",
        },
    }

    passed_count = sum(1 for entry in vectors.values() if entry["passed"])
    total_vectors = len(vectors)
    return {
        "image": spec.image,
        "vectors": vectors,
        "all_passed": passed_count == total_vectors,
        "passed_count": passed_count,
        "total_vectors": total_vectors,
        "evidence_class": "repository_local_only",
        "live_hostile_qualification": False,
        "qualification_note": (
            "Repository-side static policy audit only; live hostile-code red-team "
            "qualification on the target MicroVM/container runtime is required separately."
        ),
    }
