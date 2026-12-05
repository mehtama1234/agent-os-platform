"""add immutable tenant-scoped VaultOps adjudication receipts"""

from alembic import op
import sqlalchemy as sa


revision = "aa46d9321b07"
down_revision = "e89f6c1a2b34"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "vaultops_adjudication_receipts",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("study_id", sa.String(length=32), nullable=False),
        sa.Column("case_id", sa.String(length=64), nullable=False),
        sa.Column("study_key", sa.String(), nullable=False),
        sa.Column("receipt_sha256", sa.String(length=64), nullable=False),
        sa.Column("receipt_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.ForeignKeyConstraint(
            ["tenant_id", "study_key"],
            ["run_journal.tenant", "run_journal.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("tenant_id", "study_id", "case_id"),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE "vaultops_adjudication_receipts" ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE "vaultops_adjudication_receipts" FORCE ROW LEVEL SECURITY')
        op.execute(
            'CREATE POLICY tenant_isolation ON "vaultops_adjudication_receipts" '
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )
        op.execute(
            'CREATE TRIGGER "vaultops_adjudication_receipts_immutable" '
            'BEFORE UPDATE ON "vaultops_adjudication_receipts" '
            "FOR EACH ROW EXECUTE FUNCTION reject_immutable_row_mutation()"
        )
    else:
        op.execute(
            'CREATE TRIGGER "vaultops_adjudication_receipts_immutable_update" '
            'BEFORE UPDATE ON "vaultops_adjudication_receipts" '
            "BEGIN SELECT RAISE(ABORT, 'VaultOps adjudication receipts are immutable'); END"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            'DROP TRIGGER IF EXISTS "vaultops_adjudication_receipts_immutable" '
            'ON "vaultops_adjudication_receipts"'
        )
        op.execute(
            'DROP POLICY IF EXISTS tenant_isolation ON "vaultops_adjudication_receipts"'
        )
    else:
        op.execute(
            'DROP TRIGGER IF EXISTS "vaultops_adjudication_receipts_immutable_update"'
        )
    op.drop_table("vaultops_adjudication_receipts")
