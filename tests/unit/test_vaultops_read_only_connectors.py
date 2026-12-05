import asyncio
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

from packages.products.vaultops.read_only_connectors import (
    ConnectorError,
    StripeReadOnlyConnector,
    ZendeskFieldMap,
    ZendeskReadOnlyConnector,
    export_shadow_input,
    opaque_id,
)
from packages.products.vaultops.shadow import Billing, Refund, ShadowInput, Ticket, Tickets
from scripts.connect_vaultops_sources import (
    _bundle_digest,
    _connector_provenance,
    _write_private_bundle,
    verify_connected_bundle,
)
from scripts.import_vaultops_exports import import_manifest
from packages.products.vaultops import read_only_connectors


KEY = b"k" * 32
TENANT = "tenant-a"
MERCHANT_KEY = "partner-merchant-internal-id"
BASE_TIME = datetime.now(timezone.utc).replace(microsecond=0)


def test_read_only_connectors_create_one_minimized_cross_provider_snapshot():
    call_log = []
    charge = "ch_partner-private-1288"
    claim = "claim_partner-private-29"

    async def zendesk_handler(request):
        call_log.append(("zendesk", request.method, request.url.host))
        assert request.method == "GET"
        assert request.headers["authorization"].startswith("Basic ")
        if request.url.params.get("start_time"):
            return httpx.Response(200, json={
                "tickets": [{
                    "id": 741,
                    "status": "solved",
                    "updated_at": (BASE_TIME - timedelta(minutes=2)).isoformat(),
                    "subject": "Private customer email private@example.test",
                    "description": "Bank details and unrelated sensitive narrative",
                    "custom_fields": [
                        {"id": 11, "value": charge},
                        {"id": 12, "value": claim},
                        {"id": 13, "value": "refund"},
                        {"id": 14, "value": 2500},
                        {"id": 15, "value": "USD"},
                    ],
                }],
                "after_url": "https://acme.zendesk.com/api/v2/incremental/tickets/cursor.json?cursor=second",
                "end_of_stream": False,
            })
        assert request.url.params["cursor"] == "second"
        return httpx.Response(200, json={"tickets": [], "end_of_stream": True})

    async def stripe_handler(request):
        call_log.append(("stripe", request.method, request.url.host))
        assert request.method == "GET"
        assert request.headers["authorization"] == "Bearer rk_test_read_only"
        assert request.url.path == "/v1/refunds"
        assert request.url.params["created[gte]"]
        assert request.url.params["created[lte]"]
        if request.url.params.get("starting_after"):
            return httpx.Response(200, json={"data": [], "has_more": False})
        return httpx.Response(200, json={
            "data": [{
                "id": "re_partner-private-991",
                "charge": charge,
                "status": "succeeded",
                "amount": 2500,
                "currency": "usd",
                "created": int((BASE_TIME - timedelta(minutes=1)).timestamp()),
                "metadata": {"claim_id": claim},
            }],
            "has_more": True,
        })

    zendesk = ZendeskReadOnlyConnector(
        subdomain="acme",
        email="read-only@example.test",
        api_token="synthetic-zendesk-token",
        tenant_id=TENANT,
        merchant_key=MERCHANT_KEY,
        identifier_key=KEY,
        fields=ZendeskFieldMap(
            charge_id=11, claim_id=12, promise=13, amount_minor=14, currency=15
        ),
        transport=httpx.MockTransport(zendesk_handler),
    )
    stripe = StripeReadOnlyConnector(
        restricted_key="rk_test_read_only",
        tenant_id=TENANT,
        merchant_key=MERCHANT_KEY,
        identifier_key=KEY,
        claim_metadata_key="claim_id",
        transport=httpx.MockTransport(stripe_handler),
    )

    snapshot = asyncio.run(export_shadow_input(
        zendesk=zendesk,
        stripe=stripe,
        ticket_start=BASE_TIME - timedelta(days=3),
        refund_start=BASE_TIME - timedelta(days=3),
        refund_end=BASE_TIME,
    ))

    ticket = snapshot.tickets.records[0]
    refund = snapshot.billing.records[0]
    assert ticket.charge_id == refund.charge_id == opaque_id(
        KEY, TENANT, "charge", charge
    )
    assert ticket.charge_id != opaque_id(KEY, "tenant-b", "charge", charge)
    assert ticket.claim_id == refund.claim_id == opaque_id(
        KEY, TENANT, "claim", claim
    )
    assert ticket.merchant_id == zendesk.merchant_alias == stripe.merchant_alias
    assert ticket.status == "closed"
    assert ticket.promise == "refund"
    assert ticket.summary == ""
    assert refund.status == "succeeded"
    serialized = json.dumps(snapshot.model_dump(mode="json"))
    for private in (
        charge,
        claim,
        "private@example.test",
        "Bank details",
        "741",
        "re_partner-private-991",
        MERCHANT_KEY,
    ):
        assert private not in serialized
    assert {item[1] for item in call_log} == {"GET"}
    assert len(call_log) == 4


