import pytest
from flask import request

from smartprep import create_app


def test_liveness_does_not_need_dependencies(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    app = create_app({"TESTING": True})
    response = app.test_client().get("/api/v1/health/live")
    assert response.status_code == 200
    assert response.json == {"status": "ok", "service": "smartprep-api", "stage": 1}


def test_readiness_checks_migrations_and_redis(client):
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 200
    assert response.json["checks"] == {"database": "ready", "redis": "ready"}


@pytest.mark.parametrize("dependency", ["database", "redis"])
def test_readiness_fails_honestly(app, client, dependency):
    if dependency == "database":
        app.extensions["db_engine"] = None
    else:
        app.extensions["redis"].ping.side_effect = RuntimeError("secret-password")
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 503
    assert response.json["checks"][dependency] == "unavailable"
    assert "secret-password" not in response.text


def test_unmigrated_database_is_not_ready(app, client):
    from sqlalchemy import text

    with app.extensions["db_engine"].begin() as connection:
        connection.execute(text("DELETE FROM alembic_version"))
    assert client.get("/api/v1/health/ready").status_code == 503


def test_security_headers_and_request_ids(client):
    first = client.get("/api/v1/health/live", headers={"X-Request-ID": "attacker"})
    second = client.get("/api/v1/health/live")
    assert first.headers["X-Request-ID"] != second.headers["X-Request-ID"]
    assert first.headers["X-Request-ID"] != "attacker"
    assert first.headers["X-Content-Type-Options"] == "nosniff"
    assert first.headers["Cache-Control"] == "no-store"
    assert "Access-Control-Allow-Origin" not in first.headers


def test_errors_are_json_and_preserve_http_semantics(client):
    missing = client.get("/missing")
    assert missing.status_code == 404
    assert missing.json["error"]["request_id"] == missing.headers["X-Request-ID"]
    wrong_method = client.post("/api/v1/health/live")
    assert wrong_method.status_code == 405
    assert "GET" in wrong_method.headers["Allow"]


def test_internal_error_does_not_leak_secrets(app, client):
    @app.get("/fail")
    def fail():
        raise RuntimeError("secret-password")

    response = client.get("/fail")
    assert response.status_code == 500
    assert "secret-password" not in response.text


def test_request_body_size_limit(app, client):
    @app.post("/body")
    def body():
        return {"length": len(request.get_data())}

    assert client.post("/body", data=b"x" * 65537).status_code == 413


def test_capabilities_do_not_claim_future_features(client):
    features = client.get("/api/v1/capabilities").json["features"]
    assert features["judge"] == "disabled_until_isolation_verified"
    assert features["authentication"] == "planned_stage_3"
