"""Scope closed-loop and ForgeProof record IDs to their tenant."""

from alembic import context, op
import sqlalchemy as sa

revision = "b9435a0176cd"
down_revision = "e2f6b8309a1c"
branch_labels = None
depends_on = None


def _scope_primary_key(table: str, record_column: str) -> None:
    inspector = sa.inspect(op.get_bind())
    primary_key = inspector.get_pk_constraint(table)
    if primary_key.get("constrained_columns") == ["tenant_id", record_column]:
        return
    current = primary_key.get("constrained_columns") or []
    if current != [record_column]:
        raise RuntimeError(f"Unexpected primary key on {table}: {current}")
    with op.batch_alter_table(
        table,
        naming_convention={"pk": "pk_%(table_name)s"},
    ) as batch:
        batch.drop_constraint(
            primary_key.get("name") or f"pk_{table}", type_="primary"
        )
        batch.create_primary_key(f"pk_{table}", ["tenant_id", record_column])


def upgrade() -> None:
    # The updated fresh offline base schema has tenant-scoped primary keys.
    # Existing online installations still reflect and repair legacy keys.
    if context.is_offline_mode():
        return
    _scope_primary_key("closed_loop_cycles", "cycle_id")
    _scope_primary_key("forgeproof_bundles", "bundle_id")


def downgrade() -> None:
    raise RuntimeError(
        "Tenant-scoped pilot IDs cannot be safely downgraded after tenants reuse IDs."
    )