def test_zendesk_cursor_cannot_send_credentials_to_another_origin():
    requests = []

    async def handler(request):
        requests.append(request.url.host)
        return httpx.Response(200, json={
            "tickets": [],
            "after_url": "https://attacker.example/api/v2/incremental/tickets/cursor.json?cursor=steal",
            "end_of_stream": False,
        })

    connector = ZendeskReadOnlyConnector(
        subdomain="acme",
        email="reader@example.test",
        api_token="must-not-leak",
        tenant_id=TENANT,
        merchant_key=MERCHANT_KEY,
        identifier_key=KEY,
        fields=ZendeskFieldMap(charge_id=1, claim_id=None, promise=2, amount_minor=None, currency=None),
        transport=httpx.MockTransport(handler),
    )
    with pytest.raises(ConnectorError, match="pagination changed endpoint"):
        asyncio.run(connector.export_tickets(start_time=BASE_TIME - timedelta(days=2)))
    assert requests == ["acme.zendesk.com"]


def test_stripe_connector_requires_a_restricted_key_and_same_tenant_hmac_key():
    with pytest.raises(ConnectorError, match="restricted API key"):
        StripeReadOnlyConnector(
            restricted_key="sk_live_unrestricted",
            tenant_id=TENANT,
            merchant_key=MERCHANT_KEY,
            identifier_key=KEY,
        )

    zendesk = ZendeskReadOnlyConnector(
        subdomain="acme",
        email="reader@example.test",
        api_token="synthetic-token",
        tenant_id=TENANT,
        merchant_key=MERCHANT_KEY,
        identifier_key=KEY,
        fields=ZendeskFieldMap(charge_id=1, claim_id=None, promise=2, amount_minor=None, currency=None),
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json={"tickets": [], "end_of_stream": True})),
    )
    stripe = StripeReadOnlyConnector(
        restricted_key="rk_live_read_only",
        tenant_id=TENANT,
        merchant_key=MERCHANT_KEY,
        identifier_key=b"x" * 32,
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json={"data": [], "has_more": False})),
    )
    with pytest.raises(ConnectorError, match="scope does not match"):
        asyncio.run(export_shadow_input(
            zendesk=zendesk,
            stripe=stripe,
            ticket_start=BASE_TIME - timedelta(days=3),
            refund_start=BASE_TIME - timedelta(days=3),
            refund_end=BASE_TIME,
        ))


def test_provider_errors_are_redacted_and_response_size_is_bounded(monkeypatch):
    async def oversized(request):
        return httpx.Response(200, content=b"x" * 8)

    async def provider_error(request):
        return httpx.Response(500, text="private ticket body must not escape")

    monkeypatch.setattr(read_only_connectors, "MAX_RESPONSE_BYTES", 4)

    async def check():
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(oversized)
        ) as client:
            with pytest.raises(ConnectorError, match="size limit"):
                await read_only_connectors._get_json(client, "https://api.stripe.com/test")
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(provider_error)
        ) as client:
            with pytest.raises(ConnectorError, match="request failed") as error:
                await read_only_connectors._get_json(client, "https://api.stripe.com/test")
            assert "private ticket body" not in str(error.value)

    asyncio.run(check())


def test_connected_import_bundle_is_private_exclusive_and_outside_repository(tmp_path):
    output = tmp_path / "connected-bundle.json"
    _write_private_bundle(output, {"snapshot": {"synthetic": True}})
    assert output.stat().st_mode & 0o777 == 0o600
    assert json.loads(output.read_text())["format"] == "vaultops-connected-source-bundle/v1"
    with pytest.raises(FileExistsError):
        _write_private_bundle(output, {"snapshot": {"synthetic": True}})

    repo_output = Path(__file__).resolve().parents[2] / "should-never-create-customer-data-here.json"
    with pytest.raises(ConnectorError, match="outside the repository"):
        _write_private_bundle(repo_output, {"snapshot": {"synthetic": True}})


