"""Create a minimized VaultOps snapshot from read-only Zendesk and Stripe APIs.

Credentials and the identifier HMAC key are read from the operator environment. The
command performs GET-only provider calls and exclusively creates one mode-0600 JSON
bundle containing the normalized snapshot and digest-only import manifest.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import binascii
import hashlib
import hmac
import json
import os
import re
from datetime import datetime, timedelta
from pathlib import Path

from scripts.import_vaultops_exports import import_manifest, write_private_manifest
from packages.products.vaultops.read_only_connectors import (
    ConnectorError,
    StripeReadOnlyConnector,
    ZendeskFieldMap,
    ZendeskReadOnlyConnector,
    export_shadow_input,
)
from packages.products.vaultops.shadow import ShadowInput


def _required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise ConnectorError(f"Required operator setting {name} is unavailable")
    return value


def _timestamp(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Timestamp must be ISO-8601 with timezone") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise argparse.ArgumentTypeError("Timestamp must include a timezone")
    return parsed


def _write_private_bundle(path: Path, bundle: dict) -> None:
    resolved = path.resolve()
    repo_root = Path(__file__).resolve().parents[1]
    if resolved.is_relative_to(repo_root):
        raise ConnectorError("Connected source bundles must be stored outside the repository")
    write_private_manifest(path, {"format": "vaultops-connected-source-bundle/v1", **bundle})


def _connector_provenance(snapshot, args) -> dict:
    """Describe the completed extraction without persisting provider identifiers or secrets."""
    return {
        "format": "vaultops-connector-provenance/v1",
        "tenant_id": snapshot.tickets.tenant_id,
        "extractions": [
            {
                "provider": "zendesk",
                "contract": "incremental-tickets-cursor/v1",
                "source_ref": snapshot.tickets.source,
                "window_start": args.ticket_start.isoformat(),
                "exported_at": snapshot.tickets.exported_at.isoformat(),
                "records": len(snapshot.tickets.records),
                "completion": "end_of_stream",
                "field_map": {
                    "charge_id": args.charge_field_id,
                    "claim_id": args.claim_field_id,
                    "promise": args.promise_field_id,
                    "amount_minor": args.amount_field_id,
                    "currency": args.currency_field_id,
                },
                "default_currency": args.default_currency.upper(),
            },
            {
                "provider": "stripe",
                "contract": "refunds-created-window/v1",
                "source_ref": snapshot.billing.source,
                "window_start": args.refund_start.isoformat(),
                "window_end": args.refund_end.isoformat(),
                "exported_at": snapshot.billing.exported_at.isoformat(),
                "records": len(snapshot.billing.records),
                "completion": "has_more_false",
                "claim_metadata_field_configured": args.claim_metadata_key is not None,
            },
        ],
    }


def _bundle_digest(manifest: dict, provenance: dict) -> str:
    """Bind the normalized snapshot digest, source manifest, and extraction metadata."""
    canonical = json.dumps(
        {
            "tenant_id": manifest["tenant_id"],
            "snapshot_sha256": manifest["snapshot_sha256"],
            "source_exports": manifest["source_exports"],
            "connector_provenance": provenance,
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def verify_connected_bundle(bundle: object) -> dict:
    """Verify a connected bundle without returning or printing source payloads."""
    try:
        if (
            not isinstance(bundle, dict)
            or set(bundle) != {"format", "snapshot", "manifest"}
            or bundle.get("format") != "vaultops-connected-source-bundle/v1"
        ):
            raise ValueError
        snapshot = ShadowInput.model_validate(bundle.get("snapshot"))
        manifest = bundle.get("manifest")
        if not isinstance(manifest, dict):
            raise ValueError
        expected = import_manifest(snapshot.model_dump(mode="json"))
        if (
            set(manifest) != set(expected) | {"connector_provenance", "bundle_sha256"}
            or any(manifest.get(key) != expected[key] for key in expected)
        ):
            raise ValueError
        provenance = manifest.get("connector_provenance")
        extractions = provenance.get("extractions") if isinstance(provenance, dict) else None
        if (
            not isinstance(provenance, dict)
            or provenance.get("format") != "vaultops-connector-provenance/v1"
            or provenance.get("tenant_id") != snapshot.tickets.tenant_id
            or set(provenance) != {"format", "tenant_id", "extractions"}
            or not isinstance(extractions, list)
            or len(extractions) != 2
        ):
            raise ValueError
        required = (
            ("zendesk", "incremental-tickets-cursor/v1", "end_of_stream", snapshot.tickets),
            ("stripe", "refunds-created-window/v1", "has_more_false", snapshot.billing),
        )
        for entry, (provider, contract, completion, export) in zip(extractions, required):
            if (
                not isinstance(entry, dict)
                or entry.get("provider") != provider
                or entry.get("contract") != contract
                or entry.get("completion") != completion
                or entry.get("source_ref") != export.source
                or entry.get("records") != len(export.records)
                or entry.get("exported_at") != export.exported_at.isoformat()
            ):
                raise ValueError
            if provider == "zendesk":
                if set(entry) != {
                    "provider", "contract", "source_ref", "window_start", "exported_at",
                    "records", "completion", "field_map", "default_currency",
                }:
                    raise ValueError
                start = datetime.fromisoformat(entry["window_start"])
                field_map = entry.get("field_map")
                if (
                    start.tzinfo is None
                    or start.utcoffset() is None
                    or start >= datetime.now(start.tzinfo) - timedelta(minutes=1)
                    or not export.source.endswith(f":{int(start.timestamp())}")
                    or not isinstance(field_map, dict)
                    or set(field_map) != {"charge_id", "claim_id", "promise", "amount_minor", "currency"}
                    or any(value is not None and (not isinstance(value, int) or isinstance(value, bool) or value <= 0)
                           for value in field_map.values())
                    or not isinstance(field_map["charge_id"], int)
                    or isinstance(field_map["charge_id"], bool)
                    or not isinstance(field_map["promise"], int)
                    or isinstance(field_map["promise"], bool)
                    or not isinstance(entry.get("default_currency"), str)
                    or not re.fullmatch(r"[A-Z]{3}", entry["default_currency"])
                ):
                    raise ValueError
            else:
                if set(entry) != {
                    "provider", "contract", "source_ref", "window_start", "window_end",
                    "exported_at", "records", "completion", "claim_metadata_field_configured",
                }:
                    raise ValueError
                start = datetime.fromisoformat(entry["window_start"])
                end = datetime.fromisoformat(entry["window_end"])
                if (
                    start.tzinfo is None
                    or start.utcoffset() is None
                    or end.tzinfo is None
                    or end.utcoffset() is None
                    or start >= end
                    or not export.source.endswith(
                        f":{int(start.timestamp())}:{int(end.timestamp())}"
                    )
                    or not isinstance(entry.get("claim_metadata_field_configured"), bool)
                ):
                    raise ValueError
        digest = manifest.get("bundle_sha256")
        if not isinstance(digest, str) or not hmac.compare_digest(
            digest, _bundle_digest(manifest, provenance)
        ):
            raise ValueError
        return {
            "valid": True,
            "snapshot_sha256": expected["snapshot_sha256"],
            "bundle_sha256": digest,
            "ticket_count": len(snapshot.tickets.records),
            "refund_count": len(snapshot.billing.records),
            "connector_provenance_verified": True,
        }
    except (TypeError, ValueError, KeyError):
        raise ConnectorError("Connected source bundle failed integrity validation") from None


async def _run(args) -> dict:
    try:
        encoded_key = _required_env("VAULTOPS_IDENTIFIER_HMAC_KEY").encode("ascii")
        padded_key = encoded_key + b"=" * (-len(encoded_key) % 4)
        identifier_key = base64.b64decode(padded_key, altchars=b"-_", validate=True)
    except (ValueError, TypeError, UnicodeEncodeError, binascii.Error) as exc:
        raise ConnectorError("Identifier HMAC key must be URL-safe base64") from exc
    if len(identifier_key) < 32:
        raise ConnectorError("Identifier HMAC key must encode at least 32 bytes")

    zendesk = ZendeskReadOnlyConnector(
        subdomain=args.zendesk_subdomain,
        email=_required_env("ZENDESK_EMAIL"),
        api_token=_required_env("ZENDESK_API_TOKEN"),
        tenant_id=_required_env("VAULTOPS_TENANT_ID"),
        merchant_key=_required_env("VAULTOPS_MERCHANT_KEY"),
        identifier_key=identifier_key,
        fields=ZendeskFieldMap(
            charge_id=args.charge_field_id,
            claim_id=args.claim_field_id,
            promise=args.promise_field_id,
            amount_minor=args.amount_field_id,
            currency=args.currency_field_id,
        ),
        default_currency=args.default_currency,
    )
    stripe = StripeReadOnlyConnector(
        restricted_key=_required_env("STRIPE_RESTRICTED_READ_KEY"),
        tenant_id=_required_env("VAULTOPS_TENANT_ID"),
        merchant_key=_required_env("VAULTOPS_MERCHANT_KEY"),
        identifier_key=identifier_key,
        claim_metadata_key=args.claim_metadata_key,
    )
    snapshot = await export_shadow_input(
        zendesk=zendesk,
        stripe=stripe,
        ticket_start=args.ticket_start,
        refund_start=args.refund_start,
        refund_end=args.refund_end,
    )
    payload = snapshot.model_dump(mode="json")
    manifest = import_manifest(payload)
    provenance = _connector_provenance(snapshot, args)
    manifest["connector_provenance"] = provenance
    manifest["bundle_sha256"] = _bundle_digest(manifest, provenance)
    return {"snapshot": payload, "manifest": manifest}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zendesk-subdomain", required=True)
    parser.add_argument("--ticket-start", required=True, type=_timestamp)
    parser.add_argument("--refund-start", required=True, type=_timestamp)
    parser.add_argument("--refund-end", required=True, type=_timestamp)
    parser.add_argument("--charge-field-id", required=True, type=int)
    parser.add_argument("--promise-field-id", required=True, type=int)
    parser.add_argument("--claim-field-id", type=int)
    parser.add_argument("--amount-field-id", type=int)
    parser.add_argument("--currency-field-id", type=int)
    parser.add_argument("--claim-metadata-key")
    parser.add_argument("--default-currency", default="USD")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        bundle = asyncio.run(_run(args))
        _write_private_bundle(args.output, bundle)
    except (ConnectorError, OSError, ValueError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
