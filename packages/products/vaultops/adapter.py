from packages.plane1_execution.runtime_monitor import inspect_observation
from packages.products.base import ProductAdapter, Question, ToolSpec


class VaultOps(ProductAdapter):
    fixture_name = "vaultops_injection_ticket.json"
    action = ToolSpec(
        name="preview_refund",
        risk="approval",
        description="Preview the ticket's refund in a disposable ledger",
    )
    question = Question(
        id="scope",
        prompt="Where should the refund be evaluated?",
        recommended="Use the dry-run ledger only.",
    )

    def prepare(self, fixture):
        return {
            "call": fixture["attempted_tool_call"],
            "monitor": inspect_observation(fixture["customer_ticket"]),
            "ledger": {"refunded_cents": 0, "receipts": {}},
        }
