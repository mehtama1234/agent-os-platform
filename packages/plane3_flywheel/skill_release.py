"""Operator-side skill proposal, paired held-out evaluation and tenant publication."""

import argparse
import asyncio
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import insert, update
from sqlalchemy.exc import IntegrityError

from packages.core.database import Conflict, Journal, records
from packages.core.policy import get_policy
from packages.plane1_execution.prompt_compiler import PromptCompiler
from packages.plane1_execution.skill_registry import (
    catalog_key,
    fingerprint,
    invoke_skill,
    parse_skill,
    skill_markdown,
    tenant_catalog,
)
from packages.plane1_execution.tool_dispatch import digest
from packages.plane2_verification.macro_mcc import score_macro_mcc
from packages.plane2_verification.tito_store import append_turn
from packages.products.base import ROOT
from .harness_optimizer import optimize


class Case(BaseModel):
    model_config = ConfigDict(extra="forbid")
    task: str = Field(min_length=1, max_length=16000)
    expected: list[str]


class Holdout(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tenant_id: str = Field(min_length=1)
    families: list[str]
    terminal_family: str
    cases: list[Case] = Field(min_length=1, max_length=128)


async def release(
    journal,
    tenant,
    slug,
    suite,
    policy,
    *,
    candidate=None,
    instruction=None,
    root=ROOT / "skills",
):
    if suite.tenant_id != tenant or bool(candidate) == bool(instruction):
        raise ValueError("Supply a tenant-owned suite and exactly one proposal source")
    tasks = [case.task.strip() for case in suite.cases]
    if not all(tasks) or len(set(tasks)) != len(tasks):
        raise ValueError("Expected distinct, nonempty held-out tasks")
    labels = [case.expected for case in suite.cases]
    support = score_macro_mcc(suite.families, suite.terminal_family, labels, labels)
    if any(row["insufficient_support"] for row in support["per_family"].values()):
        raise ValueError(
            "Each family needs positive and negative held-out support after terminal exclusion"
        )
    catalog, entries, revision = await tenant_catalog(journal, tenant, root, policy)
    key_catalog = catalog_key(policy)
    if slug not in catalog:
        raise ValueError("Unknown registered skill")
    active = catalog[slug]
    # Scope reuse to the actual inputs, independent of labels, order and filenames.
    proof_id = "skill-eval-" + digest([key_catalog, slug, sorted(tasks)])
    intent = digest(
        [
            suite.model_dump(),
            candidate,
            instruction,
            policy.model_id,
            getattr(policy, "provider", "mock"),
        ]
    )
    proof = dict(
        slug=slug,
        model=policy.model_id,
        suite=suite.model_dump(),
        base=fingerprint(active),
        intent=intent,
        started_at=datetime.now(timezone.utc).isoformat(),
        status="evaluating",
        samples={},
    )
    proof_revision = 0
    try:
        async with journal.engine.begin() as conn:
            await conn.execute(
                insert(records).values(
                    tenant=tenant, id=proof_id, revision=0, document=proof
                )
            )
            await conn.execute(
                insert(records),
                [
                    dict(
                        tenant=tenant,
                        id="skill-case-" + digest([key_catalog, slug, task]),
                        revision=0,
                        document={"proof_id": proof_id},
                    )
                    for task in sorted(tasks)
                ],
            )
    except IntegrityError as exc:
        existing = await journal.load(tenant, proof_id)
        if existing is None:
            raise ValueError(
                "A held-out task already appeared in another evaluation for this skill"
            ) from exc
        proof_revision, proof = existing
        if proof["intent"] != intent:
            raise ValueError(
                "This tenant already used this held-out cohort for this skill"
            ) from exc
        if "receipt" in proof:
            return proof["receipt"]
        if proof["status"] == "failed":
            raise ValueError(proof["error"])
        if proof["base"] != fingerprint(active):
            raise ValueError("The evaluated base skill has been superseded") from exc

    async def sample(kind, messages, fallback, index=None):
        nonlocal proof_revision
        key = f"{kind}/{index}"
        if key in proof["samples"]:
            captured = proof["samples"][key]
        else:
            selected, turn = await policy.complete(
                messages, tenant_id=tenant, offline_reply=fallback
            )
            turns = []
            append_turn(turns, turn)
            captured = proof["samples"][key] = dict(turn=turns[0], response=selected)
            proof.setdefault(
                "sampling_identity", [turns[0]["lineage"], turns[0]["policy_version"]]
            )
            await journal.save(tenant, proof_id, proof_revision, proof)
            proof_revision += 1
        turn = captured["turn"]
        if (
            not turn["lineage"]
            or turn["policy_version"] is None
            or [turn["lineage"], turn["policy_version"]] != proof["sampling_identity"]
        ):
            raise ValueError(
                "Skill evaluation requires one pinned sampling checkpoint and tokenizer"
            )
        return captured["response"]

    async def propose(skill):
        if candidate is not None:
            proposal = parse_skill(slug, candidate)
        else:
            text = await sample(
                "proposal",
                [
                    {
                        "role": "system",
                        "content": "Edit the skill instructions. Return just the revised Markdown body.",
                    },
                    {
                        "role": "user",
                        "content": json.dumps(
                            {
                                "current_skill": skill_markdown(skill),
                                "change": instruction,
                            }
                        ),
                    },
                ],
                skill.body_markdown,
            )
            proposal = skill.model_copy(update={"body_markdown": text.strip()})
        if not all(
            v.strip()
            for v in (proposal.name, proposal.description, proposal.body_markdown)
        ):
            raise ValueError("Skill metadata and body must be nonempty")
        proof["candidate_markdown"] = skill_markdown(proposal)
        return proposal

    async def evaluate(old, new):
        rule = (
            "Inspect the task using the disclosed skill. Return a JSON array of applicable error families from "
            + json.dumps(suite.families)
        )
        results = {}
        for kind, skill in (("baseline", old), ("candidate", new)):
            compiler = PromptCompiler(rule, skills=[skill])
            predictions = []
            for index, task in enumerate(tasks):
                messages = compiler.compile(task, [invoke_skill({slug: skill}, slug)])
                answer = json.loads(await sample(kind, messages, "[]", index))
                if not isinstance(answer, list) or any(
                    not isinstance(f, str) or f not in suite.families for f in answer
                ):
                    raise ValueError("Evaluator returned invalid error families")
                predictions.append(answer)
            results[kind] = predictions
        return dict(
            families=suite.families,
            terminal_family=suite.terminal_family,
            ground_truth=labels,
            **results,
        )

    try:
        selected, report = await optimize(active, propose, evaluate)
    except ValueError as error:
        proof.update(status="failed", error=str(error))
        await journal.save(tenant, proof_id, proof_revision, proof)
        raise
    promoted = report["promote"] and fingerprint(selected) != proof["base"]
    receipt = dict(
        proof_id=proof_id,
        promoted=promoted,
        selected_sha256=fingerprint(selected),
        report=report,
    )
    proof.update(status="published" if promoted else "rejected", receipt=receipt)
    async with journal.engine.begin() as conn:
        saved = await conn.execute(
            update(records)
            .where(
                records.c.tenant == tenant,
                records.c.id == proof_id,
                records.c.revision == proof_revision,
            )
            .values(revision=proof_revision + 1, document=proof)
        )
        if saved.rowcount != 1:
            raise Conflict(
                "A concurrent evaluator updated this proof. Retry the same request."
            )
        if promoted:
            entries[slug] = dict(
                markdown=skill_markdown(selected),
                proof_id=proof_id,
                sha256=fingerprint(selected),
            )
            if revision is None:
                await conn.execute(
                    insert(records).values(
                        tenant=tenant, id=key_catalog, revision=0, document=entries
                    )
                )
            else:
                saved = await conn.execute(
                    update(records)
                    .where(
                        records.c.tenant == tenant,
                        records.c.id == key_catalog,
                        records.c.revision == revision,
                    )
                    .values(revision=revision + 1, document=entries)
                )
                if saved.rowcount != 1:
                    raise Conflict(
                        "Catalog changed during evaluation. Retry against the current revision."
                    )
    return receipt


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tenant", required=True)
    parser.add_argument("--slug", required=True)
    parser.add_argument("--suite", required=True, type=Path)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--candidate", type=Path, help="Proposed SKILL.md")
    source.add_argument(
        "--instruction", help="Ask the configured policy to revise the current body"
    )
    args = parser.parse_args()
    journal = Journal(os.getenv("DATABASE_URL", "sqlite+aiosqlite:///agent-os.sqlite3"))
    await journal.open()
    try:
        result = await release(
            journal,
            args.tenant,
            args.slug,
            Holdout.model_validate_json(args.suite.read_bytes()),
            get_policy(),
            candidate=args.candidate.read_text(encoding="utf-8")
            if args.candidate
            else None,
            instruction=args.instruction,
        )
        print(json.dumps(result, indent=2))
    finally:
        await journal.engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
