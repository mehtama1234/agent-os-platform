"""Read-only reconciliation of two tenant-owned snapshots. No connector or journal dependencies."""

from collections import defaultdict
from hashlib import sha256
import json
from typing import Annotated, Literal

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

Identifier = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)
]
Currency = Annotated[str, StringConstraints(pattern=r"^[A-Z]{3}$")]
Amount = Annotated[int, Field(strict=True, gt=0, le=10**12)]


class Source(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Ticket(Source):
    claim_id: Identifier | None = None
    ticket_id: Identifier
    merchant_id: Identifier
    charge_id: Identifier | None
    updated_at: AwareDatetime
    status: Literal["open", "closed"]
    promise: Literal["refund", "customer_receipt", "unclear"]
    amount_minor: Amount | None
    currency: Currency
    summary: str = Field(default="", max_length=1500)


class Refund(Source):
    claim_id: Identifier | None = None
    refund_id: Identifier
    merchant_id: Identifier
    charge_id: Identifier
    updated_at: AwareDatetime
    status: Literal["accepted", "pending", "succeeded", "failed", "canceled"]
    amount_minor: Amount
    currency: Currency


class Export(Source):
    tenant_id: Identifier
    exported_at: AwareDatetime
    source: Identifier


class Tickets(Export):
    records: list[Ticket] = Field(max_length=5000)


class Billing(Export):
    records: list[Refund] = Field(max_length=5000)


class ShadowInput(Source):
    tickets: Tickets
    billing: Billing

    @model_validator(mode="after")
    def validate_snapshots(self):
        for export, id_field in [
            (self.tickets, "ticket_id"),
            (self.billing, "refund_id"),
        ]:
            seen = set()
            for row in export.records:
                key = (row.merchant_id, getattr(row, id_field))
                if key in seen:
                    raise ValueError(
                        f"Duplicate {id_field} {key[1]} for merchant {key[0]}. Supply one current row per source ID."
                    )
                if row.updated_at > export.exported_at:
                    raise ValueError(
                        f"{id_field} {key[1]} was updated after its export time."
                    )
                seen.add(key)
        return self


def _canonical_digest(data) -> str:
    canonical = json.dumps(data, sort_keys=True, separators=(",", ":"))
    return sha256(canonical.encode("utf-8")).hexdigest()


def source_export_sha256(export: Tickets | Billing) -> str:
    """Digest one normalized export, independent of input row order."""
    data = export.model_dump(mode="json")
    id_field = "ticket_id" if isinstance(export, Tickets) else "refund_id"
    data["records"].sort(key=lambda row: (row["merchant_id"], row[id_field]))
    return _canonical_digest(data)


def shadow_input_sha256(snapshots: ShadowInput) -> str:
    """Digest both normalized exports using the VaultOps study fingerprint rules."""
    data = snapshots.model_dump(mode="json")
    for key, identifier in (("tickets", "ticket_id"), ("billing", "refund_id")):
        data[key]["records"].sort(
            key=lambda row: (row["merchant_id"], row[identifier])
        )
    return _canonical_digest(data)


def reasons_for(tickets, refunds, billing_as_of):
    if not tickets:
        return [
            "Billing has a refund without a linked support ticket. Locate the authorization or confirm it belongs outside this queue."
        ]
    if not tickets[0].charge_id:
        return [
            "The ticket lacks a charge reference. Verify the original transaction before linking it."
        ]
    reasons = []
    if len(tickets) > 1:
        reasons.append(
            "Several tickets reference this charge. Determine whether they describe one obligation or separate claims."
        )
    if any(t.updated_at > billing_as_of for t in tickets):
        reasons.append(
            "Billing predates a ticket update. Obtain a newer billing snapshot."
        )
    if any(t.promise == "unclear" or t.amount_minor is None for t in tickets):
        reasons.append(
            "The promise or amount is unclear. Check the original conversation."
        )
    if any(t.promise == "customer_receipt" for t in tickets):
        reasons.append(
            "Support promised customer receipt. Provider status alone cannot confirm receipt."
        )
    if not refunds:
        reasons.append(
            "No refund appears in this billing export. Reconcile the original intent before considering another request."
        )
        return reasons
    currencies = {r.currency for r in [*tickets, *refunds]}
    claims = {row.claim_id for row in [*tickets, *refunds]}
    if None in claims or len(claims) != 1:
        reasons.append(
            "The records lack a common claim reference. Verify that the refunds satisfy this particular promise."
        )
    if len(currencies) > 1:
        reasons.append(
            "Currencies disagree. Verify the charge and currency before comparing amounts."
        )
    states = {r.status for r in refunds}
    if states & {"accepted", "pending"}:
        reasons.append(
            "A refund is accepted or pending. Check its terminal provider disposition before closing the case."
        )
    if states & {"failed", "canceled"}:
        reasons.append(
            "A refund failed or was canceled. Verify whether a subsequent refund replaced it."
        )
    if (
        len(currencies) == 1
        and len(tickets) == 1
        and tickets[0].amount_minor is not None
    ):
        settled = sum(r.amount_minor for r in refunds if r.status == "succeeded")
        amount = tickets[0].amount_minor
        if settled > amount:
            reasons.append(
                "Successful refunds exceed the promise. Investigate a duplicate or an additional obligation."
            )
        if settled < amount:
            reasons.append(
                "Successful refunds do not yet cover the promised amount. Verify the outstanding obligation."
            )
    if not reasons and tickets[0].status == "open":
        reasons.append(
            "Billing matches the promise, but support is still open. Check whether the customer needs a response."
        )
    return reasons


def reconcile(data: ShadowInput):
    groups = defaultdict(lambda: ([], []))
    for ticket in data.tickets.records:
        groups[
            ticket.merchant_id,
            ticket.charge_id or "",
            "" if ticket.charge_id else ticket.ticket_id,
        ][0].append(ticket)
    for refund in data.billing.records:
        groups[refund.merchant_id, refund.charge_id, ""][1].append(refund)
    claim_cases = defaultdict(set)
    for (merchant, charge, ticket_id), (tickets, refunds) in groups.items():
        for row in [*tickets, *refunds]:
            if row.claim_id:
                claim_cases[merchant, row.claim_id].add(("charge", charge) if charge else ("ticket", ticket_id))
    overlaps = {
        key: ", ".join(f"{kind} {identifier}" for kind, identifier in sorted(refs)[:4])
        for key, refs in claim_cases.items() if len(refs) > 1
    }
    cases = []
    for (merchant, charge, _), (tickets, refunds) in sorted(groups.items()):
        reasons = reasons_for(tickets, refunds, data.billing.exported_at)
        for claim in sorted({row.claim_id for row in [*tickets, *refunds] if row.claim_id}):
            if (merchant, claim) in overlaps:
                reasons.append(f"Claim {claim} appears across cases ({overlaps[merchant, claim]}). Check for duplicate fulfillment.")
        cases.append(
            dict(
                merchant_id=merchant,
                charge_id=charge or None,
                disposition="review" if reasons else "matched",
                reasons=reasons,
                tickets=sorted(tickets, key=lambda t: t.ticket_id),
                refunds=sorted(refunds, key=lambda r: r.refund_id),
            )
        )
    return {
        "tickets_source": data.tickets.source,
        "billing_source": data.billing.source,
        "tickets_as_of": data.tickets.exported_at,
        "billing_as_of": data.billing.exported_at,
        "review_count": sum(c["disposition"] == "review" for c in cases),
        "cases": cases,
    }
