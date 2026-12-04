"""Add durable tenant-scoped model learning stop control."""

from alembic import op
import sqlalchemy as sa

revision = "5c28d1e6a904"
down_revision = "4b91e5a7c3d2"
branch_labels = None
depends_on = None


def _rls(table: str) -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY')
        op.execute(f'ALTER TABLE "{table}" FORCE ROW LEVEL SECURITY')
        op.execute(
            f'CREATE POLICY tenant_isolation ON "{table}" '
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )


def upgrade() -> None:
    op.create_table(
        "learning_controls",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("disabled", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.String(), nullable=False),
        sa.Column("updated_by", sa.String(), nullable=False),
        sa.Column("reason", sa.String(length=512), nullable=False),
        sa.PrimaryKeyConstraint("tenant_id"),
    )
    op.create_table(
        "learning_control_events",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("event_id", sa.String(length=32), nullable=False),
        sa.Column("disabled", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.Column("actor", sa.String(), nullable=False),
        sa.Column("reason", sa.String(length=512), nullable=False),
        sa.PrimaryKeyConstraint("tenant_id", "event_id"),
    )
    _rls("learning_controls")
    _rls("learning_control_events")


def downgrade() -> None:
    for table in ("learning_control_events", "learning_controls"):
        if op.get_bind().dialect.name == "postgresql":
            op.execute(f'DROP POLICY IF EXISTS tenant_isolation ON "{table}"')
        op.drop_table(table)
