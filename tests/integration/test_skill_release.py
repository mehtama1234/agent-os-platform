import asyncio
import json

import pytest
from fastapi.testclient import TestClient

from apps.api.main import create_app
from packages.core.database import Journal
from packages.core.policy import MockPolicy
from packages.plane1_execution.skill_registry import discover, skill_markdown
from packages.plane3_flywheel.skill_release import Holdout, release
from packages.products.base import ROOT


def holdout():
    return Holdout(
        tenant_id="alpha",
        families=["execution_failure", "wrong_data"],
        terminal_family="execution_failure",
        cases=[
            dict(task="The check did not execute.", expected=["execution_failure"]),
            dict(task="The check used a different input.", expected=["wrong_data"]),
            dict(task="The check ran with the requested input.", expected=[]),
        ],
    )


class ReviewPolicy(MockPolicy):
    """A controlled sampler with an observable response to the revised instructions."""

    async def complete(self, messages, *, tenant_id, offline_reply):
        assert tenant_id == "alpha"
        if offline_reply != "[]":
            assert "different input" not in json.dumps(messages)
            reply = "Compare the input and inspect execution status."
        else:
            task = messages[1]["content"]
            assert task in {row.task for row in holdout().cases}
            reply = []
            if "inspect execution status" in messages[-1]["content"]:
                if "did not execute" in task:
                    reply.append("execution_failure")
                if "different input" in task:
                    reply.append("wrong_data")
            reply = json.dumps(reply)
        return await super().complete(
            messages, tenant_id=tenant_id, offline_reply=reply
        )


def test_tenant_skill_publication_pins_pending_and_future_runs(tmp_path):
    url = "sqlite+aiosqlite:///" + (tmp_path / "catalog.sqlite").as_posix()
    app = create_app(url, {"alpha": "one", "beta": "two"})
    body = dict(
        tenant_id="alpha",
        product="citedesk",
        task="Review the evidence",
        skill_slugs=["scoped-review"],
    )
    with TestClient(app, headers={"Authorization": "Bearer one"}) as api:

        def metadata(headers=None):
            return api.get("/v1/session", headers=headers).json()["skills"][0]

        def trace(run):
            path = "/v1/runs/" + run.json()["run_id"]
            assert api.post(
                path + "/clarify", json={"answers": {"scope": "Verify"}}
            ).is_success
            events = [
                json.loads(line[6:])
                for line in api.get(path + "/stream").text.splitlines()
                if line.startswith("data: ")
            ]
            return next(e["payload"] for e in events if e["type"] == "turn_completed")

        original = metadata()
        old = api.post("/v1/runs", json=body)

        async def publish():
            journal = Journal(url)
            try:
                policy = ReviewPolicy()
                args = (journal, "alpha", "scoped-review", holdout(), policy)
                receipt = await release(*args, instruction="Clarify evidence checks.")
                assert receipt == await release(
                    *args, instruction="Clarify evidence checks."
                )
                with pytest.raises(ValueError, match="already used"):
                    await release(*args, instruction="Try another change.")
                overlap = holdout()
                overlap.cases[-1].task += " Independent example."
                with pytest.raises(ValueError, match="already appeared"):
                    await release(
                        journal,
                        "alpha",
                        "scoped-review",
                        overlap,
                        policy,
                        instruction="Try again.",
                    )
                evidence = (await journal.load("alpha", receipt["proof_id"]))[1]
                assert evidence["status"] == "published"
                assert evidence["receipt"]["report"]["delta_mcc"] == 1
                assert len(evidence["samples"]) == 7
                for captured in evidence["samples"].values():
                    assert (
                        bytes(captured["turn"]["output_token_ids"]).decode()
                        == captured["response"]
                    )
                return receipt
            finally:
                await journal.engine.dispose()

        receipt = asyncio.run(publish())
        current = metadata()
        assert api.get("/v1/runs/" + receipt["proof_id"]).status_code == 404
        assert current["sha256"] == receipt["selected_sha256"] != original["sha256"]
        assert metadata({"Authorization": "Bearer two"}) == original
        assert "body_markdown" not in current
        assert (
            api.post(
                "/v1/runs",
                json={
                    **body,
                    "expected_skill_revisions": {"scoped-review": original["sha256"]},
                },
            ).status_code
            == 409
        )
        earlier = trace(old)
        later = trace(
            api.post(
                "/v1/runs",
                json={
                    **body,
                    "expected_skill_revisions": {"scoped-review": current["sha256"]},
                },
            )
        )
        assert earlier["skill_revisions"]["scoped-review"] == {
            "sha256": original["sha256"],
            "proof_id": None,
        }
        assert later["skill_revisions"]["scoped-review"] == {
            "sha256": current["sha256"],
            "proof_id": receipt["proof_id"],
        }
        for payload, revised in ((earlier, False), (later, True)):
            prompt = json.loads(bytes(payload["turn"]["prompt_token_ids"]))
            assert "inspect execution status" not in prompt[0]["content"]
            assert ("inspect execution status" in prompt[-1]["content"]) is revised


def test_interrupted_evaluation_resumes_and_rubber_stamp_is_rejected(tmp_path):
    async def run():
        journal = Journal(
            "sqlite+aiosqlite:///" + (tmp_path / "resume.sqlite").as_posix()
        )
        await journal.open()
        skill = discover(ROOT / "skills")["scoped-review"]
        policy = MockPolicy()
        attempts = []
        original = policy.complete

        async def unreliable(messages, **kwargs):
            attempts.append(messages[1]["content"])
            if len(attempts) == 2:
                raise ConnectionError("sampler offline")
            return await original(messages, **kwargs)

        policy.complete = unreliable
        candidate = skill_markdown(
            skill.model_copy(update={"body_markdown": "Check the input."})
        )
        args = (journal, "alpha", skill.slug, holdout(), policy)
        try:
            with pytest.raises(ConnectionError):
                await release(*args, candidate=candidate)
            report = await release(*args, candidate=candidate)
            assert not report["promoted"]
            assert report["report"]["candidate"]["macro_mcc"] == 0
            assert attempts.count(holdout().cases[0].task) == 2
            assert len(attempts) == 7
            with pytest.raises(ValueError, match="tenant-owned"):
                await release(
                    journal, "beta", skill.slug, holdout(), policy, candidate=candidate
                )
        finally:
            await journal.engine.dispose()

    asyncio.run(run())
