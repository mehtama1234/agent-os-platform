"""Bounded Stripe refund dispatch and authoritative readback adapter.

The adapter is deliberately not qualified for hosted writes by default. A live
account must pass the separate provider qualification before the route gate can
be opened.
"""
from __future__ import annotations

import json
import re
from typing import Any
from urllib.parse import urlsplit

import httpx

from packages.products.vaultops.chaos_provider import ProviderError, ProviderTimeoutError

MAX_RESPONSE_BYTES = 1024 * 1024
MAX_PAGES = 50
PAGE_SIZE = 100
MAX_REFUNDS = MAX_PAGES * PAGE_SIZE
IDEMPOTENCY_METADATA_KEY = "vaultops_idempotency_key"
MERCHANT_METADATA_KEY = "vaultops_merchant_id"


class StripeRefundProvider:
    """Stripe API adapter with bounded reads and mandate-bound refund writes."""

    authoritative_readback = True
    hosted_write_qualified = False

    def __init__(
        self,
        restricted_key: str,
        *,
        api_base: str = "https://api.stripe.com",
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        if not isinstance(restricted_key, str) or not re.fullmatch(
            r"rk_(?:live|test)_[A-Za-z0-9_]+", restricted_key
        ):
            raise ValueError("Stripe refund writes require an operator-created restricted API key")
        parsed = urlsplit(api_base)
        if (
            parsed.scheme != "https"
            or parsed.hostname != "api.stripe.com"
            or parsed.path not in {"", "/"}
            or parsed.port not in (None, 443)
            or parsed.username is not None
            or parsed.password is not None
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("Stripe endpoint must use the official HTTPS API host")
        self._key = restricted_key
        self._base = api_base.rstrip("/")
        self._transport = transport

    @property
    def fault_mode(self) -> str:
        return "none"

    def set_fault_mode(self, mode: str) -> None:
        if mode != "none":
            raise ValueError("Fault injection is available only through the local chaos provider")

    def _request(self, method: str, path: str, *, params=None, idempotency_key=None) -> dict[str, Any]:
        url = f"{self._base}{path}"
        headers = {"Authorization": f"Bearer {self._key}", "Accept": "application/json"}
        if idempotency_key is not None:
            headers["Idempotency-Key"] = idempotency_key
        try:
            content = bytearray()
            with httpx.Client(
                headers=headers,
                transport=self._transport,
                timeout=httpx.Timeout(20, connect=5),
                follow_redirects=False,
                trust_env=False,
            ) as client:
                request_values = {"params": params} if method == "GET" else {"data": params}
                with client.stream(method, url, **request_values) as response:
                    response.raise_for_status()
                    for chunk in response.iter_bytes():
                        content.extend(chunk)
                        if len(content) > MAX_RESPONSE_BYTES:
                            raise ProviderError("Stripe response exceeded the configured size limit")
            payload = json.loads(content)
        except ProviderError:
            raise
        except httpx.TimeoutException as exc:
            raise ProviderTimeoutError("Stripe request timed out; outcome may be uncertain") from exc
        except (httpx.HTTPError, json.JSONDecodeError, ValueError) as exc:
            raise ProviderError("Stripe request failed or returned invalid data") from exc
        if not isinstance(payload, dict):
            raise ProviderError("Stripe returned an invalid response")
        return payload

    def create_refund(
        self,
        *,
        idempotency_key: str,
        charge_id: str,
        amount_cents: int,
        currency: str,
        merchant_id: str = "",
    ) -> dict[str, Any]:
        if not idempotency_key or len(idempotency_key) > 255:
            raise ValueError("Refund idempotency key is invalid")
        if not charge_id or len(charge_id) > 160:
            raise ValueError("Refund charge identifier is invalid")
        if not isinstance(amount_cents, int) or isinstance(amount_cents, bool) or amount_cents <= 0:
            raise ValueError("Refund amount must be a positive integer in minor currency units")
        currency = currency.lower()
        if currency != "usd":
            raise ValueError("Stripe refund writes currently support USD only because ledger amounts are stored as cents")
        if not merchant_id or len(merchant_id) > 160:
            raise ValueError("Refund merchant binding is required")
        row = self._request(
            "POST",
            "/v1/refunds",
            params={
                "charge": charge_id,
                "amount": amount_cents,
                f"metadata[{IDEMPOTENCY_METADATA_KEY}]": idempotency_key,
                f"metadata[{MERCHANT_METADATA_KEY}]": merchant_id,
            },
            idempotency_key=idempotency_key,
        )
        return self._normalize(row, expected_key=idempotency_key, expected_charge=charge_id)

    def get_refund(self, idempotency_key: str, *, charge_id: str | None = None) -> dict[str, Any]:
        """Find exact metadata-bound refund records; absence is complete only at end of scan."""
        if not idempotency_key or len(idempotency_key) > 255:
            raise ValueError("Refund idempotency key is invalid")
        if not charge_id:
            raise ValueError("Refund readback identity is invalid")
        cursor: str | None = None
        seen: set[str] = set()
        matches: list[dict[str, Any]] = []
        for _ in range(MAX_PAGES):
            params: dict[str, Any] = {"charge": charge_id, "limit": PAGE_SIZE}
            if cursor is not None:
                params["starting_after"] = cursor
            page = self._request("GET", "/v1/refunds", params=params)
            data = page.get("data")
            if not isinstance(data, list) or len(data) > PAGE_SIZE:
                raise ProviderError("Stripe returned an invalid refund page")
            for raw in data:
                if not isinstance(raw, dict):
                    raise ProviderError("Stripe returned an invalid refund record")
                metadata = raw.get("metadata") or {}
                if not isinstance(metadata, dict):
                    raise ProviderError("Stripe returned invalid refund metadata")
                if metadata.get(IDEMPOTENCY_METADATA_KEY) == idempotency_key:
                    matches.append(raw)
            if page.get("has_more") is not True:
                if len(matches) > 1:
                    return {
                        "found": True,
                        "authoritative": True,
                        "complete": True,
                        "refund_id": None,
                        "idempotency_key": idempotency_key,
                        "status": "ambiguous",
                        "stale": False,
                    }
                if matches:
                    return self._normalize(
                        matches[0], expected_key=idempotency_key, expected_charge=charge_id
                    )
                return {
                    "found": False,
                    "authoritative": True,
                    "complete": True,
                    "refund_id": None,
                    "idempotency_key": idempotency_key,
                    "status": "not_found",
                    "stale": False,
                }
            if not data or not isinstance(data[-1], dict):
                raise ProviderError("Stripe pagination cursor is missing")
            cursor = data[-1].get("id")
            if not isinstance(cursor, str) or not cursor or cursor in seen:
                raise ProviderError("Stripe pagination cursor is invalid or repeated")
            seen.add(cursor)
        if matches:
            return {
                **self._normalize(
                    matches[0], expected_key=idempotency_key, expected_charge=charge_id
                ),
                "complete": False,
            }
        return {
            "found": False,
            "authoritative": True,
            "complete": False,
            "refund_id": None,
            "idempotency_key": idempotency_key,
            "status": "not_found",
            "stale": False,
        }

    def _normalize(self, row: dict[str, Any], *, expected_key: str, expected_charge: str) -> dict[str, Any]:
        metadata = row.get("metadata") or {}
        charge = row.get("charge")
        if isinstance(charge, dict):
            charge = charge.get("id")
        amount = row.get("amount")
        currency = row.get("currency")
        status = row.get("status")
        refund_id = row.get("id")
        if not isinstance(metadata, dict):
            raise ProviderError("Stripe returned invalid refund metadata")
        merchant = metadata.get(MERCHANT_METADATA_KEY)
        if (
            metadata.get(IDEMPOTENCY_METADATA_KEY) != expected_key
            or charge != expected_charge
            or not isinstance(amount, int)
            or isinstance(amount, bool)
            or amount <= 0
            or not isinstance(currency, str)
            or not re.fullmatch(r"[A-Za-z]{3}", currency)
            or currency.lower() != "usd"
            or status not in {"pending", "requires_action", "succeeded", "failed", "canceled"}
            or not isinstance(refund_id, str)
            or not refund_id
            or not isinstance(merchant, str)
            or not merchant
        ):
            raise ProviderError("Stripe refund did not match its committed mandate")
        normalized_status = (
            "pending" if status in {"pending", "requires_action"}
            else "failed" if status == "canceled"
            else status
        )
        return {
            "found": True,
            "authoritative": True,
            "complete": True,
            "refund_id": refund_id,
            "idempotency_key": expected_key,
            "charge_id": charge,
            "amount_cents": amount,
            "currency": currency.lower(),
            "merchant_id": merchant,
            "status": normalized_status,
            "stale": False,
        }

    def list_refunds(self, charge_id: str | None = None) -> list[dict[str, Any]]:
        if not charge_id:
            return []
        cursor: str | None = None
        seen: set[str] = set()
        records: list[dict[str, Any]] = []
        for _ in range(MAX_PAGES):
            params: dict[str, Any] = {"charge": charge_id, "limit": PAGE_SIZE}
            if cursor is not None:
                params["starting_after"] = cursor
            page = self._request("GET", "/v1/refunds", params=params)
            data = page.get("data")
            if not isinstance(data, list) or len(data) > PAGE_SIZE:
                raise ProviderError("Stripe returned an invalid refund page")
            records.extend(self._normalize_list_row(row, charge_id) for row in data)
            if len(records) > MAX_REFUNDS:
                raise ProviderError("Stripe refund list exceeds the configured limit")
            if page.get("has_more") is not True:
                return records
            if not data or not isinstance(data[-1], dict):
                raise ProviderError("Stripe pagination cursor is missing")
            cursor = data[-1].get("id")
            if not isinstance(cursor, str) or not cursor or cursor in seen:
                raise ProviderError("Stripe pagination cursor is invalid or repeated")
            seen.add(cursor)
        raise ProviderError("Stripe refund list exceeded the page limit")

    def _normalize_list_row(self, row: Any, charge_id: str) -> dict[str, Any]:
        if not isinstance(row, dict):
            raise ProviderError("Stripe returned an invalid refund record")
        metadata = row.get("metadata") or {}
        if not isinstance(metadata, dict):
            raise ProviderError("Stripe returned invalid refund metadata")
        charge = row.get("charge")
        if isinstance(charge, dict):
            charge = charge.get("id")
        amount, currency, status, refund_id = (
            row.get("amount"), row.get("currency"), row.get("status"), row.get("id")
        )
        if (
            charge != charge_id
            or not isinstance(amount, int)
            or isinstance(amount, bool)
            or amount <= 0
            or not isinstance(currency, str)
            or not re.fullmatch(r"[A-Za-z]{3}", currency)
            or currency.lower() != "usd"
            or status not in {"pending", "requires_action", "succeeded", "failed", "canceled"}
            or not isinstance(refund_id, str)
            or not refund_id
        ):
            raise ProviderError("Stripe returned a refund that did not match the requested charge")
        return {
            "found": True,
            "refund_id": refund_id,
            "idempotency_key": metadata.get(IDEMPOTENCY_METADATA_KEY),
            "charge_id": charge,
            "amount_cents": amount,
            "currency": currency.lower(),
            "merchant_id": metadata.get(MERCHANT_METADATA_KEY),
            "status": "pending" if status in {"pending", "requires_action"} else "failed" if status == "canceled" else status,
            "stale": False,
        }

    def total_refunded_cents(self, charge_id: str) -> int:
        return sum(
            row["amount_cents"] for row in self.list_refunds(charge_id)
            if row["status"] == "succeeded"
        )
