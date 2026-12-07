# ADR-127: Type-strict VaultOps handoff counts

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-076, ADR-126

## Context

The M5 handoff verifier compared finance coverage dictionaries using ordinary
Python equality. Because `True == 1`, a malformed one-case export could supply a
boolean count and pass the expected-count comparison. A non-string finance
outcome could also raise an uncaught `TypeError` during set membership instead
of returning a controlled validation error. A missing or non-object overall
summary was treated like an old export with no three-track feature.

## Decision

Require an object-valued overall summary. Require finance coverage to contain
exactly the four documented count fields, each with strict integer type (so
booleans and floats are rejected), before reconciling expected values. Require
finance outcome labels to be strings before checking the supported domain.

## Consequences

Malformed handoff inputs fail with actionable validation errors rather than
passing count equality or escaping as an implementation exception. The
verifier continues to distinguish legacy object summaries without a
three-track field from malformed missing summaries. This validates structure
and reconciliation only; it does not authenticate source or adjudicator
claims.
