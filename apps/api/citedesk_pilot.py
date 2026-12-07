"""FastAPI router for the CiteDesk Policy-Provenance Pilot & VaultOps Bridge (ADR-010)."""
from __future__ import annotations

from collections.abc import Callable
from hashlib import sha256
import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field

from packages.products.citedesk.corpus import VersionedCorpus
from packages.products.citedesk.provenance import (
    MultiHopProvenanceEngine,
    verify_claim_grounding,
)
from .shadow_contract import PilotError
from .citedesk_evidence import (
    CITEDESK_EVIDENCE_VERSION,
    MAX_CITEDESK_EVIDENCE_CLAIMS_BYTES,
    CiteDeskEvidenceStore,
    evidence_authorization_digest,
    normalize_source_documents,
    source_snapshot_digest,
)

HOSTED_PURPOSE_RESPONSE = {
    503: {
        "model": PilotError,
        "description": "Hosted route is held or required CiteDesk encryption is not configured",
    }
}
CITEDESK_SNAPSHOT_BODY_LIMIT_RESPONSES = {
    413: {
        "description": "Request body exceeds the 16 MiB transport limit",
        "headers": {
            "Cache-Control": {
                "schema": {"type": "string", "const": "no-store"}
            }
        },
        "content": {
            "application/json": {
                "schema": {
                    "type": "object",
                    "properties": {"detail": {"type": "string"}},
                    "required": ["detail"],
                }
            }
        },
    }
}
DEFAULT_CITEDESK_QUERY_MAX_HOPS = 4
PERSISTED_EVIDENCE_RESPONSES = {
    **HOSTED_PURPOSE_RESPONSE,
    200: {
        "headers": {
            "Cache-Control": {
                "description": "Prevents caching tenant-scoped encrypted evidence metadata.",
                "schema": {"type": "string", "example": "no-store"},
            }
        }
    },
    403: {
        "model": PilotError,
        "description": "Exact evaluation and retention grants plus a registered, non-withdrawn source family are required",
        "headers": {
            "Cache-Control": {
                "description": "Prevents caching tenant-scoped authorization results.",
                "schema": {"type": "string", "example": "no-store"},
            }
        },
    },
}

EXACT_EVALUATION_RESPONSES = {
    200: {
        "headers": {
            "Cache-Control": {
                "description": "Prevents caching of tenant-scoped evaluation results.",
                "schema": {"type": "string", "example": "no-store"},
            }
        }
    },
    403: {
        "model": PilotError,
        "description": "Exact active evaluation grant required for this operation snapshot",
    },
}

PREPARATION_RESPONSES = {
    200: {
        "headers": {
            "Cache-Control": {
                "description": "Prevents caching of tenant-scoped preparation results.",
                "schema": {"type": "string", "example": "no-store"},
            }
        }
    },
    403: {
        "model": PilotError,
        "description": "Authenticated tenant mismatch or unregistered, inactive, or mismatched CiteDesk source-family member",
    },
}

CITEDESK_DELETE_RESPONSES = {
    401: {
        "model": PilotError,
        "description": "Tenant credential required",
        "headers": {
            "Cache-Control": {
                "description": "Prevents caching of tenant authentication failures.",
                "schema": {"type": "string", "example": "no-store"},
            }
        },
    },
    200: {
        "headers": {
            "Cache-Control": {
                "description": "Prevents caching of tenant-scoped deletion receipts.",
                "schema": {"type": "string", "example": "no-store"},
            }
        }
    },
    404: {
        "model": PilotError,
        "description": "Evidence not found or already purged",
        "headers": {
            "Cache-Control": {
                "description": "Prevents caching of tenant-scoped deletion status.",
                "schema": {"type": "string", "example": "no-store"},
            }
        },
    },
    503: {
        "model": PilotError,
        "description": "CiteDesk evidence storage is not configured",
        "headers": {
            "Cache-Control": {
                "description": "Prevents caching of tenant-scoped storage status.",
                "schema": {"type": "string", "example": "no-store"},
            }
        },
    },
}

