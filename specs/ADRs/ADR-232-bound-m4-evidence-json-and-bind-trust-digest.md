# ADR-232: Bound M4 evidence JSON and bind the trust digest

- Status: Accepted
- Date: 2026-12-07

## Context

The signed M4 evidence verifier checked packet and trust-store sizes only after
reading whole files into memory. It also reread the trust store to compute the
report digest, so a replacement between verification and reporting could make
the digest describe different bytes than the keys used.

## Decision

Packet and trust-store JSON reads are bounded to 2 MiB plus one byte. The
verifier retains the exact trust-store bytes it parsed and reports the digest
of those same bytes. The M4 field-evidence contract audit pins these checks;
the owner runbook documents the size limit and digest binding.

## Consequences

Oversized inputs fail before JSON parsing without unbounded allocation. The
verification report identifies the trust material actually used for signature
verification. This improves evidence handling but does not prove signer identity
or the truth of provider/owner claims.
