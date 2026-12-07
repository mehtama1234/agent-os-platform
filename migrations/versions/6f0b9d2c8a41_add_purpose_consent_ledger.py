"""Persist source-bound tenant purpose grants and withdrawal events."""

from alembic import op
import sqlalchemy as sa


revision = "6f0b9d2c8a41"
down_revision = "b9435a0176cd"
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


def _immutable(table: str) -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            f'CREATE TRIGGER "{table}_immutable" BEFORE UPDATE OR DELETE ON "{table}" '
            "FOR EACH ROW EXECUTE FUNCTION reject_immutable_row_mutation()"
        )
    else:
        op.execute(
            f'CREATE TRIGGER "{table}_immutable_update" BEFORE UPDATE ON "{table}" '
            "BEGIN SELECT RAISE(ABORT, 'purpose consent records are immutable'); END"
        )
        op.execute(
            f'CREATE TRIGGER "{table}_immutable_delete" BEFORE DELETE ON "{table}" '
            "BEGIN SELECT RAISE(ABORT, 'purpose consent records are immutable'); END"
        )


def upgrade() -> None:
    op.create_table(
        "purpose_consent_grants",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("grant_id", sa.String(length=32), nullable=False),
        sa.Column("purpose", sa.String(length=40), nullable=False),
        sa.Column("source_ref", sa.String(length=256), nullable=False),
        sa.Column("source_sha256", sa.String(length=64), nullable=False),
        sa.Column("agreement_ref", sa.String(length=256), nullable=False),
        sa.Column("granted_by", sa.String(length=128), nullable=False),
        sa.Column("granted_at", sa.String(), nullable=False),
        sa.Column("expires_at", sa.String(), nullable=False),
        sa.Column("intent_sha256", sa.String(length=64), nullable=False),
        sa.PrimaryKeyConstraint("tenant_id", "grant_id"),
    )
    op.create_index(
        "ix_purpose_consent_source",
        "purpose_consent_grants",
        ["tenant_id", "purpose", "source_ref", "source_sha256"],
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            "CREATE FUNCTION reject_immutable_row_mutation() RETURNS trigger "
            "LANGUAGE plpgsql AS $$ BEGIN "
            "RAISE EXCEPTION 'purpose consent records are immutable'; END $$"
        )
    op.create_table(
        "purpose_consent_withdrawals",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("grant_id", sa.String(length=32), nullable=False),
        sa.Column("withdrawn_at", sa.String(), nullable=False),
        sa.Column("withdrawn_by", sa.String(length=128), nullable=False),
        sa.Column("reason", sa.String(length=512), nullable=False),
        sa.ForeignKeyConstraint(
            ["tenant_id", "grant_id"],
            ["purpose_consent_grants.tenant_id", "purpose_consent_grants.grant_id"],
        ),
        sa.PrimaryKeyConstraint("tenant_id", "grant_id"),
    )
    _rls("purpose_consent_grants")
    _rls("purpose_consent_withdrawals")
    _immutable("purpose_consent_grants")
    _immutable("purpose_consent_withdrawals")


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            'DROP TRIGGER IF EXISTS "purpose_consent_withdrawals_immutable" '
            'ON "purpose_consent_withdrawals"'
        )
        op.execute(
            'DROP TRIGGER IF EXISTS "purpose_consent_grants_immutable" '
            'ON "purpose_consent_grants"'
        )
        op.execute("DROP FUNCTION IF EXISTS reject_immutable_row_mutation()")
    else:
        for table in ("purpose_consent_withdrawals", "purpose_consent_grants"):
            op.execute(f'DROP TRIGGER IF EXISTS "{table}_immutable_update"')
            op.execute(f'DROP TRIGGER IF EXISTS "{table}_immutable_delete"')
    for table in ("purpose_consent_withdrawals", "purpose_consent_grants"):
        if op.get_bind().dialect.name == "postgresql":
            op.execute(f'DROP POLICY IF EXISTS tenant_isolation ON "{table}"')
        op.drop_table(table)
