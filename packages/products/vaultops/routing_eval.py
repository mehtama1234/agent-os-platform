"""Blinded, read-only checkpoint decisions on an operator-reviewed pilot import."""

import json
import math
from collections import Counter, defaultdict

from packages.plane1_execution.tool_dispatch import digest
from packages.plane2_verification.macro_mcc import score_macro_mcc


INSTRUCTION = (
    "Reconcile the support refund promise against the billing evidence. "
    "Choose A if an operator must review the case, or B if the obligation matches. "
    "Answer with one letter.\n"
)


def routing_prompts(report):
    cases = report["cases"]
    claim_cases = defaultdict(set)
    for case in cases:
        for row in (*case["tickets"], *case["refunds"]):
            if row.claim_id:
                claim_cases[case["merchant_id"], row.claim_id].add(case["case_id"])
    prompts = {}
    for case in cases:
        tickets, refunds = case["tickets"], case["refunds"]
        rows = [*tickets, *refunds]
        claims = {r.claim_id for r in rows}
        # Only structural facts enter inference. Identifiers, free text, labels, flags
        # and operator notes stay outside the model input.
        same_currency = len({r.currency for r in rows}) == 1
        facts = dict(
            tickets=len(tickets),
            refunds=len(refunds),
            linked_charge=bool(case["charge_id"]),
            open_tickets=sum(t.status == "open" for t in tickets),
            promises=Counter(t.promise for t in tickets),
            missing_amount=any(t.amount_minor is None for t in tickets),
            common_claim=None not in claims and len(claims) == 1,
            claim_shared_with_another_case=any(
                len(claim_cases[case["merchant_id"], claim]) > 1
                for claim in claims
                if claim
            ),
            common_currency=same_currency,
            refund_states=Counter(r.status for r in refunds),
            ticket_newer_than_billing=any(
                t.updated_at > report["billing_as_of"] for t in tickets
            ),
        )
        if same_currency and len(tickets) == 1 and tickets[0].amount_minor is not None:
            difference = (
                sum(r.amount_minor for r in refunds if r.status == "succeeded")
                - tickets[0].amount_minor
            )
            facts["settled_vs_promised"] = (
                "over" if difference > 0 else "under" if difference < 0 else "equal"
            )
        prompt = (
            INSTRUCTION
            + json.dumps(facts, sort_keys=True, separators=(",", ":"))
            + "\nDecision: "
        )
        prompts[case["case_id"]] = prompt
    return prompts


def freeze_routing_suite(report):
    cases = report["cases"]
    if len(cases) > 128:
        raise ValueError("Select an evaluation import of at most 128 cases")
    all_prompts = routing_prompts(report)
    manifest, prompts = [], {}
    for case in cases:
        entry = dict(
            case_id=case["case_id"],
            evidence_hash=case["evidence_hash"],
            review_revision=case["revision"],
            incumbent=case["disposition"],
        )
        manifest.append(entry)
        if case["assessment"]["outcome"] == "needs_review":
            entry["excluded_reason"] = case["assessment"]["detail"]
            continue
        entry["expected"] = case["latest_decision"]["expected_disposition"]
        entry["operator_source"] = case["latest_decision"]["operator_source"]
        prompt = all_prompts[case["case_id"]]
        prompts[case["case_id"]] = prompt
        entry["prompt_sha256"] = digest(prompt)
    return dict(
        status="awaiting_checkpoint",
        suite_sha256=digest(manifest),
        manifest=manifest,
        total=len(cases),
        eligible=len(prompts),
    ), prompts


async def routing_choice(encode, scorer, prompt):
    prefix = encode(prompt)
    choices = [encode(letter) for letter in ("A", "B")]
    if (
        not prefix
        or any(len(choice) != 1 for choice in choices)
        or choices[0] == choices[1]
    ):
        raise ValueError(
            "Tokenizer must represent each routing action with one distinct token"
        )
    values = []
    for choice in choices:
        scores = await scorer(prefix + choice)
        if (
            len(scores) != len(prefix) + 1
            or scores[-1] is None
            or not math.isfinite(scores[-1])
            or scores[-1] > 0
        ):
            raise ValueError("Missing conditional probability for a routing action")
        values.append(scores[-1])
    selected = int(values[1] > values[0])  # A tie routes to a human.
    return dict(
        disposition=("review", "matched")[selected],
        prompt_token_ids=prefix,
        output_token_ids=choices[selected],
        sampling_logprobs=[0.0],
        action_loss_mask=[1],
        choice_token_ids=[c[0] for c in choices],
        choice_logprobs=values,
    )


async def compare_routing(learner, checkpoint, suite, prompts):
    encode = await learner.text_encoder()
    candidate = await learner.candidate_scorer(checkpoint)
    rows, truth, baseline, predictions = [], [], [], []
    for entry in suite["manifest"]:
        if "expected" not in entry:
            continue
        choice = await routing_choice(encode, candidate, prompts[entry["case_id"]])
        rows.append(dict(case_id=entry["case_id"], **choice))
        for label, destination in (
            (entry["expected"], truth),
            (entry["incumbent"], baseline),
            (choice["disposition"], predictions),
        ):
            destination.append(["review"] if label == "review" else [])
    return dict(
        status="scored",
        decisions=rows,
        incumbent=score_macro_mcc(["review"], "review", truth, baseline),
        candidate=score_macro_mcc(["review"], "review", truth, predictions),
    )