CITEDESK_RETENTION_PURGE_RESPONSES = {
    401: {
        "model": PilotError,
        "description": "Tenant credential required",
        "headers": {
            "Cache-Control": {
                "description": "Prevents caching of tenant authentication failures.",
                "schema": {"type": "string", "example": "no-store"},
            }
        },
    },
    200: {
        "headers": {
            "Cache-Control": {
                "description": "Prevents caching of tenant-scoped deletion receipts.",
                "schema": {"type": "string", "example": "no-store"},
            }
        }
    },
    503: {
        "model": PilotError,
        "description": "CiteDesk evidence storage is not configured",
        "headers": {
            "Cache-Control": {
                "description": "Prevents caching of tenant-scoped storage status.",
                "schema": {"type": "string", "example": "no-store"},
            }
        },
    },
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

MAX_EVALUATION_CLAIMS_BYTES = MAX_CITEDESK_EVIDENCE_CLAIMS_BYTES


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


def load_default_question() -> str:
    """Return the checked-in corpus question allowed as a synthetic demo."""
    default_question = (
        "What is Acme Corp's total off-balance-sheet debt including subsidiary guarantees?"
    )
    if _FIXTURE_PATH.exists():
        fx = json.loads(_FIXTURE_PATH.read_text(encoding="utf-8"))
        return fx.get("question", default_question)
    return default_question


def query_snapshot_digest(
    *, question: str, documents: list[dict[str, Any]], max_hops: int,
    source_family_binding: dict[str, str] | None = None,
) -> str:
    """Bind evaluation authorization to the exact query prompt, corpus, and bounds."""
    payload = {
        "format": "citedesk-query-snapshot.v1",
        "question": question,
        "documents": documents,
        "max_hops": max_hops,
    }
    if source_family_binding is not None:
        payload["source_family_binding"] = source_family_binding
    canonical = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), allow_nan=False
    )
    return sha256(canonical.encode("utf-8")).hexdigest()


def evaluation_snapshot_digest(
    *, operation: str, scope: dict[str, Any], documents: list[dict[str, Any]]
) -> str:
    """Bind exact operation inputs and normalized source documents to a grant."""
    payload = {
        "format": "citedesk-evaluation-snapshot.v1",
        "operation": operation,
        "scope": scope,
        "documents": documents,
    }
    canonical = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), allow_nan=False
    )
    return sha256(canonical.encode("utf-8")).hexdigest()


def _corpus_from_override(documents: list[dict[str, Any]] | None) -> VersionedCorpus:
    if documents is not None:
        return VersionedCorpus(documents=documents)
    return load_default_pilot_corpus()


class MultiHopQueryRequest(BaseModel):
    tenant_id: str | None = None
    question: str = Field(..., min_length=1, max_length=4096)
    documents: list[dict[str, Any]] | None = Field(default=None, min_length=1, max_length=100)
    source_ref: str | None = Field(default=None, min_length=1, max_length=256)
    source_family_id: str | None = Field(default=None, min_length=1, max_length=256)
    evaluation_grant_id: str | None = Field(default=None, min_length=32, max_length=32)
    max_hops: int = Field(default=DEFAULT_CITEDESK_QUERY_MAX_HOPS, ge=1, le=8)


class CiteDeskQueryPrepareRequest(BaseModel):
    tenant_id: str | None = None
    source_ref: str = Field(min_length=1, max_length=256)
    source_family_id: str | None = Field(default=None, min_length=1, max_length=256)
    question: str = Field(..., min_length=1, max_length=4096)
    documents: list[dict[str, Any]] | None = Field(default=None, min_length=1, max_length=100)
    max_hops: int = Field(default=DEFAULT_CITEDESK_QUERY_MAX_HOPS, ge=1, le=8)


