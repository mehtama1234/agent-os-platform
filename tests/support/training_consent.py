"""Synthetic training authorization for legacy integration fixtures."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4


def install_synthetic_training_grants(client):
    """Grant only exact run digests used by fixture-driven RL job requests."""
    original_post = client.post
    original_get = client.get

    def post(path, *args, **kwargs):
        body = kwargs.get("json")
        if path == "/v1/rl/jobs" and isinstance(body, dict):
            tenant_id = body.get("tenant_id")
            headers = kwargs.get("headers")
            ledger = client.app.state.purpose_consents
            for run_id in body.get("source_run_ids", []):
                response = original_get(f"/v1/runs/{run_id}", headers=headers)
                if not response.is_success:
                    continue
                source_sha256 = response.json().get("training_source_sha256")
                if not source_sha256 or ledger.active_grant(
                    tenant_id, "training", run_id, source_sha256
                ):
                    continue
                ledger.create(
                    tenant_id,
                    "synthetic-test-fixture",
                    {
                        "grant_id": uuid4().hex,
                        "purpose": "training",
                        "source_ref": run_id,
                        "source_sha256": source_sha256,
                        "agreement_ref": "synthetic-test-fixture",
                        "expires_at": datetime.now(timezone.utc) + timedelta(days=1),
                    },
                )
        return original_post(path, *args, **kwargs)

    client.post = post
