# Cloud Staging IaC Kit: Cloud Run v2 + Cloud SQL PostgreSQL 17 (RLS)

This Terraform kit provisions a fail-closed GCP staging (or production) topology for Agent OS using **Cloud Run v2**, **Cloud SQL for PostgreSQL 17**, and **Google Secret Manager**.

> **Governance Boundary — Infrastructure Does NOT Clear M4 or M5**
>
> Applying this Terraform kit provisions cloud infrastructure only. It does **NOT** clear M4 field-readiness or M5 live-write qualification without:
> 1. Real owner operational evidence collected under mode `0600` custody outside the repository (`scripts/collect_m4_evidence.py`),
> 2. Cryptographic Ed25519 signatures from the required owner roles (`scripts/sign_m4_field_evidence_packet.py`), and
> 3. Distinct reviewer signoff verified offline by `scripts/verify_m4_field_evidence_packet.py`.

## Security Invariants Enforced by This Kit

- **Fail-closed environment (`AGENT_ENV = "staging"`)**: Defaults to `"staging"` (and rejects `"development"` or `"test"`), keeping hosted write/recovery holds active at `503` until qualification is reviewed.
- **Non-root container (`10001:10001`)**: Uses the repository Dockerfile running as UID/GID `10001:10001` with `/healthz` liveness and `/readyz` database readiness probes on port `8787`.
- **PostgreSQL 17 with TLS required (`require_ssl = true`)**: Enforces `POSTGRES_17`, `require_ssl = true`, `ssl_mode = "ENCRYPTED_ONLY"`, automated backups, and point-in-time recovery.
- **Strict role separation (`agent_os_migrator` vs. `agent_os_app`)**:
  - `agent_os_migrator` is granted only to the one-shot Cloud Run v2 migration job (`python -m scripts.db_migrate`).
  - `agent_os_app` is granted only to the Cloud Run v2 API service (`python scripts/run_api.py`). `scripts/db_migrate.py` enforces `NOSUPERUSER`, `NOBYPASSRLS`, `NOINHERIT`, zero role memberships, and forced PostgreSQL RLS on tenant tables.
  - `OFFBOARD_ADMIN_DATABASE_URL` is never mounted into the API service.
- **Zero plaintext secrets in Terraform**: All credentials (`DATABASE_URL`, `MIGRATION_DATABASE_URL`, `APP_DATABASE_PASSWORD`, `AGENT_TENANT_KEYS`, `CITEDESK_ARTIFACT_KEY`, and optional `VAULTOPS_STRIPE_RESTRICTED_KEY`) are referenced exclusively via Secret Manager secret IDs populated out-of-band.

## Provisioning Workflow

1. Create and populate the required Secret Manager secrets out-of-band (never commit `.tfvars` or secrets to Git):
   - `agent-os-database-url` (`postgresql+asyncpg://agent_os_app:...@/agent_os?host=/cloudsql/<INSTANCE_CONNECTION_NAME>`)
   - `agent-os-migration-database-url` (`postgresql://agent_os_migrator:...@/agent_os?host=/cloudsql/<INSTANCE_CONNECTION_NAME>`)
   - `agent-os-app-database-password`
   - `agent-os-migrator-database-password`
   - `agent-os-tenant-keys`
   - `agent-os-citedesk-artifact-key`
   - Optional: `agent-os-vaultops-stripe-restricted-key` (only when `enable_stripe_restricted_key = true`)
2. Initialize and apply Terraform:
   ```sh
   terraform init
   terraform plan -var="project_id=<PROJECT_ID>" -var="container_image=<DIGEST_PINNED_IMAGE>"
   terraform apply -var="project_id=<PROJECT_ID>" -var="container_image=<DIGEST_PINNED_IMAGE>"
   ```
3. Run the one-shot migration job before serving traffic:
   ```sh
   gcloud run jobs execute agent-os-pilot-migrate --region us-central1 --wait
   ```
4. Collect mode-0600 field evidence outside the repository and inventory it before signing:
   ```sh
   python3 -m scripts.collect_m4_evidence --evidence-dir /secure-evidence/m4 --json
   ```
5. Complete owner signing and distinct reviewer verification using `scripts/sign_m4_field_evidence_packet.py` and `scripts/verify_m4_field_evidence_packet.py`.
