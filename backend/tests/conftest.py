from pathlib import Path
from unittest.mock import Mock

import pytest
from alembic import command
from alembic.config import Config

from smartprep import create_app

BACKEND = Path(__file__).resolve().parents[1]


@pytest.fixture
def migrated_url(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'test.db'}"
    monkeypatch.setenv("DATABASE_URL", url)
    command.upgrade(Config(str(BACKEND / "alembic.ini")), "head")
    return url


@pytest.fixture
def app(migrated_url):
    app = create_app({"TESTING": True, "DATABASE_URL": migrated_url})
    engine = app.extensions["db_engine"]
    app.extensions["redis"] = Mock()
    app.extensions["redis"].eval.return_value = 1
    yield app
    engine.dispose()


@pytest.fixture
def client(app):
    return app.test_client()
