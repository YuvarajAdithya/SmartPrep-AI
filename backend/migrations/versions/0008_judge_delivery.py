"""Pin original judge problem versions and record bundle-scoped results."""

import hashlib
from datetime import datetime
from uuid import UUID, uuid5

import sqlalchemy as sa
from alembic import op

revision = "0008_judge_delivery"
down_revision = "0007_judge_queue"
branch_labels = None
depends_on = None

PROBLEMS = (
    (
        "8ae4ea36-1e5b-5bc5-9d44-a89bd95e96e8",
        "warming-steps",
        "Count warming steps",
        "Count adjacent temperature increases.",
    ),
    (
        "cbeb8314-f45d-5387-a979-335ea0f1f6ad",
        "first-repeat",
        "First repeated reading",
        "Find the first index at which a reading repeats.",
    ),
)


def identity(version):
    return str(uuid5(UUID(version), "problem"))


def upgrade():
    op.add_column("judge_jobs", sa.Column("bundle_digest", sa.String(64)))
    op.add_column("judge_jobs", sa.Column("result", sa.JSON(none_as_null=True)))
    op.create_index("ix_judge_jobs_bundle_digest", "judge_jobs", ["bundle_digest"])
    problem_table = sa.table(
        "problems",
        sa.column("id", sa.String),
        sa.column("title", sa.String),
        sa.column("mode", sa.String),
        sa.column("hosting", sa.String),
        sa.column("topic", sa.String),
        sa.column("difficulty", sa.String),
    )
    version_table = sa.table(
        "problem_versions",
        sa.column("id", sa.String),
        sa.column("problem_id", sa.String),
        sa.column("version", sa.Integer),
        sa.column("statement", sa.Text),
        sa.column("content_hash", sa.String),
        sa.column("judge_bundle_ref", sa.String),
        sa.column("approval", sa.String),
        sa.column("created_at", sa.DateTime),
    )
    op.bulk_insert(
        problem_table,
        [
            {
                "id": identity(version),
                "title": title,
                "mode": "verified",
                "hosting": "internal",
                "topic": "arrays",
                "difficulty": "easy",
            }
            for version, _, title, _ in PROBLEMS
        ],
    )
    op.bulk_insert(
        version_table,
        [
            {
                "id": version,
                "problem_id": identity(version),
                "version": 1,
                "statement": statement,
                "content_hash": hashlib.sha256(statement.encode()).hexdigest(),
                "judge_bundle_ref": slug + "-v1",
                "approval": "approved",
                "created_at": datetime(2026, 12, 8),
            }
            for version, slug, _, statement in PROBLEMS
        ],
    )


def downgrade():
    version_table = sa.table("problem_versions", sa.column("id", sa.String))
    problem_table = sa.table("problems", sa.column("id", sa.String))
    # This migration owns these records and their runs. Rollback is intentionally destructive.
    submission_table = sa.table("submissions", sa.column("problem_version_id", sa.String))
    ids = [row[0] for row in PROBLEMS]
    op.execute(submission_table.delete().where(submission_table.c.problem_version_id.in_(ids)))
    op.execute(version_table.delete().where(version_table.c.id.in_(ids)))
    op.execute(problem_table.delete().where(problem_table.c.id.in_([identity(id_) for id_ in ids])))
    op.drop_index("ix_judge_jobs_bundle_digest", table_name="judge_jobs")
    op.drop_column("judge_jobs", "result")
    op.drop_column("judge_jobs", "bundle_digest")
