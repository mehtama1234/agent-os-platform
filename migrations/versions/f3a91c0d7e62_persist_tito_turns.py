"""persist tenant-owned TITO turns"""

from alembic import op
import sqlalchemy as sa


revision = "f3a91c0d7e62"
down_revision = "e1b4a6d93c2f"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tito_turns",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("run_id", sa.String(), nullable=False),
        sa.Column("turn_index", sa.Integer(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("captured_at", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("tenant_id", "run_id", "turn_index"),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE "tito_turns" ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE "tito_turns" FORCE ROW LEVEL SECURITY')
        op.execute(
            'CREATE POLICY tenant_isolation ON "tito_turns" '
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute('DROP POLICY IF EXISTS tenant_isolation ON "tito_turns"')
    op.drop_table("tito_turns")
