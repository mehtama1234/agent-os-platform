import asyncio
import hashlib
import json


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


async def dispatch_reads(calls):
    async def observe(call):
        try:
            return {"result": await call()}
        except (TimeoutError, ConnectionError):
            return {"error": "read_unavailable", "retryable": True}

    return await asyncio.gather(*(observe(call) for call in calls))
