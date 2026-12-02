"""Only shipped fixture programs may use the local runner. No user-supplied code."""

import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def run_locked_program(program: str) -> str:
    backend = os.getenv("AGENT_SANDBOX", "fixture")
    if backend == "modal":
        import modal

        app = modal.App.lookup(os.environ["MODAL_APP"])
        sandbox = modal.Sandbox.create(
            app=app,
            image=modal.Image.debian_slim(python_version="3.12"),
            block_network=True,
            timeout=60,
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
