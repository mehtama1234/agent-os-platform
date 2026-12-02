import json
import math
import re
from pathlib import Path

import jsonschema
import pytest
import yaml
from fastapi.testclient import TestClient

from apps.api.main import create_app
from packages.plane1_execution.security_proxy import SecurityProxy
from packages.plane1_execution.tool_dispatch import digest

ROOT = Path(__file__).resolve().parents[2]
ALPHA = {"Authorization": "Bearer alpha-key"}
BETA = {"Authorization": "Bearer beta-key"}


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_POLICY", "mock")
    monkeypatch.setenv("AGENT_SANDBOX", "fixture")
    monkeypatch.setenv("AGENT_TRAINER", "offline")
    app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / "test.sqlite3").as_posix(),
        {"alpha": "alpha-key", "beta": "beta-key"},
    )
    with TestClient(app) as client:
        client.headers.update(ALPHA)
        yield client


def launch(api, product):
    r = api.post(
        "/v1/runs",
        json=dict(
            tenant_id="alpha",
            product=product,
            task="Test the fixture",
            clarify_first=True,
        ),
    )
    assert r.status_code == 201, r.text
    return "/v1/runs/" + r.json()["run_id"]


def test_training_holdout_uses_frozen_verified_actions(api, monkeypatch):
    paths = []
    for product in ("citedesk", "scottystudio", "citedesk"):
        path = launch(api, product)
        assert api.post(
            path + "/clarify", json={"answers": {"scope": "fixture"}}
        ).is_success
        paths.append(path)
    training, heldout, sibling = [p.rsplit("/", 1)[1] for p in paths]
    body = dict(
        tenant_id="alpha",
        base_model="mock-policy-v1",
        algorithm="sft_masked",
        source_run_ids=[training],
        holdout_run_ids=[heldout, heldout],
    )
    for overlap in (training, sibling):
        assert (
            api.post(
                "/v1/rl/jobs", json=body | {"holdout_run_ids": [overlap]}
            ).status_code
            == 422
        )
    foreign = body | {"tenant_id": "beta", "source_run_ids": []}
    assert api.post("/v1/rl/jobs", headers=BETA, json=foreign).status_code == 404
    pending = api.post("/v1/rl/jobs", json=body | {"algorithm": "sync_grpo"}).json()
    assert pending["holdout"]["status"] == "awaiting_checkpoint"
    result = api.post("/v1/rl/jobs", json=body)
    assert result.status_code == 201, result.text
    job = result.json()
    report = job["holdout"]
    contract = yaml.safe_load((ROOT / "specs/contracts/openapi.yaml").read_bytes())
    jsonschema.validate(
        job,
        {
            "$ref": "#/components/schemas/TrainingResult",
            "components": contract["components"],
        },
    )
    assert api.get("/v1/rl/jobs/" + job["job_id"]).json() == job
    assert report["status"] == "scored"
    assert [item["run_id"] for item in job["source_manifest"]] == [training]
    assert (
        report["suite_sha256"]
        == digest(report["manifest"])
        == pending["holdout"]["suite_sha256"]
    )
    (entry,) = report["manifest"]
    assert entry["run_id"] == heldout
    assert entry["proof_sha256"] == digest(api.get(paths[1]).json()["proof"])
    events = [
        json.loads(line[6:])
        for line in api.get(paths[1] + "/stream").text.splitlines()
        if line.startswith("data: ")
    ]
    turns = [
        event["payload"]["turn"]
        for event in events
        if event["type"] == "turn_completed"
    ]
    assert entry["turns_sha256"] == digest(turns)
    ids = [
        token
        for turn in turns
        for token, mask in zip(
            turn["output_token_ids"], turn["action_loss_mask"], strict=True
        )
        if mask
    ]
    weights = job["checkpoint"]["logits"]
    expected = math.log(sum(math.exp(w) for w in weights)) - sum(
        weights[i] for i in ids
    ) / len(ids)
    assert entry["action_tokens"] == report["action_tokens"] == len(ids)
    assert report["capture_base_checkpoint"] == body["base_model"]
    assert report["baseline_checkpoint"] == digest({"step": 0, "logits": [0.0] * 256})
    assert report["candidate_checkpoint"] == job["checkpoint"]["checkpoint_id"]
    assert report["baseline_nll"] == pytest.approx(math.log(256))
    assert report["candidate_nll"] == pytest.approx(expected)
    assert report["candidate_minus_baseline_nll"] == pytest.approx(
        expected - math.log(256)
    )

    async def unavailable(*args):
        raise TimeoutError("sampler unavailable")

    from packages.plane3_flywheel.async_grpo_trainer import OfflineLearner

    monkeypatch.setattr(OfflineLearner, "reference_scorers", unavailable)
    failure = api.post("/v1/rl/jobs", json=body).json()
    assert failure["checkpoint"] == job["checkpoint"]
    assert failure["holdout"]["status"] == "scoring_failed"
    assert "candidate_nll" not in failure["holdout"]


