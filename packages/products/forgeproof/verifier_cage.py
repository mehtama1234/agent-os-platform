import difflib
import hashlib

from packages.plane1_execution.sandbox_adapter import run_locked_program_with_receipt
from packages.plane2_verification.verifier_cages.base import VerifierReport
from .adapter import ForgeProof


class Cage:
    def verify(self, run, artifacts):
        fx = ForgeProof().fixture()
        original = fx["buggy_file"]["content"]
        test = fx["locked_test_file"]["content"]
        candidate = artifacts["candidate"]
        # Local execution only accepts this single source transformation.
        permitted = candidate == original.replace(
            "return value or 3", "return 3 if value is None else value"
        )

        # Use a fresh module and test namespace for each case in one isolated interpreter.
        sources = [original, candidate] if permitted else [original]
        suite = test + "\ntest_explicit_zero_survives()"
        program = f"""import sys, types
for source in {sources!r}:
    module = types.ModuleType('src.client')
    sys.modules['src.client'] = module
    exec(source, module.__dict__)
    try:
        exec({suite!r}, {{}})
    except AssertionError:
        print('FAIL')
    else:
        print('PASS')
"""
        execution = run_locked_program_with_receipt(
            program,
            tenant_id=getattr(run, "tenant_id", None),
            run_id=getattr(run, "run_id", None),
        )
        outcomes = execution.output.splitlines()
        reproduced = outcomes[0] == "FAIL"
        passed = permitted and outcomes == ["FAIL", "PASS"]
        diff = list(
            difflib.unified_diff(
                original.splitlines(),
                candidate.splitlines(),
                "a/src/client.py",
                "b/src/client.py",
                lineterm="",
            )
        )
        lines = sum(line.startswith(("+", "-")) for line in diff[2:])
        return VerifierReport(
            verified=reproduced and passed and 0 < lines <= fx["max_diff_lines"],
            evidence=dict(
                diff_lines=lines,
                diff="\n".join(diff),
                locked_tests_passed=passed,
                reproduced=reproduced,
                test_sha256=hashlib.sha256(test.encode()).hexdigest(),
                execution_receipt=execution.receipt.__dict__,
            ),
            findings=[
                "Checked explicit zero, None and a positive retry count.",
                f"{lines} changed lines in src/client.py.",
            ],
            limits="The locked regression covers three inputs in the supplied fixture.",
        )
