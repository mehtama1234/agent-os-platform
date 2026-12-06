# ADR-080: Bind grouped splits to exact trajectory manifests

## Status

Accepted

## Context

Grouped split records stored trajectory IDs and source-family names, but their
digest covered only the assignment and family lists. A split read checked
revocation, but did not re-read the referenced manifests or their retention
deadlines. An expired or changed member could therefore remain visible through
the frozen split API until the scheduled purge ran.

## Decision

- Emit `grouped-split.v2` records whose digest binds the canonical SHA-256 of
  every exact trajectory manifest in addition to the train/holdout assignment.
- On split reads, re-load every active tenant-scoped member in one bounded query,
  validate its schema, retention deadline, source-family side, and complete
  recomputed split digest before returning the split payload.
- Hide the split payload and return only status, counts, and digests when any
  member is missing, expired, malformed, changed, or inconsistently assigned.
- Treat legacy v1 splits without per-trajectory manifest digests as
  `lineage_review_required`. They never become evaluation- or training-eligible
  through this read path.
- Preserve the existing fail-closed behavior for revoked trajectories and
  withdrawn source families.
- During restore quarantine, recompute each v2 split against active manifests
  before access release. A split bound to a withdrawn family is still scheduled
  for purge if its lineage is stale; stale non-withdrawn splits remain owner
  review candidates and keep access closed.

## Consequences

- A frozen split cannot silently outlive or drift away from the manifests it
  references, even if the owner retention sweep has not yet run.
- The bounded read adds one tenant-scoped query for up to 500 trajectories.
- Legacy splits require owner review or expiry purge; the system does not invent
  missing digests or infer consent.
- Restore cleanup can remove withdrawn split payloads even when a stale member
  would otherwise require lineage review.
- This is repository evidence only. It does not establish external source
  authority, held-out outcome validity, or hosted authorization.
