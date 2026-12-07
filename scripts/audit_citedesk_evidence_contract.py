"""Keep persisted CiteDesk evidence request schemas aligned with OpenAPI."""

from __future__ import annotations

from apps.api.main import create_app
import yaml

REQUEST_SCHEMAS = ("CiteDeskEvidencePrepareRequest", "CiteDeskEvidenceRequest")


def normalize_schema(value):
    if isinstance(value, dict):
        if value.get("nullable") is True:
            schema = {
                key: item
                for key, item in value.items()
                if key not in {"nullable", "title"}
            }
            return {
                "anyOf": [normalize_schema(schema), {"type": "null"}]
            }
        return {
            key: normalize_schema(item)
            for key, item in value.items()
            if key != "title"
        }
    if isinstance(value, list):
        return [normalize_schema(item) for item in value]
    return value


def main() -> int:
    with open("specs/contracts/openapi.yaml", encoding="utf-8") as contract_file:
        contract = yaml.safe_load(contract_file)
    contract_schemas = contract["components"]["schemas"]
    live_schemas = create_app().openapi()["components"]["schemas"]
    missing = [
        schema
        for schema in REQUEST_SCHEMAS
        if schema not in contract_schemas or schema not in live_schemas
    ]
    if missing:
        print("Missing CiteDesk evidence schemas: " + ", ".join(missing))
        return 1

    mismatched = [
        schema
        for schema in REQUEST_SCHEMAS
        if normalize_schema(contract_schemas[schema])
        != normalize_schema(live_schemas[schema])
    ]
    if mismatched:
        print("CiteDesk evidence schemas differ from live models: " + ", ".join(mismatched))
        return 1

    print("CiteDesk evidence request schemas match live models")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
