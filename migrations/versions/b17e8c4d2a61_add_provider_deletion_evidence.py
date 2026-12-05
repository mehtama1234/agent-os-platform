"""add append-only provider deletion evidence and review ledger"""

from alembic import op
import sqlalchemy as sa


revision = "b17e8c4d2a61"
down_revision = "86cbf14a23d9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "provider_deletion_evidence",
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("event_id", sa.String(length=32), nullable=False),
        sa.Column("event_type", sa.String(length=24), nullable=False),
        sa.Column("submission_id", sa.String(length=32), nullable=True),
        sa.Column("checkpoint_id_sha256", sa.String(length=64), nullable=True),
        sa.Column("worklist_sha256", sa.String(length=64), nullable=True),
        sa.Column("provider_code", sa.String(length=32), nullable=True),
        sa.Column("outcome", sa.String(length=32), nullable=True),
        sa.Column("evidence_sha256", sa.String(length=64), nullable=True),
        sa.Column("actor_id", sa.String(length=128), nullable=False),
        sa.Column("reason_code", sa.String(length=32), nullable=False),
        sa.Column("recorded_at", sa.String(length=40), nullable=False),
        sa.PrimaryKeyConstraint("tenant_id", "event_id"),
        sa.UniqueConstraint(
            "tenant_id", "submission_id", name="uq_provider_deletion_evidence_review"
        ),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE "provider_deletion_evidence" ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE "provider_deletion_evidence" FORCE ROW LEVEL SECURITY')
        op.execute(
            'CREATE POLICY tenant_isolation ON "provider_deletion_evidence" '
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )
        op.execute(
            'CREATE TRIGGER "provider_deletion_evidence_immutable" '
            'BEFORE UPDATE OR DELETE ON "provider_deletion_evidence" '
            "FOR EACH ROW EXECUTE FUNCTION reject_immutable_row_mutation()"
        )
    else:
        for action in ("UPDATE", "DELETE"):
            op.execute(
                f'''CREATE TRIGGER "provider_deletion_evidence_immutable_{action.lower()}"
                BEFORE {action} ON "provider_deletion_evidence"
                BEGIN SELECT RAISE(ABORT, 'provider deletion evidence is immutable'); END'''
            )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            'DROP TRIGGER IF EXISTS "provider_deletion_evidence_immutable" '
            'ON "provider_deletion_evidence"'
        )
        op.execute('DROP POLICY IF EXISTS tenant_isolation ON "provider_deletion_evidence"')
    else:
        for action in ("update", "delete"):
            op.execute(f'DROP TRIGGER IF EXISTS "provider_deletion_evidence_immutable_{action}"')
    op.drop_table("provider_deletion_evidence")