def test_published_openapi_covers_public_operations(api):
    contract = yaml.safe_load((ROOT / "specs/contracts/openapi.yaml").read_bytes())

    def operations(spec):
        return {
            (re.sub(r"\{[^}]+\}", "{}", path), method)
            for path, methods in spec["paths"].items()
            for method in methods
        }

    assert operations(contract) == operations(api.get("/openapi.json").json())


@pytest.mark.parametrize(
    "product", ["forgeproof", "vaultops", "citedesk", "scottystudio"]
)
def test_verified_fixtures_and_sse_replay(api, product):
    path = launch(api, product)
    answer = dict(answers={"scope": "Use the supplied fixture"})
    assert api.post(path + "/clarify", json=answer).status_code == 200
    if product == "vaultops":
        assert (
            api.post(
                path + "/approve",
                json=dict(turn_id="refund-1", decision="approve_once"),
            ).status_code
            == 409
        )
        block = dict(
            turn_id="refund-1", decision="block_and_create_rule", note="Review refunds"
        )
        for _ in range(2):
            assert api.post(path + "/approve", json=block).status_code == 200
        assert api.get(path).json()["draft_rule"]["status"] == "draft"
    proof = api.get(path).json()["proof"]
    assert proof and proof["verified"]
    schemas = ROOT / "specs" / "contracts"
    jsonschema.validate(
        proof, json.loads((schemas / "proof-bundle.schema.json").read_bytes())
    )
    r = api.get(path + "/stream")
    assert r.headers["content-type"].startswith("text/event-stream")
    events = [
        json.loads(line[6:])
        for line in r.text.splitlines()
        if line.startswith("data: ")
    ]
    for e in events:
        jsonschema.validate(
            e, json.loads((schemas / "sse-events.schema.json").read_bytes())
        )
    assert [e["type"] for e in events][:2] == ["clarification_needed", "plan_proposed"]
    assert events[-1]["payload"]["proof"] == proof
    replay = api.get(path + "/stream", headers={"Last-Event-ID": str(len(events) - 1)})
    assert replay.text.count("data: ") == 1


