"""Add owner-attested source-family registry tables."""

from alembic import op
import sqlalchemy as sa


revision = "a3506e12c98f"
down_revision = "62fa9c1d4e80"
branch_labels = None
depends_on = None


TABLES = (
    "source_family_registrations",
    "source_family_members",
    "source_family_withdrawals",
)


def upgrade() -> None:
    op.create_table(
        "source_family_registrations",
        sa.Column("tenant_id", sa.String(length=256), nullable=False),
        sa.Column("source_family_id", sa.String(length=256), nullable=False),
        sa.Column("authority_ref", sa.String(length=512), nullable=False),
        sa.Column("authority_sha256", sa.String(length=64), nullable=False),
        sa.Column("registered_by", sa.String(length=256), nullable=False),
        sa.Column("registered_at", sa.String(length=40), nullable=False),
        sa.Column("registration_sha256", sa.String(length=64), nullable=False),
        sa.CheckConstraint(
            "length(authority_sha256) = 64",
            name="ck_source_family_authority_digest_length",
        ),
        sa.CheckConstraint(
            "length(registration_sha256) = 64",
            name="ck_source_family_registration_digest_length",
        ),
        sa.PrimaryKeyConstraint("tenant_id", "source_family_id"),
    )
    op.create_table(
        "source_family_members",
        sa.Column("tenant_id", sa.String(length=256), nullable=False),
        sa.Column("source_family_id", sa.String(length=256), nullable=False),
        sa.Column("product", sa.String(length=32), nullable=False),
        sa.Column("record_id", sa.String(length=256), nullable=False),
        sa.Column("record_digest", sa.String(length=64), nullable=False),
        sa.Column("record_version", sa.String(length=128), nullable=False),
        sa.Column("source_ref", sa.String(length=256), nullable=True),
        sa.Column("source_sha256", sa.String(length=64), nullable=True),
        sa.CheckConstraint(
            "product IN ('forgeproof', 'vaultops', 'citedesk', 'scottystudio')",
            name="ck_source_family_member_product",
        ),
        sa.CheckConstraint(
            "length(record_digest) = 64",
            name="ck_source_family_member_digest_length",
        ),
        sa.CheckConstraint(
            "(source_ref IS NULL AND source_sha256 IS NULL) OR "
            "(source_ref IS NOT NULL AND source_sha256 IS NOT NULL AND length(source_sha256) = 64)",
            name="ck_source_family_member_source_binding_pair",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "source_family_id"],
            ["source_family_registrations.tenant_id", "source_family_registrations.source_family_id"],
        ),
        sa.PrimaryKeyConstraint("tenant_id", "source_family_id", "product", "record_id"),
        sa.UniqueConstraint("tenant_id", "product", "record_id"),
    )
    op.create_table(
        "source_family_withdrawals",
        sa.Column("tenant_id", sa.String(length=256), nullable=False),
        sa.Column("source_family_id", sa.String(length=256), nullable=False),
        sa.Column("withdrawn_by", sa.String(length=256), nullable=False),
        sa.Column("withdrawn_at", sa.String(length=40), nullable=False),
        sa.Column("reason", sa.String(length=1024), nullable=False),
        sa.Column("withdrawal_sha256", sa.String(length=64), nullable=False),
        sa.CheckConstraint(
            "length(withdrawal_sha256) = 64",
            name="ck_source_family_withdrawal_digest_length",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "source_family_id"],
            ["source_family_registrations.tenant_id", "source_family_registrations.source_family_id"],
        ),
        sa.PrimaryKeyConstraint("tenant_id", "source_family_id"),
    )

    if op.get_bind().dialect.name == "postgresql":
        for table in TABLES:
            op.execute(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY')
            op.execute(f'ALTER TABLE "{table}" FORCE ROW LEVEL SECURITY')
            op.execute(
                f'CREATE POLICY tenant_isolation ON "{table}" '
                "USING (tenant_id = current_setting('app.tenant_id', true)) "
                "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
            )
        op.execute(
            """CREATE FUNCTION reject_source_family_mutation() RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'source-family registry records are append-only';
            END;
            $$ LANGUAGE plpgsql"""
        )
        for table in TABLES:
            op.execute(
                f'CREATE TRIGGER "{table}_append_only" BEFORE UPDATE OR DELETE '
                f'ON "{table}" FOR EACH ROW EXECUTE FUNCTION reject_source_family_mutation()'
            )
    else:
        for table in TABLES:
            op.execute(
                f'''CREATE TRIGGER "{table}_append_only_update"
                BEFORE UPDATE ON "{table}"
                BEGIN SELECT RAISE(ABORT, 'source-family registry records are append-only'); END'''
            )
            op.execute(
                f'''CREATE TRIGGER "{table}_append_only_delete"
                BEFORE DELETE ON "{table}"
                BEGIN SELECT RAISE(ABORT, 'source-family registry records are append-only'); END'''
            )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        for table in TABLES:
            op.execute(f'DROP POLICY IF EXISTS tenant_isolation ON "{table}"')
    for table in reversed(TABLES):
        op.drop_table(table)
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP FUNCTION IF EXISTS reject_source_family_mutation()")
