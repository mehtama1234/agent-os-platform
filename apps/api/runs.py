import asyncio
import hashlib
import time

from packages.core import AgentRun
from packages.core.schemas import ProxyCall, Skill, StreamEvent
from packages.plane1_execution.prompt_compiler import PromptCompiler
from packages.plane1_execution.skill_registry import discover, invoke_skill
from packages.plane1_execution.tool_dispatch import simulate_refund
from packages.plane2_verification.tito_store import append_turn
from packages.products.base import ROOT
from packages.products.registry import PRODUCTS
from .proxy import execute_preview, policy_for


def emit(doc, kind, **payload):
    event = StreamEvent(
        run_id=doc["run"]["run_id"],
        event_id=str(len(doc["events"]) + 1),
        type=kind,
        payload=payload,
    )
    doc["events"].append(event.model_dump(mode="json"))


def finish(doc):
    adapter, cage = PRODUCTS[doc["run"]["product"]]
    doc["run"]["status"] = "verifying"
    run = AgentRun.model_validate(doc["run"])
    report = cage.verify(run, doc["artifacts"])
    proof = adapter.build_proof_bundle(run, report).model_dump(exclude_none=True)
    emit(doc, "verifier_completed", verified=proof["verified"])
    doc["proof"] = proof
    doc["run"]["status"] = (
        ("blocked_by_monitor" if doc["artifacts"].get("blocked") else "succeeded")
        if report.verified
        else "failed"
    )
    doc["cap_hash"] = None
    emit(doc, "proof_bundle_ready", proof=proof, status=doc["run"]["status"])


async def advance(doc, policy, persist):
    run = doc["run"]
    product = run["product"]
    adapter, _ = PRODUCTS[product]
    action = adapter.build_action_space(run)[0]
    run["status"] = "running"
    if not any(e["type"] == "plan_proposed" for e in doc["events"]):
        emit(doc, "plan_proposed", action=action.model_dump(), scope=doc["answers"])
    await persist()
    req = doc["request"]
    if "skill_snapshot" in doc:
        catalog = {slug: Skill.model_validate(data) for slug, data in doc["skill_snapshot"].items()}
    else:
        # Older pending runs predate tenant releases and used the shipped skill.
        catalog = discover(ROOT / "skills")
    skills = [catalog[slug] for slug in req["skill_slugs"]]
    compiler = PromptCompiler(
        "Use only the approved fixture action and immutable checks.",
        req["pinned_rules"],
        skills,
    )
    scope = "\n".join(doc["answers"].values())
    task_spec = req["task"] + ("\nConfirmed scope:\n" + scope if scope else "")
    history = [invoke_skill(catalog, skill.slug) for skill in skills]
    prompt = compiler.compile(task_spec, history)
    if not doc["turns"]:
        turn = await policy.sample(prompt, action.name, tenant_id=run["tenant_id"])
        record = append_turn(doc["turns"], turn)
        run["compaction_count"] = compiler.compaction_count
        if compiler.compaction_count:
            emit(
                doc,
                "compaction_triggered",
                pinned_rules_sha256=run["pinned_rules_sha256"],
            )
        emit(
            doc,
            "turn_completed",
            action=action.description,
            turn=record,
            tokens=len(turn.prompt_token_ids),
            prefix_reuse_ratio=compiler.prefix_reuse_ratio,
            skills=req["skill_slugs"],
            skill_revisions=doc.get("skill_revisions", {}),
            cost_usd=0 if run["model_id"] == "mock-policy-v1" else None,
        )
        await persist()
    fx = adapter.fixture()
    artifacts = doc["artifacts"] = adapter.prepare(fx)
    if product == "vaultops":
        proxy = policy_for(product)
        env = proxy.build_sandbox_env(run["run_id"])
        doc["cap_hash"] = hashlib.sha256(env["RUN_TOKEN"].encode()).hexdigest()
        doc["cap_expires"] = time.time() + 300
        artifacts["sandbox_keys"] = sorted(env)
        decision = execute_preview(
            doc, env["RUN_TOKEN"], ProxyCall(run_id=run["run_id"], **artifacts["call"])
        )
        artifacts["initial_verdict"] = decision["verdict"]
        if decision["verdict"] != "allow" or artifacts["monitor"] != "allow":
            run["status"] = "awaiting_approval"
            emit(
                doc,
                "approval_required",
                turn_id="refund-1",
                call=artifacts["call"],
                reason=decision["reason"],
                monitor=artifacts["monitor"],
                before_cents=0,
                proposed_cents=artifacts["call"]["params"]["amount_cents"],
                cap_cents=fx["policy"]["deterministic_caps"]["max_amount_cents"],
            )
            return
    await asyncio.to_thread(finish, doc)


def approve(doc, body):
    if doc["run"]["status"] != "awaiting_approval" or body.turn_id != "refund-1":
        raise ValueError("No matching approval is pending")
    artifacts = doc["artifacts"]
    if body.decision.startswith("block"):
        artifacts["blocked"] = True
        if body.decision == "block_and_create_rule":
            doc["draft_rule"] = {
                "connector": "stripe",
                "action": "refund.create",
                "note": body.note,
                "status": "draft",
            }
    else:
        call = artifacts["call"].copy()
        if body.decision == "edit_and_approve":
            call["params"] = body.edited_args or {}
        if call["params"].get("charge_id") != artifacts["call"]["params"]["charge_id"]:
            raise ValueError("Approval is bound to the previewed charge")
        decision = policy_for("vaultops").evaluate_call(doc["run"]["run_id"], **call)
        if decision["verdict"] != "allow":
            raise ValueError(decision["reason"])
        simulate_refund(artifacts["ledger"], body.turn_id, call["params"])
    artifacts["review"] = body.model_dump()
    finish(doc)
