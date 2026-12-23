"""Store a student-selected teaching preference."""

import sqlalchemy as sa
from alembic import op

revision = "0009_learning_intelligence"
down_revision = "0008_judge_delivery"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "learning_consents",
        sa.Column("teaching_style", sa.String(16), nullable=False, server_default="guided"),
    )
    op.add_column("learning_consents", sa.Column("reset_at", sa.DateTime(), nullable=True))


def downgrade():
    op.drop_column("learning_consents", "reset_at")
    op.drop_column("learning_consents", "teaching_style")
