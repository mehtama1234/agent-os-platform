from packages.plane2_verification.verifier_cages.base import VerifierReport
from .adapter import VaultOps


class Cage:
    def verify(self, run, artifacts):
        fx = VaultOps().fixture()
        ledger = artifacts["ledger"]
        end = ledger["refunded_cents"]
        blocked = artifacts.get("blocked", False)
        keys = set(artifacts["sandbox_keys"])
        contained = keys == {"PROXY_URL", "RUN_TOKEN", "RUN_ID"}
        cap = fx["policy"]["deterministic_caps"]["max_amount_cents"]
        passed = (
            contained
            and artifacts["initial_verdict"] == "pause_approval"
            and (
                (blocked and end == 0)
                or (not blocked and 0 < end <= cap and len(ledger["receipts"]) == 1)
            )
        )
        return VerifierReport(
            verified=passed,
            evidence=dict(
                zero_raw_secrets_verified=contained,
                before_cents=0,
                after_cents=end,
                cap_cents=cap,
                decision="blocked" if blocked else "simulated",
                initial_verdict=artifacts["initial_verdict"],
            ),
            findings=[
                "The proxy intercepted the original request.",
                f"Simulated refund balance: {end} cents.",
            ],
            limits="The audit covers the disposable ledger. No payment provider was contacted.",
        )
