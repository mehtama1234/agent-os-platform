"""Add tenant-scoped ForgeProof bundle expiry and deletion tombstones."""

from alembic import op
import sqlalchemy as sa


revision = "74a1f0b9d2ce"
down_revision = "df3a6b2e8c41"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "forgeproof_bundles",
        sa.Column("retention_until", sa.String(length=40), nullable=True),
    )
    op.create_index(
        "ix_forgeproof_bundles_retention",
        "forgeproof_bundles",
        ["tenant_id", "retention_until"],
    )
    op.create_table(
        "forgeproof_bundle_tombstones",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("bundle_id", sa.String(length=32), nullable=False),
        sa.Column("proof_sha256", sa.String(length=64), nullable=False),
        sa.Column("purged_at", sa.String(length=40), nullable=False),
        sa.PrimaryKeyConstraint("tenant_id", "bundle_id"),
    )

    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            'ALTER TABLE "forgeproof_bundle_tombstones" '
            "ENABLE ROW LEVEL SECURITY"
        )
        op.execute(
            'ALTER TABLE "forgeproof_bundle_tombstones" '
            "FORCE ROW LEVEL SECURITY"
        )
        op.execute(
            'CREATE POLICY tenant_isolation ON "forgeproof_bundle_tombstones" '
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )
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
        op.execute(
            '''CREATE TRIGGER "forgeproof_bundles_immutable_update"
            BEFORE UPDATE ON "forgeproof_bundles"
            FOR EACH ROW EXECUTE FUNCTION protect_forgeproof_bundle()'''
        )
        op.execute(
            '''CREATE TRIGGER "forgeproof_bundles_retention_delete"
            BEFORE DELETE ON "forgeproof_bundles"
            FOR EACH ROW EXECUTE FUNCTION protect_forgeproof_bundle()'''
        )
        for action in ("update", "delete"):
            op.execute(
                f'''CREATE TRIGGER "forgeproof_bundle_tombstones_immutable_{action}"
                BEFORE {action.upper()} ON "forgeproof_bundle_tombstones"
                FOR EACH ROW EXECUTE FUNCTION protect_forgeproof_bundle()'''
            )
    else:
        op.execute(
            '''CREATE TRIGGER "forgeproof_bundles_immutable_update"
            BEFORE UPDATE ON "forgeproof_bundles"
            WHEN OLD.retention_until IS NOT NULL OR NEW.retention_until IS NULL OR
                 NEW.tenant_id != OLD.tenant_id OR NEW.bundle_id != OLD.bundle_id OR
                 NEW.task_id != OLD.task_id OR NEW.verified != OLD.verified OR
                 NEW.proof_sha256 != OLD.proof_sha256 OR NEW.created_at != OLD.created_at OR
                 NEW.payload_json != OLD.payload_json
            BEGIN SELECT RAISE(ABORT, 'ForgeProof bundles are immutable'); END'''
        )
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
                    (tenant_id, bundle_id, proof_sha256, purged_at)
                VALUES (OLD.tenant_id, OLD.bundle_id, OLD.proof_sha256,
                    strftime('%Y-%m-%dT%H:%M:%f+00:00', 'now'));
            END'''
        )
        for action in ("update", "delete"):
            op.execute(
                f'''CREATE TRIGGER "forgeproof_bundle_tombstones_immutable_{action}"
                BEFORE {action.upper()} ON "forgeproof_bundle_tombstones"
                BEGIN SELECT RAISE(ABORT, 'ForgeProof bundle tombstones are immutable'); END'''
            )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        for name, table in (
            ("forgeproof_bundle_tombstones_immutable_update", "forgeproof_bundle_tombstones"),
            ("forgeproof_bundle_tombstones_immutable_delete", "forgeproof_bundle_tombstones"),
            ("forgeproof_bundles_immutable_update", "forgeproof_bundles"),
            ("forgeproof_bundles_retention_delete", "forgeproof_bundles"),
        ):
            op.execute(f'DROP TRIGGER IF EXISTS "{name}" ON "{table}"')
        op.execute('DROP POLICY IF EXISTS tenant_isolation ON "forgeproof_bundle_tombstones"')
        op.execute("DROP FUNCTION IF EXISTS protect_forgeproof_bundle()")
    else:
        for name in (
            "forgeproof_bundle_tombstones_immutable_update",
            "forgeproof_bundle_tombstones_immutable_delete",
            "forgeproof_bundles_immutable_update",
            "forgeproof_bundles_retention_delete",
            "forgeproof_bundles_tombstone_after_delete",
        ):
            op.execute(f'DROP TRIGGER IF EXISTS "{name}"')
    op.drop_table("forgeproof_bundle_tombstones")
    op.drop_index("ix_forgeproof_bundles_retention", table_name="forgeproof_bundles")
    op.drop_column("forgeproof_bundles", "retention_until")
