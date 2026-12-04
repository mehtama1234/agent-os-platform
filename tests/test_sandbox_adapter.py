import sys
import types
from io import StringIO

import pytest

from packages.plane1_execution.sandbox_adapter import (
    run_locked_program,
    run_locked_program_with_receipt,
)


def test_modal_requires_pinned_image_before_connecting(monkeypatch):
    monkeypatch.setenv("AGENT_SANDBOX", "modal")
    monkeypatch.setenv("MODAL_APP", "forgeproof")
    monkeypatch.setenv("MODAL_IMAGE_REF", "python:3.12-slim")
    monkeypatch.setenv("MODAL_ENVIRONMENT", "pilot")

    with pytest.raises(ValueError, match="pin an image"):
        run_locked_program("print('ok')", tenant_id="tenant-a", run_id="run-a")


def test_modal_requires_explicit_environment_before_connecting(monkeypatch):
    monkeypatch.setenv("AGENT_SANDBOX", "modal")
    monkeypatch.setenv("MODAL_APP", "forgeproof")
    monkeypatch.setenv("MODAL_IMAGE_REF", "registry.example/python@sha256:" + "a" * 64)
    monkeypatch.delenv("MODAL_ENVIRONMENT", raising=False)

    with pytest.raises(ValueError, match="MODAL_ENVIRONMENT"):
        run_locked_program("print('ok')", tenant_id="tenant-a", run_id="run-a")


def test_modal_uses_bounded_isolated_run_and_always_terminates(monkeypatch):
    image_refs = []
    create_args = {}
    terminated = []

    class Process:
        returncode = 0
        stdout = StringIO("PASS\n")

        def wait(self):
            return None

    class Sandbox:
        def exec(self, *args, **kwargs):
            create_args["exec"] = (args, kwargs)
            return Process()

        object_id = "sb-test123"

        def terminate(self, *, wait=False):
            assert wait is True
            terminated.append(True)

    class Image:
        @staticmethod
        def from_registry(ref):
            image_refs.append(ref)
            return object()

    class App:
        @staticmethod
        def lookup(name, *, environment_name):
            assert name == "forgeproof"
            assert environment_name == "pilot"
            return object()

    def create(**kwargs):
        create_args.update(kwargs)
        return Sandbox()

    monkeypatch.setitem(
        sys.modules,
        "modal",
        types.SimpleNamespace(App=App, Image=Image, Sandbox=types.SimpleNamespace(create=create)),
    )
    monkeypatch.setenv("AGENT_SANDBOX", "modal")
    monkeypatch.setenv("MODAL_APP", "forgeproof")
    monkeypatch.setenv("MODAL_IMAGE_REF", "registry.example/python@sha256:" + "a" * 64)
    monkeypatch.setenv("MODAL_ENVIRONMENT", "pilot")

    result = run_locked_program_with_receipt(
        "print('PASS')", tenant_id="tenant-a", run_id="run-a"
    )

    assert result.output == "PASS"
    assert result.receipt.backend == "modal"
    assert result.receipt.environment_name == "pilot"
    assert result.receipt.sandbox_id == "sb-test123"
    assert result.receipt.image_ref.endswith("a" * 64)
    assert result.receipt.terminated is True
    assert result.receipt.returncode == 0
    assert result.receipt.network_blocked is True
    assert (result.receipt.cpu_request, result.receipt.cpu_limit) == (0.25, 1.0)
    assert (result.receipt.memory_request_mib, result.receipt.memory_limit_mib) == (256, 1024)
    assert len(result.receipt.program_sha256) == 64
    assert len(result.receipt.output_sha256) == 64
    assert image_refs == ["registry.example/python@sha256:" + "a" * 64]
    assert create_args["block_network"] is True
    assert create_args["timeout"] == 60
    assert create_args["cpu"] == (0.25, 1.0)
    assert create_args["memory"] == (256, 1024)
    assert create_args["tags"]["tenant"] != "tenant-a"
    assert create_args["tags"]["run"] != "run-a"
    assert create_args["exec"][1]["timeout"] == 45
    assert terminated == [True]


def test_fixture_returns_receipt_and_compatibility_helper(monkeypatch):
    monkeypatch.setenv("AGENT_SANDBOX", "fixture")

    result = run_locked_program_with_receipt("print('PASS')", tenant_id="tenant-a", run_id="run-a")

    assert result.output == "PASS"
    assert result.receipt.backend == "fixture"
    assert result.receipt.terminated is True
    assert run_locked_program("print('PASS')") == "PASS"
