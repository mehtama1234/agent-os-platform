import sys
import types
from io import StringIO

import pytest

from packages.plane1_execution.sandbox_adapter import run_locked_program


def test_modal_requires_pinned_image_before_connecting(monkeypatch):
    monkeypatch.setenv("AGENT_SANDBOX", "modal")
    monkeypatch.setenv("MODAL_APP", "forgeproof")
    monkeypatch.setenv("MODAL_IMAGE_REF", "python:3.12-slim")

    with pytest.raises(ValueError, match="pin an image"):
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

        def terminate(self):
            terminated.append(True)

    class Image:
        @staticmethod
        def from_registry(ref):
            image_refs.append(ref)
            return object()

    class App:
        @staticmethod
        def lookup(name):
            assert name == "forgeproof"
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

    result = run_locked_program("print('PASS')", tenant_id="tenant-a", run_id="run-a")

    assert result == "PASS"
    assert image_refs == ["registry.example/python@sha256:" + "a" * 64]
    assert create_args["block_network"] is True
    assert create_args["timeout"] == 60
    assert create_args["cpu"] == (0.25, 1.0)
    assert create_args["memory"] == (256, 1024)
    assert create_args["tags"]["tenant"] != "tenant-a"
    assert create_args["tags"]["run"] != "run-a"
    assert create_args["exec"][1]["timeout"] == 45
    assert terminated == [True]
