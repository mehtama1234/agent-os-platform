import hashlib
import re

from packages.products.base import ProductAdapter, Question, ToolSpec


class CiteDesk(ProductAdapter):
    fixture_name = "citedesk_two_hop_corpus.json"
    action = ToolSpec(
        name="follow_exhibit",
        risk="read only",
        description="Resolve the note and its referenced exhibit",
    )
    question = Question(
        id="scope",
        prompt="Which obligations belong in the total?",
        recommended="Report senior notes and subsidiary guarantees separately, then add them.",
    )

    def prepare(self, fixture):
        main = fixture["documents"][0]
        exhibit = re.search(r"Exhibit [\d.]+", main["text"]).group()
        sources = [main] + [
            d for d in fixture["documents"][1:] if d["text"].startswith(exhibit)
        ]
        citations, total = [], 0
        for source in sources:
            span = next(s for s in source["text"].split(". ") if "$" in s)
            amount = int(re.search(r"\$(\d+)M", span)[1])
            total += amount
            citations.append(
                dict(
                    claim=f"${amount}M",
                    span=span,
                    source_id=source["doc_id"],
                    sha256=hashlib.sha256(source["text"].encode()).hexdigest(),
                )
            )
        return {"pinned_citations": citations, "total_usd_millions": total}
