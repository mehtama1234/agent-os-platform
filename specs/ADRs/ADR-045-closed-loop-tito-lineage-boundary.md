# ADR-045: Closed-Loop TITO Lineage Boundary

**Status:** Accepted (repository implementation)

## Context

Closed-Loop constructs a process-local `TitoGateway`. It stores TITO turns in
that gateway's in-memory run map and persists only cycle summary fields such as
turn count, token-cache metrics, and model lineage in `closed_loop_cycles`.
Separately, the hosted TITO router persists token payloads, completion intents,
and provider responses in shared SQL tables. The two implementations do not
write a durable relationship between a cycle and those SQL rows.

An earlier cleanup proposal treated equal `run_id`/`cycle_id` strings as proof
that the separate TITO rows were derived from the cycle. That identity match is
not a lineage link and could erase an independent TITO record.

## Decision

Product artifact retention purges only the tenant-scoped cycle row and its
serialized summary. It does not modify TITO turns, completion intents, or
provider calls based on matching IDs. Those SQL stores retain their own
tenant-scoped retention procedures. Future cross-store cleanup must first add
and verify an explicit durable relationship; string equality alone is
insufficient.

## Verification

Synthetic integration coverage seeds independent TITO turn, request, and
provider-call records whose `run_id` equals an expired cycle ID. Product purge
removes and tombstones the cycle while confirming all three separate TITO
records remain intact. No external deletion evidence is claimed.
