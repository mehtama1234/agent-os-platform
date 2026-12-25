# Pilot Deployment: Compose and Render

The API and React console share one container image. The image runs as UID 10001, serves `/` from the built console, exposes liveness at `/healthz` and database readiness at `/readyz`, and contains no credentials. Compose and Render build the same Dockerfile; both use the same Alembic migration script.

## Local PostgreSQL pilot

1. Copy `.env.example` to `.env`. Replace every placeholder with a different URL-safe secret. Keep `.env` out of source control.
2. Start PostgreSQL and wait for it to become healthy: `docker compose up -d db`.
3. Apply migrations and provision the restricted runtime database role: `docker compose --profile tools run --rm migrate`.
4. Start the API and console: `docker compose up -d api`.
5. Check `http://127.0.0.1:8787/readyz` and open `http://127.0.0.1:8787/`.

The database has no published host port. The migration role owns the schema and grants access to a separate role with `NOSUPERUSER`, `NOBYPASSRLS`, `NOINHERIT`, and no role memberships. The migration runner fails if the runtime role owns the database, a schema object, or a function; the runtime role cannot create in `public` or modify `alembic_version`. The API receives only its restricted `DATABASE_URL`; migration credentials are confined to the one-shot migration container. After a schema change, run step 3 before step 4.

To review a fresh PostgreSQL schema script without connecting to a database,
run `alembic -x offline_dialect=postgresql upgrade head --sql`. This renders
PostgreSQL-specific DDL, including RLS statements, but does not execute or
qualify it. It assumes a fresh database; apply migrations online against the
actual database using step 3.

### VaultOps refund stop control

`GET /v1/vaultops/writes/kill-switch` returns the tenant's current dispatch state and recent audit events. Any named tenant operator can stop new refund dispatch with `PUT /v1/vaultops/writes/kill-switch`, setting `disabled` to `true` and supplying a reason. Re-enabling requires an operator named in that tenant's `VAULTOPS_RELEASE_OPERATORS` mapping. The durable state and audit events are tenant isolated by PostgreSQL RLS. While stopped, new refund dispatch and outbox retries are held, while provider readback remains available; a provider request already submitted may finish.

The optional `VAULTOPS_STRIPE_RESTRICTED_KEY` configures the bounded Stripe refund adapter in staging or production. Store only an operator-created restricted key with the minimum Stripe refund read/write permissions in the deployment secret manager. The adapter uses Stripe's official API host, sends the ledger idempotency key in the `Idempotency-Key` header and refund metadata, and bounds response size and charge-scoped pagination. It currently accepts USD only because VaultOps stores refund amounts in cents. Do not set this variable in development; startup rejects it there. Adapter configuration alone does not qualify live writes: `hosted_write_qualified` remains false until the account owner and operator complete provider verification and record the deployed account's actual readback/idempotency evidence. Until that qualification is reviewed in a release, write and recovery routes remain at 503 and status summaries make no provider calls.

### Model and learning stop control

`GET /v1/rl/kill-switch` returns the tenant's model/learning stop state and recent operator audit events. Any named tenant operator may stop new training with `PUT /v1/rl/kill-switch`, setting `disabled` to `true` and supplying a reason. Only a tenant operator named in `VAULTOPS_RELEASE_OPERATORS` may resume it. The state and append-only audit events are tenant isolated by PostgreSQL RLS. New model jobs are rejected while stopped; active fresh-rollout training checks the control between completed producer results and will not publish a checkpoint when the stop is active. A provider/sampler request already in flight may finish. This stop control does not revoke data consent or replace source revocation and deletion workflows.

### Service SLO thresholds

