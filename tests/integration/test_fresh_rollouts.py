import asyncio
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
from threading import Event

import jsonschema
import pytest
import yaml
from fastapi.testclient import TestClient

from apps.api.main import create_app
from packages.core.schemas import TITOTurn
from packages.plane3_flywheel.async_grpo_trainer import (
    AsyncGRPOTrainer,
    Group,
    OfflineLearner,
)
from packages.plane3_flywheel.sequence_stitcher import stitch_trajectory
from tests.support.training_consent import install_synthetic_training_grants


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_POLICY", "mock")
    monkeypatch.setenv("AGENT_TRAINER", "offline")
    monkeypatch.setenv("AGENT_SANDBOX", "fixture")
    app = create_app(
        "sqlite+aiosqlite:///" + (tmp_path / "rollouts.db").as_posix(),
        {"a": "one", "b": "two"},
    )
    with TestClient(app, headers={"Authorization": "Bearer one"}) as client:
        install_synthetic_training_grants(client)
        yield client


def launch(api, product):
    run = api.post(
        "/v1/runs",
        json=dict(
            tenant_id="a",
            task="Check the supplied evidence",
            product=product,
            pinned_rules=["Use the disposable fixture only."],
        ),
    ).json()
    path = "/v1/runs/" + run["run_id"]
    assert api.post(
        path + "/clarify", json={"answers": {"scope": "Only this fixture"}}
    ).is_success
    if product == "vaultops":
        assert api.post(
            path + "/approve", json={"turn_id": "refund-1", "decision": "block"}
        ).is_success
    assert api.get(path).json()["proof"]["verified"]
    return run["run_id"]


def request(sources):
    return dict(
        tenant_id="a",
        base_model="mock-policy-v1",
        algorithm="async_grpo",
        source_run_ids=sources,
        group_size_g=64,
        fresh_rollouts=dict(request_id="1" * 32, groups=8),
    )


def test_samples_native_policy_and_reconstructs_optimizer_updates(api):
    sources = [
        launch(api, product)
        for product in ("forgeproof", "vaultops", "citedesk", "scottystudio")
    ]
    body = request(sources)
    result = api.post("/v1/rl/jobs", json=body)
    assert result.status_code == 201, result.text
    job = result.json()
    assert job["status"] == "completed" and job["checkpoint_version"] >= 2
    assert len(job["rollouts"]) == 8
    assert {t["source_run_id"] for t in job["rollouts"]} == set(sources)
    assert {t["policy_version"] for t in job["rollouts"]} > {0}
    assert any(t["consumed_at_version"] > t["policy_version"] for t in job["rollouts"])

    async def reproduce():
        learner = OfflineLearner()
        trainer = AsyncGRPOTrainer(
            learner, base_checkpoint=learner.reference_baseline_id
        )
        by_version = {0: None}
        for trace in sorted(
            job["rollouts"], key=lambda item: item["consumption_order"]
        ):
            sampled = trace["policy_version"]
            assert (
                trace["lineage"]["behavior_checkpoint"] == trainer.checkpoints[sampled]
            )
            scores = learner.scorer(
                learner.initial_logits if not sampled else by_version[sampled]["logits"]
            )
            assert (
                "Use the disposable fixture only."
                in bytes(trace["prompt_token_ids"]).decode()
            )
            assert sorted(x["verified"] for x in trace["choices"].values()) == [
                False,
                True,
            ]
            episodes, rewards = [], []
            for sample in trace["samples"]:
                assert sample["sampling_logprobs"] == pytest.approx(
                    await scores(sample["output_token_ids"])
                )
                choice = sample["choice"]
                assert sample["reward"] == bool(
                    choice and trace["choices"][choice]["verified"]
                )
                turn = TITOTurn.model_validate(
                    {
                        **sample,
                        "lineage": trace["lineage"],
                        "policy_version": sampled,
                        "prompt_token_ids": trace["prompt_token_ids"],
                    }
                )
                episodes.append(stitch_trajectory([turn]))
                rewards.append(sample["reward"])
            assert (
                len(episodes) == 64 and trace["consumed_at_version"] == trainer.version
            )
            group = Group(
                sampled, episodes, rewards, trace["lineage"]["behavior_checkpoint"]
            )
            ckpt = await trainer.step(first=[group])
            assert group.disposition == trace["disposition"]
            if ckpt:
                by_version[trainer.version] = ckpt
        assert job["checkpoint"] == by_version[trainer.version]

    asyncio.run(reproduce())
    assert api.post("/v1/rl/jobs", json=body).json() == job
    changed = deepcopy(body)
    changed["fresh_rollouts"]["seed"] = 2
    assert api.post("/v1/rl/jobs", json=changed).status_code == 409
    assert (
        api.get(
            "/v1/rl/jobs/" + job["job_id"], headers={"Authorization": "Bearer two"}
        ).status_code
        == 404
    )
    spec = yaml.safe_load(
        (
            Path(__file__).resolve().parents[2] / "specs/contracts/openapi.yaml"
        ).read_bytes()
    )
    jsonschema.validate(
        job,
        {
            "$ref": "#/components/schemas/TrainingResult",
            "components": spec["components"],
        },
    )


