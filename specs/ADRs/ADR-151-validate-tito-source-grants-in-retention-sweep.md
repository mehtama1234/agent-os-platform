# ADR-151: Validate exact TITO grants in retention sweep

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-140, ADR-147, ADR-150

## Context

The owner purge treated a TITO source manifest's training and retention grants as active based only on grant status and expiry. It did not verify that those immutable grant IDs still named the manifest's exact purpose, source ID, authorization digest, or that retention covered the manifest deadline. Request-time use checks rejected mismatches, but the owner retention report could leave such a source looking healthy.

## Decision

During inactive-grant manifest cleanup, require distinct training and retention grant IDs with exact purpose/source/digest bindings. Inspect grant IDs in deterministic order and examine all grants before classifying the row. A training or retention binding mismatch is review-required and leaves the manifest untouched even if another binding is inactive. An inactive grant, expired grant, or retention grant that no longer covers the manifest deadline remains purge-eligible when all indexed bindings are consistent.

## Consequences

Owner retention now distinguishes unauthorized lineage from ordinary expired/revoked source material. Invalid rows cannot be reported as clean or silently tombstoned; owner reconciliation is required. Request-time and atomic admission checks remain authoritative for use.