`PILOT_SLO_THRESHOLDS` is an optional JSON map keyed by configured tenant ID. Each tenant may set one or more of `max_server_error_rate` (0–1), `max_mean_duration_ms` (positive milliseconds), `max_metric_age_minutes` (1–1,440), `max_import_age_seconds` (positive seconds), `max_review_queue_depth` (0–10,000,000), and `max_oldest_review_age_seconds` (positive seconds). Agree thresholds with the tenant before configuring them; no universal defaults are invented. A successful `/v1/vaultops/shadow/reconcile` records the two export times, unresolved review count, and oldest unresolved source-record age in a tenant-scoped RLS table. Raw rows, IDs, and source text are not copied into this operational record. The latest snapshot is replaced on the next reconciliation and removed by the telemetry retention worker after 30 days; if it expires, configured freshness limits alert on missing metrics. `/v1/platform/slo` reports current import and queue metrics with `alert_evaluation` and `alert_delivery` state. Metrics are `null` before the first successful reconciliation, which fires any configured freshness/queue threshold until evidence arrives. To send transitions, configure `PILOT_SLO_ALERT_WEBHOOKS` as a JSON tenant map with an HTTPS `url` and an independent `secret` of 32–512 characters, supplied by the approved tenant incident receiver. The hosted worker checks every minute, places only tenant ID, state, timestamp, and bounded violation values in the durable RLS-protected outbox, and sends canonical JSON with `X-AgentOS-Signature: sha256=<HMAC-SHA256>` and an `Idempotency-Key`. It emits firing/resolved transitions, retries failures from 15 seconds up to one hour, and stores only a status/error code. Successfully delivered events are removed after 30 days; unresolved events remain queued for retry and operator review. Receiver implementations must verify the signature and deduplicate by idempotency key. Webhook delivery is at least once; it does not prove a human on-call response. Record the named on-call owner and rehearse firing, resolution, receiver failure/retry, kill, incident, restore, and deletion procedures before enabling a tenant.

### PostgreSQL backup and restore rehearsal

Run `scripts/verify_postgres_backup.py` from an operations host with PostgreSQL client tools installed. It writes a mode-0600 custom-format `pg_dump` archive, restores it into a uniquely named scratch database on the same cluster, and drops that database on every exit path. Supply a source URL whose role can read the full tenant dataset despite forced RLS (normally a dedicated `BYPASSRLS` backup role), an admin URL whose role can create/drop the scratch database, revoke database access, and terminate scratch sessions (normally a database superuser), the restricted runtime application URL, and at least two tenant IDs with persisted records. Keep backup/admin identities separate from the runtime role. All three URLs must target the same source database before restore. Use a protected secret source and never put real URLs in shell history or logs. Archive and optional manifest outputs must be new files outside the repository. The manifest is created mode `0600` only after a successful restore and scratch cleanup; it binds archive name/size/SHA-256 to the sanitized per-tenant fingerprint and quarantine result. It contains tenant IDs and digests, so preserve both artifacts in encrypted, access-controlled storage under the approved retention policy. The script intentionally does not upload or delete backups.

Example with URLs supplied by a secret manager as environment variables:

```sh
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
python3 -m scripts.verify_postgres_backup \
  --source-url "$PILOT_MIGRATION_DATABASE_URL" \
  --admin-url "$PILOT_BACKUP_ADMIN_URL" \
  --application-url "$PILOT_DATABASE_URL" \
  --tenant "$RECOVERY_TENANT_A" \
  --tenant "$RECOVERY_TENANT_B" \
  --output "/secure-backups/agent-os-$STAMP.dump" \
  --manifest-out "/secure-backups/agent-os-$STAMP.manifest.json"
```

The verifier exports one repeatable PostgreSQL snapshot for source fingerprinting and `pg_dump`, and holds access-share locks to prevent concurrent DDL without pausing row writes. It compares canonical row counts and digests for every tenant-owned shared application table without printing row contents, checks that the Alembic revision matches this checkout, verifies forced PostgreSQL RLS and the restricted runtime role, then checks tenant isolation and application startup against the restored scratch database. Table ACLs are preserved so the runtime-role check exercises the restored permissions. The CI rehearsal uses only synthetic records across product/plane stores. The archive still contains the complete source database and must be handled as sensitive data.

After the account owner stores the archive and recovery manifest, record a protected custody attestation. This command rechecks the manifest's archive SHA-256 and size, stores only a digest of the storage locator, and requires explicit owner attestations for encryption at rest, access review, and a timezone-aware retention deadline:

