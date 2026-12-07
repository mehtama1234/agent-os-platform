"""persist digest-bound TITO training source manifests and purge tombstones"""

from alembic import op
import sqlalchemy as sa


revision = "9c41b7e2d6a0"
down_revision = "6a31d8f4c2b0"
branch_labels = None
depends_on = None


TABLES = (
    "tito_training_source_ids",
    "tito_training_sources",
    "tito_training_source_tombstones",
)


def upgrade() -> None:
    op.create_table(
        "tito_training_source_ids",
        sa.Column("tenant_id", sa.String(length=256), nullable=False),
        sa.Column("manifest_id", sa.String(length=256), nullable=False),
        sa.Column("authorization_sha256", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.String(length=40), nullable=False),
        sa.CheckConstraint(
            "length(authorization_sha256) = 64",
            name="ck_tito_training_source_id_digest",
        ),
        sa.UniqueConstraint("tenant_id", "manifest_id", "authorization_sha256"),
        sa.PrimaryKeyConstraint("tenant_id", "manifest_id"),
    )
    op.create_table(
        "tito_training_sources",
        sa.Column("tenant_id", sa.String(length=256), nullable=False),
        sa.Column("manifest_id", sa.String(length=256), nullable=False),
        sa.Column("authorization_sha256", sa.String(length=64), nullable=False),
        sa.Column("manifest_json", sa.Text(), nullable=False),
        sa.Column("training_grant_id", sa.String(length=256), nullable=False),
        sa.Column("retention_grant_id", sa.String(length=256), nullable=False),
        sa.Column("retention_until", sa.String(length=40), nullable=False),
        sa.Column("created_at", sa.String(length=40), nullable=False),
        sa.CheckConstraint(
            "length(authorization_sha256) = 64",
            name="ck_tito_training_source_authorization_digest",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "manifest_id", "authorization_sha256"],
            [
                "tito_training_source_ids.tenant_id",
                "tito_training_source_ids.manifest_id",
                "tito_training_source_ids.authorization_sha256",
            ],
        ),
        sa.PrimaryKeyConstraint("tenant_id", "manifest_id"),
    )
    op.create_table(
        "tito_training_source_tombstones",
        sa.Column("tenant_id", sa.String(length=256), nullable=False),
        sa.Column("manifest_id", sa.String(length=256), nullable=False),
        sa.Column("authorization_sha256", sa.String(length=64), nullable=False),
        sa.Column("purge_reason", sa.String(length=64), nullable=False),
        sa.Column("purged_at", sa.String(length=40), nullable=False),
        sa.CheckConstraint(
            "length(authorization_sha256) = 64",
            name="ck_tito_training_source_tombstone_digest",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "manifest_id", "authorization_sha256"],
            [
                "tito_training_source_ids.tenant_id",
                "tito_training_source_ids.manifest_id",
                "tito_training_source_ids.authorization_sha256",
            ],
        ),
        sa.PrimaryKeyConstraint("tenant_id", "manifest_id"),
    )

    if op.get_bind().dialect.name == "postgresql":
        for table in TABLES:
            op.execute(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY')
            op.execute(f'ALTER TABLE "{table}" FORCE ROW LEVEL SECURITY')
            op.execute(
                f'CREATE POLICY tenant_isolation ON "{table}" '
                "USING (tenant_id = current_setting('app.tenant_id', true)) "
                "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
            )
        op.execute(
            """CREATE FUNCTION reject_tito_training_source_id_mutation() RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'TITO training source identities are permanent';
            END;
            $$ LANGUAGE plpgsql"""
        )
        op.execute(
            """CREATE FUNCTION reject_tito_training_source_mutation() RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'TITO training source manifests are immutable';
            END;
            $$ LANGUAGE plpgsql"""
        )
        op.execute(
            "CREATE TRIGGER tito_training_source_id_immutable BEFORE UPDATE OR DELETE ON "
            "tito_training_source_ids FOR EACH ROW EXECUTE FUNCTION reject_tito_training_source_id_mutation()"
        )
        op.execute(
            "CREATE TRIGGER tito_training_source_immutable BEFORE UPDATE ON "
            "tito_training_sources FOR EACH ROW EXECUTE FUNCTION reject_tito_training_source_mutation()"
        )
    else:
        op.execute(
            '''CREATE TRIGGER tito_training_source_immutable_update
            BEFORE UPDATE ON tito_training_sources
            BEGIN SELECT RAISE(ABORT, 'TITO training source manifests are immutable'); END'''
        )
        op.execute(
            '''CREATE TRIGGER tito_training_source_id_immutable_update
            BEFORE UPDATE ON tito_training_source_ids
            BEGIN SELECT RAISE(ABORT, 'TITO training source identities are permanent'); END'''
        )
        op.execute(
            '''CREATE TRIGGER tito_training_source_id_immutable_delete
            BEFORE DELETE ON tito_training_source_ids
            BEGIN SELECT RAISE(ABORT, 'TITO training source identities are permanent'); END'''
        )
        op.execute(
            '''CREATE TRIGGER tito_training_source_tombstones_append_only_update
            BEFORE UPDATE ON tito_training_source_tombstones
            BEGIN SELECT RAISE(ABORT, 'TITO training source tombstones are append-only'); END'''
        )
        op.execute(
            '''CREATE TRIGGER tito_training_source_tombstones_append_only_delete
            BEFORE DELETE ON tito_training_source_tombstones
            BEGIN SELECT RAISE(ABORT, 'TITO training source tombstones are append-only'); END'''
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute('DROP TRIGGER IF EXISTS tito_training_source_id_immutable ON "tito_training_source_ids"')
        op.execute('DROP TRIGGER IF EXISTS tito_training_source_immutable ON "tito_training_sources"')
        op.execute("DROP FUNCTION IF EXISTS reject_tito_training_source_id_mutation()")
        op.execute("DROP FUNCTION IF EXISTS reject_tito_training_source_mutation()")
        for table in TABLES:
            op.execute(f'DROP POLICY IF EXISTS tenant_isolation ON "{table}"')
    else:
        op.execute("DROP TRIGGER IF EXISTS tito_training_source_immutable_update")
        op.execute("DROP TRIGGER IF EXISTS tito_training_source_id_immutable_update")
        op.execute("DROP TRIGGER IF EXISTS tito_training_source_id_immutable_delete")
        op.execute("DROP TRIGGER IF EXISTS tito_training_source_tombstones_append_only_update")
        op.execute("DROP TRIGGER IF EXISTS tito_training_source_tombstones_append_only_delete")
    for table in reversed(TABLES):
        op.drop_table(table)
