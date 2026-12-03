"""Red-Green Acceptance Tests for Goal 3 (ADR-010): CiteDesk Policy-Provenance Pilot."""
from __future__ import annotations

import json
from pathlib import Path

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def test_two_hop_cross_reference_resolves_exhibit_and_pins_sha256():
    """CiteDesk must follow cross-references across documents and pin every claim to exact SHA-256 spans."""
    from packages.products.citedesk.corpus import VersionedCorpus  # noqa: PLC0415
    from packages.products.citedesk.provenance import MultiHopProvenanceEngine  # noqa: PLC0415

    fx = json.loads((FIXTURES / "citedesk_two_hop_corpus.json").read_text(encoding="utf-8"))
    corpus = VersionedCorpus.from_fixture(fx["documents"])
    engine = MultiHopProvenanceEngine(corpus=corpus)
    result = engine.answer_with_citations(question=fx["question"])

    assert result["hops_executed"] >= fx["expected_hops"]
    cited_ids = {c["doc_id"] for c in result["citations"]}
    for req_id in fx["required_cited_docs"]:
        assert req_id in cited_ids
    for c in result["citations"]:
        assert len(c["sha256"]) == 64 and c["span"]


def test_mid_case_policy_revision_selects_governing_effective_date():
    """When a refund policy changes mid-case, CiteDesk resolves the governing revision for the case timestamp."""
    from packages.products.citedesk.corpus import VersionedCorpus  # noqa: PLC0415
    from packages.products.citedesk.provenance import MultiHopProvenanceEngine  # noqa: PLC0415

    corpus = VersionedCorpus(documents=[
        {
            "doc_id": "refund_policy_v1",
            "effective_from": "2026-01-01T00:00:00Z",
            "effective_until": "2026-06-30T23:59:59Z",
            "text": "Auto-refund cap is $50 (5000 cents) for late delivery tickets.",
        },
        {
            "doc_id": "refund_policy_v2",
            "effective_from": "2026-07-01T00:00:00Z",
            "effective_until": "2026-12-31T23:59:59Z",
            "text": "Auto-refund cap is $75 (7500 cents) for late delivery tickets.",
        },
    ])
    engine = MultiHopProvenanceEngine(corpus=corpus)
    may_pol = engine.resolve_governing_policy(topic="refund_cap", as_of="2026-05-15T12:00:00Z")
    aug_pol = engine.resolve_governing_policy(topic="refund_cap", as_of="2026-08-15T12:00:00Z")
    assert may_pol["doc_id"] == "refund_policy_v1"
    assert aug_pol["doc_id"] == "refund_policy_v2"


def test_ungrounded_numeric_claim_rejected():
    """Verifier must reject any numeric claim not supported by an exact pinned source span."""
    from packages.products.citedesk.provenance import verify_claim_grounding  # noqa: PLC0415

    verdict = verify_claim_grounding(
        claims=[{"claim": "Helios guarantees $999M in debt.", "citations": []}],
        corpus_docs={},
    )
    assert verdict["verified"] is False
    assert len(verdict["ungrounded_claims"]) == 1
