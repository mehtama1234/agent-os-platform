"""FastAPI router for the TITO Inference Gateway and Contextual Policy Learner (ADR-009)."""

from __future__ import annotations

from collections.abc import Callable
import hashlib
import json
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, FiniteFloat, model_validator

from packages.plane2_verification.tito_gateway import (
    InferenceCapabilities,
    TitoContractError,
    TitoGateway,
)
from packages.core.schemas import MAX_TITO_TOKEN_COUNT
from packages.plane3_flywheel.contextual_learner import ContextualPolicyLearner
from packages.plane1_execution.tool_dispatch import digest
from .tito_proxy import HttpTitoProxy
from .tito_body_limit import MAX_TITO_BODY_BYTES
from .tito_store import (
    DuplicateTurn,
    IdempotencyConflict,
    InactivePurposeGrant,
    PayloadExpired,
    TitoTurnStore,
)
from .shadow_contract import PilotError

HOSTED_PURPOSE_RESPONSES = {
    503: {
        "model": PilotError,
        "description": "Hosted TITO data handling is disabled until purpose-specific consent is enforced",
        "headers": {
            "Cache-Control": {
                "description": "Prevents caching tenant-scoped TITO data and errors.",
                "schema": {"type": "string", "example": "no-store"},
            }
        },
    }
}
TITO_NO_STORE_RESPONSE = {
    "headers": {
        "Cache-Control": {
            "description": "Prevents caching tenant-scoped TITO responses.",
            "schema": {"type": "string", "example": "no-store"},
        }
    }
}
TITO_BODY_LIMIT_RESPONSE = {
    413: {
        "description": (
            "Request body exceeds the "
            f"{MAX_TITO_BODY_BYTES // (1024 * 1024)} MiB transport limit"
        ),
        **TITO_NO_STORE_RESPONSE,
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
TITO_NO_STORE_ERROR_RESPONSES = {
    status_code: TITO_NO_STORE_RESPONSE
    for status_code in (400, 401, 403, 404, 409, 410, 422, 429, 500, 502, 503)
}

_gateway = TitoGateway(
    provider="unconfigured",
    base_checkpoint="unverified",
    tokenizer_revision="unverified",
)
_run_owners: dict[str, str] = {}
_turn_store = TitoTurnStore()


def _default_tenant() -> str:
    return "demo"


def _is_auth_enforced(request: Request) -> bool:
    return bool(getattr(request.app.state, "auth_enforced", False))


def _require_tenant_match(request: Request, tenant_id: str, owner: str) -> None:
    if _is_auth_enforced(request) and tenant_id != owner:
        raise HTTPException(
            status_code=403,
            detail="Cross-tenant access denied",
            headers={"Cache-Control": "no-store"},
        )


def get_gateway() -> TitoGateway:
    """Return the process-scoped TITO gateway instance."""
    return _gateway


def reset_gateway(
    *,
    provider: str = "unconfigured",
    base_checkpoint: str = "unverified",
    tokenizer_revision: str = "unverified",
    sampling_checkpoint: str | None = None,
    capabilities: InferenceCapabilities | None = None,
) -> TitoGateway:
    """Reset the module-level gateway (used in unit tests and local demos)."""
    global _gateway
    _gateway = TitoGateway(
        provider=provider,
        base_checkpoint=base_checkpoint,
        tokenizer_revision=tokenizer_revision,
        sampling_checkpoint=sampling_checkpoint,
        capabilities=capabilities,
    )
    _run_owners.clear()
    return _gateway


def _completion_request_material(
    body: CompletionPrepareRequest,
    adapter: HttpTitoProxy,
    source_family_binding: dict[str, str] | None = None,
) -> dict[str, Any]:
    identity = adapter.identity
    if identity is None:
        raise HTTPException(
            status_code=503,
            detail="Inference provider identity is not qualified",
            headers={"Cache-Control": "no-store"},
        )
    material = {
        "provider": identity.provider,
        "model": identity.model,
        "tokenizer_revision": identity.tokenizer_revision,
        "sampling_checkpoint": identity.sampling_checkpoint,
        "prompt_token_ids": body.prompt_token_ids,
        "sampling_params": body.sampling_params,
        "policy_version": body.policy_version,
    }
    if source_family_binding is not None:
        material["source_family_binding"] = source_family_binding
    return material


def _completion_request_sha256(request_material: dict[str, Any]) -> str:
    try:
        canonical = json.dumps(
            request_material,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode()
    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=422,
            detail="TITO request parameters must be finite JSON values",
            headers={"Cache-Control": "no-store"},
        ) from exc
    return hashlib.sha256(canonical).hexdigest()


def _bound_capture_material(
    body: RecordTurnRequest | IngestUpstreamRequest,
    source_family_binding: dict[str, str] | None = None,
) -> dict[str, Any]:
    material = body.model_dump(
        exclude={
            "tenant_id",
            "source_ref",
            "source_family_id",
            "inference_grant_id",
            "provider_processing_grant_id",
            "retention_grant_id",
        }
    )
    material["operation"] = (
        "tito_turn_capture" if isinstance(body, RecordTurnRequest) else "tito_upstream_ingest"
    )
    if source_family_binding is not None:
        material["source_family_binding"] = source_family_binding
    return material


def _require_tito_grants(
    request: Request, owner: str, body, source_sha256: str,
    source_family_binding: dict[str, str] | None = None,
) -> list[dict[str, str]]:
    if not isinstance(body.source_ref, str):
        raise HTTPException(
            status_code=403,
            detail="Active exact-source inference, provider-processing, and retention grants are required",
            headers={"Cache-Control": "no-store"},
        )
    ledger = getattr(request.app.state, "purpose_consents", None)
    if ledger is None:
        raise HTTPException(
            status_code=503,
            detail="Purpose consent ledger is unavailable",
            headers={"Cache-Control": "no-store"},
        )
    ids = {
        "inference": body.inference_grant_id,
        "provider_processing": body.provider_processing_grant_id,
        "retention": body.retention_grant_id,
    }
    if any(not isinstance(grant_id, str) for grant_id in ids.values()):
        raise HTTPException(
            status_code=403,
            detail="Active exact-source inference, provider-processing, and retention grants are required",
            headers={"Cache-Control": "no-store"},
        )
    bindings = []
    for purpose, grant_id in ids.items():
        grant = ledger.get(owner, grant_id)
        if (
            grant is None
            or grant["status"] != "active"
            or grant["purpose"] != purpose
            or grant["source_ref"] != body.source_ref
            or grant["source_sha256"] != source_sha256
        ):
            raise HTTPException(
                status_code=403,
                detail="Active exact-source inference, provider-processing, and retention grants are required",
                headers={"Cache-Control": "no-store"},
            )
        binding = {
            "purpose": purpose,
            "grant_id": grant_id,
            "source_ref": body.source_ref,
            "source_sha256": source_sha256,
        }
        if source_family_binding is not None:
            binding.update(source_family_binding)
        bindings.append(binding)
    return bindings


def _tito_turn_has_active_bindings(turn: dict[str, Any], owner: str, ledger) -> bool:
    if not isinstance(turn, dict) or turn.get("_invalid_payload") is True:
        return False
    bindings = turn.get("purpose_grant_bindings")
    source_ref = turn.get("source_ref")
    source_sha256 = turn.get("source_sha256")
    if (
        not isinstance(bindings, list)
        or len(bindings) != 3
        or not isinstance(source_ref, str)
        or not isinstance(source_sha256, str)
        or len(source_sha256) != 64
    ):
        return False
    required = {"inference", "provider_processing", "retention"}
    if any(not isinstance(binding, dict) for binding in bindings):
        return False
    legacy_fields = {"purpose", "grant_id", "source_ref", "source_sha256"}
    family_fields = legacy_fields | {"source_family_id", "family_registration_sha256"}
    binding_shapes = {frozenset(binding) for binding in bindings}
    if binding_shapes not in ({frozenset(legacy_fields)}, {frozenset(family_fields)}):
        return False
    if binding_shapes == {frozenset(family_fields)}:
        family_ids = {binding.get("source_family_id") for binding in bindings}
        registration_hashes = {
            binding.get("family_registration_sha256") for binding in bindings
        }
        if (
            len(family_ids) != 1
            or len(registration_hashes) != 1
            or not isinstance(next(iter(family_ids)), str)
            or not next(iter(family_ids))
            or not isinstance(next(iter(registration_hashes)), str)
            or len(next(iter(registration_hashes))) != 64
            or any(
                char not in "0123456789abcdef"
                for char in next(iter(registration_hashes))
            )
        ):
            return False
        family_binding = turn.get("source_family_binding")
        if family_binding != {
            "source_family_id": next(iter(family_ids)),
            "family_registration_sha256": next(iter(registration_hashes)),
        }:
            return False
    purposes = [binding["purpose"] for binding in bindings]
    if any(not isinstance(purpose, str) for purpose in purposes) or set(purposes) != required:
        return False
    if any(
        binding["source_ref"] != source_ref
        or binding["source_sha256"] != source_sha256
        or not isinstance(binding["grant_id"], str)
        for binding in bindings
    ):
        return False
    for binding in bindings:
        try:
            grant = ledger.get(owner, binding["grant_id"])
        except Exception:
            return False
        if (
            not isinstance(grant, dict)
            or grant.get("status") != "active"
            or grant.get("purpose") != binding["purpose"]
            or grant.get("source_ref") != source_ref
            or grant.get("source_sha256") != source_sha256
        ):
            return False
    return True


def _tito_run_has_active_bindings(turns: list[dict[str, Any]], owner: str, ledger) -> bool:
    if not turns or not all(_tito_turn_has_active_bindings(turn, owner, ledger) for turn in turns):
        return False
    run_ids = [turn.get("run_id") for turn in turns]
    turn_indexes = [turn.get("turn_index") for turn in turns]
    return (
        all(isinstance(run_id, str) for run_id in run_ids)
        and len(set(run_ids)) == 1
        and all(type(index) is int for index in turn_indexes)
        and turn_indexes == list(range(len(turns)))
    )


class RecordTurnRequest(BaseModel):
    tenant_id: str | None = None
    source_ref: str | None = Field(default=None, min_length=1, max_length=256)
    source_family_id: str | None = Field(default=None, min_length=1, max_length=256)
    inference_grant_id: str | None = Field(default=None, pattern=r"^[a-f0-9]{32}$")
    provider_processing_grant_id: str | None = Field(default=None, pattern=r"^[a-f0-9]{32}$")
    retention_grant_id: str | None = Field(default=None, pattern=r"^[a-f0-9]{32}$")
    run_id: str = Field(min_length=1, max_length=256)
    turn_index: int = Field(ge=0, strict=True)
    policy_version: int = Field(default=1, ge=0, strict=True)
    prompt_token_ids: list[Annotated[int, Field(ge=0, strict=True)]] = Field(
        max_length=MAX_TITO_TOKEN_COUNT
    )
    output_token_ids: list[Annotated[int, Field(ge=0, strict=True)]] = Field(
        min_length=1, max_length=MAX_TITO_TOKEN_COUNT
    )
    sampling_logprobs: list[Annotated[FiniteFloat, Field(le=0)]] = Field(
        max_length=MAX_TITO_TOKEN_COUNT,
        description=(
            "Must align one-to-one with output_token_ids; each value is finite "
            "and nonpositive."
        ),
    )
    action_loss_mask: list[Annotated[int, Field(ge=0, le=1, strict=True)]] | None = Field(
        default=None,
        max_length=MAX_TITO_TOKEN_COUNT,
        description=(
            "When present, must align one-to-one with output_token_ids and "
            "contain only 0 or 1."
        ),
    )
    sampling_checkpoint: str | None = Field(default=None, max_length=512)

    @model_validator(mode="after")
    def aligned_capture_arrays(self):
        output_count = len(self.output_token_ids)
        if len(self.sampling_logprobs) != output_count:
            raise ValueError("sampling log probabilities must align with output tokens")
        if (
            self.action_loss_mask is not None
            and len(self.action_loss_mask) != output_count
        ):
            raise ValueError("action loss mask must align with output tokens")
        return self


class IngestUpstreamRequest(BaseModel):
    tenant_id: str | None = None
    source_ref: str | None = Field(default=None, min_length=1, max_length=256)
    source_family_id: str | None = Field(default=None, min_length=1, max_length=256)
    inference_grant_id: str | None = Field(default=None, pattern=r"^[a-f0-9]{32}$")
    provider_processing_grant_id: str | None = Field(default=None, pattern=r"^[a-f0-9]{32}$")
    retention_grant_id: str | None = Field(default=None, pattern=r"^[a-f0-9]{32}$")
    run_id: str = Field(min_length=1, max_length=256)
    payload: dict[str, Any] = Field(
        description="Canonical JSON payload limit: 10,500,000 UTF-8 bytes."
    )
    turn_index: int | None = Field(default=None, ge=0, strict=True)
    policy_version: int | None = Field(default=None, ge=0, strict=True)

    @model_validator(mode="after")
    def enforce_canonical_payload_limit(self):
        try:
            encoded = json.dumps(
                self.payload,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
                allow_nan=False,
            ).encode("utf-8")
        except (TypeError, ValueError, UnicodeError, RecursionError) as exc:
            raise ValueError("payload must be canonicalizable JSON") from exc
        if len(encoded) > 10_500_000:
            raise ValueError("canonical payload exceeds 10,500,000 UTF-8 bytes")
        return self


class LabeledCase(BaseModel):
    features: dict[str, Any]
    label: str = Field(min_length=1)


class ContextualEvalRequest(BaseModel):
    tenant_id: str | None = None
    seed: int = 42
    train_cases: list[LabeledCase] = Field(default_factory=list)
    holdout_cases: list[LabeledCase] = Field(default_factory=list)
    use_demo_dataset: bool = False
    source_ref: str | None = Field(
        default=None,
        min_length=1,
        max_length=256,
        description="Opaque source identifier bound by the evaluation grant",
    )
    evaluation_grant_id: str | None = Field(
        default=None,
        pattern=r"^[a-f0-9]{32}$",
        description="Active evaluation grant bound to the effective cases and seed digest",
    )


class CompletionPrepareRequest(BaseModel):
    tenant_id: str | None = None
    run_id: str = Field(min_length=1, max_length=256)
    turn_index: int = Field(ge=0, strict=True)
    policy_version: int = Field(default=1, ge=0, strict=True)
    source_ref: str = Field(min_length=1, max_length=256)
    source_family_id: str | None = Field(default=None, min_length=1, max_length=256)
    prompt_token_ids: list[Annotated[int, Field(ge=0, strict=True)]] = Field(
        min_length=1, max_length=MAX_TITO_TOKEN_COUNT
    )
    sampling_params: dict[str, Any] = Field(default_factory=dict)


class CompletionRequest(CompletionPrepareRequest):
    inference_grant_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    provider_processing_grant_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    retention_grant_id: str = Field(pattern=r"^[a-f0-9]{32}$")


_DEMO_TRAIN_CASES = [
    {"features": {"discrepancy_cents": 4000, "duplicate_ticket": 1}, "label": "needs_review"},
    {"features": {"discrepancy_cents": 2500, "duplicate_ticket": 1}, "label": "needs_review"},
    {"features": {"discrepancy_cents": 0, "duplicate_ticket": 0}, "label": "matched"},
    {"features": {"discrepancy_cents": 0, "duplicate_ticket": 0}, "label": "matched"},
] * 10

_DEMO_HOLDOUT_CASES = [
    {"features": {"discrepancy_cents": 3000, "duplicate_ticket": 1}, "label": "needs_review"},
    {"features": {"discrepancy_cents": 0, "duplicate_ticket": 0}, "label": "matched"},
    {"features": {"discrepancy_cents": 1500, "duplicate_ticket": 1}, "label": "needs_review"},
    {"features": {"discrepancy_cents": 0, "duplicate_ticket": 0}, "label": "matched"},
]


def make_router(tenant_dep: Callable[..., Any] | None = None) -> APIRouter:
    """Create the TITO Gateway router wired with an optional tenant auth dependency."""
    api = APIRouter(
        prefix="/v1/tito",
        tags=["tito-gateway"],
        responses={
            **TITO_NO_STORE_ERROR_RESPONSES,
            **HOSTED_PURPOSE_RESPONSES,
            200: TITO_NO_STORE_RESPONSE,
        },
    )
    dep = tenant_dep or _default_tenant

    async def _source_family_binding(request: Request, owner: str, body):
        family_id = getattr(body, "source_family_id", None)
        if family_id is None:
            return None
        registry = getattr(request.app.state, "source_family_registry", None)
        if registry is None:
            raise HTTPException(
                status_code=503,
                detail="Source-family registry is unavailable",
                headers={"Cache-Control": "no-store"},
            )
        family = await registry.get(owner, family_id)
        source_ref = getattr(body, "source_ref", None)
        if (
            family is None
            or family.get("status") != "active"
            or not isinstance(source_ref, str)
            or not any(
                isinstance(member, dict) and member.get("source_ref") == source_ref
                for member in family.get("members", [])
            )
            or not isinstance(family.get("registration_sha256"), str)
            or len(family.get("registration_sha256", "")) != 64
            or any(
                char not in "0123456789abcdef"
                for char in family.get("registration_sha256", "")
            )
        ):
            raise HTTPException(
                status_code=403,
                detail="TITO source reference is not bound to an active source family",
                headers={"Cache-Control": "no-store"},
            )
        return {
            "source_family_id": family_id,
            "family_registration_sha256": family["registration_sha256"],
        }

    async def _turn_family_is_active(request: Request, tenant: str, turn: dict[str, Any]) -> bool:
        binding = turn.get("source_family_binding")
        if binding is None:
            # Legacy/local synthetic rows remain identifiable for owner review.
            return True
        if (
            not isinstance(binding, dict)
            or set(binding) != {"source_family_id", "family_registration_sha256"}
            or not isinstance(binding.get("source_family_id"), str)
            or not binding.get("source_family_id")
            or not isinstance(binding.get("family_registration_sha256"), str)
            or len(binding.get("family_registration_sha256", "")) != 64
            or any(
                char not in "0123456789abcdef"
                for char in binding.get("family_registration_sha256", "")
            )
        ):
            return False
        registry = getattr(request.app.state, "source_family_registry", None)
        if registry is None:
            return False
        try:
            family = await registry.get(tenant, binding["source_family_id"])
        except Exception:
            return False
        return bool(
            family
            and family.get("status") == "active"
            and family.get("registration_sha256") == binding["family_registration_sha256"]
        )

    async def _stored_turns(request: Request, tenant: str, run_id: str | None = None):
        journal = getattr(request.app.state, "journal", None)
        if journal is None:
            return None
        return await _turn_store.list_turns(journal.engine, tenant, run_id)

    async def _prepare_run(request: Request, tenant: str, run_id: str) -> list[dict[str, Any]] | None:
        turns = await _stored_turns(request, tenant, run_id)
        if turns is None:
            try:
                turns = get_gateway().get_run_telemetry(run_id).get("turns", [])
            except KeyError:
                return None
        if turns:
            ledger = getattr(request.app.state, "purpose_consents", None)
            if ledger is None:
                raise HTTPException(
                    status_code=503,
                    detail="Purpose consent ledger is unavailable",
                    headers={"Cache-Control": "no-store"},
                )
            if not _tito_run_has_active_bindings(turns, tenant, ledger):
                raise HTTPException(
                    status_code=403,
                    detail="TITO run is unavailable without active exact-source grants",
                    headers={"Cache-Control": "no-store"},
                )
            if not all(
                [await _turn_family_is_active(request, tenant, turn) for turn in turns]
            ):
                raise HTTPException(
                    status_code=403,
                    detail="TITO run is unavailable after source-family withdrawal",
                    headers={"Cache-Control": "no-store"},
                )
        get_gateway().replace_run(run_id, turns)
        if turns:
            _run_owners[run_id] = tenant
        return turns

    async def _persist_turn(request: Request, tenant: str, result: dict[str, Any]) -> None:
        journal = getattr(request.app.state, "journal", None)
        if journal is None:
            try:
                turns = get_gateway().get_run_telemetry(result["run_id"])["turns"]
            except KeyError:
                return
            for index, turn in enumerate(turns):
                if turn.get("turn_index") == result.get("turn_index"):
                    turns[index] = dict(result)
                    break
            get_gateway().replace_run(result["run_id"], turns)
            return
        try:
            await _turn_store.record(journal.engine, tenant, result)
        except InactivePurposeGrant as exc:
            raise HTTPException(
                status_code=403,
                detail="TITO turn grants became unavailable before persistence",
                headers={"Cache-Control": "no-store"},
            ) from exc
        except DuplicateTurn as exc:
            raise HTTPException(
                status_code=409,
                detail="TITO turn already exists; refresh the run before retrying.",
                headers={"Cache-Control": "no-store"},
            ) from exc
        _run_owners[result["run_id"]] = tenant

    def _require_next_turn(turns: list[dict[str, Any]] | None, turn_index: int) -> None:
        if turns is None:
            return
        expected = turns[-1]["turn_index"] + 1 if turns else 0
        if turn_index != expected:
            raise HTTPException(
                status_code=409,
                detail="TITO turns must be appended in order; refresh the run before retrying.",
                headers={"Cache-Control": "no-store"},
            )

    @api.post("/completions/prepare", responses=TITO_BODY_LIMIT_RESPONSE)
    async def prepare_tito_completion(
        body: CompletionPrepareRequest,
        request: Request,
        response: Response,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        """Return the exact provider request digest for grant creation; sends no prompt."""
        response.headers["Cache-Control"] = "no-store"
        if body.tenant_id is not None:
            _require_tenant_match(request, body.tenant_id, owner)
        adapter: HttpTitoProxy | None = getattr(request.app.state, "tito_proxy", None)
        if adapter is None or not adapter.capabilities.tito_ready:
            raise HTTPException(
                status_code=503,
                detail="No TITO-qualified inference adapter is configured.",
                headers={"Cache-Control": "no-store"},
            )
        family_binding = await _source_family_binding(request, owner, body)
        request_material = _completion_request_material(body, adapter, family_binding)
        return {
            "tenant_id": owner if _is_auth_enforced(request) else body.tenant_id,
            "source_ref": body.source_ref,
            "source_sha256": _completion_request_sha256(request_material),
            "provider": adapter.identity.provider,
            "model": adapter.identity.model,
            "tokenizer_revision": adapter.identity.tokenizer_revision,
            "sampling_checkpoint": adapter.identity.sampling_checkpoint,
            "purposes_required": ["inference", "provider_processing", "retention"],
            **({"source_family_id": body.source_family_id} if family_binding else {}),
        }

    @api.post("/completions", responses=TITO_BODY_LIMIT_RESPONSE)
    async def create_tito_completion(
        body: CompletionRequest,
        request: Request,
        response: Response,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        """Send a token-exact request to the configured trusted provider adapter."""
        response.headers["Cache-Control"] = "no-store"
        adapter: HttpTitoProxy | None = getattr(request.app.state, "tito_proxy", None)
        if adapter is None or not adapter.capabilities.tito_ready:
            raise HTTPException(
                status_code=503,
                detail="No TITO-qualified inference adapter is configured.",
                headers={"Cache-Control": "no-store"},
            )
        if body.tenant_id is not None:
            _require_tenant_match(request, body.tenant_id, owner)
        if _is_auth_enforced(request) and body.run_id in _run_owners and _run_owners[body.run_id] != owner:
            raise HTTPException(
                status_code=403,
                detail="Cross-tenant access denied",
                headers={"Cache-Control": "no-store"},
            )
        family_binding = await _source_family_binding(request, owner, body)
        request_material = _completion_request_material(body, adapter, family_binding)
        request_hash = _completion_request_sha256(request_material)
        purpose_consents = getattr(request.app.state, "purpose_consents", None)
        if purpose_consents is None:
            raise HTTPException(
                status_code=503,
                detail="Purpose consent ledger is unavailable",
                headers={"Cache-Control": "no-store"},
            )
        grant_ids = {
            "inference": body.inference_grant_id,
            "provider_processing": body.provider_processing_grant_id,
            "retention": body.retention_grant_id,
        }
        grant_bindings = []
        for purpose, grant_id in grant_ids.items():
            grant = purpose_consents.get(owner, grant_id)
            if (
                grant is None
                or grant["status"] != "active"
                or grant["purpose"] != purpose
                or grant["source_ref"] != body.source_ref
                or grant["source_sha256"] != request_hash
            ):
                raise HTTPException(
                    status_code=403,
                    detail="Active exact-source inference, provider-processing, and retention grants are required",
                    headers={"Cache-Control": "no-store"},
                )
            binding = {
                "purpose": purpose,
                "grant_id": grant_id,
                "source_ref": body.source_ref,
                "source_sha256": request_hash,
            }
            if family_binding is not None:
                binding.update(family_binding)
            grant_bindings.append(binding)
        stored = await _prepare_run(request, owner, body.run_id)
        stable_request_id = "tito_" + hashlib.sha256(
            f"{owner}\0{body.run_id}\0{body.turn_index}\0{request_hash}".encode()
        ).hexdigest()[:32]
        journal = getattr(request.app.state, "journal", None)
        completion_state = None
        if journal is not None:
            try:
                completion_state = await _turn_store.begin_completion(
                    journal.engine,
                    owner,
                    body.run_id,
                    body.turn_index,
                    request_hash,
                    stable_request_id,
                    source_ref=body.source_ref,
                    source_sha256=request_hash,
                    purpose_grant_bindings=grant_bindings,
                )
            except InactivePurposeGrant as exc:
                raise HTTPException(
                    status_code=403,
                    detail="TITO turn grants became unavailable before provider dispatch",
                    headers={"Cache-Control": "no-store"},
                ) from exc
            except IdempotencyConflict as exc:
                raise HTTPException(
                    status_code=409,
                    detail="TITO turn request identity was reused with different input.",
                    headers={"Cache-Control": "no-store"},
                ) from exc
            if completion_state.status == "payload_expired":
                raise HTTPException(
                    status_code=410,
                    detail="This TITO turn payload expired; its request identity is retained to prevent resampling.",
                    headers={"Cache-Control": "no-store"},
                )
            if completion_state.status == "succeeded":
                cached_result = dict(completion_state.result or {})
                cached_result["source_ref"] = body.source_ref
                cached_result["source_sha256"] = request_hash
                cached_result["purpose_grant_bindings"] = grant_bindings
                if family_binding is not None:
                    cached_result["source_family_binding"] = family_binding
                if _is_auth_enforced(request):
                    cached_result["tenant_id"] = owner
                return cached_result
        _require_next_turn(stored, body.turn_index)
        try:
            result = await adapter.complete(
                prompt_token_ids=body.prompt_token_ids,
                sampling_params=body.sampling_params,
                run_id=body.run_id,
                turn_index=body.turn_index,
                policy_version=body.policy_version,
                request_id=completion_state.request_id if completion_state else stable_request_id,
                tenant_id=owner,
            )
        except TitoContractError as exc:
            if journal is not None and completion_state is not None:
                try:
                    await _turn_store.fail_contract_completion(
                        journal.engine,
                        owner,
                        body.run_id,
                        body.turn_index,
                        request_hash,
                        completion_state.request_id,
                    )
                except Exception as cleanup_exc:
                    raise HTTPException(
                        status_code=503,
                        detail="TITO completion cleanup is pending; do not replay this request",
                        headers={"Cache-Control": "no-store"},
                    ) from cleanup_exc
            raise HTTPException(
                status_code=422,
                detail=str(exc),
                headers={"Cache-Control": "no-store"},
            ) from exc
        except Exception as exc:
            # Do not expose provider response bodies, credentials, or request payloads.
            raise HTTPException(
                status_code=502,
                detail="Trusted inference provider request failed.",
                headers={"Cache-Control": "no-store"},
            ) from exc
        result["source_ref"] = body.source_ref
        result["source_sha256"] = request_hash
        result["purpose_grant_bindings"] = grant_bindings
        if family_binding is not None:
            result["source_family_binding"] = family_binding
        if journal is not None:
            try:
                result = await _turn_store.commit_completion(
                    journal.engine, owner, request_hash, result
                )
                _run_owners[body.run_id] = owner
            except PayloadExpired as exc:
                raise HTTPException(
                    status_code=410,
                    detail="This TITO turn payload expired; its request identity is retained to prevent resampling.",
                    headers={"Cache-Control": "no-store"},
                ) from exc
            except InactivePurposeGrant as exc:
                raise HTTPException(
                    status_code=403,
                    detail="TITO turn grants became unavailable before persistence",
                    headers={"Cache-Control": "no-store"},
                ) from exc
            except (DuplicateTurn, IdempotencyConflict) as exc:
                raise HTTPException(
                    status_code=409,
                    detail="TITO completion could not be committed; retry the identical request.",
                    headers={"Cache-Control": "no-store"},
                ) from exc
        else:
            await _persist_turn(request, owner, result)
        if _is_auth_enforced(request):
            _run_owners[body.run_id] = owner
            result["tenant_id"] = owner
        return result

    def require_trusted_provider_adapter(request: Request) -> None:
        runtime = getattr(request.app.state, "runtime", None)
        if getattr(runtime, "environment", "development") in {"staging", "production"}:
            raise HTTPException(
                status_code=503,
                detail="TITO capture is disabled until a trusted provider proxy is configured.",
            )

    @api.post("/turns/prepare", responses=TITO_BODY_LIMIT_RESPONSE)
    async def prepare_tito_turn(
        body: RecordTurnRequest,
        response: Response,
        request: Request,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        response.headers["Cache-Control"] = "no-store"
        if body.tenant_id is not None:
            _require_tenant_match(request, body.tenant_id, owner)
        if not body.source_ref:
            raise HTTPException(status_code=422, detail="source_ref is required to prepare TITO capture grants")
        family_binding = await _source_family_binding(request, owner, body)
        source_sha256 = _completion_request_sha256(
            _bound_capture_material(body, family_binding)
        )
        return {
            "tenant_id": owner if _is_auth_enforced(request) else body.tenant_id,
            "source_ref": body.source_ref,
            "source_sha256": source_sha256,
            "purposes_required": ["inference", "provider_processing", "retention"],
            **({"source_family_id": body.source_family_id} if family_binding else {}),
        }

    @api.post("/turns", responses=TITO_BODY_LIMIT_RESPONSE)
    async def record_tito_turn(
        body: RecordTurnRequest,
        request: Request,
        response: Response,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        """Capture a grant-bound exact TITO turn and return its KV-cache telemetry."""
        response.headers["Cache-Control"] = "no-store"
        require_trusted_provider_adapter(request)
        if body.tenant_id is not None:
            _require_tenant_match(request, body.tenant_id, owner)
        enforced = _is_auth_enforced(request)
        if enforced and body.run_id in _run_owners and _run_owners[body.run_id] != owner:
            raise HTTPException(
                status_code=403,
                detail="Cross-tenant access denied",
                headers={"Cache-Control": "no-store"},
            )
        family_binding = await _source_family_binding(request, owner, body)
        source_sha256 = _completion_request_sha256(
            _bound_capture_material(body, family_binding)
        )
        bindings = _require_tito_grants(
            request, owner, body, source_sha256, family_binding
        )
        stored = await _prepare_run(request, owner, body.run_id)
        _require_next_turn(stored, body.turn_index)
        try:
            result = get_gateway().record_completion(
                run_id=body.run_id,
                turn_index=body.turn_index,
                policy_version=body.policy_version,
                prompt_token_ids=body.prompt_token_ids,
                output_token_ids=body.output_token_ids,
                sampling_logprobs=body.sampling_logprobs,
                action_loss_mask=body.action_loss_mask,
                sampling_checkpoint=body.sampling_checkpoint,
            )
        except TitoContractError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        result["source_ref"] = body.source_ref
        result["source_sha256"] = source_sha256
        result["purpose_grant_bindings"] = bindings
        if family_binding is not None:
            result["source_family_binding"] = family_binding
        await _persist_turn(request, owner, result)
        if enforced:
            _run_owners[body.run_id] = owner
            result["tenant_id"] = owner
        return result

    @api.post("/ingest/prepare", responses=TITO_BODY_LIMIT_RESPONSE)
    async def prepare_tito_ingest(
        body: IngestUpstreamRequest,
        response: Response,
        request: Request,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        response.headers["Cache-Control"] = "no-store"
        if body.tenant_id is not None:
            _require_tenant_match(request, body.tenant_id, owner)
        if not body.source_ref:
            raise HTTPException(status_code=422, detail="source_ref is required to prepare TITO ingest grants")
        family_binding = await _source_family_binding(request, owner, body)
        source_sha256 = _completion_request_sha256(
            _bound_capture_material(body, family_binding)
        )
        return {
            "tenant_id": owner if _is_auth_enforced(request) else body.tenant_id,
            "source_ref": body.source_ref,
            "source_sha256": source_sha256,
            "purposes_required": ["inference", "provider_processing", "retention"],
            **({"source_family_id": body.source_family_id} if family_binding else {}),
        }

    @api.post("/ingest", responses=TITO_BODY_LIMIT_RESPONSE)
    async def ingest_upstream_response(
        body: IngestUpstreamRequest,
        request: Request,
        response: Response,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        """Ingest a grant-bound OpenAI/vLLM/SGLang response; rejects text-only payloads."""
        response.headers["Cache-Control"] = "no-store"
        require_trusted_provider_adapter(request)
        if body.tenant_id is not None:
            _require_tenant_match(request, body.tenant_id, owner)
        enforced = _is_auth_enforced(request)
        if enforced and body.run_id in _run_owners and _run_owners[body.run_id] != owner:
            raise HTTPException(
                status_code=403,
                detail="Cross-tenant access denied",
                headers={"Cache-Control": "no-store"},
            )
        family_binding = await _source_family_binding(request, owner, body)
        source_sha256 = _completion_request_sha256(
            _bound_capture_material(body, family_binding)
        )
        bindings = _require_tito_grants(
            request, owner, body, source_sha256, family_binding
        )
        stored = await _prepare_run(request, owner, body.run_id)
        if stored is not None:
            turn_index = body.turn_index if body.turn_index is not None else (stored[-1]["turn_index"] + 1 if stored else 0)
            _require_next_turn(stored, turn_index)
        try:
            result = get_gateway().ingest_upstream_response(
                run_id=body.run_id,
                payload=body.payload,
                turn_index=body.turn_index,
                policy_version=body.policy_version,
            )
        except TitoContractError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        result["source_ref"] = body.source_ref
        result["source_sha256"] = source_sha256
        result["purpose_grant_bindings"] = bindings
        if family_binding is not None:
            result["source_family_binding"] = family_binding
        await _persist_turn(request, owner, result)
        if enforced:
            _run_owners[body.run_id] = owner
            result["tenant_id"] = owner
        return result

    @api.get("/runs")
    async def list_tito_runs(
        request: Request,
        response: Response,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        """List all runs tracked by the TITO gateway with KV-cache hit telemetry."""
        response.headers["Cache-Control"] = "no-store"
        gw = get_gateway()
        ledger = getattr(request.app.state, "purpose_consents", None)
        if ledger is None:
            raise HTTPException(
                status_code=503,
                detail="Purpose consent ledger is unavailable",
                headers={"Cache-Control": "no-store"},
            )
        stored = await _stored_turns(request, owner)
        excluded_runs = 0
        if stored is None:
            summaries = gw.list_runs()
            if _is_auth_enforced(request):
                summaries = [r for r in summaries if _run_owners.get(r["run_id"]) == owner]
            runs = []
            for summary in summaries:
                turns = gw.get_run_telemetry(summary["run_id"]).get("turns", [])
                if _tito_run_has_active_bindings(turns, owner, ledger):
                    runs.append(summary)
                else:
                    excluded_runs += 1
        else:
            grouped: dict[str, list[dict[str, Any]]] = {}
            for turn in stored:
                grouped.setdefault(turn["run_id"], []).append(turn)
            runs = []
            for run_id, turns in grouped.items():
                if _tito_run_has_active_bindings(turns, owner, ledger):
                    runs.append(gw.get_run_telemetry_for_turns(run_id, turns))
                else:
                    excluded_runs += 1
        return {
            "gateway": gw.capability_report()
            | {"sampling_checkpoint": gw.sampling_checkpoint},
            "runs": runs,
            "excluded_unavailable_run_count": excluded_runs,
        }

    @api.get("/runs/{run_id}")
    async def get_tito_run(
        run_id: str,
        request: Request,
        response: Response,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        """Inspect token-exact KV-cache hit ratio, sequence extensions, and lineage for a run."""
        response.headers["Cache-Control"] = "no-store"
        if _is_auth_enforced(request) and run_id in _run_owners and _run_owners[run_id] != owner:
            raise HTTPException(
                status_code=403,
                detail="Cross-tenant access denied",
                headers={"Cache-Control": "no-store"},
            )
        stored = await _stored_turns(request, owner, run_id)
        ledger = getattr(request.app.state, "purpose_consents", None)
        if ledger is None:
            raise HTTPException(
                status_code=503,
                detail="Purpose consent ledger is unavailable",
                headers={"Cache-Control": "no-store"},
            )
        try:
            if stored is None:
                telemetry = get_gateway().get_run_telemetry(run_id)
                turns = telemetry.get("turns", [])
                if not _tito_run_has_active_bindings(turns, owner, ledger):
                    raise HTTPException(
                        status_code=403,
                        detail="TITO run is unavailable without active exact-source grants",
                        headers={"Cache-Control": "no-store"},
                    )
            elif stored:
                if not _tito_run_has_active_bindings(stored, owner, ledger):
                    raise HTTPException(
                        status_code=403,
                        detail="TITO run is unavailable without active exact-source grants",
                        headers={"Cache-Control": "no-store"},
                    )
                telemetry = get_gateway().get_run_telemetry_for_turns(run_id, stored)
            else:
                if _is_auth_enforced(request) and run_id in _run_owners and _run_owners[run_id] != owner:
                    raise HTTPException(
                        status_code=403,
                        detail="Cross-tenant access denied",
                        headers={"Cache-Control": "no-store"},
                    )
                raise KeyError(run_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=f"Unknown TITO run: {run_id}") from exc
        if _is_auth_enforced(request):
            if _run_owners.get(run_id) not in (None, owner):
                raise HTTPException(
                    status_code=403,
                    detail="Cross-tenant access denied",
                    headers={"Cache-Control": "no-store"},
                )
            telemetry["tenant_id"] = owner
        return telemetry

    @api.post("/contextual-learner/evaluate")
    def evaluate_contextual_learner(
        body: ContextualEvalRequest,
        request: Request,
        response: Response,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        """Fit and evaluate the deterministic contextual policy learner on holdout cases."""
        response.headers["Cache-Control"] = "no-store"
        if body.tenant_id is not None:
            _require_tenant_match(request, body.tenant_id, owner)
        if body.use_demo_dataset and (body.train_cases or body.holdout_cases):
            raise HTTPException(
                status_code=422,
                detail="The synthetic demo dataset cannot be mixed with supplied contextual cases",
            )
        train_cases = (
            _DEMO_TRAIN_CASES
            if body.use_demo_dataset
            else [case.model_dump() for case in body.train_cases]
        )
        holdout_cases = (
            _DEMO_HOLDOUT_CASES
            if body.use_demo_dataset
            else [case.model_dump() for case in body.holdout_cases]
        )
        binding = None
        using_demo = body.use_demo_dataset
        if not using_demo:
            if not train_cases or not holdout_cases:
                raise HTTPException(
                    status_code=422,
                    detail="Custom contextual evaluation requires both train and holdout cases",
                )
            if not body.source_ref or not body.evaluation_grant_id:
                raise HTTPException(
                    status_code=403,
                    detail="An exact evaluation grant is required for supplied contextual cases",
                )
            purpose_consents = getattr(request.app.state, "purpose_consents", None)
            if purpose_consents is None:
                raise HTTPException(
                    status_code=503,
                    detail="Purpose consent ledger is unavailable",
                    headers={"Cache-Control": "no-store"},
                )
            source_sha256 = digest({
                "seed": body.seed,
                "train_cases": train_cases,
                "holdout_cases": holdout_cases,
            })
            grant = purpose_consents.get(owner, body.evaluation_grant_id)
            if (
                grant is None
                or grant["status"] != "active"
                or grant["purpose"] != "evaluation"
                or grant["source_ref"] != body.source_ref
                or grant["source_sha256"] != source_sha256
            ):
                raise HTTPException(
                    status_code=403,
                    detail="Evaluation grant does not authorize these exact contextual cases",
                )
            binding = {
                "source_ref": body.source_ref,
                "source_sha256": source_sha256,
                "purpose": "evaluation",
            }
        try:
            learner = ContextualPolicyLearner(seed=body.seed)
            result = learner.fit_and_evaluate(train_cases=train_cases, holdout_cases=holdout_cases)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        if binding is not None:
            result.update(binding)
        if _is_auth_enforced(request):
            result["tenant_id"] = owner
        return result

    return api


router = make_router(None)
