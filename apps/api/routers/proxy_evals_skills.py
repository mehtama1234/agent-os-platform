"""Proxy execute preview, macro-MCC eval scoring, and skill ablation router."""

from pathlib import Path
from fastapi import APIRouter, Depends, Header, HTTPException, Response


def build_proxy_evals_skills_router(
    *,
    tenant,
    load,
    execute_preview,
    authorize_evaluation_request,
    purpose_consents,
    score_macro_mcc,
    products: dict,
    journal,
    root: Path,
    policy,
    tenant_catalog,
    ablate,
    apply_trigger_gate,
    proxy_call_model,
    evaluation_request_model,
    ablation_model,
    hosted_sensitive_purpose_response: dict,
    cache_control_header: dict,
) -> APIRouter:
    router = APIRouter()

    @router.post(
        "/v1/proxy/execute",
        responses={
            **hosted_sensitive_purpose_response,
            200: {"headers": cache_control_header},
        },
    )
    async def proxy(
        body: proxy_call_model, x_run_token: str = Header(), x_tenant_id: str = Header()
    ):
        _, doc = await load(x_tenant_id, body.run_id)
        return execute_preview(doc, x_run_token, body)

    @router.post(
        "/v1/evals/score",
        responses={
            **hosted_sensitive_purpose_response,
            200: {"headers": cache_control_header},
        },
    )
    def score(body: evaluation_request_model, response: Response, owner=Depends(tenant)):
        payload, binding = authorize_evaluation_request(
            owner, body, response, purpose_consents
        )
        try:
            report = score_macro_mcc(**payload)
            report.update(binding)
            return report
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @router.post(
        "/v1/skills/ablate",
        responses={
            **hosted_sensitive_purpose_response,
            200: {"headers": cache_control_header},
        },
    )
    async def ablation(
        response: Response,
        body: ablation_model | None = None,
        owner=Depends(tenant),
    ):
        response.headers["Cache-Control"] = "no-store"
        binding = None
        if body is not None:
            payload, binding = authorize_evaluation_request(
                owner, body, response, purpose_consents
            )
            body = ablation_model.model_validate(payload)
        if body is None:
            fx = products["scottystudio"][0].fixture()
            baseline = fx["rubber_stamp_predictions"]
            body = ablation_model(
                families=fx["eval_families"],
                terminal_family=fx["terminal_family"],
                ground_truth=fx["ground_truth"],
                predictions=baseline,
                candidate=baseline,
            )
        catalog, _, _ = await tenant_catalog(journal, owner, root / "skills", policy)
        skill = catalog.get(body.skill_slug)
        if skill is None:
            raise HTTPException(422, "Unknown skill")
        try:
            report = ablate(
                body.families,
                body.terminal_family,
                body.ground_truth,
                body.predictions,
                body.candidate,
            )
            result = apply_trigger_gate(report, skill)
            if binding is not None:
                result.update(binding)
            return result
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    return router
