"""Allow source-family withdrawal to purge ForgeProof bundles."""

from alembic import op


revision = "b51e903a6df2"
down_revision = "a3506e12c98f"
branch_labels = None
depends_on = None


def _install_postgresql(*, allow_family_withdrawal: bool) -> None:
    family_check = """
                SELECT EXISTS (
                    SELECT 1 FROM source_family_withdrawals AS family_withdrawal
                    WHERE family_withdrawal.tenant_id = OLD.tenant_id
                      AND family_withdrawal.source_family_id =
                          OLD.payload_json::jsonb ->> 'source_family_id'
                ) INTO family_withdrawn;
""" if allow_family_withdrawal else ""
    family_reason = (
        "WHEN family_withdrawn THEN 'source_family_withdrawn' "
        if allow_family_withdrawal else ""
    )
    family_allowed = " OR family_withdrawn" if allow_family_withdrawal else ""
    op.execute(
        f'''CREATE OR REPLACE FUNCTION protect_forgeproof_bundle() RETURNS trigger AS $$
        DECLARE
            grant_withdrawn boolean := false;
            family_withdrawn boolean := false;
            retention_expired boolean := false;
            purge_reason text;
        BEGIN
            IF TG_TABLE_NAME = 'forgeproof_bundle_tombstones' THEN
                RAISE EXCEPTION 'ForgeProof bundle tombstones are immutable';
            END IF;
            IF TG_OP = 'UPDATE' THEN
                IF OLD.retention_until IS NULL
                   AND NEW.retention_until IS NOT NULL
                   AND NEW.tenant_id IS NOT DISTINCT FROM OLD.tenant_id
                   AND NEW.bundle_id IS NOT DISTINCT FROM OLD.bundle_id
                   AND NEW.task_id IS NOT DISTINCT FROM OLD.task_id
                   AND NEW.verified IS NOT DISTINCT FROM OLD.verified
                   AND NEW.proof_sha256 IS NOT DISTINCT FROM OLD.proof_sha256
                   AND NEW.created_at IS NOT DISTINCT FROM OLD.created_at
                   AND NEW.payload_json IS NOT DISTINCT FROM OLD.payload_json THEN
                    RETURN NEW;
                END IF;
                RAISE EXCEPTION 'ForgeProof bundles are immutable except for initial retention assignment';
            END IF;
            IF OLD.retention_until IS NOT NULL THEN
                BEGIN
                    retention_expired := OLD.retention_until::timestamptz <= statement_timestamp();
                EXCEPTION WHEN others THEN
                    retention_expired := false;
                END;
            END IF;
            SELECT EXISTS (
                SELECT 1
                FROM jsonb_array_elements(
                    COALESCE(OLD.payload_json::jsonb -> 'purpose_grant_bindings', '[]'::jsonb)
                ) AS binding
                JOIN purpose_consent_grants AS grant_record
                  ON grant_record.tenant_id = OLD.tenant_id
                 AND grant_record.grant_id = binding.value ->> 'grant_id'
                 AND grant_record.purpose = binding.value ->> 'purpose'
                 AND grant_record.source_ref = binding.value ->> 'source_ref'
                 AND grant_record.source_sha256 = binding.value ->> 'source_sha256'
                JOIN purpose_consent_withdrawals AS withdrawal
                  ON withdrawal.tenant_id = OLD.tenant_id
                 AND withdrawal.grant_id = grant_record.grant_id
                WHERE grant_record.purpose IN ('evaluation', 'retention')
            ) INTO grant_withdrawn;
            {family_check}
            IF NOT retention_expired AND NOT grant_withdrawn{family_allowed} THEN
                RAISE EXCEPTION 'ForgeProof bundle is not retention-eligible or revoked';
            END IF;
            purge_reason := CASE {family_reason}
                WHEN grant_withdrawn THEN 'purpose_grant_withdrawn'
                ELSE 'retention_expired' END;
            INSERT INTO forgeproof_bundle_tombstones
                (tenant_id, bundle_id, proof_sha256, source_family_id, purge_reason, purged_at)
            VALUES (
                OLD.tenant_id, OLD.bundle_id, OLD.proof_sha256,
                OLD.payload_json::jsonb ->> 'source_family_id', purge_reason,
                clock_timestamp()::text
            ) ON CONFLICT (tenant_id, bundle_id) DO NOTHING;
            RETURN OLD;
        END;
        $$ LANGUAGE plpgsql'''
    )


