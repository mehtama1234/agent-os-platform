# ADR-255: Cloud staging IaC kit (Cloud Run + PostgreSQL 17 RLS) and M4 field-evidence collector CLI

- Status: Accepted
- Date: 2026-12-07

## Context

Moving Agent OS from local Compose and Render pilot blueprints to a repeatable
GCP staging topology requires infrastructure-as-code that preserves the
repository's fail-closed security invariants: non-root `10001:10001` container
execution, `AGENT_ENV = "staging"` hosted holds active by default, TLS-required
PostgreSQL 17 (`require_ssl = true`), strict separation between the
schema-owning `agent_os_migrator` role and the restricted `agent_os_app`
runtime role, and zero plaintext secrets in source control.

At the same time, operators collecting operational proof for the 5 required and
2 conditional M4 field-readiness gates need a deterministic, pure-stdlib
inventory CLI to verify mode-`0600` custody, regular-file integrity (no
symlinks), bounded file sizes (`<= 8 MiB`), and SHA-256 digests before handing
artifacts to the separate Ed25519 signing and verification workflow.

## Decision

1. **Cloud Staging IaC Kit (`infra/cloudrun-postgres17/`)**:
   - Add `main.tf`, `variables.tf`, `outputs.tf`, and `README.md` targeting GCP
     Cloud Run v2, Cloud SQL for PostgreSQL 17 (`POSTGRES_17`), and Google
     Secret Manager.
   - Enforce `AGENT_ENV = "staging"` by default (allowing only `"staging"` or
     `"production"`), `require_ssl = true` with `ssl_mode = "ENCRYPTED_ONLY"`,
     non-root container user `10001:10001`, `/readyz` startup and `/healthz`
     liveness probes on port `8787`, and separate service accounts and database
     users for the one-shot `agent_os_migrator` job (`python -m scripts.db_migrate`)
     and the restricted `agent_os_app` API runtime (`python scripts/run_api.py`).
   - Reference `DATABASE_URL`, `MIGRATION_DATABASE_URL`, `APP_DATABASE_PASSWORD`,
     `AGENT_TENANT_KEYS`, `CITEDESK_ARTIFACT_KEY`, and optional
     `VAULTOPS_STRIPE_RESTRICTED_KEY` exclusively through Secret Manager secret
     IDs populated out-of-band, with zero plaintext secrets in `.tf` files.
   - Document explicitly in `infra/cloudrun-postgres17/README.md` and
     `outputs.tf` that applying Terraform provisions infrastructure only and
     does not clear M4 or M5 without signed owner operational evidence and
     distinct reviewer signoff.

2. **M4 Field-Evidence Collector CLI (`scripts/collect_m4_evidence.py`)**:
   - Provide a pure Python stdlib CLI (`--evidence-dir <path> --json`) and
     importable `collect_evidence_inventory(evidence_dir, required_gates=None)`
     function aligned with the canonical 5 required and 2 conditional M4 gates
     from `scripts/audit_m4_field_evidence_contract.py`.
   - Reject missing required gates, symlinks (`symlink_violation`), non-regular
     files, non-`0600` permissions (`permission_violation`), and files exceeding
     `8 MiB` (`size_limit_violation`) fail-closed with exit code `1`.
   - Compute deterministic SHA-256 digests for valid mode-`0600` artifacts while
     always emitting `"m4_field_gate_cleared": false`, preserving the strict
     separation between local custody inventory and external cryptographic
     verification in `scripts/verify_m4_field_evidence_packet.py`.

## Consequences

Operators gain a repeatable, secret-free GCP staging Terraform kit and a
fail-closed M4 evidence inventory CLI that catches missing gates and custody
permission errors before signing. Neither component weakens hosted `503` holds,
fabricates external approvals, or alters existing runtime routes or the
canonical Ed25519 M4 verifier.
