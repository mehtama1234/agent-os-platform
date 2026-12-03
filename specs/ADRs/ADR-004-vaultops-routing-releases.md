# ADR-004 — Release a tenant checkpoint into read-only routing

Accepted for VaultOps shadow-mode routing.

## Eligibility

A release operator submits a saved training job and a separate reviewed import. The server reads the latest named operator judgments, freezes their revisions and requires both routing classes. Case, charge, claim, ticket and refund identities are reserved within the tenant before a candidate sees any input. Changing the export time or moving an existing claim to another charge cannot create a fresh release case. Comparisons, deployed checkpoint predictions and previous release attempts consume those identities. For comparisons recorded before family tracking, the release check conservatively excludes the merchants of previously scored cases.

To recover a legacy merchant's eligibility, resubmit its historical exports under `vaultops_evaluation` with an empty `source_run_ids` list. This records family keys without fitting a model. The release check recognizes an exact match to the historic evidence digest. Once every previously scored case for that merchant has its original families registered, new independent obligations can enter a release cohort.

The gate grades the saved weights, the current routing rules and any active checkpoint on the same cases. It requires positive routing MCC, predictions from both classes, a strict MCC improvement over each baseline and no increase in either missed exceptions or unnecessary flags. Both-class support is a minimum engineering check. A small cohort still leaves statistical uncertainty, and an operator-selected import can introduce selection bias. The holdout guarantee covers evaluations recorded by this installation.

## Activation and recovery

Evaluation and promotion are separate actions. Only a named operator granted release authority for that tenant can change its pointer. The evaluation ID binds a retry to the same inputs. A sampler outage leaves an inspectable pending attempt with the frozen inputs. Every change binds a request ID, state revision, actor, reason and target. The tenant journal commits the release stack and change history together.

The routing reader opens saved sampler weights on demand and returns advisory dispositions. It records exact token traces for served checkpoint decisions. A corrected release judgment, concurrent state change or unavailable sampler returns the tenant's deterministic rule decisions. The reconciliation queue, support tickets and billing records keep their existing semantics.

Rollback restores the prior eligible release, or the rules when the stack is empty. Revocation removes a checkpoint wherever it appears in the stack. Withdrawing a training source removes releases that used it and rejects new training requests for that run. An optimizer call already in flight may finish. Job responses withhold its checkpoint and preserve the historical evidence. The deployment controls access through this installation. Physical deletion of copies previously exported to another system requires action in that system.
