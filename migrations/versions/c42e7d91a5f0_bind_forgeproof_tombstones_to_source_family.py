"""Bind ForgeProof retention tombstones to their source family."""

from alembic import op
import sqlalchemy as sa


revision = "c42e7d91a5f0"
down_revision = "b17e8c4d2a61"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "forgeproof_bundle_tombstones",
        sa.Column("source_family_id", sa.String(length=256), nullable=True),
    )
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
                    RAISE EXCEPTION 'ForgeProof bundle is immutable except for initial retention assignment';
                END IF;
                IF OLD.retention_until IS NULL
                   OR OLD.retention_until::timestamptz > statement_timestamp() THEN
                    RAISE EXCEPTION 'ForgeProof bundle is not retention-eligible';
                END IF;
                INSERT INTO forgeproof_bundle_tombstones
                    (tenant_id, bundle_id, proof_sha256, source_family_id, purged_at)
                VALUES (
                    OLD.tenant_id,
                    OLD.bundle_id,
                    OLD.proof_sha256,
                    OLD.payload_json::jsonb ->> 'source_family_id',
                    clock_timestamp()::text
                )
                ON CONFLICT (tenant_id, bundle_id) DO NOTHING;
                RETURN OLD;
            END;
            $$ LANGUAGE plpgsql'''
        )
    else:
        op.execute(
            'DROP TRIGGER IF EXISTS "forgeproof_bundles_tombstone_after_delete"'
        )
        op.execute(
            '''CREATE TRIGGER "forgeproof_bundles_tombstone_after_delete"
            AFTER DELETE ON "forgeproof_bundles"
            BEGIN
                INSERT OR IGNORE INTO forgeproof_bundle_tombstones
                    (tenant_id, bundle_id, proof_sha256, source_family_id, purged_at)
                VALUES (
                    OLD.tenant_id,
                    OLD.bundle_id,
                    OLD.proof_sha256,
                    json_extract(OLD.payload_json, '$.source_family_id'),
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
                    RAISE EXCEPTION 'ForgeProof bundle is immutable except for initial retention assignment';
                END IF;
                IF OLD.retention_until IS NULL
                   OR OLD.retention_until::timestamptz > statement_timestamp() THEN
                    RAISE EXCEPTION 'ForgeProof bundle is not retention-eligible';
                END IF;
                INSERT INTO forgeproof_bundle_tombstones
                    (tenant_id, bundle_id, proof_sha256, purged_at)
                VALUES (OLD.tenant_id, OLD.bundle_id, OLD.proof_sha256,
                    clock_timestamp()::text)
                ON CONFLICT (tenant_id, bundle_id) DO NOTHING;
                RETURN OLD;
            END;
            $$ LANGUAGE plpgsql'''
        )
    else:
        op.execute(
            'DROP TRIGGER IF EXISTS "forgeproof_bundles_tombstone_after_delete"'
        )
        op.execute(
            '''CREATE TRIGGER "forgeproof_bundles_tombstone_after_delete"
            AFTER DELETE ON "forgeproof_bundles"
            BEGIN
                INSERT OR IGNORE INTO forgeproof_bundle_tombstones
                    (tenant_id, bundle_id, proof_sha256, purged_at)
                VALUES (OLD.tenant_id, OLD.bundle_id, OLD.proof_sha256,
                    strftime('%Y-%m-%dT%H:%M:%f+00:00', 'now'));
            END'''
        )
    op.drop_column("forgeproof_bundle_tombstones", "source_family_id")
