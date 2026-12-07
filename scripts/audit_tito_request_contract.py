"""Keep exact-purpose TITO request schemas aligned with checked-in OpenAPI."""

from __future__ import annotations

from apps.api.main import create_app
import yaml


REQUEST_SCHEMAS = (
    "RecordTurnRequest",
    "IngestUpstreamRequest",
    "CompletionPrepareRequest",
    "CompletionRequest",
    "TitoTrainingOutcomeReference",
    "TitoTrainingSourceManifest",
)


def _without_titles(value):
    if isinstance(value, dict):
        if value.get("nullable") is True:
            schema = {
                key: item
                for key, item in value.items()
                if key not in {"nullable", "title"}
            }
            return {
                "anyOf": [_without_titles(schema), {"type": "null"}]
            }
        return {
            key: _without_titles(item)
            for key, item in value.items()
            if key != "title"
        }
    if isinstance(value, list):
        return [_without_titles(item) for item in value]
    return value


def main() -> int:
    with open("specs/contracts/openapi.yaml", encoding="utf-8") as contract_file:
        contract = yaml.safe_load(contract_file)
    contract_schemas = contract["components"]["schemas"]
    live_schemas = create_app().openapi()["components"]["schemas"]

    missing = [
        name
        for name in REQUEST_SCHEMAS
        if name not in contract_schemas or name not in live_schemas
    ]
    if missing:
        print(f"Missing TITO request schemas: {', '.join(missing)}")
        return 1

    mismatched = [
        name
        for name in REQUEST_SCHEMAS
        if _without_titles(contract_schemas[name])
        != _without_titles(live_schemas[name])
    ]
    if mismatched:
        print(
            "Checked-in OpenAPI TITO request schemas differ from live models: "
            + ", ".join(mismatched)
        )
        return 1

    print(
        "Checked-in OpenAPI matches live TITO request schemas: "
        + ", ".join(REQUEST_SCHEMAS)
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
