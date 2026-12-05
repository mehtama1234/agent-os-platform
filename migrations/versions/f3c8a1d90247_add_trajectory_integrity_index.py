"""persist immutable tenant-scoped trajectory integrity receipts"""

from alembic import op
import sqlalchemy as sa


revision = "f3c8a1d90247"
down_revision = "d9b73a0c4e21"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "trajectory_integrity_receipts",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("trajectory_id", sa.String(), nullable=False),
        sa.Column("receipt_id", sa.String(length=32), nullable=False),
        sa.Column("manifest_sha256", sa.String(length=64), nullable=False),
        sa.Column("receipt_sha256", sa.String(length=64), nullable=False),
        sa.Column("schema_version", sa.String(length=64), nullable=False),
        sa.Column("verifier_version", sa.String(length=128), nullable=False),
        sa.Column("checked_at", sa.String(), nullable=False),
        sa.Column("receipt_json", sa.JSON(), nullable=False),
        sa.PrimaryKeyConstraint("tenant_id", "trajectory_id", "receipt_id"),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE "trajectory_integrity_receipts" ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE "trajectory_integrity_receipts" FORCE ROW LEVEL SECURITY')
        op.execute(
            'CREATE POLICY tenant_isolation ON "trajectory_integrity_receipts" '
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )
        op.execute(
            """CREATE FUNCTION protect_trajectory_integrity_receipt() RETURNS trigger AS $$
            BEGIN RAISE EXCEPTION 'trajectory integrity receipts are immutable'; END;
            $$ LANGUAGE plpgsql"""
        )
        op.execute(
            'CREATE TRIGGER "trajectory_integrity_receipts_immutable" '
            'BEFORE UPDATE OR DELETE ON "trajectory_integrity_receipts" '
            "FOR EACH ROW EXECUTE FUNCTION protect_trajectory_integrity_receipt()"
        )
    else:
        op.execute(
            '''CREATE TRIGGER "trajectory_integrity_receipts_immutable_update"
            BEFORE UPDATE ON "trajectory_integrity_receipts"
            BEGIN SELECT RAISE(ABORT, 'trajectory integrity receipts are immutable'); END'''
        )
        op.execute(
            '''CREATE TRIGGER "trajectory_integrity_receipts_immutable_delete"
            BEFORE DELETE ON "trajectory_integrity_receipts"
            BEGIN SELECT RAISE(ABORT, 'trajectory integrity receipts are immutable'); END'''
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            'DROP TRIGGER IF EXISTS "trajectory_integrity_receipts_immutable" '
            'ON "trajectory_integrity_receipts"'
        )
        op.execute("DROP FUNCTION IF EXISTS protect_trajectory_integrity_receipt()")
        op.execute(
            'DROP POLICY IF EXISTS tenant_isolation ON "trajectory_integrity_receipts"'
        )
    else:
        op.execute('DROP TRIGGER IF EXISTS "trajectory_integrity_receipts_immutable_update"')
        op.execute('DROP TRIGGER IF EXISTS "trajectory_integrity_receipts_immutable_delete"')
    op.drop_table("trajectory_integrity_receipts")
