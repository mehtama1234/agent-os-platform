"""Persist append-only Closed-Loop outcome attestations and reviews."""

from alembic import op
import sqlalchemy as sa


revision = "8a17c2d9e610"
down_revision = "e271c4a8b913"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "closed_loop_intent_outcome_events",
        sa.Column("tenant_id", sa.String(length=256), nullable=False),
        sa.Column("event_id", sa.String(length=64), nullable=False),
        sa.Column("event_type", sa.String(length=24), nullable=False),
        sa.Column("cycle_id", sa.String(length=64), nullable=True),
        sa.Column("submission_id", sa.String(length=64), nullable=True),
        sa.Column("outcome", sa.String(length=32), nullable=True),
        sa.Column("evidence_sha256", sa.String(length=64), nullable=True),
        sa.Column("actor_id", sa.String(length=256), nullable=False),
        sa.Column("reason_code", sa.String(length=64), nullable=False),
        sa.Column("recorded_at", sa.String(length=40), nullable=False),
        sa.CheckConstraint(
            "event_type IN ('submitted', 'review_accepted', 'review_rejected')",
            name="ck_closed_loop_outcome_event_type",
        ),
        sa.CheckConstraint(
            "(event_type = 'submitted' AND cycle_id IS NOT NULL AND submission_id IS NULL "
            "AND outcome IS NOT NULL "
            "AND outcome IN ('provider_succeeded', 'provider_absent', 'provider_failed', 'indeterminate') "
            "AND evidence_sha256 IS NOT NULL AND length(evidence_sha256) = 64) OR "
            "(event_type IN ('review_accepted', 'review_rejected') AND cycle_id IS NULL "
            "AND submission_id IS NOT NULL AND outcome IS NULL AND evidence_sha256 IS NULL)",
            name="ck_closed_loop_outcome_event_shape",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "submission_id"],
            ["closed_loop_intent_outcome_events.tenant_id", "closed_loop_intent_outcome_events.event_id"],
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "cycle_id"],
            ["closed_loop_execution_intents.tenant_id", "closed_loop_execution_intents.cycle_id"],
        ),
        sa.PrimaryKeyConstraint("tenant_id", "event_id"),
        sa.UniqueConstraint("tenant_id", "submission_id", name="uq_closed_loop_outcome_review"),
    )
    op.create_index(
        "ix_closed_loop_outcome_events_tenant_cycle",
        "closed_loop_intent_outcome_events",
        ["tenant_id", "cycle_id"],
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE "closed_loop_intent_outcome_events" ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE "closed_loop_intent_outcome_events" FORCE ROW LEVEL SECURITY')
        op.execute(
            'CREATE POLICY tenant_isolation ON "closed_loop_intent_outcome_events" '
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )
        op.execute(
            'CREATE TRIGGER "closed_loop_intent_outcome_events_immutable" '
            'BEFORE UPDATE OR DELETE ON "closed_loop_intent_outcome_events" '
            "FOR EACH ROW EXECUTE FUNCTION reject_immutable_row_mutation()"
        )
    else:
        for action in ("UPDATE", "DELETE"):
            op.execute(
                f'''CREATE TRIGGER "closed_loop_intent_outcome_events_immutable_{action.lower()}"
                BEFORE {action} ON "closed_loop_intent_outcome_events"
                BEGIN SELECT RAISE(ABORT, 'Closed-Loop outcome evidence is append-only'); END'''
            )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            'DROP TRIGGER IF EXISTS "closed_loop_intent_outcome_events_immutable" '
            'ON "closed_loop_intent_outcome_events"'
        )
        op.execute('DROP POLICY IF EXISTS tenant_isolation ON "closed_loop_intent_outcome_events"')
    else:
        for action in ("update", "delete"):
            op.execute(
                f'DROP TRIGGER IF EXISTS "closed_loop_intent_outcome_events_immutable_{action}"'
            )
    op.drop_index(
        "ix_closed_loop_outcome_events_tenant_cycle",
        table_name="closed_loop_intent_outcome_events",
    )
    op.drop_table("closed_loop_intent_outcome_events")
