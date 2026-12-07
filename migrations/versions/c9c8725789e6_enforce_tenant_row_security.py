"""enforce tenant row security

Revision ID: c9c8725789e6
Revises: 40dd1b709e0c
Create Date: 2026-12-03 11:55:42.086500
"""
from alembic import op
import sqlalchemy as sa


revision = 'c9c8725789e6'
down_revision = '40dd1b709e0c'
branch_labels = None
depends_on = None


def upgrade() -> None:
    if op.get_bind().dialect.name != "postgresql":
        return
    tenant_columns = {
        "closed_loop_cycles": "tenant_id",
        "fast_loop_patches": "tenant_id",
        "forgeproof_bundles": "tenant_id",
        "vaultops_intents": "tenant_id",
    }
    for table, tenant_column in tenant_columns.items():
        op.execute(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY')
        op.execute(f'ALTER TABLE "{table}" FORCE ROW LEVEL SECURITY')
        op.execute(
            f'CREATE POLICY tenant_isolation ON "{table}" '
            f"USING (\"{tenant_column}\" = current_setting('app.tenant_id', true)) "
            f"WITH CHECK (\"{tenant_column}\" = current_setting('app.tenant_id', true))"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name != "postgresql":
        return
    for table in (
        "closed_loop_cycles", "fast_loop_patches", "forgeproof_bundles",
        "vaultops_intents",
    ):
        op.execute(f'DROP POLICY IF EXISTS tenant_isolation ON "{table}"')
        op.execute(f'ALTER TABLE "{table}" NO FORCE ROW LEVEL SECURITY')
        op.execute(f'ALTER TABLE "{table}" DISABLE ROW LEVEL SECURITY')