def test_sampler_failure_preserves_job_without_publishing(api, monkeypatch):
    source = launch(api, "citedesk")

    async def failed(*args):
        raise ConnectionError("Unavailable")

    monkeypatch.setattr(OfflineLearner, "sample_group", failed)
    body = request([source])
    assert (
        api.post("/v1/rl/jobs", json=body | {"algorithm": "sft_masked"}).status_code
        == 422
    )
    job = api.post("/v1/rl/jobs", json=body).json()
    assert job["status"] == "failed" and job["checkpoint"] is None
    assert api.post("/v1/rl/jobs", json=body).json() == job


def test_withdrawal_masks_hosted_checkpoint_in_nested_evaluations(api):
    path = "tinker://tenant/weights"
    source = {"run_id": "withdrawn", "used_for_update": True}
    job = dict(
        status="completed",
        source_manifest=[source],
        checkpoint={"path": path, "checkpoint_id": path},
        holdout={"candidate_checkpoint": path},
        vaultops_evaluation={"candidate_checkpoint": path},
    )
    journal = api.app.state.journal
    api.portal.call(journal.create, "a", "job-derived", job)
    api.portal.call(
        journal.create,
        "a",
        "vaultops-routing-state",
        {
            "revision": 0,
            "stack": [],
            "revoked_checkpoints": [],
            "revoked_sources": ["withdrawn"],
            "history": [],
            "invalidations": [],
            "history_tombstones": [],
        },
    )
    response = api.get("/v1/rl/jobs/derived")
    assert response.is_success and path not in response.text
    receipt = response.json()
    assert receipt["checkpoint"] is None and receipt["availability"] == "revoked"
    assert receipt["holdout"]["candidate_checkpoint"].startswith("sha256:")


def test_interruption_fences_inflight_checkpoint_and_duplicate_requests(
    api, monkeypatch
):
    source = launch(api, "scottystudio")
    body = request([source]) | {"algorithm": "sync_grpo"}
    started, resume = Event(), Event()
    calls = []
    sample = OfflineLearner.sample_group

    async def slow(self, *args):
        calls.append(1)
        started.set()
        assert await asyncio.to_thread(resume.wait, 120)
        return await sample(self, *args)

    monkeypatch.setattr(OfflineLearner, "sample_group", slow)
    path = "/v1/rl/jobs/" + body["fresh_rollouts"]["request_id"]
    with ThreadPoolExecutor(max_workers=1) as pool:
        running = pool.submit(api.post, "/v1/rl/jobs", json=body)
        try:
            assert started.wait(120)
            assert api.post("/v1/rl/jobs", json=body).json()["status"] == "sampling"
            assert (
                api.post(
                    path + "/interrupt", headers={"Authorization": "Bearer two"}
                ).status_code
                == 404
            )
            stopped = api.post(path + "/interrupt").json()
            assert stopped["status"] == "interrupted"
        finally:
            resume.set()
        assert running.result().json() == stopped
    assert api.get(path).json()["checkpoint"] is None and len(calls) == 1
