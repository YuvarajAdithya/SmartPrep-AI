"""Seed the first approved, link-only DSA catalog and external practice records."""

from datetime import datetime

import sqlalchemy as sa
from alembic import op

from smartprep.dsa_release import approved_release, fingerprint, problem_id, source_id, version_id

revision = "0005_verified_dsa"
down_revision = "0004_curriculum"
branch_labels = None
depends_on = None
SEED_RELEASE = "dsa-v1"

sources = sa.table(
    "content_sources",
    sa.column("id", sa.String),
    sa.column("name", sa.String),
    sa.column("canonical_url", sa.String),
    sa.column("kind", sa.String),
    sa.column("rights_status", sa.String),
    sa.column("rights_evidence", sa.Text),
    sa.column("verified_at", sa.DateTime),
)
problems = sa.table(
    "problems",
    sa.column("id", sa.String),
    sa.column("source_id", sa.String),
    sa.column("title", sa.String),
    sa.column("mode", sa.String),
    sa.column("hosting", sa.String),
    sa.column("original_url", sa.String),
    sa.column("topic", sa.String),
    sa.column("difficulty", sa.String),
)
versions = sa.table(
    "problem_versions",
    sa.column("id", sa.String),
    sa.column("problem_id", sa.String),
    sa.column("version", sa.Integer),
    sa.column("content_hash", sa.String),
    sa.column("approval", sa.String),
    sa.column("created_at", sa.DateTime),
)


def upgrade():
    release = approved_release(SEED_RELEASE)
    reviewed = datetime.fromisoformat(release["reviewed_on"])
    by_source = {row["key"]: source_id(row) for row in release["sources"]}
    topic = {row["id"]: row["topic"] for row in release["patterns"]}
    op.bulk_insert(
        sources,
        [
            {
                "id": source_id(row),
                "name": row["name"],
                "canonical_url": row["url"],
                "kind": row["kind"],
                "rights_status": "link_only",
                "rights_evidence": row["scope"],
                "verified_at": reviewed,
            }
            for row in release["sources"]
        ],
    )
    op.bulk_insert(
        problems,
        [
            {
                "id": problem_id(row),
                "source_id": by_source[row["source"]],
                "title": row["title"],
                "mode": "verified",
                "hosting": "external",
                "original_url": row["url"],
                "topic": topic[row["pattern"]],
                "difficulty": row["difficulty"],
            }
            for row in release["problems"]
        ],
    )
    op.bulk_insert(
        versions,
        [
            {
                "id": version_id(row, SEED_RELEASE),
                "problem_id": problem_id(row),
                "version": 1,
                "content_hash": fingerprint(row),
                "approval": "approved",
                "created_at": reviewed,
            }
            for row in release["problems"]
        ],
    )
    op.create_table(
        "external_progress",
        sa.Column(
            "user_id",
            sa.String(36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "version_id", sa.String(36), sa.ForeignKey("problem_versions.id"), primary_key=True
        ),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint("status IN ('attempted','self_reported')", name="ck_external_status"),
    )


def downgrade():
    release = approved_release(SEED_RELEASE)
    op.drop_table("external_progress")
    op.execute(
        versions.delete().where(
            versions.c.id.in_([version_id(r, SEED_RELEASE) for r in release["problems"]])
        )
    )
    op.execute(
        problems.delete().where(problems.c.id.in_([problem_id(r) for r in release["problems"]]))
    )
    op.execute(sources.delete().where(sources.c.id.in_([source_id(r) for r in release["sources"]])))
