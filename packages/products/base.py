import json
from pathlib import Path

from pydantic import BaseModel

from packages.core.schemas import ProofBundle

ROOT = Path(__file__).resolve().parents[2]


class ToolSpec(BaseModel):
    name: str
    risk: str
    description: str


class Question(BaseModel):
    id: str
    prompt: str
    recommended: str


class ProductAdapter:
    fixture_name: str
    action: ToolSpec
    question: Question

    def fixture(self):
        return json.loads(
            (ROOT / "specs" / "fixtures" / self.fixture_name).read_bytes()
        )

    def build_action_space(self, run_ctx):
        return [self.action]

    def clarification_questions(self, task):
        return [self.question]

    def build_proof_bundle(self, run, verifier_report):
        return ProofBundle(
            run_id=run.run_id,
            product=run.product,
            verified=verifier_report.verified,
            summary_bullets=verifier_report.findings,
            evidence=verifier_report.evidence,
            what_proof_does_not_establish=verifier_report.limits,
        )
