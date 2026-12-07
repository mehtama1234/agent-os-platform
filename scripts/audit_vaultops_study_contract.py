"""Keep VaultOps blinded-study schemas aligned with checked-in OpenAPI."""

from __future__ import annotations

import yaml

from apps.api.main import create_app

SCHEMAS = (
    "Observation",
    "Protocol",
    "Enrollment",
    "SourceCoverageSubmission",
    "SourceCoverageAttestation",
    "StudyStats",
    "StudyThreeTrackComparison",
    "StudyResultCase",
    "StudyPlan",
    "StudyEvidenceAssurance",
    "StudyResults",
    "StudyExport",
    "StudyPage",
    "StudyEntry",
    "FinanceOutcomeReceipt",
    "WithdrawalCleanupAttemptHistory",
    "WithdrawalCleanupAttemptRecord",
)


def normalize_schema(value):
    if isinstance(value, dict):
        if value.get("nullable") is True:
            schema = {
                key: item
                for key, item in value.items()
                if key not in {"nullable", "title"}
            }
            return {"anyOf": [normalize_schema(schema), {"type": "null"}]}
        normalized = {
            key: normalize_schema(item)
            for key, item in value.items()
            if key != "title"
        }
        if isinstance(normalized.get("required"), list):
            normalized["required"] = sorted(normalized["required"])
        return normalized
    if isinstance(value, list):
        return [normalize_schema(item) for item in value]
    return value


def main() -> int:
    with open("specs/contracts/openapi.yaml", encoding="utf-8") as contract_file:
        contract = yaml.safe_load(contract_file)
    contract_schemas = contract["components"]["schemas"]
    live_document = create_app().openapi()
    live_schemas = live_document["components"]["schemas"]
    missing = [
        name
        for name in SCHEMAS
        if name not in contract_schemas or name not in live_schemas
    ]
    if missing:
        print("Missing VaultOps study schemas: " + ", ".join(missing))
        return 1
    mismatched = [
        name
        for name in SCHEMAS
        if normalize_schema(contract_schemas[name])
        != normalize_schema(live_schemas[name])
    ]
    if mismatched:
        print("VaultOps study schemas differ from live models: " + ", ".join(mismatched))
        return 1
    cleanup_paths = (
        "/v1/consents/grants/{grant_id}/cleanup-attempts",
        "/v1/source-families/{source_family_id}/cleanup-attempts",
    )
    cleanup_schema = {"$ref": "#/components/schemas/WithdrawalCleanupAttemptHistory"}
    contract_mismatches = []
    for path in cleanup_paths:
        contract_response = contract["paths"][path]["get"]["responses"]["200"]
        live_response = live_document["paths"][path]["get"]["responses"]["200"]
        contract_schema = contract_response["content"]["application/json"]["schema"]
        live_schema = live_response["content"]["application/json"]["schema"]
        if contract_schema != cleanup_schema or live_schema != cleanup_schema:
            contract_mismatches.append(path)
    if contract_mismatches:
        print("Cleanup history response schemas differ from live routes: " + ", ".join(contract_mismatches))
        return 1
    print("VaultOps study schemas match live models: " + ", ".join(SCHEMAS))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
