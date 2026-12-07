"""Only shipped fixture programs may use the local runner. No user-supplied code."""

import hashlib
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory


@dataclass(frozen=True)
class ExecutionReceipt:
    backend: str
    environment_name: str | None
    sandbox_id: str | None
    image_ref: str | None
    tenant_tag: str | None
    run_tag: str | None
    network_blocked: bool | None
    cpu_request: float | None
    cpu_limit: float | None
    memory_request_mib: int | None
    memory_limit_mib: int | None
    sandbox_timeout_seconds: int | None
    command_timeout_seconds: int | None
    program_sha256: str
    output_sha256: str
    returncode: int
    terminated: bool
    started_at: str
    finished_at: str


@dataclass(frozen=True)
class SandboxExecution:
    output: str
    receipt: ExecutionReceipt


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def _identity_tag(value: str | None) -> str | None:
    return hashlib.sha256(value.encode()).hexdigest()[:24] if value else None


def run_locked_program_with_receipt(
    program: str, *, tenant_id: str | None = None, run_id: str | None = None
) -> SandboxExecution:
    started_at = _timestamp()
    program_sha256 = hashlib.sha256(program.encode()).hexdigest()
    backend = os.getenv("AGENT_SANDBOX", "fixture")
    if backend == "modal":
        if not tenant_id or not run_id:
            raise ValueError("Modal execution requires tenant_id and run_id")
        image_ref = os.environ.get("MODAL_IMAGE_REF", "")
        if not re.fullmatch(r"[^\s@]+@sha256:[0-9a-f]{64}", image_ref):
            raise ValueError("MODAL_IMAGE_REF must pin an image by sha256 digest")
        environment_name = os.environ.get("MODAL_ENVIRONMENT", "").strip()
        if not environment_name:
            raise ValueError("MODAL_ENVIRONMENT must name the isolated Modal environment")
        import modal

        app = modal.App.lookup(
            os.environ["MODAL_APP"], environment_name=environment_name
        )
        # Provider-side tags bind the sandbox to its tenant/run without placing
        # identifiers in the untrusted program's environment.
        tags = {
            "tenant": _identity_tag(tenant_id),
            "run": _identity_tag(run_id),
        }
        sandbox = modal.Sandbox.create(
            app=app,
            image=modal.Image.from_registry(image_ref),
            block_network=True,
            timeout=60,
            cpu=(0.25, 1.0),
            memory=(256, 1024),
            tags=tags,
        )
        try:
            process = sandbox.exec("python", "-I", "-S", "-c", program, timeout=45)
            process.wait()
            if process.returncode != 0:
                raise RuntimeError("Locked test interpreter failed")
        finally:
            sandbox.terminate(wait=True)
        output = process.stdout.read().strip()
        receipt = ExecutionReceipt(
            backend="modal",
            environment_name=environment_name,
            sandbox_id=sandbox.object_id,
            image_ref=image_ref,
            tenant_tag=tags["tenant"],
            run_tag=tags["run"],
            network_blocked=True,
            cpu_request=0.25,
            cpu_limit=1.0,
            memory_request_mib=256,
            memory_limit_mib=1024,
            sandbox_timeout_seconds=60,
            command_timeout_seconds=45,
            program_sha256=program_sha256,
            output_sha256=hashlib.sha256(output.encode()).hexdigest(),
            returncode=process.returncode,
            terminated=True,
            started_at=started_at,
            finished_at=_timestamp(),
        )
        return SandboxExecution(output=output, receipt=receipt)
    if backend != "fixture":
        raise ValueError("Unknown sandbox backend")
    with TemporaryDirectory(prefix="forgeproof-") as directory:
        path = Path(directory) / "locked_check.py"
        path.write_text(program, encoding="utf-8")
        env = {"SYSTEMROOT": os.environ["SYSTEMROOT"]} if os.name == "nt" else {}
        result = subprocess.run(
            [getattr(sys, "_base_executable", sys.executable), "-I", "-S", "-B", str(path)],
            cwd=directory,
            env=env,
            timeout=45,
            capture_output=True,
            check=True,
            text=True,
        )
        output = result.stdout.strip()
        receipt = ExecutionReceipt(
            backend="fixture",
            environment_name=None,
            sandbox_id=None,
            image_ref=None,
            tenant_tag=_identity_tag(tenant_id),
            run_tag=_identity_tag(run_id),
            network_blocked=None,
            cpu_request=None,
            cpu_limit=None,
            memory_request_mib=None,
            memory_limit_mib=None,
            sandbox_timeout_seconds=45,
            command_timeout_seconds=45,
            program_sha256=program_sha256,
            output_sha256=hashlib.sha256(output.encode()).hexdigest(),
            returncode=result.returncode,
            terminated=True,
            started_at=started_at,
            finished_at=_timestamp(),
        )
        return SandboxExecution(output=output, receipt=receipt)


def run_locked_program(
    program: str, *, tenant_id: str | None = None, run_id: str | None = None
) -> str:
    """Compatibility helper for fixture callers that only need captured stdout."""
    return run_locked_program_with_receipt(
        program, tenant_id=tenant_id, run_id=run_id
    ).output
