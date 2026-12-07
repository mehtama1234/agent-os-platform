"""Check bounded raw-body middleware covers every large model-ingestion route."""

from __future__ import annotations

from pathlib import Path

import yaml

from apps.api.main import app as main_app
from apps.api.tito_body_limit import (
    MAX_TITO_BODY_BYTES,
    MODEL_INGESTION_BODY_LIMIT_PATHS,
    RequestBodyLimitMiddleware,
    TITO_BODY_LIMIT_PATHS,
)
from apps.api.vllm_tito_shim import (
    MAX_REQUEST_BYTES,
    app as shim_app,
)

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_TITO_PATHS = frozenset(
    {
        "/v1/tito/turns",
        "/v1/tito/turns/prepare",
        "/v1/tito/completions",
        "/v1/tito/completions/prepare",
        "/v1/tito/ingest",
        "/v1/tito/ingest/prepare",
    }
)
EXPECTED_MODEL_PATHS = EXPECTED_TITO_PATHS | {"/v1/rl/jobs"}
EXPECTED_CITEDESK_PATHS = frozenset(
    {
        "/v1/citedesk/pilot/query/prepare",
        "/v1/citedesk/pilot/query",
        "/v1/citedesk/pilot/policy/resolve/prepare",
        "/v1/citedesk/pilot/policy/resolve",
        "/v1/citedesk/pilot/verify/prepare",
        "/v1/citedesk/pilot/verify",
        "/v1/citedesk/pilot/evidence/prepare",
        "/v1/citedesk/pilot/evidence",
    }
)
EXPECTED_MODEL_PATHS |= EXPECTED_CITEDESK_PATHS


def _body_limit_options(app):
    for middleware in app.user_middleware:
        if middleware.cls is RequestBodyLimitMiddleware:
            return middleware.kwargs
    return None


def _has_no_store_header(document, operation):
    response = operation.get("responses", {}).get("413", {})
    header = response.get("headers", {}).get("Cache-Control", {})
    reference = header.get("$ref")
    if reference:
        prefix = "#/components/headers/"
        if not reference.startswith(prefix):
            return False
        header = document.get("components", {}).get("headers", {}).get(
            reference[len(prefix) :], {}
        )
    schema = header.get("schema", {})
    return schema.get("const") == "no-store" or schema.get("example") == "no-store"


def main() -> int:
    contract = yaml.safe_load(
        (ROOT / "specs/contracts/openapi.yaml").read_text(encoding="utf-8")
    )
    api_document = main_app.openapi()
    shim_document = shim_app.openapi()
    issues = []

    if TITO_BODY_LIMIT_PATHS != EXPECTED_TITO_PATHS:
        issues.append("TITO raw-body path inventory changed")
    if MODEL_INGESTION_BODY_LIMIT_PATHS != EXPECTED_MODEL_PATHS:
        issues.append("model-ingestion raw-body path inventory changed")
    if MAX_TITO_BODY_BYTES != 16 * 1024 * 1024:
        issues.append("main API model-ingestion body limit is not 16 MiB")
    if MAX_REQUEST_BYTES != 2_097_152:
        issues.append("standalone shim body limit is not 2 MiB")

    options = _body_limit_options(main_app)
    if options is None or set(options.get("paths", ())) != EXPECTED_MODEL_PATHS:
        issues.append("main API middleware is not installed on all model-ingestion paths")
    elif options.get("max_bytes", MAX_TITO_BODY_BYTES) != MAX_TITO_BODY_BYTES:
        issues.append("main API middleware cap differs from the documented 16 MiB")

    shim_options = _body_limit_options(shim_app)
    if (
        shim_options is None
        or set(shim_options.get("paths", ())) != {"/v1/completions"}
        or shim_options.get("max_bytes") != MAX_REQUEST_BYTES
    ):
        issues.append("standalone shim middleware is not bound to its 2 MiB completion path")

    for path in sorted(EXPECTED_MODEL_PATHS):
        for label, document in (("live API", api_document), ("contract", contract)):
            operation = document.get("paths", {}).get(path, {}).get("post", {})
            if "413" not in operation.get("responses", {}):
                issues.append(f"{label} omits 413 for POST {path}")
            elif not _has_no_store_header(document, operation):
                issues.append(f"{label} does not mark POST {path} 413 as no-store")

    shim_operation = shim_document.get("paths", {}).get("/v1/completions", {}).get(
        "post", {}
    )
    if "413" not in shim_operation.get("responses", {}):
        issues.append("standalone shim OpenAPI omits 413 for POST /v1/completions")
    elif not _has_no_store_header(shim_document, shim_operation):
        issues.append("standalone shim 413 response is not no-store")

    if issues:
        for issue in issues:
            print(issue)
        return 1

    print(
        "Raw-body limits and no-store 413 contracts match on fifteen API paths "
        "and the standalone shim completion path"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
