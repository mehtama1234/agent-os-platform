"""Only shipped fixture programs may use the local runner. No user-supplied code."""

import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def run_locked_program(
    program: str, *, tenant_id: str | None = None, run_id: str | None = None
) -> str:
    backend = os.getenv("AGENT_SANDBOX", "fixture")
    if backend == "modal":
        if not tenant_id or not run_id:
            raise ValueError("Modal execution requires tenant_id and run_id")
        image_ref = os.environ.get("MODAL_IMAGE_REF", "")
        if not re.fullmatch(r"[^\s@]+@sha256:[0-9a-f]{64}", image_ref):
            raise ValueError("MODAL_IMAGE_REF must pin an image by sha256 digest")
        import modal

        app = modal.App.lookup(os.environ["MODAL_APP"])
        # Provider-side tags bind each disposable sandbox to its tenant/run without
        # placing identifiers in the untrusted program's environment.
        tags = {
            "tenant": hashlib.sha256(tenant_id.encode()).hexdigest()[:24],
            "run": hashlib.sha256(run_id.encode()).hexdigest()[:24],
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
            return process.stdout.read().strip()
        finally:
            sandbox.terminate()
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
        return result.stdout.strip()