```sh
python3 -m scripts.register_recovery_manifest_custody \
  --archive "/secure-backups/agent-os-$STAMP.dump" \
  --manifest "/secure-backups/agent-os-$STAMP.manifest.json" \
  --owner-id "$RECOVERY_OWNER_ID" \
  --storage-reference-sha256 "$RECOVERY_STORAGE_REF_SHA256" \
  --retention-until "$RECOVERY_RETENTION_UNTIL" \
  --encrypted-at-rest-confirmed \
  --access-control-reviewed \
  --custody-out "/secure-backups/agent-os-$STAMP.custody.json"
```

Keep the custody file mode `0600` outside the repository with the protected archive. Its status is `owner_attested`; the script cannot inspect remote storage encryption, ACLs, legal retention, independent custody, or deletion and continues to report external-copy deletion as `not_verified`.

Success means the source digests match the restored per-tenant state, the app role can read its own data and pass the startup schema/readiness checks, cross-tenant reads and writes are denied, the archive checksum and size are recorded, and the scratch database was dropped. A verification or restore failure returns nonzero; if cleanup fails, the error names the scratch database for operator cleanup. The script ignores ambient `PG*` connection variables and derives credentials and TLS settings from the supplied URLs. This validates logical backup/restore on the selected PostgreSQL version; it does not validate point-in-time recovery, cross-region disaster recovery, hosted-provider backup controls, external provider state, or offsite archive custody. A failed restore must be treated as a release blocker until the cause is resolved and the rehearsal passes.

## Render target

`render.yaml` defines a paid Docker API service, a paid Docker exact-token capture shim service, and a PostgreSQL 17 database. It disables automatic deploys so the image can be released after migration review. Render provides public HTTPS endpoints and probes `/readyz` on each service.

The blueprint also defines `agent-os-tito-shim`, a separately authenticated HTTPS service that adapts the native vLLM exact-token endpoint. It uses the same application database role and the `tito_provider_calls` table under PostgreSQL RLS. The shim records an input hash before dispatch, persists the exact normalized response before returning success, replays only stored successes, and never redispatches a pending/ambiguous request. Configure `TITO_SHIM_OPERATOR_KEYS` as a JSON map from named operator IDs to independent tokens of at least 32 characters. Operators can inspect a call with `GET /v1/operator/provider-calls/{tenant_id}/{request_id}` using `Authorization: Bearer <operator-token>` and `X-Operator-ID: <name>`. The response contains status, input hash, timestamps, prior resolution metadata, and any review digest/disposition; it never returns the prompt or sampled output. For confirmed unresolved calls, `POST /v1/operator/provider-calls/{tenant_id}/{request_id}/abandon` with `{"reason":"..."}` records the first operator, reason, and resolution time, clears any response payload, and creates an `abandoned` tombstone. Calls still marked `dispatching` can be abandoned only after 15 minutes; fresh dispatches and succeeded calls cannot be abandoned. A different named operator then reviews the source evidence in approved custody and posts its SHA-256 digest with disposition `provider_not_dispatched` or `provider_copy_deleted` to `POST /v1/operator/provider-calls/{tenant_id}/{request_id}/review`. This records a one-time local review and lets the next idempotent grant-withdrawal retry clear its pending completion. `external_deletion_verified` remains false: neither the review digest nor disposition proves provider-side deletion. Abandonment never authorizes replay; start a new run/request identity only after the incident owner has reviewed provider-side evidence and approved it. The background retention worker clears cached generated output after the tenant-specific period in `TITO_PROVIDER_RETENTION_DAYS`, leaving only a no-resample tombstone. Configure retention from the tenant's agreement before sending customer data; tenant deletion must revoke credentials first and remove provider-call rows with its other retained data.

The API applies a 16 MiB raw-body cap before parsing the six exact-token capture and completion JSON endpoints, `/v1/rl/jobs`, and CiteDesk query, policy, verification, and persisted-evidence snapshot endpoints. The shim applies its 2 MiB cap to `/v1/completions` before JSON parsing. Both services return `413` with `Cache-Control: no-store`. For a self-hosted reverse proxy, configure its request-body limit at or below the corresponding application limit so it does not buffer a larger body first. The application limits do not establish Render edge buffering limits; retain provider/platform documentation or owner verification as a separate M4 readiness item.

