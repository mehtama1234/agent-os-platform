# ADR-187: Bind M4 receipt scopes to the stage inventory

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-138, ADR-139, ADR-182, ADR-165

## Context

The M4 receipt verifier required the canonical ordered stage names, but accepted
arbitrary scope descriptions for each stage. A receipt could therefore retain
the expected labels while silently changing the stated checks covered.

## Decision

The runner now owns a canonical mapping from every stage name to its scope
description. Stage recording consumes that mapping, and the standalone receipt
verifier requires the exact canonical scope for each stage. The mapping's order
must match the declared stage-name inventory at import time.

## Consequences

Reordered, omitted, or altered scope descriptions are rejected by receipt
verification. This improves internal consistency only; the receipt digest is
still not a signature and does not authenticate the runner or its creator.
