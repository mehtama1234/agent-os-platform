from .forgeproof import adapter as forge, verifier_cage as code
from .vaultops import adapter as vault, verifier_cage as ops
from .citedesk import adapter as desk, verifier_cage as cite
from .scottystudio import adapter as studio, verifier_cage as evals

PRODUCTS = {
    "forgeproof": (forge.ForgeProof(), code.Cage()),
    "vaultops": (vault.VaultOps(), ops.Cage()),
    "citedesk": (desk.CiteDesk(), cite.Cage()),
    "scottystudio": (studio.ScottyStudio(), evals.Cage()),
}
