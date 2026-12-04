import csv

import pytest

from scripts.import_vaultops_exports import normalize_exports


def _write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def test_normalized_exports_produce_valid_tenant_scoped_shadow_input(tmp_path):
    tickets_path = tmp_path / "tickets.csv"
    billing_path = tmp_path / "refunds.csv"
    _write_csv(
        tickets_path,
        [
            "claim_id", "ticket_id", "merchant_id", "charge_id", "updated_at",
            "status", "promise", "amount_minor", "currency", "summary",
        ],
        [{
            "claim_id": "claim-1", "ticket_id": "ticket-1", "merchant_id": "merchant-1",
            "charge_id": "charge-1", "updated_at": "2026-12-01T10:00:00Z",
            "status": "closed", "promise": "refund", "amount_minor": "1250",
            "currency": "USD", "summary": "Refund promised",
        }],
    )
    _write_csv(
        billing_path,
        [
            "claim_id", "refund_id", "merchant_id", "charge_id", "updated_at",
            "status", "amount_minor", "currency",
        ],
        [{
            "claim_id": "claim-1", "refund_id": "refund-1", "merchant_id": "merchant-1",
            "charge_id": "charge-1", "updated_at": "2026-12-01T10:30:00Z",
            "status": "succeeded", "amount_minor": "1250", "currency": "USD",
        }],
    )

    payload = normalize_exports(
        tickets_path=tickets_path,
        billing_path=billing_path,
        tenant_id="tenant-a",
        tickets_source="zendesk-export",
        tickets_exported_at="2026-12-02T00:00:00Z",
        billing_source="stripe-export",
        billing_exported_at="2026-12-02T00:00:00Z",
    )

    assert payload["tickets"]["tenant_id"] == "tenant-a"
    assert payload["billing"]["tenant_id"] == "tenant-a"
    assert payload["tickets"]["records"][0]["amount_minor"] == 1250
    assert payload["billing"]["records"][0]["amount_minor"] == 1250


def test_invalid_export_errors_do_not_echo_row_contents(tmp_path):
    tickets_path = tmp_path / "tickets.csv"
    billing_path = tmp_path / "refunds.csv"
    _write_csv(
        tickets_path,
        ["claim_id", "ticket_id", "merchant_id", "charge_id", "updated_at", "status", "promise", "amount_minor", "currency", "summary"],
        [{
            "claim_id": "claim-private-123", "ticket_id": "ticket-1", "merchant_id": "merchant-1",
            "charge_id": "charge-1", "updated_at": "not-a-date", "status": "closed",
            "promise": "refund", "amount_minor": "1250", "currency": "USD",
            "summary": "raw customer detail should never appear in parser errors",
        }],
    )
    _write_csv(
        billing_path,
        ["claim_id", "refund_id", "merchant_id", "charge_id", "updated_at", "status", "amount_minor", "currency"],
        [],
    )

    with pytest.raises(ValueError, match="snapshot contract") as error:
        normalize_exports(
            tickets_path=tickets_path,
            billing_path=billing_path,
            tenant_id="tenant-a",
            tickets_source="support-export",
            tickets_exported_at="2026-12-02T00:00:00Z",
            billing_source="billing-export",
            billing_exported_at="2026-12-02T00:00:00Z",
        )
    assert "claim-private-123" not in str(error.value)
    assert "raw customer detail" not in str(error.value)
