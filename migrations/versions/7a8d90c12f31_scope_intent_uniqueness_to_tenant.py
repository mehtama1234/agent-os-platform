"""Scope VaultOps identity and idempotency constraints to the tenant."""

from alembic import context, op
import sqlalchemy as sa

revision = "7a8d90c12f31"
down_revision = "15efe65c0869"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # The fresh offline base schema already uses the tenant-scoped constraints.
    # Legacy online databases still require reflection and the repair below.
    if context.is_offline_mode():
        return
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    unique_constraints = inspector.get_unique_constraints("vaultops_intents")
    old_unique = [
        item
        for item in unique_constraints
        if item.get("column_names") in (["claim_key"], ["idempotency_key"])
    ]
    primary_key = inspector.get_pk_constraint("vaultops_intents")
    old_primary_key = primary_key.get("constrained_columns") == ["intent_id"]

    if not old_unique and not old_primary_key:
        return

    with op.batch_alter_table(
        "vaultops_intents",
        naming_convention={
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "pk": "pk_%(table_name)s",
        },
    ) as batch:
        for item in old_unique:
            columns = item.get("column_names") or []
            name = item.get("name") or (
                f"uq_vaultops_intents_{columns[0]}" if columns else None
            )
            if name:
                batch.drop_constraint(name, type_="unique")
        if old_primary_key:
            batch.drop_constraint(
                primary_key.get("name") or "pk_vaultops_intents",
                type_="primary",
            )
        if old_primary_key:
            batch.create_primary_key(
                "pk_vaultops_intents", ["tenant_id", "intent_id"]
            )
        if any(item.get("column_names") == ["claim_key"] for item in old_unique):
            batch.create_unique_constraint(
                "uq_vaultops_intents_tenant_claim", ["tenant_id", "claim_key"]
            )
        if any(
            item.get("column_names") == ["idempotency_key"]
            for item in old_unique
        ):
            batch.create_unique_constraint(
                "uq_vaultops_intents_tenant_idempotency",
                ["tenant_id", "idempotency_key"],
            )


def downgrade() -> None:
    raise RuntimeError(
        "Tenant-scoped intent uniqueness cannot be safely downgraded while "
        "multiple tenants may reuse a claim or idempotency key."
    )
