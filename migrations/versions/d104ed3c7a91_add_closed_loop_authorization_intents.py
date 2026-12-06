"""Persist exact-purpose authorization before Closed-Loop dispatch."""

from alembic import op
import sqlalchemy as sa


revision = "d104ed3c7a91"
down_revision = "c8e4f1b27d9a"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "closed_loop_execution_intents",
        sa.Column("tenant_id", sa.String(length=256), nullable=False),
        sa.Column("cycle_id", sa.String(length=64), nullable=False),
        sa.Column("request_sha256", sa.String(length=64), nullable=False),
        sa.Column("source_family_id", sa.String(length=256), nullable=True),
        sa.Column("source_bindings_json", sa.Text(), nullable=False),
        sa.Column("grant_bindings_json", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.String(length=40), nullable=False),
        sa.Column("updated_at", sa.String(length=40), nullable=False),
        sa.CheckConstraint(
            "status IN ('dispatching', 'completed', 'review_required', 'grant_revoked')",
            name="ck_closed_loop_execution_intent_status",
        ),
        sa.PrimaryKeyConstraint("tenant_id", "cycle_id"),
        sa.UniqueConstraint("tenant_id", "request_sha256"),
    )
    op.create_index(
        "ix_closed_loop_execution_intents_tenant_status",
        "closed_loop_execution_intents",
        ["tenant_id", "status"],
    )
    op.create_index(
        "ix_closed_loop_execution_intents_tenant_source_family",
        "closed_loop_execution_intents",
        ["tenant_id", "source_family_id"],
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE "closed_loop_execution_intents" ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE "closed_loop_execution_intents" FORCE ROW LEVEL SECURITY')
        op.execute(
            'CREATE POLICY tenant_isolation ON "closed_loop_execution_intents" '
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute('DROP POLICY IF EXISTS tenant_isolation ON "closed_loop_execution_intents"')
    op.drop_index(
        "ix_closed_loop_execution_intents_tenant_source_family",
        table_name="closed_loop_execution_intents",
    )
    op.drop_index(
        "ix_closed_loop_execution_intents_tenant_status",
        table_name="closed_loop_execution_intents",
    )
    op.drop_table("closed_loop_execution_intents")
