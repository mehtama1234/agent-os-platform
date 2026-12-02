# ADR-003 — Evaluate candidate routing against operator decisions

Accepted for the read-only VaultOps pilot.

## Decision

The operator chooses a training run and an evaluation import. ScottyStudio freezes the tenant's latest evidence-bound routing judgments before fitting. Each case retains its evidence digest, review revision, incumbent decision and either an expected decision or an exclusion reason. Selecting any VaultOps training run alongside the pilot import rejects the job. The current product fixtures each represent one task family.

At inference time, a candidate sees counts, statuses, relationships between claims, snapshot ordering and the comparison of settled and promised amounts. Identifiers, free text, operator notes, labels and incumbent decisions stay outside the prompt. The saved weights score two permitted single-token completions against the same input. A selects review and B selects matched. The higher conditional log probability wins, and an exact tie selects review. The journal records the two scores and the exact token trace. The log probability of the deterministically selected action under this decision rule is zero.

## Interpretation

Both the candidate and the incumbent face the same reviewed cases. A false negative is a missed exception, and a false positive is an unnecessary flag. Report both counts, routing MCC, class support, constant decisions and eligible cases over the full import. A model can agree with every operator on a one-class sample. That sample supplies no evidence about its ability to distinguish the classes.

The score estimates agreement on the assessed portion of this import. The operator may have seen the incumbent recommendation or selected particularly difficult cases. A release decision requires separate evidence from an untouched cohort and a recoverable tenant deployment. Running this comparison only writes the training job and its evaluation.
