from __future__ import annotations

import asyncio
import hashlib
import json

from packages.plane1_execution.privacy_guard import EgressDestination, PrivacyPolicy
from packages.plane1_execution.runtime_monitor import sanitize_observation_for_prompt


def digest(value):
    return hashlib.sha256(
        json.dumps(
            value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode()
    ).hexdigest()


def simulate_refund(ledger, key, params):
    """Apply to a journal-local simulation. Caller commits ledger and receipt atomically."""
    fingerprint = digest(params)
    old = ledger["receipts"].get(key)
    if old:
        if old["digest"] != fingerprint:
            raise ValueError("Idempotency key reused with different parameters")
        return old
    before = ledger["refunded_cents"]
    receipt = {
        "digest": fingerprint,
        "before": before,
        "after": before + params["amount_cents"],
        "mode": "simulation",
    }
    ledger["receipts"][key] = receipt
    ledger["refunded_cents"] = receipt["after"]
    return receipt


async def dispatch_reads(
    calls,
    *,
    privacy_policy: PrivacyPolicy | None = None,
    destination: EgressDestination = "hosted_model",
    scope: str | None = None,
):
    async def observe(call):
        try:
            raw_result = await call()
        except (TimeoutError, ConnectionError):
            return {"error": "read_unavailable", "retryable": True}

        if privacy_policy is None:
            return {"result": raw_result}

        sanitized = sanitize_observation_for_prompt(
            raw_result,
            destination=destination,
            policy=privacy_policy,
            scope=scope,
        )
        if not sanitized["allowed"]:
            return {
                "result": sanitized["redacted_text"],
                "privacy_redacted": True,
                "privacy_audit": sanitized["audit"],
            }
        return {"result": raw_result}

    return await asyncio.gather(*(observe(call) for call in calls))
