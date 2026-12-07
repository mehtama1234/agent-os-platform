"""persist append-only training artifact invalidation evidence"""

from alembic import op
import sqlalchemy as sa


revision = "c87a2fbd401e"
down_revision = "aa46d9321b07"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "training_invalidations",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("job_id", sa.String(length=32), nullable=False),
        sa.Column("source_run_id", sa.String(), nullable=False),
        sa.Column("checkpoint_id", sa.String(), nullable=True),
        sa.Column("training_grant_id", sa.String(length=32), nullable=False),
        sa.Column("source_sha256", sa.String(length=64), nullable=False),
        sa.Column("invalidated_at", sa.String(), nullable=False),
        sa.Column("reason", sa.String(length=32), nullable=False),
        sa.PrimaryKeyConstraint("tenant_id", "job_id", "source_run_id"),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE "training_invalidations" ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE "training_invalidations" FORCE ROW LEVEL SECURITY')
        op.execute(
            'CREATE POLICY tenant_isolation ON "training_invalidations" '
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )
        op.execute(
            'CREATE TRIGGER "training_invalidations_immutable" '
            'BEFORE UPDATE OR DELETE ON "training_invalidations" '
            "FOR EACH ROW EXECUTE FUNCTION reject_immutable_row_mutation()"
        )
    else:
        op.execute(
            'CREATE TRIGGER "training_invalidations_immutable_update" '
            'BEFORE UPDATE ON "training_invalidations" '
            "BEGIN SELECT RAISE(ABORT, 'training invalidation records are immutable'); END"
        )
        op.execute(
            'CREATE TRIGGER "training_invalidations_immutable_delete" '
            'BEFORE DELETE ON "training_invalidations" '
            "BEGIN SELECT RAISE(ABORT, 'training invalidation records are immutable'); END"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            'DROP TRIGGER IF EXISTS "training_invalidations_immutable" '
            'ON "training_invalidations"'
        )
        op.execute(
            'DROP POLICY IF EXISTS tenant_isolation ON "training_invalidations"'
        )
    else:
        op.execute(
            'DROP TRIGGER IF EXISTS "training_invalidations_immutable_update"'
        )
        op.execute(
            'DROP TRIGGER IF EXISTS "training_invalidations_immutable_delete"'
        )
    op.drop_table("training_invalidations")
