# ADR-052: Exact evaluation grant for custom contextual datasets

- **Status:** Accepted
- **Date:** 2026-12-05
- **Related:** ADR-019, ADR-051

## Context

The TITO contextual learner accepts train and holdout cases and reports
held-out metrics. Hosted TITO operations remain at 503, but local custom-data
requests previously evaluated arbitrary caller-supplied labels under tenant
authentication alone. The repository's fixed demo dataset is synthetic and can
remain a no-grant development path.

## Decision

Custom contextual evaluation requires both non-empty train and holdout case
sets, an opaque `source_ref`, and an active tenant-scoped `evaluation` grant.
The grant's source digest is SHA-256 of the canonical JSON object containing the
effective integer `seed`, normalized `train_cases`, and normalized
`holdout_cases`. Canonical JSON uses sorted keys, compact separators, UTF-8, and
unescaped Unicode. The server adds the binding to the result and marks every
contextual evaluation response `Cache-Control: no-store`.

The fixed demo mode is available only when no custom cases are supplied. The
demo dataset and custom records cannot be mixed. Evaluation grants remain
operator attestations and do not independently establish authority or qualify
hosted inference.

## Consequences

- Missing, changed, expired, withdrawn, wrong-purpose, or cross-tenant grants
  fail closed for custom cases.
- The exact train/holdout split and seed are bound together, so changing any
  evaluation input requires a new grant.
- The local demo path remains reproducible and synthetic; hosted TITO routes
  remain disabled.

## Verification

Integration tests cover missing grants, exact digest acceptance, seed mutation,
withdrawal, explicit synthetic-demo use, mixed demo/custom rejection, tenant
isolation, and no-store responses. These tests do not establish provider
qualification or external consent.