### Tenant credential provisioning

Generate a tenant credential bundle outside the repository with `python3 scripts/provision_tenant.py --tenant-id partner-one --operator Coordinator --operator Reviewer --operator FinanceOwner --operator PartnerOwner --release-operator Coordinator --cohort-source-owner PartnerOwner --output /secure/pilot-secrets/partner-one.json`. The command creates unique 32-byte URL-safe credentials, requires a named release operator, refuses to overwrite files, sets mode 0600, and prints no tokens. Use `scripts.prepare_tenant_secret_config` below to merge the tenant keys and named release, source-coverage, reviewer, and finance-adjudicator roles into the approved maps. Set `AGENT_PURPOSE_GRANTORS` for a tenant only after the partner's data authority has been recorded; its names must match entries in `AGENT_TENANT_KEYS`. That mapping authorizes grant ledger writes, but it does not establish legal authority or enable hosted data routes. Upload the generated maps through the deployment secret manager, validate hosted configuration, then securely delete the temporary files. These helpers do not provision a tenant in Render or replace secret-store access control.

To avoid hand-editing role maps, prepare an offline JSON payload for the supported role-map variables. For an initial tenant, omit `--existing-config`; for subsequent tenants, provide a protected JSON file containing the current values of `AGENT_TENANT_KEYS`, `VAULTOPS_RELEASE_OPERATORS`, `VAULTOPS_COHORT_SOURCE_OWNERS`, `VAULTOPS_STUDY_REVIEWERS`, `VAULTOPS_FINANCE_ADJUDICATORS`, and `AGENT_PURPOSE_GRANTORS`:

```sh
python3 -m scripts.prepare_tenant_secret_config \
  --tenant-credentials /secure/pilot-secrets/partner-one.json \
  --existing-config /secure/pilot-secrets/role-maps.json \
  --reviewer Reviewer \
  --finance-adjudicator FinanceOwner \
  --output /secure/pilot-secrets/role-maps-next.json
```

The command validates unique credentials, provisioned role identities, and separation between routing reviewers, finance adjudicators, and source-coverage owners. It writes a new mode-0600 file and never prints tokens or overwrites the existing config. Upload the result through the approved secret-manager process, merge it with unrelated service secrets there, and securely remove the temporary local files. Purpose-grantor entries for a new tenant are intentionally omitted until the partner authority record is approved; the command does not create hosted tenants or call a secret manager.

Before the first deploy, configure these service values in Render:

- `APP_DATABASE_PASSWORD`: unique URL-safe secret with at least 32 characters.
- `DATABASE_URL`: Render's internal host/database with username `agent_os_app` and the same password. Use the `postgresql+asyncpg` scheme. Set the app role password to the `APP_DATABASE_PASSWORD` value.
- `AGENT_TENANT_KEYS`: real tenant/operator credentials; use distinct values of at least 24 characters.
- `VAULTOPS_STUDY_REVIEWERS`, `VAULTOPS_COHORT_SOURCE_OWNERS`, and `VAULTOPS_RELEASE_OPERATORS`: approved tenant role mappings. Configure a distinct source owner before expecting a hosted study to seal.
- `AGENT_PURPOSE_GRANTORS`: tenant-to-named-operator mapping for creating and withdrawing source-bound purpose grants; use only after recording partner authority.
- `CITEDESK_ARTIFACT_KEY`: URL-safe base64 encoding of a random 32-byte key for AES-256-GCM encryption of retained CiteDesk source snapshots and citation receipts. Generate it outside the repo, store it in the secret manager, back it up under the same access and recovery policy as the database, and keep it stable while ciphertext exists. Without the key, evidence creation and reads fail closed, while tenant-local purge and expiry/inactive-grant cleanup remain available and report encryption unavailable. Losing the key makes retained artifact payloads unrecoverable; keyless cleanup still does not delete backups or external copies. The example file leaves this unset.
- `PILOT_SLO_THRESHOLDS`: optional tenant-specific alert limits agreed with pilot owners.
- `PILOT_SLO_ALERT_WEBHOOKS`: optional tenant-specific HTTPS incident receiver and HMAC signing secret; configure only with the approved receiver's values.
- `FORGEPROOF_RETENTION_DAYS`: explicit tenant-ID-to-days map for ForgeProof bundles, read by the owner purge command. Set only after agreeing the artifact horizon with the tenant owner.
- `PRODUCT_ARTIFACT_RETENTION_DAYS`: optional explicit tenant-ID-to-days map used for new Closed-Loop/Fast-Loop artifacts. For legacy records, pass the approved horizon to the owner purge with `--product-artifact-retention-days TENANT=DAYS`. Missing policies keep legacy rows in review and do not invent deadlines.
- `TITO_UPSTREAM_URL` and `TITO_UPSTREAM_API_KEY`: leave empty until a provider passes live exact-token qualification.
- For the API service, set `TITO_UPSTREAM_URL` to the shim's HTTPS URL and set `TITO_UPSTREAM_API_KEY` to the shared shim credential.
- For the shim service, set `DATABASE_URL` to the restricted `agent_os_app` URL; set `TITO_SHIM_API_KEY` to the same value as the API key; set `TITO_VLLM_UPSTREAM_URL` and required production `TITO_VLLM_API_KEY` from the pinned vLLM deployment; set `TITO_MODEL`, `TITO_TOKENIZER_REVISION`, and `TITO_SAMPLING_CHECKPOINT` to immutable identities; and set `TITO_PROVIDER_RETENTION_DAYS` to a JSON tenant-ID-to-days map agreed with each pilot owner.

`MIGRATION_DATABASE_URL` is bound to Render's PostgreSQL connection string and is available to the release migration command. The migration provisions the restricted app role and grants current schema access. The application launcher removes `MIGRATION_DATABASE_URL`, `APP_DATABASE_PASSWORD`, and `APP_DATABASE_ROLE` before execing Uvicorn. Confirm that the app `DATABASE_URL` uses `agent_os_app`; never copy the migration URL into it.

The Render blueprint is deployable configuration, not deployment evidence. Before calling the target pilot-ready, confirm the instance is serving HTTPS, run the live smoke command against its URL with a tenant credential, validate provider/sandbox gates independently, and complete a backup restore exercise. Current repo evidence does not include a Render account, provisioned database, live inference provider, or partner data.

### CiteDesk encrypted evidence lifecycle

Local/test CiteDesk evidence uses `POST /v1/citedesk/pilot/evidence/prepare` to compute the canonical source snapshot digest, then creates separate `evaluation` and `retention` purpose grants against that exact `source_ref` and digest. The authenticated, no-store prepare endpoint is available in staging/production to compute those grant inputs; it does not persist evidence or record purpose use (ADR-112). `POST /v1/citedesk/pilot/evidence` encrypts source text, claims, and grounding results with AES-256-GCM and tenant/evidence/version-bound associated data before writing the shared PostgreSQL row. `GET` requires the same grants to remain active. Tenant-authenticated `DELETE /evidence/{evidence_id}` and `POST /evidence/retention/purge` are available as no-store local cleanup controls (ADR-113), and leave digest-only tombstones. The retention purge deletes only evidence whose exact grants are inactive or whose bound deadline has expired. PostgreSQL RLS and SQLite repository filters scope every record by tenant. Evidence create/read remain held at 503. Local cleanup does not establish external agreement or deletion from provider systems, backups, logs, or exports.

The live smoke preflight checks that `AGENT_SANDBOX=modal`, Modal credentials, `MODAL_ENVIRONMENT`, `MODAL_APP`, and a SHA-256-pinned `MODAL_IMAGE_REF` are either all absent or consistently configured. A complete set is reported as `configured_unqualified`: the command does not execute hostile code, verify Modal account access, or qualify isolation, resource enforcement, or cleanup. Keep ForgeProof disabled in hosted environments until a separate live qualification run passes.