def test_proxy_scoping_revocation_and_training(api, monkeypatch):
    original = SecurityProxy.build_sandbox_env
    issued = {}

    def capture(self, run_id):
        issued.update(original(self, run_id))
        return issued

    monkeypatch.setattr(SecurityProxy, "build_sandbox_env", capture)
    path = launch(api, "vaultops")
    key = path.rsplit("/", 1)[1]
    assert api.get(path, headers=BETA).status_code == 404
    assert api.get(path + "/stream", headers=BETA).status_code == 404
    assert (
        api.post(path + "/clarify", json={"answers": {"scope": "Dry run"}}).status_code
        == 200
    )
    call = dict(
        run_id=key,
        connector="stripe",
        action="refund.create",
        params={"charge_id": "ch_123", "amount_cents": 500000},
    )
    headers = {"X-Run-Token": issued["RUN_TOKEN"], "X-Tenant-ID": "alpha"}
    assert (
        api.post("/v1/proxy/execute", headers=headers, json=call).json()["verdict"]
        == "pause_approval"
    )
    assert (
        api.post(
            "/v1/proxy/execute", headers=headers | {"X-Run-Token": "invalid"}, json=call
        ).status_code
        == 403
    )
    assert (
        api.post(
            "/v1/proxy/execute", headers=headers, json=call | {"connector": "unknown"}
        ).json()["verdict"]
        == "block"
    )
    approved = {
        "turn_id": "refund-1",
        "decision": "edit_and_approve",
        "edited_args": {"charge_id": "ch_123", "amount_cents": 125},
    }
    for _ in range(2):
        assert api.post(path + "/approve", json=approved).status_code == 200
    assert api.get(path).json()["proof"]["evidence"]["after_cents"] == 125
    assert api.post("/v1/proxy/execute", headers=headers, json=call).status_code == 403
    job = dict(
        tenant_id="alpha",
        base_model="mock-policy-v1",
        algorithm="sft_masked",
        source_run_ids=[key],
    )
    result = api.post("/v1/rl/jobs", json=job)
    assert result.status_code == 201 and result.json()["checkpoint"]["step"] == 1
    manifest = result.json()["source_manifest"]
    assert (
        len(manifest) == 1
        and manifest[0]["run_id"] == key
        and manifest[0]["used_for_update"]
    )
    assert manifest[0]["lineage"]["tokenizer_revision"] == "utf8-bytes-v1"
    events = [
        json.loads(line[6:])
        for line in api.get(path + "/stream").text.splitlines()
        if line.startswith("data: ")
    ]
    turns = [
        event["payload"]["turn"]
        for event in events
        if event["type"] == "turn_completed"
    ]
    assert manifest[0]["turns_sha256"] == digest(turns)
    assert manifest[0]["proof_sha256"] == digest(api.get(path).json()["proof"])
    incomplete = api.post("/v1/rl/jobs", json=job | {"algorithm": "sync_grpo"}).json()
    assert (
        incomplete["status"] == "awaiting_samples" and incomplete["max_staleness"] == 0
    )
    assert not incomplete["source_manifest"][0]["used_for_update"]
    contract = yaml.safe_load((ROOT / "specs/contracts/openapi.yaml").read_bytes())
    job_path = "/v1/rl/jobs/" + result.json()["job_id"]
    recorded = api.get(job_path)
    assert recorded.status_code == 200 and recorded.json() == result.json()
    jsonschema.validate(
        recorded.json(),
        {
            "$ref": "#/components/schemas/TrainingResult",
            "components": contract["components"],
        },
    )
    assert api.get(job_path, headers=BETA).status_code == 404
    assert (
        api.post(
            "/v1/rl/jobs", json=job | {"tenant_id": "beta"}, headers=BETA
        ).status_code
        == 404
    )


@pytest.mark.parametrize(
    "change", ["legacy", "tokenizer_revision", "base_checkpoint", "behavior_checkpoint"]
)
def test_training_rejects_unknown_or_conflicting_lineage(api, monkeypatch, change):
    from packages.core.policy import MockPolicy

    def verified_run():
        path = launch(api, "citedesk")
        answer = api.post(
            path + "/clarify", json={"answers": {"scope": "Use the supplied evidence"}}
        )
        assert answer.status_code == 200 and api.get(path).json()["proof"]["verified"]
        return path.rsplit("/", 1)[1]

    first = verified_run()
    sample = MockPolicy.sample

    async def sample_changed(self, *args, **kwargs):
        turn = await sample(self, *args, **kwargs)
        lineage = (
            None
            if change == "legacy"
            else turn.lineage.model_copy(update={change: "different"})
        )
        return turn.model_copy(update={"lineage": lineage})

    monkeypatch.setattr(MockPolicy, "sample", sample_changed)
    second = verified_run()
    request = dict(
        tenant_id="alpha",
        base_model=MockPolicy.model_id,
        algorithm="sft_masked",
        source_run_ids=[first, second],
    )
    result = api.post("/v1/rl/jobs", json=request)
    assert result.status_code == 422
    assert (
        api.post(
            "/v1/rl/jobs", json=request | {"source_run_ids": [first, first]}
        ).json()["checkpoint"]["step"]
        == 1
    )


def test_concurrent_forgeproof_transactions(api):
    from concurrent.futures import ThreadPoolExecutor

    paths = [launch(api, "forgeproof") for _ in range(2)]

    def verify(path):
        response = api.post(
            path + "/clarify", json={"answers": {"scope": "Keep explicit zero"}}
        )
        assert response.status_code == 200, response.text
        return api.get(path).json()["proof"]

    with ThreadPoolExecutor(max_workers=2) as pool:
        proofs = list(pool.map(verify, paths))
    assert all(p["verified"] for p in proofs)
    assert len({p["run_id"] for p in proofs}) == 2
