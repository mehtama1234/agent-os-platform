# ADR-205: Bind M4 synthetic rehearsal to worktree state

## Status

Accepted

## Context

The M4 synthetic runner required a clean worktree and bound its receipt only to
the current commit and toolchain. In this long-running engineering effort,
reviewable work is often present in uncommitted or newly created files. The
clean-tree requirement made the repository-owned rehearsal unavailable during
active development; removing it without a replacement would let source change
during the stages without changing the receipt identity.

## Decision

Replace the clean-tree precondition with a canonical source-state fingerprint
that includes the commit and branch, Git status, the binary tracked diff from
HEAD, and content/mode digests for all untracked non-ignored files. The runner
recomputes the fingerprint after every stage and fails if it changed. Receipt
format v5 records only the status flag, untracked count, and component/source
digests; it excludes source content and path names. The verifier recomputes the
composite digest and preserves `repo_synthetic_only`, `hosted_field_readiness: not_assessed`,
and `external_gates: not_run`.

## Consequences

The local M4 check set can produce a protected receipt from an unchanged dirty
worktree. Reviewers can identify the exact source snapshot by recomputing its
digest from the same workspace. The verifier offers an opt-in
`--check-current-source-state` mode for this comparison; normal receipt
integrity verification remains usable after the repository advances. This
receipt remains synthetic repository evidence; it does not certify deployed
code, hosted operations, or M5.

## Validation

Static compilation, the M4 field-evidence contract audit, and `git diff --check`
are recorded in the platform goal register. The full rehearsal, including its
test stages, was not run.
