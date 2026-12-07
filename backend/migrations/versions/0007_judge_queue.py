"""Add durable judge jobs with bounded worker leases."""

import sqlalchemy as sa
from alembic import op

revision = "0007_judge_queue"
down_revision = "0006_workspace_drafts"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "judge_jobs",
        sa.Column(
            "submission_id",
            sa.String(36),
            sa.ForeignKey("submissions.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("samples_only", sa.Boolean(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("lease_hash", sa.String(64)),
        sa.Column("lease_until", sa.DateTime()),
        sa.Column("outcome", sa.String(24)),
        sa.CheckConstraint("attempts >= 0 AND attempts <= 2", name="ck_judge_attempts"),
        sa.CheckConstraint(
            "(lease_hash IS NULL AND lease_until IS NULL) OR "
            "(lease_hash IS NOT NULL AND lease_until IS NOT NULL)",
            name="ck_judge_lease_pair",
        ),
    )


def downgrade():
    op.drop_table("judge_jobs")
