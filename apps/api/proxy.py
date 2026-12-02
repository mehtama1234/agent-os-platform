"""Shared control-plane boundary for the sandbox transport and the internal HTTP route."""

import hashlib
import hmac
import time
from copy import deepcopy

from fastapi import HTTPException

from packages.core.schemas import ProxyCall
from packages.plane1_execution.security_proxy import SecurityProxy
from packages.plane1_execution.tool_dispatch import simulate_refund
from packages.products.registry import PRODUCTS


def policy_for(product):
    policies = (
        [PRODUCTS[product][0].fixture()["policy"]] if product == "vaultops" else []
    )
    return SecurityProxy(policies)


def execute_preview(doc, capability, call: ProxyCall):
    expected = doc.get("cap_hash")
    if (
        call.run_id != doc["run"]["run_id"]
        or not expected
        or time.time() >= doc["cap_expires"]
        or not hmac.compare_digest(
            expected, hashlib.sha256(capability.encode()).hexdigest()
        )
    ):
        raise HTTPException(403, "Run capability unavailable")
    decision = policy_for(doc["run"]["product"]).evaluate_call(**call.model_dump())
    if decision["verdict"] == "allow":
        if doc["run"]["status"] == "awaiting_approval":
            return {"verdict": "pause_approval", "reason": "Pending human review"}
        original = doc["artifacts"]["call"]
        if (
            original["connector"],
            original["action"],
            original["params"]["charge_id"],
        ) != (call.connector, call.action, call.params.get("charge_id")):
            return {"verdict": "block", "reason": "Resource outside run grant"}
        snapshot = deepcopy(doc["artifacts"]["ledger"])
        decision["preview"] = simulate_refund(snapshot, "refund-1", call.params)
    return decision
