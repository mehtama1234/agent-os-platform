"""Read-only Zendesk and Stripe adapters for minimized VaultOps exports.

These adapters use only GET requests. They emit the existing ShadowInput contract,
replace partner IDs with tenant-scoped HMAC pseudonyms, and never copy ticket text.
They do not establish source completeness, authority, or point-in-time consistency.
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import urlsplit

import httpx

from packages.products.vaultops.shadow import (
    Billing,
    Refund,
    ShadowInput,
    Ticket,
    Tickets,
)


MAX_RECORDS = 5000
MAX_PAGES = 100
PAGE_SIZE = 100
MAX_RESPONSE_BYTES = 8 * 1024 * 1024


class ConnectorError(ValueError):
    """Sanitized connector failure without partner response bodies or IDs."""


def opaque_id(key: bytes, tenant_id: str, kind: str, raw_value: Any) -> str | None:
    if raw_value is None or raw_value == "":
        return None
    if not isinstance(raw_value, (str, int)) or isinstance(raw_value, bool):
        raise ConnectorError("Provider returned an invalid identifier")
    message = f"vaultops-id-v1:{tenant_id}:{kind}:{raw_value}".encode("utf-8")
    return f"{kind}_{hmac.new(key, message, hashlib.sha256).hexdigest()[:40]}"


def _aware_datetime(value: Any, label: str) -> datetime:
    try:
        result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ConnectorError(f"Provider returned an invalid {label} timestamp") from exc
    if result.tzinfo is None or result.utcoffset() is None:
        raise ConnectorError(f"Provider returned an invalid {label} timestamp")
    return result.astimezone(timezone.utc)


def _validate_base_url(value: str) -> str:
    if not isinstance(value, str):
        raise ConnectorError("Connector endpoint must be a clean HTTPS URL")
    parsed = urlsplit(value)
    try:
        port = parsed.port
    except ValueError as exc:
        raise ConnectorError("Connector endpoint must be a clean HTTPS URL") from exc
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or port not in (None, 443)
        or parsed.query
        or parsed.fragment
    ):
        raise ConnectorError("Connector endpoint must be a clean HTTPS URL")
    return value.rstrip("/")


def _validate_zendesk_page_url(value: str, base_url: str) -> str:
    parsed = urlsplit(value)
    base = urlsplit(base_url)
    if (
        parsed.scheme != "https"
        or parsed.netloc != base.netloc
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path.rstrip("/") != "/api/v2/incremental/tickets/cursor.json"
        or parsed.fragment
    ):
        raise ConnectorError("Zendesk pagination changed endpoint")
    return value


async def _get_json(client: httpx.AsyncClient, url: str, params=None) -> dict:
    try:
        content = bytearray()
        async with client.stream("GET", url, params=params) as response:
            response.raise_for_status()
            async for chunk in response.aiter_bytes():
                content.extend(chunk)
                if len(content) > MAX_RESPONSE_BYTES:
                    raise ConnectorError(
                        "Provider response exceeds the configured size limit"
                    )
        payload = json.loads(content)
    except ConnectorError:
        raise
    except (httpx.HTTPError, json.JSONDecodeError, ValueError) as exc:
        raise ConnectorError("Read-only provider request failed") from exc
    if not isinstance(payload, dict):
        raise ConnectorError("Provider returned an invalid response")
    return payload


@dataclass(frozen=True)
class ZendeskFieldMap:
    charge_id: int
    claim_id: int | None
    promise: int
    amount_minor: int | None
    currency: int | None


class ZendeskReadOnlyConnector:
    def __init__(
        self,
        *,
        subdomain: str,
        email: str,
        api_token: str,
        tenant_id: str,
        merchant_key: str,
        identifier_key: bytes,
        fields: ZendeskFieldMap,
        default_currency: str = "USD",
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        if (
            not subdomain
            or any(ch in subdomain for ch in "/:@")
            or not re.fullmatch(r"[a-zA-Z0-9-]+", subdomain)
        ):
            raise ConnectorError("Zendesk subdomain is invalid")
        if not isinstance(identifier_key, bytes) or len(identifier_key) < 32:
            raise ConnectorError("Identifier pseudonym key must contain at least 32 bytes")
        if (
            not isinstance(tenant_id, str) or not tenant_id.strip()
            or not isinstance(merchant_key, str) or not merchant_key.strip()
        ):
            raise ConnectorError("Tenant and merchant mapping are required")
        if not isinstance(fields, ZendeskFieldMap):
            raise ConnectorError("Zendesk field mapping is invalid")
        if (
            not isinstance(email, str) or not email.strip()
            or not isinstance(api_token, str) or not api_token
            or any(ch in email for ch in "\r\n")
            or any(ch in api_token for ch in "\r\n")
        ):
            raise ConnectorError("Zendesk read-only credentials are required")
        if not isinstance(default_currency, str) or not re.fullmatch(r"[A-Za-z]{3}", default_currency):
            raise ConnectorError("Default currency must be a three-letter code")
        for field_id in (fields.charge_id, fields.promise, fields.claim_id,
                         fields.amount_minor, fields.currency):
            if field_id is not None and (
                not isinstance(field_id, int) or isinstance(field_id, bool) or field_id <= 0
            ):
                raise ConnectorError("Zendesk field mapping is invalid")
        self.base_url = _validate_base_url(f"https://{subdomain}.zendesk.com")
        self.email = email
        self.api_token = api_token
        self.tenant_id = tenant_id
        self.merchant_alias = opaque_id(
            identifier_key, tenant_id, "merchant", merchant_key
        )
        self.identifier_key = identifier_key
        self.fields = fields
        self.default_currency = default_currency.upper()
        self.transport = transport

    async def export_tickets(self, *, start_time: datetime) -> Tickets:
        start_time = _aware_datetime(start_time.isoformat(), "start")
        if start_time >= datetime.now(timezone.utc) - timedelta(minutes=1):
            raise ConnectorError("Zendesk export start must be over one minute in the past")
        url = f"{self.base_url}/api/v2/incremental/tickets/cursor.json"
        params: dict[str, Any] | None = {"start_time": int(start_time.timestamp())}
        seen_urls: set[str] = set()
        seen_ticket_ids: set[str] = set()
        records: list[Ticket] = []
        auth = httpx.BasicAuth(f"{self.email}/token", self.api_token)
        async with httpx.AsyncClient(
            auth=auth,
            transport=self.transport,
            timeout=httpx.Timeout(20, connect=5),
            follow_redirects=False,
            trust_env=False,
            headers={"Accept": "application/json"},
        ) as client:
            for _ in range(MAX_PAGES):
                url = _validate_zendesk_page_url(url, self.base_url)
                if url in seen_urls:
                    raise ConnectorError("Zendesk cursor repeated; export aborted")
                seen_urls.add(url)
                page = await _get_json(client, url, params)
                params = None
                tickets = page.get("tickets")
                if not isinstance(tickets, list):
                    raise ConnectorError("Zendesk returned an invalid ticket page")
                for row in tickets:
                    ticket = self._ticket(row)
                    raw_ticket_id = row.get("id") if isinstance(row, dict) else None
                    key = str(raw_ticket_id)
                    if key in seen_ticket_ids:
                        raise ConnectorError("Zendesk returned a duplicate ticket")
                    seen_ticket_ids.add(key)
                    records.append(ticket)
                    if len(records) > MAX_RECORDS:
                        raise ConnectorError("Zendesk export exceeds the 5,000-record limit")
                if page.get("end_of_stream") is True:
                    break
                next_url = page.get("after_url")
                if not isinstance(next_url, str) or not next_url:
                    raise ConnectorError("Zendesk cursor ended without a completion marker")
                url = next_url
            else:
                raise ConnectorError("Zendesk export exceeded the page limit")
        exported_at = datetime.now(timezone.utc)
        return Tickets(
            tenant_id=self.tenant_id,
            source=f"zendesk-cursor:{self.merchant_alias}:{int(start_time.timestamp())}",
            exported_at=exported_at,
            records=records,
        )

    def _ticket(self, row: Any) -> Ticket:
        if not isinstance(row, dict):
            raise ConnectorError("Zendesk returned an invalid ticket")
        custom_fields = row.get("custom_fields")
        if not isinstance(custom_fields, list):
            raise ConnectorError("Zendesk ticket has no structured custom fields")
        values: dict[int, Any] = {}
        for item in custom_fields:
            if (
                not isinstance(item, dict)
                or not isinstance(item.get("id"), int)
                or isinstance(item.get("id"), bool)
                or item["id"] in values
            ):
                raise ConnectorError("Zendesk returned an invalid custom field")
            values[item["id"]] = item.get("value")
        status = row.get("status")
        if not isinstance(status, str):
            raise ConnectorError("Zendesk returned an unsupported ticket status")
        if status not in {"new", "open", "pending", "hold", "solved", "closed"}:
            raise ConnectorError("Zendesk returned an unsupported ticket status")
        promise_raw = values.get(self.fields.promise)
        if not isinstance(promise_raw, str):
            promise_raw = "unclear"
        promise = (
            promise_raw
            if promise_raw in {"refund", "customer_receipt", "unclear"}
            else "unclear"
        )
        currency = values.get(self.fields.currency) if self.fields.currency else None
        currency = currency or self.default_currency
        if not isinstance(currency, str) or not re.fullmatch(r"[A-Za-z]{3}", currency):
            raise ConnectorError("Zendesk ticket has an invalid currency")
        amount = values.get(self.fields.amount_minor) if self.fields.amount_minor else None
        if amount in (None, ""):
            amount = None
        else:
            try:
                if isinstance(amount, bool):
                    raise ValueError
                if isinstance(amount, str):
                    if not re.fullmatch(r"-?[0-9]+", amount):
                        raise ValueError
                    amount = int(amount)
                elif not isinstance(amount, int):
                    raise ValueError
            except (TypeError, ValueError, OverflowError) as exc:
                raise ConnectorError("Zendesk ticket has an invalid minor-unit amount") from exc
        ticket_id = opaque_id(
            self.identifier_key, self.tenant_id, "ticket", row.get("id")
        )
        if ticket_id is None:
            raise ConnectorError("Zendesk returned a ticket without an ID")
        return Ticket(
            claim_id=opaque_id(
                self.identifier_key,
                self.tenant_id,
                "claim",
                values.get(self.fields.claim_id),
            ) if self.fields.claim_id else None,
            ticket_id=ticket_id,
            merchant_id=self.merchant_alias,
            charge_id=opaque_id(
                self.identifier_key,
                self.tenant_id,
                "charge",
                values.get(self.fields.charge_id),
            ),
            updated_at=_aware_datetime(row.get("updated_at"), "ticket update"),
            status="closed" if status in {"solved", "closed"} else "open",
            promise=promise,
            amount_minor=amount,
            currency=currency.upper(),
            summary="",
        )


class StripeReadOnlyConnector:
    def __init__(
        self,
        *,
        restricted_key: str,
        tenant_id: str,
        merchant_key: str,
        identifier_key: bytes,
        claim_metadata_key: str | None = None,
        api_base: str = "https://api.stripe.com",
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        if (
            not isinstance(restricted_key, str)
            or not re.fullmatch(r"rk_(?:live|test)_[A-Za-z0-9_]+", restricted_key)
        ):
            raise ConnectorError("Stripe requires an operator-created restricted API key")
        if not isinstance(identifier_key, bytes) or len(identifier_key) < 32:
            raise ConnectorError("Identifier pseudonym key must contain at least 32 bytes")
        if (
            not isinstance(tenant_id, str) or not tenant_id.strip()
            or not isinstance(merchant_key, str) or not merchant_key.strip()
        ):
            raise ConnectorError("Tenant and merchant mapping are required")
        if claim_metadata_key is not None and (
            not isinstance(claim_metadata_key, str)
            or not re.fullmatch(r"[A-Za-z0-9_]{1,40}", claim_metadata_key)
        ):
            raise ConnectorError("Stripe claim metadata key is invalid")
        self.api_base = _validate_base_url(api_base)
        if urlsplit(self.api_base).hostname != "api.stripe.com":
            raise ConnectorError("Stripe endpoint must use the official API host")
        self.restricted_key = restricted_key
        self.tenant_id = tenant_id
        self.merchant_alias = opaque_id(
            identifier_key, tenant_id, "merchant", merchant_key
        )
        self.identifier_key = identifier_key
        self.claim_metadata_key = claim_metadata_key
        self.transport = transport

    async def export_refunds(self, *, created_after: datetime, created_before: datetime) -> Billing:
        created_after = _aware_datetime(created_after.isoformat(), "start")
        created_before = _aware_datetime(created_before.isoformat(), "end")
        if created_after >= created_before:
            raise ConnectorError("Stripe export window is invalid")
        params: dict[str, Any] | None = {
            "limit": PAGE_SIZE,
            "created[gte]": int(created_after.timestamp()),
            "created[lte]": int(created_before.timestamp()),
        }
        url = f"{self.api_base}/v1/refunds"
        seen_cursors: set[str] = set()
        records: list[Refund] = []
        async with httpx.AsyncClient(
            headers={"Authorization": f"Bearer {self.restricted_key}", "Accept": "application/json"},
            transport=self.transport,
            timeout=httpx.Timeout(20, connect=5),
            follow_redirects=False,
            trust_env=False,
        ) as client:
            for _ in range(MAX_PAGES):
                page = await _get_json(client, url, params)
                params = None
                data = page.get("data")
                if not isinstance(data, list):
                    raise ConnectorError("Stripe returned an invalid refund page")
                for row in data:
                    records.append(self._refund(row))
                    if len(records) > MAX_RECORDS:
                        raise ConnectorError("Stripe export exceeds the 5,000-record limit")
                if page.get("has_more") is not True:
                    break
                if not data or not isinstance(data[-1], dict) or not data[-1].get("id"):
                    raise ConnectorError("Stripe pagination cursor is missing")
                cursor = data[-1]["id"]
                if cursor in seen_cursors:
                    raise ConnectorError("Stripe pagination cursor repeated; export aborted")
                seen_cursors.add(cursor)
                params = {
                    "limit": PAGE_SIZE,
                    "created[gte]": int(created_after.timestamp()),
                    "created[lte]": int(created_before.timestamp()),
                    "starting_after": cursor,
                }
            else:
                raise ConnectorError("Stripe export exceeded the page limit")
        return Billing(
            tenant_id=self.tenant_id,
            source=f"stripe-refunds:{self.merchant_alias}:{int(created_after.timestamp())}:{int(created_before.timestamp())}",
            exported_at=datetime.now(timezone.utc),
            records=records,
        )

    def _refund(self, row: Any) -> Refund:
        if not isinstance(row, dict):
            raise ConnectorError("Stripe returned an invalid refund")
        charge = row.get("charge")
        if isinstance(charge, dict):
            charge = charge.get("id")
        status = row.get("status")
        status_map = {
            "pending": "pending",
            "requires_action": "pending",
            "succeeded": "succeeded",
            "failed": "failed",
            "canceled": "canceled",
        }
        if not isinstance(status, str) or status not in status_map:
            raise ConnectorError("Stripe returned an unsupported refund status")
        metadata = row.get("metadata") or {}
        if not isinstance(metadata, dict):
            raise ConnectorError("Stripe returned invalid refund metadata")
        amount = row.get("amount")
        currency = row.get("currency")
        if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
            raise ConnectorError("Stripe returned an invalid refund amount")
        if not isinstance(currency, str) or len(currency) != 3:
            raise ConnectorError("Stripe returned an invalid refund currency")
        created = row.get("created")
        if not isinstance(created, int) or isinstance(created, bool):
            raise ConnectorError("Stripe returned an invalid refund timestamp")
        refund_id = opaque_id(
            self.identifier_key, self.tenant_id, "refund", row.get("id")
        )
        charge_id = opaque_id(
            self.identifier_key, self.tenant_id, "charge", charge
        )
        if refund_id is None or charge_id is None:
            raise ConnectorError("Stripe refund is missing an identifier")
        claim_value = metadata.get(self.claim_metadata_key) if self.claim_metadata_key else None
        return Refund(
            claim_id=opaque_id(
                self.identifier_key, self.tenant_id, "claim", claim_value
            ),
            refund_id=refund_id,
            merchant_id=self.merchant_alias,
            charge_id=charge_id,
            updated_at=datetime.fromtimestamp(created, timezone.utc),
            status=status_map[status],
            amount_minor=amount,
            currency=currency.upper(),
        )


async def export_shadow_input(
    *,
    zendesk: ZendeskReadOnlyConnector,
    stripe: StripeReadOnlyConnector,
    ticket_start: datetime,
    refund_start: datetime,
    refund_end: datetime,
) -> ShadowInput:
    """Fetch both providers and validate their joint, minimized study contract."""
    if (
        zendesk.tenant_id != stripe.tenant_id
        or zendesk.merchant_alias != stripe.merchant_alias
        or not hmac.compare_digest(zendesk.identifier_key, stripe.identifier_key)
    ):
        raise ConnectorError("Support and billing connector scope does not match")
    tickets, billing = await asyncio.gather(
        zendesk.export_tickets(start_time=ticket_start),
        stripe.export_refunds(created_after=refund_start, created_before=refund_end),
    )
    try:
        return ShadowInput(tickets=tickets, billing=billing)
    except (TypeError, ValueError) as exc:
        raise ConnectorError("Provider snapshots do not satisfy the joint source contract") from exc
