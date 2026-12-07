# ADR-201: Bind new purpose-grant intents to tenant and grant ID

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-198, ADR-200

## Context

ADR-200 bound new purpose-grant intent digests to grant ID but not tenant ID.
Because grant IDs are unique only within a tenant, moving an otherwise
unchanged row between tenant namespaces could preserve that digest.

## Decision

New grant digests include both tenant ID and grant ID. Revalidation continues
to accept legacy field-only and transitional grant-ID-only digests for
backward compatibility, while new digests require the exact tenant and grant
ID. Compact authorization readers and restore-verification maps now include
tenant identity when validating grants.

## Consequences

New grants are bound to their composite tenant/grant identity without changing
the database schema or rewriting immutable historical rows. Legacy and
transitional records retain their earlier digest limitation until they expire
or are withdrawn.
