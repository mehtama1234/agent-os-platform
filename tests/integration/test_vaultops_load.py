import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fastapi.testclient import TestClient

from apps.api.main import create_app


SAMPLES = Path(__file__).resolve().parents[2] / "apps/web/public/shadow"


def sample(name, tenant):
    value = json.loads((SAMPLES / f"{name}.json").read_bytes())
    value["tenant_id"] = tenant
    return value


def test_concurrent_read_only_reconciliation_stays_tenant_scoped(tmp_path):
    app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / "load.db").as_posix(),
        {"alpha": "alpha-key", "beta": "beta-key"},
    )

    def request(client, tenant):
        payload = {
            "tickets": sample("tickets", tenant),
            "billing": sample("billing", tenant),
        }
        response = client.post(
            "/v1/vaultops/shadow/reconcile",
            json=payload,
            headers={"Authorization": "Bearer " + tenant + "-key"},
        )
        return response.status_code, response.json()["review_count"]

    jobs = ["alpha", "beta"] * 8
    with TestClient(app) as client:
        with ThreadPoolExecutor(max_workers=8) as pool:
            outcomes = list(pool.map(lambda tenant: request(client, tenant), jobs))

    assert outcomes == [(200, 3)] * 16
