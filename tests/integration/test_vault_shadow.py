import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from apps.api.main import create_app
from packages.products.vaultops.shadow import ShadowInput, reconcile

SAMPLES = Path(__file__).resolve().parents[2] / "apps/web/public/shadow"


@pytest.fixture
def batch():
    return {
        key: json.loads((SAMPLES / f"{key}.json").read_bytes())
        for key in ["tickets", "billing"]
    }


def single(batch):
    for export in batch.values():
        export["records"] = [r for r in export["records"] if r["charge_id"] == "ch_403"]
    return batch["tickets"]["records"][0], batch["billing"]["records"][0]


def results(batch):
    return reconcile(ShadowInput.model_validate(batch))


def test_one_claim_cannot_silently_match_twice(batch):
    ticket, refund = single(batch)
    batch["tickets"]["records"].append(ticket | {"ticket_id": "other", "charge_id": "another"})
    batch["billing"]["records"].append(refund | {"refund_id": "other", "charge_id": "another"})
    report = results(batch)
    assert report["review_count"] == 2
    assert all("duplicate fulfillment" in c["reasons"][-1] for c in report["cases"])


@pytest.mark.parametrize(
    ("side", "field", "value", "reason"),
    [
        ("ticket", "charge_id", None, "lacks a charge reference"),
        ("ticket", "status", "open", "support is still open"),
        ("ticket", "promise", "customer_receipt", "cannot confirm receipt"),
        ("ticket", "amount_minor", None, "amount is unclear"),
        ("refund", "claim_id", "other", "common claim reference"),
        ("refund", "status", "pending", "terminal provider disposition"),
        ("refund", "status", "failed", "failed or was canceled"),
        ("refund", "currency", "EUR", "Currencies disagree"),
        ("refund", "amount_minor", 1000, "outstanding obligation"),
        ("refund", "amount_minor", 8000, "exceed the promise"),
    ],
)
def test_uncertain_inputs_require_review(batch, side, field, value, reason):
    ticket, refund = single(batch)
    (ticket if side == "ticket" else refund)[field] = value
    report = results(batch)
    assert report["review_count"] == len(report["cases"])
    assert any(reason in r for c in report["cases"] for r in c["reasons"])


def test_split_refund_freshness_and_merchant_scope(batch):
    ticket, refund = single(batch)
    refund["amount_minor"] = 2000
    batch["billing"]["records"].append(refund | {"refund_id": "second"})
    assert results(batch)["review_count"] == 0
    ticket["updated_at"] = batch["tickets"]["exported_at"] = "2026-12-02T00:00:00Z"
    assert "predates" in results(batch)["cases"][0]["reasons"][0]
    ticket["merchant_id"] = "other"
    report = results(batch)
    assert report["review_count"] == len(report["cases"]) == 2


def test_read_only_authenticated_endpoint(batch, tmp_path, monkeypatch):
    app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / "shadow.db").as_posix(), {"demo": "test"}
    )

    def forbidden(*args, **kwargs):
        pytest.fail("Shadow comparison attempted a journal write")

    monkeypatch.setattr(app.state.journal, "create", forbidden)
    monkeypatch.setattr(app.state.journal, "save", forbidden)
    path = "/v1/vaultops/shadow/reconcile"
    with TestClient(app) as client:
        assert client.post(path, json=batch).status_code == 401
        client.headers["Authorization"] = "Bearer test"
        response = client.post(path, json=batch)
        assert (
            response.status_code == 200
            and response.headers["cache-control"] == "no-store"
        )
        report = response.json()
        assert report["review_count"] == 3 and len(report["cases"]) == 4
        assert len(report["cases"][0]["tickets"]) == 2
        assert report == client.post(path, json=batch).json()
        batch["tickets"]["tenant_id"] = "another"
        assert client.post(path, json=batch).status_code == 403
        batch["tickets"]["tenant_id"] = "demo"
        batch["billing"]["records"] *= 2
        assert client.post(path, json=batch).status_code == 422
