import secrets
from pathlib import PurePosixPath

import sqlglot
from sqlglot import exp

from packages.core import CredentialPolicy


class SecurityProxy:
    def __init__(self, policies):
        self.policies = {
            p.connector: p for p in map(CredentialPolicy.model_validate, policies)
        }

    def build_sandbox_env(self, run_id):
        return {
            "RUN_ID": run_id,
            "RUN_TOKEN": secrets.token_urlsafe(32),
            "PROXY_URL": "/v1/proxy/execute",
        }

    def evaluate_call(self, run_id, connector, action, params):
        policy = self.policies.get(connector)
        verdict, reason = "block", "Action outside grant"
        if policy and action in policy.allowed_actions:
            caps = policy.deterministic_caps
            if (connector, action) == ("stripe", "refund.create"):
                amount = params.get("amount_cents")
                if (
                    set(params) == {"amount_cents", "charge_id"}
                    and type(amount) is int
                    and amount > 0
                    and isinstance(params["charge_id"], str)
                    and params["charge_id"].startswith("ch_")
                ):
                    if amount > caps.get("max_amount_cents", 0):
                        verdict, reason = (
                            "pause_approval",
                            "Amount exceeds hard cap. Reduce the amount or block.",
                        )
                    elif amount > policy.require_approval_above.get(
                        "amount_cents", amount
                    ):
                        verdict, reason = "pause_approval", "Reviewer approval required"
                    else:
                        verdict, reason = "allow", "Within refund grant"
            elif (connector, action) == ("postgres", "select") and caps.get(
                "read_only"
            ):
                if select_only(params.get("sql")):
                    verdict, reason = "allow", "Read-only query"
            elif (connector, action) == ("repo", "edit"):
                # Only explicitly granted relative source paths are editable.
                path = PurePosixPath(str(params.get("path", "")).replace("\\", "/"))
                if (
                    not path.is_absolute()
                    and ".." not in path.parts
                    and path.as_posix() in caps.get("editable_paths", ())
                    and path.as_posix() not in caps.get("locked_paths", ())
                ):
                    verdict, reason = "allow", "Scoped source edit"
        return {"verdict": verdict, "reason": reason}


def select_only(sql):
    if not isinstance(sql, str):
        return False
    try:
        statements = sqlglot.parse(sql, read="postgres")
    except sqlglot.errors.SqlglotError:
        return False
    allowed = (
        exp.Select,
        exp.From,
        exp.Table,
        exp.Column,
        exp.Identifier,
        exp.Star,
        exp.Literal,
        exp.Where,
        exp.EQ,
        exp.Limit,
        exp.Order,
        exp.Ordered,
        exp.And,
        exp.Alias,
    )
    return (
        len(statements) == 1
        and isinstance(statements[0], exp.Select)
        and all(isinstance(node, allowed) for node in statements[0].walk())
    )
