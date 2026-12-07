"""Add account profile, provider identity, recovery and idle expiry."""

import sqlalchemy as sa
from alembic import op

revision = "0002_accounts"
down_revision = "0001_foundation"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("users") as table:
        table.add_column(sa.Column("display_name", sa.String(80)))
        table.add_column(sa.Column("github_id", sa.String(32)))
        table.add_column(sa.Column("recovery_hash", sa.String(64)))
        table.add_column(sa.Column("recovery_expires_at", sa.DateTime()))
        table.create_unique_constraint("uq_user_github", ["github_id"])
        table.create_unique_constraint("uq_user_recovery", ["recovery_hash"])
    op.add_column("auth_sessions", sa.Column("idle_expires_at", sa.DateTime()))


def downgrade():
    op.drop_column("auth_sessions", "idle_expires_at")
    with op.batch_alter_table("users") as table:
        table.drop_constraint("uq_user_recovery", type_="unique")
        table.drop_constraint("uq_user_github", type_="unique")
        for column in ("recovery_expires_at", "recovery_hash", "github_id", "display_name"):
            table.drop_column(column)
