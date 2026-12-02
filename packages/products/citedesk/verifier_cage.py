import hashlib
import re

from packages.plane2_verification.verifier_cages.base import VerifierReport
from .adapter import CiteDesk


class Cage:
    def verify(self, run, artifacts):
        fx = CiteDesk().fixture()
        docs = {d["doc_id"]: d["text"] for d in fx["documents"]}
        cites = artifacts["pinned_citations"]
        valid = [
            c
            for c in cites
            if c["source_id"] in docs
            and c["span"]
            and c["span"] in docs[c["source_id"]]
            and re.fullmatch(r"\$\d+M", c["claim"])
            and c["claim"] in c["span"]
            and c["sha256"] == hashlib.sha256(docs[c["source_id"]].encode()).hexdigest()
        ]
        total = sum(int(c["claim"][1:-1]) for c in valid)
        passed = (
            [c["source_id"] for c in valid] == fx["required_cited_docs"]
            and len(valid) == len(cites)
            and total
            == artifacts["total_usd_millions"]
            == fx["expected_total_usd_millions"]
        )
        return VerifierReport(
            verified=passed,
            evidence=artifacts,
            findings=[
                f"Combined obligations total ${total}M.",
                "Senior notes and subsidiary guarantees have separate source spans.",
            ],
            limits="Only the guarantee is identified as off-balance-sheet. Source hashes establish the identity of fixture text.",
        )
