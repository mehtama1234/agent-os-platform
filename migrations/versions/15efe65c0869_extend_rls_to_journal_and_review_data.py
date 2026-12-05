"""extend RLS to journal and review data

Revision ID: 15efe65c0869
Revises: c9c8725789e6
Create Date: 2026-12-03 12:07:37.395129
"""
from alembic import op
import sqlalchemy as sa


revision = '15efe65c0869'
down_revision = 'c9c8725789e6'
branch_labels = None
depends_on = None


def upgrade() -> None:
    if op.get_bind().dialect.name != "postgresql":
        return
    for table, tenant_column in (
        ("run_journal", "tenant"),
        ("vaultops_case_exposures", "tenant"),
        ("vaultops_review_events", "tenant"),
    ):
        op.execute(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY')
        op.execute(f'ALTER TABLE "{table}" FORCE ROW LEVEL SECURITY')
        op.execute(
            f"CREATE POLICY tenant_isolation ON \"{table}\" "
            f"USING (\"{tenant_column}\" = current_setting('app.tenant_id', true)) "
            f"WITH CHECK (\"{tenant_column}\" = current_setting('app.tenant_id', true))"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name != "postgresql":
        return
    for table in (
        "run_journal", "vaultops_case_exposures", "vaultops_review_events"
    ):
        op.execute(f'DROP POLICY IF EXISTS tenant_isolation ON "{table}"')
        op.execute(f'ALTER TABLE "{table}" NO FORCE ROW LEVEL SECURITY')
        op.execute(f'ALTER TABLE "{table}" DISABLE ROW LEVEL SECURITY')