class PolicyResolveRequest(BaseModel):
    tenant_id: str | None = None
    topic: str = Field(..., min_length=1, max_length=256)
    as_of: str = Field(..., min_length=1, max_length=128)
    case_id: str | None = Field(default=None, max_length=256)
    documents: list[dict[str, Any]] | None = Field(default=None, min_length=1, max_length=100)
    source_ref: str | None = Field(default=None, min_length=1, max_length=256)
    source_family_id: str | None = Field(default=None, min_length=1, max_length=256)
    evaluation_grant_id: str | None = Field(default=None, min_length=32, max_length=32)


class VerifyGroundingRequest(BaseModel):
    tenant_id: str | None = None
    claims: list[dict[str, Any]] = Field(..., max_length=1000)
    documents: list[dict[str, Any]] | None = Field(default=None, min_length=1, max_length=100)
    source_ref: str | None = Field(default=None, min_length=1, max_length=256)
    source_family_id: str | None = Field(default=None, min_length=1, max_length=256)
    evaluation_grant_id: str | None = Field(default=None, min_length=32, max_length=32)


class PolicyResolvePrepareRequest(BaseModel):
    tenant_id: str | None = None
    source_ref: str = Field(..., min_length=1, max_length=256)
    source_family_id: str | None = Field(default=None, min_length=1, max_length=256)
    topic: str = Field(..., min_length=1, max_length=256)
    as_of: str = Field(..., min_length=1, max_length=128)
    case_id: str | None = Field(default=None, max_length=256)
    documents: list[dict[str, Any]] = Field(..., min_length=1, max_length=100)


class VerifyGroundingPrepareRequest(BaseModel):
    tenant_id: str | None = None
    source_ref: str = Field(..., min_length=1, max_length=256)
    source_family_id: str | None = Field(default=None, min_length=1, max_length=256)
    claims: list[dict[str, Any]] = Field(..., max_length=1000)
    documents: list[dict[str, Any]] = Field(..., min_length=1, max_length=100)


class CiteDeskEvidenceRequest(BaseModel):
    tenant_id: str | None = None
    source_ref: str = Field(..., min_length=1, max_length=256)
    source_family_id: str = Field(..., min_length=1, max_length=256)
    as_of: str = Field(..., min_length=1, max_length=128)
    documents: list[dict[str, Any]] = Field(..., min_length=1, max_length=100)
    claims: list[dict[str, Any]] = Field(
        ...,
        max_length=1000,
        description=(
            "At most 2,000,000 canonical UTF-8 bytes total; each claim text "
            "is at most 16,000 bytes and each citations array at most 50 items."
        ),
    )
    evaluation_grant_id: str = Field(..., min_length=32, max_length=32)
    retention_grant_id: str = Field(..., min_length=32, max_length=32)
    retention_until: str = Field(..., min_length=1, max_length=128)


class CiteDeskEvidencePrepareRequest(BaseModel):
    tenant_id: str | None = None
    source_ref: str = Field(..., min_length=1, max_length=256)
    source_family_id: str = Field(..., min_length=1, max_length=256)
    as_of: str = Field(..., min_length=1, max_length=128)
    documents: list[dict[str, Any]] = Field(..., min_length=1, max_length=100)
    claims: list[dict[str, Any]] = Field(
        ...,
        max_length=1000,
        description=(
            "At most 2,000,000 canonical UTF-8 bytes total; each claim text "
            "is at most 16,000 bytes and each citations array at most 50 items."
        ),
    )
    retention_until: str = Field(..., min_length=1, max_length=128)


