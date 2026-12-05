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
import json
import os
from datetime import datetime
from pathlib import Path

from scripts.import_vaultops_exports import import_manifest, write_private_manifest
from packages.products.vaultops.read_only_connectors import (
    ConnectorError,
    StripeReadOnlyConnector,
    ZendeskFieldMap,
    ZendeskReadOnlyConnector,
    export_shadow_input,
)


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
    return {"snapshot": payload, "manifest": import_manifest(payload)}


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
