# ADR-146: Sanitize M4 rehearsal Python import path

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-139

## Context

The M4 rehearsal's child-process environment inherited `PYTHONPATH`. That variable can redirect Python imports to arbitrary caller-selected code while leaving the recorded installed-distribution inventory unchanged. The runner already invokes the selected interpreter from the repository root, so an ambient import-path override is unnecessary.

## Decision

Do not pass `PYTHONPATH` into rehearsal subprocesses. Keep the environment allowlist limited to runtime necessities and locale/temp settings. The rehearsal remains offline from provider and customer state.

## Consequences

Subprocess imports resolve using the selected interpreter and checked-out repository context, making the toolchain receipt more representative of code actually reviewed. This does not attest external provider behavior or replace M4 owner approval.
