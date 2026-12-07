# ADR-239: Protect local VaultOps economics inputs and reports

- Status: Accepted
- Date: 2026-12-07

## Context

The M5 cost calculator and local handoff can process per-case cost references,
finance outcomes, and source-coverage identities. Printing their full output to
a terminal or accepting broadly readable input/output files can disclose
protected study information. A digest check alone also does not protect the
input parser from ambiguous JSON or unbounded reads.

## Decision

Both CLIs require regular input files outside the repository with mode 0600 or
stricter permissions and bounded reads. They reject duplicate JSON keys,
non-finite constants, and malformed/deep JSON. Reports are written only to a
new mode-0600 file outside the repository. Standard output is restricted to
status and the report digest. Documentation and the M5 contract audit pin these
requirements.

These controls protect local handling; they do not establish partner authority,
complete sampling, independent adjudication, or M5 acceptance. The external
acceptance signal remains `not_established` until real evidence is independently
reviewed.

## Consequences

Operators must provision protected directories and unique output paths before
running either command. Existing output files are never overwritten. The report
files remain sensitive and must be retained only in the approved evidence
store.
