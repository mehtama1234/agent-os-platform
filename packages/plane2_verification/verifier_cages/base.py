from typing import Protocol

from pydantic import BaseModel

from packages.core.schemas import Evidence


class VerifierReport(BaseModel):
    verified: bool
    evidence: Evidence
    findings: list[str]
    limits: str


class VerifierCage(Protocol):
    def verify(self, run, artifacts) -> VerifierReport: ...
