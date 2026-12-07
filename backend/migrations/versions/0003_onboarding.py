"""Persist one versioned baseline and setup per student."""

import sqlalchemy as sa
from alembic import op

revision = "0003_onboarding"
down_revision = "0002_accounts"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "student_onboarding",
        sa.Column(
            "user_id",
            sa.String(36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("language", sa.String(12), nullable=False),
        sa.Column("goal", sa.String(20), nullable=False),
        sa.Column("experience", sa.String(20), nullable=False),
        sa.Column("assessment_id", sa.String(36), nullable=False),
        sa.Column("question_version", sa.String(20), nullable=False),
        sa.Column("result", sa.JSON(none_as_null=True), nullable=True),
        sa.CheckConstraint("language IN ('python','cpp','java')", name="ck_onboarding_language"),
        sa.CheckConstraint(
            "goal IN ('fundamentals','dsa','interviews')", name="ck_onboarding_goal"
        ),
        sa.CheckConstraint(
            "experience IN ('new','some','regular')", name="ck_onboarding_experience"
        ),
    )


def downgrade():
    op.drop_table("student_onboarding")
