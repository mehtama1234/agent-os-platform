# Tenant database offboarding

This procedure removes one tenant's rows from every modeled tenant-scoped table
in the shared PostgreSQL database. It is an irreversible database operation,
not proof of complete data erasure. It does not revoke credentials, stop the
service, delete provider/checkpoint copies, expire backups, or remove logs and
exports.

## Preconditions

1. The account owner has approved offboarding and resolved legal holds and
   retention duties. Export any audit evidence that the agreement requires
   retaining.
2. Revoke the tenant's API/operator credentials in the secret manager and stop
   every API and worker that can write to the shared database. Keep all tenant
   writers stopped through the operation.
3. Create and restore-verify the recovery backup according to the
   [PostgreSQL rehearsal](SELF-HOSTED-COMPOSE-AND-RENDER.md#postgresql-backup-and-restore-rehearsal).
4. Supply a short-lived PostgreSQL superuser URL through
   `OFFBOARD_ADMIN_DATABASE_URL`. Never place this URL in the API's environment.

## Dry run and apply

Run a dry run first:

```sh
python3 -m scripts.offboard_tenant --database agent_os --tenant partner-one
```

The JSON report lists candidate row counts by table and a digest over the table
counts. It returns no row IDs or source payloads. Review the report in the
protected operations record. If the schema contains any table that is not in
the current application metadata, or is missing a modeled table, the command
fails closed.

Only after the preconditions and counts are reviewed, repeat the exact tenant
and database with the required apply attestations:

```sh
python3 -m scripts.offboard_tenant \
  --database agent_os \
  --tenant partner-one \
  --apply \
  --confirm-tenant partner-one \
  --writers-stopped \
  --recovery-backup-verified
```

Apply deletes rows from every discovered tenant-scoped table in one database
transaction, in foreign-key dependency order, and verifies zero rows remain for
that tenant before commit. The command temporarily disables only the known
immutable delete guards on purpose grants/withdrawals, training invalidations,
trajectory integrity receipts, and CiteDesk evidence; it restores and verifies
those guards before committing. Any failure rolls the transaction back.

## Closeout evidence and limits

Store the dry-run and apply reports, deployment revision, approver, writer-stop
window, and backup reference in the protected operations record. The report
sets `external_cleanup_verified` to `false` intentionally. Separately revoke
credentials and provider keys, request provider/checkpoint deletion, expire or
delete backups under the agreed schedule, purge external exports/logs/object
stores, and retain the corresponding receipts. Do not describe offboarding as
complete until every external location in the agreement has its own verified
outcome. The command does not disable tenant-specific tables in providers or
delete the tenant from secret/configuration maps.
