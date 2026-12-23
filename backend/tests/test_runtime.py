"""Actual infrastructure checks. Skipped unless explicitly enabled on a test database."""

import os
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from redis import Redis
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError, OperationalError

from smartprep import models  # noqa: F401
from smartprep.db import Base

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.getenv("RUN_INTEGRATION") != "1",
        reason="Requires real MySQL and Redis; RUN_INTEGRATION=1",
    ),
]


def test_real_mysql_migration_and_constraints():
    url = os.environ["DATABASE_URL"]
    assert url.startswith("mysql+pymysql://"), "Integration must use real MySQL"
    command.upgrade(Config(str(Path(__file__).resolve().parents[1] / "alembic.ini")), "head")
    engine = create_engine(url)
    with engine.connect() as connection:
        assert (
            connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
            == "0010_ai_practice"
        )
        assert compare_metadata(MigrationContext.configure(connection), Base.metadata) == []
        transaction = connection.get_transaction()
        connection.execute(
            text(
                "INSERT INTO users (id,email,`role`,active,created_at) "
                "VALUES (:id,:email,'student',1,UTC_TIMESTAMP())"
            ),
            {"id": str(uuid4()), "email": f"{uuid4()}@example.test"},
        )
        transaction.rollback()
    engine.dispose()


def test_real_redis_roundtrip():
    redis = Redis.from_url(os.environ["REDIS_URL"], socket_timeout=3)
    key = f"smartprep:test:{uuid4()}"
    try:
        assert redis.ping()
        assert redis.set(key, "stage1", ex=10)
        assert redis.get(key) == b"stage1"
    finally:
        redis.delete(key)
        redis.close()


@pytest.mark.parametrize("operation", ["reset", "delete"])
def test_real_mysql_practice_cleanup(operation):
    from test_workspace import ORIGIN, register

    from smartprep import create_app
    from smartprep.judge_catalog import JUDGE_VERSIONS
    from smartprep.practice_content import fallback, fingerprint

    app = create_app({"DATABASE_URL": os.environ["DATABASE_URL"], "TESTING": True})
    client = app.test_client()
    email = f"practice-db-{uuid4()}@example.test"
    csrf = register(client, email)
    headers = {**ORIGIN, "X-CSRF-Token": csrf}
    try:
        with app.extensions["db_sessions"].begin() as db:
            user = db.query(models.User).filter_by(email=email).one()
            content = fallback("first-repeat")
            exercise = models.PracticeExercise(
                user_id=user.id,
                origin="fallback",
                content=content,
                content_hash=fingerprint(content),
                selection_reason="Database test",
            )
            submission = models.Submission(
                user_id=user.id,
                problem_version_id=JUDGE_VERSIONS["first-repeat"],
                idempotency_key=str(uuid4()),
                language="python",
            )
            db.add_all([exercise, submission])
            db.flush()
            exercise_id, submission_id = exercise.id, submission.id
            db.add(models.JudgeJob(submission_id=submission_id, source="pass", samples_only=False))
            db.add(models.PracticeAttempt(submission_id=submission_id, practice_id=exercise_id))
        if operation == "reset":
            response = client.post("/api/v1/auth/reset-learning", headers=headers)
        else:
            response = client.delete(
                "/api/v1/auth/profile", headers=headers, json={"confirm": "DELETE"}
            )
        assert response.status_code == 200
        with app.extensions["db_sessions"]() as db:
            assert db.get(models.PracticeExercise, exercise_id) is None
            assert db.get(models.Submission, submission_id) is None
            assert db.get(models.PracticeAttempt, submission_id) is None
    finally:
        client.delete("/api/v1/auth/profile", headers=headers, json={"confirm": "DELETE"})
        app.extensions["db_engine"].dispose()


def test_real_mysql_constraints_and_unicode():
    engine = create_engine(os.environ["DATABASE_URL"])
    user_id = str(uuid4())
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            payload = {
                "id": user_id,
                "email": f"student-{uuid4()}@example.test",
                "role": "student",
                "active": True,
                "created_at": models.now(),
            }
            connection.execute(models.User.__table__.insert().values(**payload))
            with pytest.raises(IntegrityError):
                with connection.begin_nested():
                    connection.execute(
                        models.User.__table__.insert().values(**{**payload, "id": str(uuid4())})
                    )
            with pytest.raises(OperationalError) as rejected_role:
                with connection.begin_nested():
                    connection.execute(
                        models.User.__table__.insert().values(
                            **{
                                **payload,
                                "id": str(uuid4()),
                                "email": f"{uuid4()}@example.test",
                                "role": "superuser",
                            }
                        )
                    )
            assert rejected_role.value.orig.args[0] == 3819
            with pytest.raises(IntegrityError):
                with connection.begin_nested():
                    connection.execute(
                        models.AuthSession.__table__.insert().values(
                            id_hash=uuid4().hex * 2,
                            user_id=str(uuid4()),
                            csrf_hash=uuid4().hex * 2,
                            expires_at=models.now(),
                        )
                    )
            source_id = str(uuid4())
            connection.execute(
                models.ContentSource.__table__.insert().values(
                    id=source_id,
                    name="स्वतंत्र अभ्यास 🧩",
                    canonical_url="https://example.test",
                    kind="tutorial",
                    rights_status="original",
                )
            )
            assert (
                connection.execute(
                    text("SELECT name FROM content_sources WHERE id=:id"), {"id": source_id}
                ).scalar()
                == "स्वतंत्र अभ्यास 🧩"
            )
        finally:
            transaction.rollback()
    engine.dispose()
