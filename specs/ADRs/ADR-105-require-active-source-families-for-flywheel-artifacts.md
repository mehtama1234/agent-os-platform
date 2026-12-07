# ADR-105: Require active source families for flywheel artifacts

- Status: Accepted
- Date: 2026-12-06

## Context

Trajectory and grouped-split stores already rejected withdrawn source families,
but their registration lookups were informational only. A caller could therefore
persist a trajectory or split naming a family that had never been registered.
Reads also relied on withdrawal cleanup to hide artifacts, so an interrupted
cleanup could leave a still-readable artifact whose family was no longer active.

## Decision

The trajectory and split persistence boundaries require every referenced source
family to have a tenant-scoped registration and no withdrawal record. Trajectory
reads, batch trajectory reads, and split reads apply the same active-family
check before returning artifact payloads. Missing registration, malformed or
unattributed lineage, and withdrawal all fail closed.

The checks do not establish source truth or partner authorization. Registration
remains an explicit tenant-scoped attestation; external evidence gates remain
unchanged.

## Consequences

Legacy artifacts with missing or withdrawn family registrations are no longer
served by these read methods. They require registration recovery or the existing
withdrawal and retention workflows before being used in new splits or studies.
Hosted routes remain subject to their existing purpose and environment gates.
