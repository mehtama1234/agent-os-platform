# ADR-163: Bind M4 receipts to the canonical stage inventory

- **Status:** Accepted
- **Date:** 2026-12-06
- **Decision owners:** Platform engineering

## Context

The M4 synthetic rehearsal CLI passes its declared stage list into the receipt
builder. The builder also exposed an optional expected-stage argument and
previously defaulted that value to the stage names supplied by the caller. A
partial stage list could therefore produce a receipt with
`repo_synthetic_status: pass` when the helper was called outside the CLI.

## Decision

The receipt builder always evaluates the canonical `EXPECTED_STAGE_NAMES`
sequence. If a caller supplies an expected-stage list, it must equal the
canonical sequence. A receipt passes only when its actual stages match the
complete ordered inventory and every stage passes.

## Consequences

No partial or reordered M4 stage sequence can be labeled repo-synthetic pass
through the receipt builder. Existing receipt coverage now constructs every
canonical stage. No rehearsal or hosted operation was run; the check remains
local software evidence and does not establish M4 field readiness.
