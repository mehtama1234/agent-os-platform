"""FastAPI router for the CiteDesk Policy-Provenance Pilot & VaultOps Bridge (ADR-010)."""
from __future__ import annotations

from collections.abc import Callable
import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

from packages.products.citedesk.corpus import VersionedCorpus
from packages.products.citedesk.provenance import (
    MultiHopProvenanceEngine,
    verify_claim_grounding,
)
from .shadow_contract import PilotError

HOSTED_PURPOSE_RESPONSE = {
    503: {
        "model": PilotError,
        "description": "Hosted supplied-document analysis is disabled until purpose-specific consent is enforced",
    }
}

_FIXTURE_PATH = (
    Path(__file__).resolve().parents[2]
    / "specs"
    / "fixtures"
    / "citedesk_two_hop_corpus.json"
)

_DEFAULT_POLICY_DOCUMENTS: list[dict[str, Any]] = [
    {
        "doc_id": "refund_policy_v1",
        "topic": "refund_cap",
        "title": "VaultOps Late-Delivery Auto-Refund Policy v1 (H1 2026)",
        "effective_from": "2026-01-01T00:00:00Z",
        "effective_until": "2026-06-30T23:59:59Z",
        "text": "Auto-refund cap is $50 (5000 cents) for late delivery tickets.",
    },
    {
        "doc_id": "refund_policy_v2",
        "topic": "refund_cap",
        "title": "VaultOps Late-Delivery Auto-Refund Policy v2 (H2 2026)",
        "effective_from": "2026-07-01T00:00:00Z",
        "effective_until": "2026-12-31T23:59:59Z",
        "text": "Auto-refund cap is $75 (7500 cents) for late delivery tickets.",
    },
]


def _default_tenant() -> str:
    return "demo"


def _is_auth_enforced(request: Request) -> bool:
    return bool(getattr(request.app.state, "auth_enforced", False))


def _require_tenant_match(request: Request, tenant_id: str, owner: str) -> None:
    if _is_auth_enforced(request) and tenant_id != owner:
        raise HTTPException(status_code=403, detail="Cross-tenant access denied")


def load_default_pilot_corpus() -> VersionedCorpus:
    """Load the two-hop filing fixture plus versioned VaultOps policy revisions."""
    docs: list[dict[str, Any]] = []
    if _FIXTURE_PATH.exists():
        fx = json.loads(_FIXTURE_PATH.read_text(encoding="utf-8"))
        docs.extend(fx.get("documents", []))
    docs.extend(_DEFAULT_POLICY_DOCUMENTS)
    return VersionedCorpus(documents=docs)


def _corpus_from_override(documents: list[dict[str, Any]] | None) -> VersionedCorpus:
    if documents is not None:
        return VersionedCorpus(documents=documents)
    return load_default_pilot_corpus()


class MultiHopQueryRequest(BaseModel):
    tenant_id: str | None = None
    question: str = Field(..., min_length=1)
    documents: list[dict[str, Any]] | None = None
    max_hops: int = Field(default=4, ge=1, le=8)


class PolicyResolveRequest(BaseModel):
    tenant_id: str | None = None
    topic: str = Field(..., min_length=1)
    as_of: str = Field(..., min_length=1)
    case_id: str | None = None
    documents: list[dict[str, Any]] | None = None


class VerifyGroundingRequest(BaseModel):
    tenant_id: str | None = None
    claims: list[dict[str, Any]]
    documents: list[dict[str, Any]] | dict[str, Any] | None = None


def make_router(tenant_dep: Callable[..., Any] | None = None) -> APIRouter:
    """Create the CiteDesk Pilot router wired with an optional tenant auth dependency."""
    api = APIRouter(
        prefix="/v1/citedesk/pilot",
        tags=["citedesk-pilot"],
        responses=HOSTED_PURPOSE_RESPONSE,
    )
    dep = tenant_dep or _default_tenant

    @api.get("/corpus")
    def get_pilot_corpus(
        request: Request,
        tenant_id: str | None = Query(default=None),
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        """Return the default CiteDesk pilot corpus with SHA-256 hashes and effective dates."""
        if tenant_id is not None:
            _require_tenant_match(request, tenant_id, owner)
        corpus = load_default_pilot_corpus()
        default_question = (
            "What is Acme Corp's total off-balance-sheet debt including subsidiary guarantees?"
        )
        if _FIXTURE_PATH.exists():
            fx = json.loads(_FIXTURE_PATH.read_text(encoding="utf-8"))
            default_question = fx.get("question", default_question)
        result: dict[str, Any] = {
            "default_question": default_question,
            "default_policy_topic": "refund_cap",
            "documents": [doc.to_dict() for doc in corpus.all_documents()],
        }
        if _is_auth_enforced(request):
            result["tenant_id"] = owner
        return result

    @api.post("/query", responses=HOSTED_PURPOSE_RESPONSE)
    def query_multihop_provenance(
        req: MultiHopQueryRequest,
        request: Request,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        """Run multi-hop cross-reference resolution and return SHA-256 pinned citations."""
        if req.tenant_id is not None:
            _require_tenant_match(request, req.tenant_id, owner)
        corpus = _corpus_from_override(req.documents)
        engine = MultiHopProvenanceEngine(corpus=corpus)
        result = engine.answer_with_citations(question=req.question, max_hops=req.max_hops)
        if _is_auth_enforced(request):
            result["tenant_id"] = owner
        return result

    @api.post("/policy/resolve", responses=HOSTED_PURPOSE_RESPONSE)
    def resolve_governing_policy(
        req: PolicyResolveRequest,
        request: Request,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        """Resolve the governing policy revision active at a VaultOps case timestamp."""
        if req.tenant_id is not None:
            _require_tenant_match(request, req.tenant_id, owner)
        corpus = _corpus_from_override(req.documents)
        engine = MultiHopProvenanceEngine(corpus=corpus)
        try:
            resolved = engine.resolve_governing_policy(topic=req.topic, as_of=req.as_of)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=f"Invalid timestamp: {exc}") from exc
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

        if req.case_id is not None:
            resolved["vaultops_case_id"] = req.case_id
        if _is_auth_enforced(request):
            resolved["tenant_id"] = owner
        return resolved

    @api.post("/verify", responses=HOSTED_PURPOSE_RESPONSE)
    def verify_grounding(
        req: VerifyGroundingRequest,
        request: Request,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        """Verify claim-to-span grounding and reject any ungrounded numeric or factual claim."""
        if req.tenant_id is not None:
            _require_tenant_match(request, req.tenant_id, owner)
        corpus_docs: Any = (
            req.documents if req.documents is not None else load_default_pilot_corpus()
        )
        result = verify_claim_grounding(claims=req.claims, corpus_docs=corpus_docs)
        if _is_auth_enforced(request):
            result["tenant_id"] = owner
        return result

    return api


router = make_router(None)
