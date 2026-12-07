"""Add a private revisioned draft for each exercise and language."""

import sqlalchemy as sa
from alembic import op

revision = "0006_workspace_drafts"
down_revision = "0005_verified_dsa"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "workspace_drafts",
        sa.Column(
            "user_id",
            sa.String(36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("exercise", sa.String(32), primary_key=True),
        sa.Column("language", sa.String(12), primary_key=True),
        sa.Column("code", sa.Text(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint("revision >= 1", name="ck_workspace_revision"),
        sa.CheckConstraint("language IN ('python','cpp','java')", name="ck_workspace_language"),
    )


def downgrade():
    op.drop_table("workspace_drafts")
