"""Record minimized per-grant query authorization uses."""

from alembic import op
import sqlalchemy as sa


revision = "3c7a1d9e5b20"
down_revision = "1f6a9c3d7b42"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "purpose_consent_uses",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("use_id", sa.String(length=32), nullable=False),
        sa.Column("grant_id", sa.String(length=32), nullable=False),
        sa.Column("operation", sa.String(length=64), nullable=False),
        sa.Column("snapshot_sha256", sa.String(length=64), nullable=False),
        sa.Column("authorized_at", sa.String(), nullable=False),
        sa.ForeignKeyConstraint(
            ["tenant_id", "grant_id"],
            ["purpose_consent_grants.tenant_id", "purpose_consent_grants.grant_id"],
        ),
        sa.PrimaryKeyConstraint("tenant_id", "use_id"),
    )
    op.create_index(
        "ix_purpose_consent_uses_grant",
        "purpose_consent_uses",
        ["tenant_id", "grant_id"],
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            'ALTER TABLE "purpose_consent_uses" ENABLE ROW LEVEL SECURITY'
        )
        op.execute(
            'ALTER TABLE "purpose_consent_uses" FORCE ROW LEVEL SECURITY'
        )
        op.execute(
            'CREATE POLICY tenant_isolation ON "purpose_consent_uses" '
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )
        op.execute(
            'CREATE TRIGGER "purpose_consent_uses_immutable" '
            'BEFORE UPDATE OR DELETE ON "purpose_consent_uses" '
            "FOR EACH ROW EXECUTE FUNCTION reject_immutable_row_mutation()"
        )
    else:
        op.execute(
            'CREATE TRIGGER "purpose_consent_uses_immutable_update" '
            'BEFORE UPDATE ON "purpose_consent_uses" '
            "BEGIN SELECT RAISE(ABORT, 'purpose consent records are immutable'); END"
        )
        op.execute(
            'CREATE TRIGGER "purpose_consent_uses_immutable_delete" '
            'BEFORE DELETE ON "purpose_consent_uses" '
            "BEGIN SELECT RAISE(ABORT, 'purpose consent records are immutable'); END"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            'DROP TRIGGER IF EXISTS "purpose_consent_uses_immutable" '
            'ON "purpose_consent_uses"'
        )
        op.execute(
            'DROP POLICY IF EXISTS tenant_isolation ON "purpose_consent_uses"'
        )
    else:
        op.execute('DROP TRIGGER IF EXISTS "purpose_consent_uses_immutable_update"')
        op.execute('DROP TRIGGER IF EXISTS "purpose_consent_uses_immutable_delete"')
    op.drop_index("ix_purpose_consent_uses_grant", table_name="purpose_consent_uses")
    op.drop_table("purpose_consent_uses")
