"""Store student quiz progress by language, lesson and course version."""

import sqlalchemy as sa
from alembic import op

revision = "0004_curriculum"
down_revision = "0003_onboarding"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "curriculum_progress",
        sa.Column(
            "user_id",
            sa.String(36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("language", sa.String(12), primary_key=True),
        sa.Column("lesson_id", sa.String(32), primary_key=True),
        sa.Column("content_version", sa.String(24), primary_key=True),
        sa.Column("best_correct", sa.Integer(), nullable=False),
        sa.Column("completed_at", sa.DateTime()),
        sa.CheckConstraint("language IN ('python','cpp','java')", name="ck_curriculum_language"),
        sa.CheckConstraint("best_correct >= 0", name="ck_curriculum_score"),
    )


def downgrade():
    op.drop_table("curriculum_progress")
