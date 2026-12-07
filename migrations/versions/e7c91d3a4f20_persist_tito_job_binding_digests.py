"""persist immutable hash-only TITO training job admission identities"""

from alembic import op
import sqlalchemy as sa


revision = "e7c91d3a4f20"
down_revision = "d4e8b1c6a920"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tito_training_job_bindings",
        sa.Column("tenant_id", sa.String(length=256), nullable=False),
        sa.Column("job_id", sa.String(length=256), nullable=False),
        sa.Column("binding_sha256", sa.String(length=64), nullable=False),
        sa.Column("use_record_sha256", sa.String(length=64), nullable=False),
        sa.Column("source_manifest_sha256", sa.String(length=64), nullable=False),
        sa.Column("source_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.String(length=40), nullable=False),
        sa.CheckConstraint("length(binding_sha256) = 64", name="ck_tito_training_job_binding_digest"),
        sa.CheckConstraint("length(use_record_sha256) = 64", name="ck_tito_training_job_use_digest"),
        sa.CheckConstraint("length(source_manifest_sha256) = 64", name="ck_tito_training_job_manifest_digest"),
        sa.CheckConstraint("source_count > 0", name="ck_tito_training_job_source_count"),
        sa.PrimaryKeyConstraint("tenant_id", "job_id"),
    )

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute(
            'ALTER TABLE "tito_training_job_bindings" ENABLE ROW LEVEL SECURITY'
        )
        op.execute(
            'ALTER TABLE "tito_training_job_bindings" FORCE ROW LEVEL SECURITY'
        )
        op.execute(
            'CREATE POLICY tenant_isolation ON "tito_training_job_bindings" '
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )
        op.execute(
            """CREATE FUNCTION reject_tito_training_job_binding_mutation()
            RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'TITO training job bindings are append-only';
            END;
            $$ LANGUAGE plpgsql"""
        )
        op.execute(
            'CREATE TRIGGER "tito_training_job_bindings_immutable" '
            'BEFORE UPDATE OR DELETE ON "tito_training_job_bindings" '
            "FOR EACH ROW EXECUTE FUNCTION reject_tito_training_job_binding_mutation()"
        )
    else:
        op.execute(
            '''CREATE TRIGGER tito_training_job_bindings_immutable_update
            BEFORE UPDATE ON tito_training_job_bindings
            BEGIN SELECT RAISE(ABORT, 'TITO training job bindings are append-only'); END'''
        )
        op.execute(
            '''CREATE TRIGGER tito_training_job_bindings_immutable_delete
            BEFORE DELETE ON tito_training_job_bindings
            BEGIN SELECT RAISE(ABORT, 'TITO training job bindings are append-only'); END'''
        )
def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            'DROP TRIGGER IF EXISTS "tito_training_job_bindings_immutable" '
            'ON "tito_training_job_bindings"'
        )
        op.execute(
            "DROP FUNCTION IF EXISTS reject_tito_training_job_binding_mutation()"
        )
        op.execute(
            'DROP POLICY IF EXISTS tenant_isolation ON "tito_training_job_bindings"'
        )
    else:
        op.execute("DROP TRIGGER IF EXISTS tito_training_job_bindings_immutable_update")
        op.execute("DROP TRIGGER IF EXISTS tito_training_job_bindings_immutable_delete")
    op.drop_table("tito_training_job_bindings")