def test_connector_provenance_binds_windows_mapping_and_completion_without_secrets():
    tickets = SimpleNamespace(
        tenant_id=TENANT,
        source="zendesk-cursor:merchant_opaque:123",
        exported_at=BASE_TIME,
        records=[object(), object()],
    )
    billing = SimpleNamespace(
        tenant_id=TENANT,
        source="stripe-refunds:merchant_opaque:123:456",
        exported_at=BASE_TIME,
        records=[object()],
    )
    snapshot = SimpleNamespace(tickets=tickets, billing=billing)
    args = SimpleNamespace(
        ticket_start=BASE_TIME - timedelta(days=3),
        refund_start=BASE_TIME - timedelta(days=3),
        refund_end=BASE_TIME,
        charge_field_id=11,
        claim_field_id=12,
        promise_field_id=13,
        amount_field_id=14,
        currency_field_id=15,
        default_currency="usd",
        claim_metadata_key="claim_id",
    )
    provenance = _connector_provenance(snapshot, args)
    manifest = {
        "tenant_id": TENANT,
        "snapshot_sha256": "a" * 64,
        "source_exports": [{"kind": "tickets"}, {"kind": "billing"}],
        "connector_provenance": provenance,
    }
    digest = _bundle_digest(manifest, provenance)

    assert [entry["completion"] for entry in provenance["extractions"]] == [
        "end_of_stream",
        "has_more_false",
    ]
    assert [entry["records"] for entry in provenance["extractions"]] == [2, 1]
    assert provenance["extractions"][0]["field_map"]["charge_id"] == 11
    assert "synthetic-zendesk-token" not in json.dumps(provenance)
    assert MERCHANT_KEY not in json.dumps(provenance)
    manifest["connector_provenance"]["extractions"][0]["records"] = 3
    assert _bundle_digest(manifest, provenance) != digest


def test_connected_bundle_verification_binds_snapshot_and_extraction_metadata(tmp_path):
    snapshot = ShadowInput(
        tickets=Tickets(
            tenant_id=TENANT,
            source=f"zendesk-cursor:merchant_opaque:{int((BASE_TIME - timedelta(days=3)).timestamp())}",
            exported_at=BASE_TIME,
            records=[Ticket(
                ticket_id="ticket_opaque",
                merchant_id="merchant_opaque",
                charge_id="charge_opaque",
                updated_at=BASE_TIME - timedelta(minutes=1),
                status="closed",
                promise="refund",
                amount_minor=2500,
                currency="USD",
            )],
        ),
        billing=Billing(
            tenant_id=TENANT,
            source=(
                f"stripe-refunds:merchant_opaque:{int((BASE_TIME - timedelta(days=3)).timestamp())}"
                f":{int(BASE_TIME.timestamp())}"
            ),
            exported_at=BASE_TIME,
            records=[Refund(
                refund_id="refund_opaque",
                merchant_id="merchant_opaque",
                charge_id="charge_opaque",
                updated_at=BASE_TIME - timedelta(minutes=1),
                status="succeeded",
                amount_minor=2500,
                currency="USD",
            )],
        ),
    )
    args = SimpleNamespace(
        ticket_start=BASE_TIME - timedelta(days=3),
        refund_start=BASE_TIME - timedelta(days=3),
        refund_end=BASE_TIME,
        charge_field_id=11,
        claim_field_id=None,
        promise_field_id=13,
        amount_field_id=14,
        currency_field_id=15,
        default_currency="USD",
        claim_metadata_key=None,
    )
    payload = snapshot.model_dump(mode="json")
    manifest = import_manifest(payload)
    provenance = _connector_provenance(snapshot, args)
    manifest["connector_provenance"] = provenance
    manifest["bundle_sha256"] = _bundle_digest(manifest, provenance)
    bundle = {
        "format": "vaultops-connected-source-bundle/v1",
        "snapshot": payload,
        "manifest": manifest,
    }

    report = verify_connected_bundle(bundle)
    assert report["valid"] is True
    assert report["ticket_count"] == report["refund_count"] == 1
    assert report["snapshot_sha256"] == manifest["snapshot_sha256"]

    bundle_path = tmp_path / "connected-source-bundle.json"
    _write_private_bundle(bundle_path, bundle)
    cli = subprocess.run(
        [sys.executable, "-m", "scripts.verify_vaultops_source_bundle", str(bundle_path)],
        check=True,
        capture_output=True,
        text=True,
    )
    cli_report = json.loads(cli.stdout)
    assert cli_report["bundle_sha256"] == report["bundle_sha256"]
    assert "ticket_opaque" not in cli.stdout
    assert TENANT not in cli.stdout

    bundle["snapshot"]["tickets"]["records"][0]["promise"] = "unclear"
    with pytest.raises(ConnectorError, match="integrity validation"):
        verify_connected_bundle(bundle)
