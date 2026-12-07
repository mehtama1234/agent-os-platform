# ADR-195: Type-check source-family products before membership validation

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-079, ADR-184

## Context

The source-family registry normalizes raw dictionaries in addition to the
typed API request path. It previously tested the raw `product` value against a
set before checking its type. An unhashable malformed value could therefore
raise `TypeError` instead of following the registry's explicit validation
path.

## Decision

Require the raw source-family product value to be a string before checking it
against the supported product set. Reject unsupported and malformed values
with the same validation error.

## Consequences

Direct library callers and API callers now receive deterministic fail-closed
validation for malformed product values. The change does not establish source
authority or alter external evidence requirements.
