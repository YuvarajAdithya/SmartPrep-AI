import io
from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from smartprep.db import Base
from smartprep.models import LearningConsent, User

BACKEND = Path(__file__).resolve().parents[1]


def test_migration_roundtrip_and_model_drift(migrated_url):
    engine = create_engine(migrated_url)
    config = Config(str(BACKEND / "alembic.ini"))
    with engine.connect() as connection:
        assert compare_metadata(MigrationContext.configure(connection), Base.metadata) == []
    command.downgrade(config, "base")
    assert inspect(engine).get_table_names() == ["alembic_version"]
    command.upgrade(config, "head")
    assert len(inspect(engine).get_table_names()) == 11
    engine.dispose()


def test_mysql_migration_sql_compiles_without_server(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "mysql+pymysql://unused:unused@localhost/smartprep")
    output = io.StringIO()
    config = Config(str(BACKEND / "alembic.ini"), output_buffer=output)
    command.upgrade(config, "head", sql=True)
    sql = output.getvalue()
    assert "CREATE TABLE users" in sql
    assert "FOREIGN KEY(problem_version_id)" in sql
    assert "ck_submission_verdict" in sql
    assert "JSON" in sql


def test_stage3_account_survives_onboarding_migration(migrated_url):
    config = Config(str(BACKEND / "alembic.ini"))
    command.downgrade(config, "0002_accounts")
    engine = create_engine(migrated_url)
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO users (id, email, role, active, created_at, display_name) "
                "VALUES ('old-id', 'learner@example.test', 'student', TRUE, "
                "CURRENT_TIMESTAMP, 'Sam')"
            )
        )
    command.upgrade(config, "head")
    with engine.connect() as connection:
        assert (
            connection.execute(
                text("SELECT display_name FROM users WHERE id='old-id'")
            ).scalar_one()
            == "Sam"
        )
    assert "student_onboarding" in inspect(engine).get_table_names()
    engine.dispose()


def test_unique_email_and_role_constraint(app):
    with app.extensions["db_sessions"]() as session:
        session.add(User(email="same@example.test"))
        session.commit()
        session.add(User(email="same@example.test"))
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()
        session.add(User(email="other@example.test", role="superuser"))
        with pytest.raises(IntegrityError):
            session.commit()


def test_personalization_is_opt_in(app):
    with Session(app.extensions["db_engine"]) as session:
        user = User(email="private@example.test")
        session.add(user)
        session.flush()
        consent = LearningConsent(user_id=user.id)
        session.add(consent)
        session.flush()
        assert consent.personalized_analysis is False