def _install_sqlite(*, allow_family_withdrawal: bool) -> None:
    op.execute('DROP TRIGGER IF EXISTS "forgeproof_bundles_retention_delete"')
    op.execute('DROP TRIGGER IF EXISTS "forgeproof_bundles_tombstone_after_delete"')
    family_allowed = """
              AND NOT EXISTS (
                  SELECT 1 FROM source_family_withdrawals AS family_withdrawal
                  WHERE family_withdrawal.tenant_id = OLD.tenant_id
                    AND family_withdrawal.source_family_id =
                        json_extract(OLD.payload_json, '$.source_family_id')
              )
""" if allow_family_withdrawal else ""
    family_reason = """
                    CASE WHEN EXISTS (
                              SELECT 1 FROM source_family_withdrawals AS family_withdrawal
                              WHERE family_withdrawal.tenant_id = OLD.tenant_id
                                AND family_withdrawal.source_family_id =
                                    json_extract(OLD.payload_json, '$.source_family_id')
                          ) THEN 'source_family_withdrawn'
                         WHEN EXISTS (
""" if allow_family_withdrawal else "                    CASE WHEN EXISTS (\n"
    op.execute(
        f'''CREATE TRIGGER "forgeproof_bundles_retention_delete"
        BEFORE DELETE ON "forgeproof_bundles"
        WHEN (OLD.retention_until IS NULL OR
              julianday(OLD.retention_until) IS NULL OR
              julianday(OLD.retention_until) > julianday('now'))
          AND NOT EXISTS (
              SELECT 1
              FROM json_each(OLD.payload_json, '$.purpose_grant_bindings') AS binding
              JOIN purpose_consent_grants AS grant_record
                ON grant_record.tenant_id = OLD.tenant_id
               AND grant_record.grant_id = json_extract(binding.value, '$.grant_id')
               AND grant_record.purpose = json_extract(binding.value, '$.purpose')
               AND grant_record.source_ref = json_extract(binding.value, '$.source_ref')
               AND grant_record.source_sha256 = json_extract(binding.value, '$.source_sha256')
              JOIN purpose_consent_withdrawals AS withdrawal
                ON withdrawal.tenant_id = OLD.tenant_id
               AND withdrawal.grant_id = grant_record.grant_id
             WHERE grant_record.purpose IN ('evaluation', 'retention')
          )
          {family_allowed}
        BEGIN SELECT RAISE(ABORT, 'ForgeProof bundle is not retention-eligible'); END'''
    )
    op.execute(
        f'''CREATE TRIGGER "forgeproof_bundles_tombstone_after_delete"
        AFTER DELETE ON "forgeproof_bundles"
        BEGIN
            INSERT OR IGNORE INTO forgeproof_bundle_tombstones
                (tenant_id, bundle_id, proof_sha256, source_family_id, purge_reason, purged_at)
            VALUES (
                OLD.tenant_id, OLD.bundle_id, OLD.proof_sha256,
                json_extract(OLD.payload_json, '$.source_family_id'),
                {family_reason}
                              SELECT 1
                              FROM json_each(OLD.payload_json, '$.purpose_grant_bindings') AS binding
                              JOIN purpose_consent_grants AS grant_record
                                ON grant_record.tenant_id = OLD.tenant_id
                               AND grant_record.grant_id = json_extract(binding.value, '$.grant_id')
                               AND grant_record.purpose = json_extract(binding.value, '$.purpose')
                               AND grant_record.source_ref = json_extract(binding.value, '$.source_ref')
                               AND grant_record.source_sha256 = json_extract(binding.value, '$.source_sha256')
                              JOIN purpose_consent_withdrawals AS withdrawal
                                ON withdrawal.tenant_id = OLD.tenant_id
                               AND withdrawal.grant_id = grant_record.grant_id
                              WHERE grant_record.purpose IN ('evaluation', 'retention')
                          ) THEN 'purpose_grant_withdrawn'
                         WHEN OLD.retention_until IS NOT NULL
                              AND julianday(OLD.retention_until) <= julianday('now')
                         THEN 'retention_expired' ELSE 'purpose_grant_withdrawn' END,
                strftime('%Y-%m-%dT%H:%M:%f+00:00', 'now')
            );
        END'''
    )


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        _install_postgresql(allow_family_withdrawal=True)
    else:
        _install_sqlite(allow_family_withdrawal=True)


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        _install_postgresql(allow_family_withdrawal=False)
    else:
        _install_sqlite(allow_family_withdrawal=False)
