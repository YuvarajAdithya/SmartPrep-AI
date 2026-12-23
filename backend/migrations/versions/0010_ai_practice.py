"""Persist validated original practice and its judge attempts."""

import sqlalchemy as sa
from alembic import op

revision = "0010_ai_practice"
down_revision = "0009_learning_intelligence"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "practice_exercises",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("origin", sa.String(16), nullable=False),
        sa.Column("fallback_reason", sa.String(32)),
        sa.Column("model", sa.String(128)),
        sa.Column("content", sa.JSON(), nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("selection_reason", sa.String(200), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint("origin IN ('ai','fallback')", name="ck_practice_origin"),
    )
    op.create_index("ix_practice_exercises_user_id", "practice_exercises", ["user_id"])
    op.create_table(
        "practice_attempts",
        sa.Column(
            "submission_id",
            sa.String(36),
            sa.ForeignKey("submissions.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "practice_id",
            sa.String(36),
            sa.ForeignKey("practice_exercises.id", ondelete="CASCADE"),
            nullable=False,
        ),
    )
    op.create_index("ix_practice_attempts_practice_id", "practice_attempts", ["practice_id"])


def downgrade():
    op.drop_table("practice_attempts")
    op.drop_table("practice_exercises")
