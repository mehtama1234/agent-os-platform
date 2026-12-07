"""Allow exact withdrawn grants to purge ForgeProof bundles immediately."""

from alembic import op
import sqlalchemy as sa


revision = "62fa9c1d4e80"
down_revision = "54a8bc7d1e30"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "forgeproof_bundle_tombstones",
        sa.Column(
            "purge_reason",
            sa.String(length=40),
            nullable=False,
            server_default="retention_expired",
        ),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            '''CREATE OR REPLACE FUNCTION protect_forgeproof_bundle() RETURNS trigger AS $$
            DECLARE
                grant_withdrawn boolean := false;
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
                IF NOT retention_expired AND NOT grant_withdrawn THEN
                    RAISE EXCEPTION 'ForgeProof bundle is not retention-eligible or grant-revoked';
                END IF;
                purge_reason := CASE WHEN grant_withdrawn
                    THEN 'purpose_grant_withdrawn' ELSE 'retention_expired' END;
                INSERT INTO forgeproof_bundle_tombstones
                    (tenant_id, bundle_id, proof_sha256, source_family_id, purge_reason, purged_at)
                VALUES (
                    OLD.tenant_id,
                    OLD.bundle_id,
                    OLD.proof_sha256,
                    OLD.payload_json::jsonb ->> 'source_family_id',
                    purge_reason,
                    clock_timestamp()::text
                )
                ON CONFLICT (tenant_id, bundle_id) DO NOTHING;
                RETURN OLD;
            END;
            $$ LANGUAGE plpgsql'''
        )
    else:
        op.execute('DROP TRIGGER IF EXISTS "forgeproof_bundles_retention_delete"')
        op.execute('DROP TRIGGER IF EXISTS "forgeproof_bundles_tombstone_after_delete"')
        op.execute(
            '''CREATE TRIGGER "forgeproof_bundles_retention_delete"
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
            BEGIN SELECT RAISE(ABORT, 'ForgeProof bundle is not retention-eligible or grant-revoked'); END'''
        )
        op.execute(
            '''CREATE TRIGGER "forgeproof_bundles_tombstone_after_delete"
            AFTER DELETE ON "forgeproof_bundles"
            BEGIN
                INSERT OR IGNORE INTO forgeproof_bundle_tombstones
                    (tenant_id, bundle_id, proof_sha256, source_family_id, purge_reason, purged_at)
                VALUES (
                    OLD.tenant_id,
                    OLD.bundle_id,
                    OLD.proof_sha256,
                    json_extract(OLD.payload_json, '$.source_family_id'),
                    CASE WHEN EXISTS (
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


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            '''CREATE OR REPLACE FUNCTION protect_forgeproof_bundle() RETURNS trigger AS $$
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
                IF OLD.retention_until IS NULL
                   OR OLD.retention_until::timestamptz > statement_timestamp() THEN
                    RAISE EXCEPTION 'ForgeProof bundle is not retention-eligible';
                END IF;
                INSERT INTO forgeproof_bundle_tombstones
                    (tenant_id, bundle_id, proof_sha256, source_family_id, purge_reason, purged_at)
                VALUES (OLD.tenant_id, OLD.bundle_id, OLD.proof_sha256,
                    OLD.payload_json::jsonb ->> 'source_family_id', 'retention_expired', clock_timestamp()::text)
                ON CONFLICT (tenant_id, bundle_id) DO NOTHING;
                RETURN OLD;
            END;
            $$ LANGUAGE plpgsql'''
        )
    else:
        op.execute('DROP TRIGGER IF EXISTS "forgeproof_bundles_retention_delete"')
        op.execute('DROP TRIGGER IF EXISTS "forgeproof_bundles_tombstone_after_delete"')
        op.execute(
            '''CREATE TRIGGER "forgeproof_bundles_retention_delete"
            BEFORE DELETE ON "forgeproof_bundles"
            WHEN OLD.retention_until IS NULL OR
                 julianday(OLD.retention_until) IS NULL OR
                 julianday(OLD.retention_until) > julianday('now')
            BEGIN SELECT RAISE(ABORT, 'ForgeProof bundle is not retention-eligible'); END'''
        )
        op.execute(
            '''CREATE TRIGGER "forgeproof_bundles_tombstone_after_delete"
            AFTER DELETE ON "forgeproof_bundles"
            BEGIN
                INSERT OR IGNORE INTO forgeproof_bundle_tombstones
                    (tenant_id, bundle_id, proof_sha256, source_family_id, purge_reason, purged_at)
                VALUES (OLD.tenant_id, OLD.bundle_id, OLD.proof_sha256,
                    json_extract(OLD.payload_json, '$.source_family_id'), 'retention_expired',
                    strftime('%Y-%m-%dT%H:%M:%f+00:00', 'now'));
            END'''
        )
    op.drop_column("forgeproof_bundle_tombstones", "purge_reason")