def make_router(
    tenant_dep: Callable[..., Any] | None = None,
    evidence_store: CiteDeskEvidenceStore | None = None,
    purpose_consents=None,
    source_family_registry=None,
) -> APIRouter:
    """Create the CiteDesk Pilot router wired with an optional tenant auth dependency."""
    api = APIRouter(
        prefix="/v1/citedesk/pilot",
        tags=["citedesk-pilot"],
    )
    dep = tenant_dep or _default_tenant

    async def registered_source_binding(
        req, owner: str, request: Request, documents: list[dict[str, Any]],
        *, require_source_authorization: bool = True,
    ) -> dict[str, str] | None:
        """Bind hosted custom CiteDesk inputs to an active registered family member."""
        family_id = getattr(req, "source_family_id", None)
        source_ref = getattr(req, "source_ref", None)
        hosted = getattr(getattr(request.app.state, "runtime", None), "environment", "development") in {
            "staging", "production"
        }
        if family_id is None:
            if hosted:
                raise HTTPException(
                    status_code=403,
                    detail="Hosted custom CiteDesk documents require an active registered source family",
                )
            return None
        if source_family_registry is None or not source_ref:
            raise HTTPException(status_code=503, detail="CiteDesk source-family registry is not configured")
        try:
            normalized = normalize_source_documents(documents)
        except (TypeError, ValueError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        family = await source_family_registry.get(owner, family_id)
        source_digest = source_snapshot_digest(normalized)
        member = next(
            (
                item for item in (family or {}).get("source_authorization", {}).get("sources", [])
                if item.get("source_ref") == source_ref
                and item.get("source_sha256") == source_digest
            ),
            None,
        )
        if (
            family is None
            or family.get("status") != "active"
            or (require_source_authorization and member is None)
        ):
            raise HTTPException(
                status_code=403,
            detail="CiteDesk documents do not match an active authorized source-family binding",
            )
        return {
            "source_family_id": family_id,
            "registration_sha256": family["registration_sha256"],
            "source_sha256": source_digest,
        }

    def evaluation_snapshot(req, operation: str, scope: dict[str, Any]):
        """Normalize source rows and digest every input consumed by one operation."""
        try:
            if not isinstance(req.documents, list):
                raise ValueError("supplied documents must be a list of source documents")
            documents = normalize_source_documents(req.documents)
            if "claims" in scope:
                claims_bytes = json.dumps(
                    scope["claims"],
                    sort_keys=True,
                    separators=(",", ":"),
                    ensure_ascii=False,
                    allow_nan=False,
                ).encode("utf-8")
                if len(claims_bytes) > MAX_EVALUATION_CLAIMS_BYTES:
                    raise ValueError(
                        "the claim snapshot must be at most 2 MB"
                    )
        except (TypeError, ValueError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return documents, evaluation_snapshot_digest(
            operation=operation, scope=scope, documents=documents
        )

    def authorized_documents(
        req,
        owner: str,
        request: Request,
        *,
        operation: str,
        scope: dict[str, Any],
    ) -> tuple[list[dict[str, Any]] | None, str | None]:
        """Atomically authorize and record an exact CiteDesk evaluation use."""
        if req.documents is None:
            if _is_auth_enforced(request):
                raise HTTPException(
                    status_code=403,
                    detail="Hosted CiteDesk evaluation requires supplied documents and an exact evaluation grant",
                )
            return None, None
        if purpose_consents is None:
            raise HTTPException(status_code=503, detail="CiteDesk purpose consent is not configured")
        if not req.source_ref or not req.evaluation_grant_id:
            raise HTTPException(status_code=403, detail="An exact evaluation grant is required for this operation")
        documents, digest = evaluation_snapshot(req, operation, scope)
        if not purpose_consents.authorize_and_record_use(
            owner,
            req.evaluation_grant_id,
            purpose="evaluation",
            source_ref=req.source_ref,
            source_sha256=digest,
            operation=operation,
            snapshot_sha256=digest,
            source_family_id=(scope.get("source_family_binding") or {}).get(
                "source_family_id"
            ),
            source_family_member_sha256=(scope.get("source_family_binding") or {}).get(
                "source_sha256"
            ),
            product=(
                "citedesk"
                if (scope.get("source_family_binding") or {}).get("source_family_id")
                else None
            ),
        ):
            raise HTTPException(
                status_code=403,
                detail="Evaluation grant does not authorize this exact CiteDesk operation snapshot",
            )
        return documents, digest

    def query_snapshot(req) -> list[dict[str, Any]]:
        if req.documents is not None:
            try:
                return normalize_source_documents(req.documents)
            except (TypeError, ValueError) as exc:
                raise HTTPException(status_code=422, detail=str(exc)) from exc
        return [
            document.to_dict()
            for document in load_default_pilot_corpus().all_documents()
        ]

    async def authorize_query(req, owner: str, request: Request):
        """Require exact prompt/corpus scope except for the fixed synthetic demo."""
        if (
            req.documents is None
            and req.question == load_default_question()
            and req.max_hops == DEFAULT_CITEDESK_QUERY_MAX_HOPS
            and req.source_family_id is None
            and req.source_ref is None
            and req.evaluation_grant_id is None
        ):
            return None, None
        if not req.source_ref or not req.evaluation_grant_id:
            raise HTTPException(
                status_code=403,
                detail="An exact evaluation grant is required for this CiteDesk query",
            )
        if purpose_consents is None:
            raise HTTPException(
                status_code=503, detail="CiteDesk purpose consent is not configured"
            )
        documents = query_snapshot(req)
        family_binding = (
            await registered_source_binding(req, owner, request, documents)
            if req.documents is not None
            else None
        )
        digest = query_snapshot_digest(
            question=req.question, documents=documents, max_hops=req.max_hops,
            source_family_binding=family_binding,
        )
        if not purpose_consents.authorize_and_record_use(
            owner,
            req.evaluation_grant_id,
            purpose="evaluation",
            source_ref=req.source_ref,
            source_sha256=digest,
            operation="citedesk.query",
            snapshot_sha256=digest,
            source_family_id=(family_binding or {}).get("source_family_id"),
            source_family_member_sha256=(family_binding or {}).get("source_sha256"),
            product="citedesk" if family_binding is not None else None,
        ):
            raise HTTPException(
                status_code=403,
                detail="Evaluation grant does not authorize this exact CiteDesk query snapshot",
            )
        return documents, digest

    @api.get(
        "/corpus",
        responses={
            200: {
                "headers": {
                    "Cache-Control": {
                        "description": "Prevents caching of tenant-scoped response data.",
                        "schema": {"type": "string", "example": "no-store"},
                    }
                }
            },
            403: {
                "model": PilotError,
                "description": "Authenticated tenant mismatch",
            },
        },
    )
    def get_pilot_corpus(
        request: Request,
        response: Response,
        tenant_id: str | None = Query(default=None),
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        """Return the default CiteDesk pilot corpus with SHA-256 hashes and effective dates."""
        response.headers["Cache-Control"] = "no-store"
        if tenant_id is not None:
            _require_tenant_match(request, tenant_id, owner)
        corpus = load_default_pilot_corpus()
        result: dict[str, Any] = {
            "default_question": load_default_question(),
            "default_policy_topic": "refund_cap",
            "documents": [doc.to_dict() for doc in corpus.all_documents()],
        }
        if _is_auth_enforced(request):
            result["tenant_id"] = owner
        return result

    @api.post(
        "/query/prepare",
        responses={
            **CITEDESK_SNAPSHOT_BODY_LIMIT_RESPONSES,
            200: {
                "headers": {
                    "Cache-Control": {
                        "description": "Prevents caching of tenant-scoped response data.",
                        "schema": {"type": "string", "example": "no-store"},
                    }
                }
            },
            403: {
                "model": PilotError,
                "description": "Authenticated tenant mismatch",
            },
        },
    )
    async def prepare_query_snapshot(
        req: CiteDeskQueryPrepareRequest,
        request: Request,
        response: Response,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        """Digest an exact query/corpus snapshot so its owner can grant evaluation."""
        response.headers["Cache-Control"] = "no-store"
        if req.tenant_id is not None:
            _require_tenant_match(request, req.tenant_id, owner)
        documents = query_snapshot(req)
        family_binding = (
            await registered_source_binding(
                req, owner, request, documents, require_source_authorization=False
            )
            if req.documents is not None
            else None
        )
        return {
            "tenant_id": owner if _is_auth_enforced(request) else req.tenant_id,
            "source_ref": req.source_ref,
            "source_sha256": query_snapshot_digest(
                question=req.question,
                documents=documents,
                max_hops=req.max_hops,
                source_family_binding=family_binding,
            ),
            "document_count": len(documents),
            "purpose_grants_required": ["evaluation"],
            **({"source_family_id": req.source_family_id} if family_binding else {}),
        }

    @api.post(
        "/query",
        responses={
            **CITEDESK_SNAPSHOT_BODY_LIMIT_RESPONSES,
            200: {
                "headers": {
                    "Cache-Control": {
                        "description": "Prevents caching of tenant-scoped response data.",
                        "schema": {"type": "string", "example": "no-store"},
                    }
                }
            },
            403: {
                "model": PilotError,
                "description": "Exact active evaluation grant required for this query snapshot",
            },
        },
    )
    async def query_multihop_provenance(
        req: MultiHopQueryRequest,
        request: Request,
        response: Response,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        """Run multi-hop cross-reference resolution and return SHA-256 pinned citations."""
        response.headers["Cache-Control"] = "no-store"
        if req.tenant_id is not None:
            _require_tenant_match(request, req.tenant_id, owner)
        documents, digest = await authorize_query(req, owner, request)
        corpus = _corpus_from_override(documents)
        engine = MultiHopProvenanceEngine(corpus=corpus)
        result = engine.answer_with_citations(question=req.question, max_hops=req.max_hops)
        if _is_auth_enforced(request):
            result["tenant_id"] = owner
        if digest is not None:
            result.update(source_ref=req.source_ref, source_sha256=digest, purpose="evaluation")
            if req.source_family_id is not None and req.documents is not None:
                result["source_family_id"] = req.source_family_id
        return result

    @api.post(
        "/policy/resolve/prepare",
        responses={**PREPARATION_RESPONSES, **CITEDESK_SNAPSHOT_BODY_LIMIT_RESPONSES},
    )
    async def prepare_policy_resolution(
        req: PolicyResolvePrepareRequest,
        request: Request,
        response: Response,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        """Digest an exact policy resolution request for purpose-grant creation."""
        response.headers["Cache-Control"] = "no-store"
        if req.tenant_id is not None:
            _require_tenant_match(request, req.tenant_id, owner)
        family_binding = await registered_source_binding(
            req, owner, request, req.documents, require_source_authorization=False
        )
        scope = {"topic": req.topic, "as_of": req.as_of, "case_id": req.case_id}
        if family_binding is not None:
            scope["source_family_binding"] = family_binding
        _documents, digest = evaluation_snapshot(
            req, "citedesk.policy.resolve", scope
        )
        return {
            "tenant_id": owner if _is_auth_enforced(request) else req.tenant_id,
            "source_ref": req.source_ref,
            "source_sha256": digest,
            "document_count": len(req.documents),
            "purpose_grants_required": ["evaluation"],
            "source_family_id": req.source_family_id,
        }

    @api.post(
        "/policy/resolve",
        responses={**EXACT_EVALUATION_RESPONSES, **CITEDESK_SNAPSHOT_BODY_LIMIT_RESPONSES},
    )
    async def resolve_governing_policy(
        req: PolicyResolveRequest,
        request: Request,
        response: Response,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        """Resolve the governing policy revision active at a VaultOps case timestamp."""
        response.headers["Cache-Control"] = "no-store"
        if req.tenant_id is not None:
            _require_tenant_match(request, req.tenant_id, owner)
        family_binding = (
            await registered_source_binding(req, owner, request, req.documents)
            if req.documents is not None
            else None
        )
        scope = {"topic": req.topic, "as_of": req.as_of, "case_id": req.case_id}
        if family_binding is not None:
            scope["source_family_binding"] = family_binding
        documents, digest = authorized_documents(
            req,
            owner,
            request,
            operation="citedesk.policy.resolve",
            scope=scope,
        )
        corpus = _corpus_from_override(documents)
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
        if digest is not None:
            resolved.update(source_ref=req.source_ref, source_sha256=digest, purpose="evaluation")
            if req.source_family_id is not None and req.documents is not None:
                resolved["source_family_id"] = req.source_family_id
        return resolved

    @api.post(
        "/verify/prepare",
        responses={**PREPARATION_RESPONSES, **CITEDESK_SNAPSHOT_BODY_LIMIT_RESPONSES},
    )
    async def prepare_grounding_verification(
        req: VerifyGroundingPrepareRequest,
        request: Request,
        response: Response,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        """Digest exact claims and corpus inputs for evaluation-grant creation."""
        response.headers["Cache-Control"] = "no-store"
        if req.tenant_id is not None:
            _require_tenant_match(request, req.tenant_id, owner)
        family_binding = await registered_source_binding(
            req, owner, request, req.documents, require_source_authorization=False
        )
        scope = {"claims": req.claims}
        if family_binding is not None:
            scope["source_family_binding"] = family_binding
        _documents, digest = evaluation_snapshot(req, "citedesk.verify", scope)
        return {
            "tenant_id": owner if _is_auth_enforced(request) else req.tenant_id,
            "source_ref": req.source_ref,
            "source_sha256": digest,
            "document_count": len(req.documents),
            "claim_count": len(req.claims),
            "purpose_grants_required": ["evaluation"],
            "source_family_id": req.source_family_id,
        }

    @api.post(
        "/verify",
        responses={**EXACT_EVALUATION_RESPONSES, **CITEDESK_SNAPSHOT_BODY_LIMIT_RESPONSES},
    )
    async def verify_grounding(
        req: VerifyGroundingRequest,
        request: Request,
        response: Response,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        """Verify claim-to-span grounding and reject any ungrounded numeric or factual claim."""
        response.headers["Cache-Control"] = "no-store"
        if req.tenant_id is not None:
            _require_tenant_match(request, req.tenant_id, owner)
        family_binding = (
            await registered_source_binding(req, owner, request, req.documents)
            if req.documents is not None
            else None
        )
        scope = {"claims": req.claims}
        if family_binding is not None:
            scope["source_family_binding"] = family_binding
        documents, digest = authorized_documents(
            req,
            owner,
            request,
            operation="citedesk.verify",
            scope=scope,
        )
        corpus_docs: Any = documents if documents is not None else load_default_pilot_corpus()
        result = verify_claim_grounding(claims=req.claims, corpus_docs=corpus_docs)
        if _is_auth_enforced(request):
            result["tenant_id"] = owner
        if digest is not None:
            result.update(source_ref=req.source_ref, source_sha256=digest, purpose="evaluation")
            if req.source_family_id is not None and req.documents is not None:
                result["source_family_id"] = req.source_family_id
        return result

    @api.post(
        "/evidence/prepare",
        responses={**PREPARATION_RESPONSES, **CITEDESK_SNAPSHOT_BODY_LIMIT_RESPONSES},
    )
    async def prepare_persisted_evidence(
        req: CiteDeskEvidencePrepareRequest,
        request: Request,
        response: Response,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        """Return the exact snapshot digest needed to create purpose grants."""
        if req.tenant_id is not None:
            _require_tenant_match(request, req.tenant_id, owner)
        response.headers["Cache-Control"] = "no-store"
        try:
            documents = normalize_source_documents(req.documents)
            await registered_source_binding(
                req, owner, request, documents, require_source_authorization=False
            )
            source_digest = source_snapshot_digest(documents)
            digest = evidence_authorization_digest(
                source_ref=req.source_ref,
                source_family_id=req.source_family_id,
                as_of=req.as_of,
                documents=documents,
                claims=req.claims,
                retention_until=req.retention_until,
            )
        except (TypeError, ValueError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return {
            "tenant_id": owner if _is_auth_enforced(request) else req.tenant_id,
            "source_ref": req.source_ref,
            "source_sha256": digest,
            "source_documents_sha256": source_digest,
            "document_count": len(documents),
            "claim_count": len(req.claims),
            "schema_version": CITEDESK_EVIDENCE_VERSION,
            "purpose_grants_required": ["evaluation", "retention"],
        }

    @api.post(
        "/evidence",
        responses={**PERSISTED_EVIDENCE_RESPONSES, **CITEDESK_SNAPSHOT_BODY_LIMIT_RESPONSES},
    )
    def persist_verified_evidence(
        req: CiteDeskEvidenceRequest,
        request: Request,
        response: Response,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        if req.tenant_id is not None:
            _require_tenant_match(request, req.tenant_id, owner)
        response.headers["Cache-Control"] = "no-store"
        if (
            evidence_store is None
            or purpose_consents is None
            or not evidence_store.encryption_ready
        ):
            raise HTTPException(
                status_code=503,
                detail="CiteDesk evidence encryption is not configured",
            )
        try:
            result = evidence_store.put(
                owner,
                source_ref=req.source_ref,
                source_family_id=req.source_family_id,
                documents=req.documents,
                claims=req.claims,
                as_of=req.as_of,
                evaluation_grant_id=req.evaluation_grant_id,
                retention_grant_id=req.retention_grant_id,
                retention_until=req.retention_until,
                authorization_sha256=evidence_authorization_digest(
                    source_ref=req.source_ref,
                    source_family_id=req.source_family_id,
                    as_of=req.as_of,
                    documents=req.documents,
                    claims=req.claims,
                    retention_until=req.retention_until,
                ),
            )
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except (TypeError, ValueError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        result["tenant_id"] = owner if _is_auth_enforced(request) else req.tenant_id
        return result

    @api.get("/evidence/{evidence_id}", responses=HOSTED_PURPOSE_RESPONSE)
    def get_persisted_evidence(
        evidence_id: str,
        request: Request,
        response: Response,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        response.headers["Cache-Control"] = "no-store"
        if evidence_store is None or not evidence_store.encryption_ready:
            raise HTTPException(
                status_code=503,
                detail="CiteDesk evidence decryption is not configured",
            )
        record = evidence_store.load(owner, evidence_id)
        if record is None:
            raise HTTPException(status_code=404, detail="CiteDesk evidence not found")
        if "payload" not in record:
            raise HTTPException(status_code=410, detail=record.get("unavailable_reason", "evidence unavailable"))
        return {
            "tenant_id": owner if _is_auth_enforced(request) else None,
            "evidence_id": evidence_id,
            "schema_version": record["schema_version"],
            "source_ref": record["source_ref"],
            "source_family_id": record["source_family_id"],
            "source_sha256": record["source_sha256"],
            "authorization_sha256": record["authorization_sha256"],
            "receipt_sha256": record["receipt_sha256"],
            "retention_until": record["retention_until"],
            "documents": record["payload"]["documents"],
            "claims": record["payload"]["claims"],
            "verification": record["payload"]["verification"],
        }

    @api.delete("/evidence/{evidence_id}", responses=CITEDESK_DELETE_RESPONSES)
    def purge_persisted_evidence(
        evidence_id: str,
        request: Request,
        response: Response,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        response.headers["Cache-Control"] = "no-store"
        if evidence_store is None:
            raise HTTPException(status_code=503, detail="CiteDesk evidence storage is not configured")
        purged = evidence_store.purge(owner, evidence_id)
        if not purged:
            raise HTTPException(status_code=404, detail="CiteDesk evidence not found or already purged")
        return {"tenant_id": owner if _is_auth_enforced(request) else None,
                "evidence_id": evidence_id, "purged": True}

    @api.post("/evidence/retention/purge", responses=CITEDESK_RETENTION_PURGE_RESPONSES)
    def purge_expired_persisted_evidence(
        request: Request,
        response: Response,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        response.headers["Cache-Control"] = "no-store"
        if evidence_store is None:
            raise HTTPException(status_code=503, detail="CiteDesk evidence storage is not configured")
        expiry = evidence_store.purge_expired(owner)
        inactive = evidence_store.purge_inactive_grants(owner)
        return {
            "tenant_id": owner if _is_auth_enforced(request) else None,
            "expired_artifacts_purged": expiry["purged_count"],
            "inactive_grant_artifacts_purged": inactive["purged_count"],
        }

    return api


router = make_router(None)
