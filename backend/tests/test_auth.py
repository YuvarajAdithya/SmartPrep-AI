import secrets
from datetime import timedelta

import pytest

from smartprep.auth import digest, require_session
from smartprep.models import AuthSession, User, now


def seed_session(app, *, role="student", active=True, expired=False, revoked=False):
    token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    with app.extensions["db_sessions"]() as session:
        user = User(email=f"{secrets.token_hex(8)}@example.test", role=role, active=active)
        session.add(user)
        session.flush()
        session.add(
            AuthSession(
                id_hash=digest(token),
                user_id=user.id,
                csrf_hash=digest(csrf),
                expires_at=now() + timedelta(hours=-1 if expired else 1),
                revoked_at=now() if revoked else None,
            )
        )
        session.commit()
    return token, csrf


@pytest.mark.parametrize("token", [None, "admin", "x" * 43])
def test_missing_malformed_or_unknown_cookie_is_unauthorized(client, token):
    if token:
        client.set_cookie("smartprep_stage4_session", token)
    assert client.get("/api/v1/auth/me").status_code == 401


@pytest.mark.parametrize("kwargs", [{"expired": True}, {"revoked": True}, {"active": False}])
def test_invalid_session_is_rejected(app, client, kwargs):
    token, _ = seed_session(app, **kwargs)
    client.set_cookie("smartprep_stage4_session", token)
    assert client.get("/api/v1/auth/me").status_code == 401


def test_valid_session_only_returns_public_identity(app, client):
    token, _ = seed_session(app)
    client.set_cookie("smartprep_stage4_session", token)
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 200
    assert set(response.json["user"]) == {"id", "role"}


def test_role_and_csrf_checks(app, client):
    @app.post("/admin-action")
    @require_session(role="admin")
    def action():
        return {"ok": True}

    student, student_csrf = seed_session(app)
    client.set_cookie("smartprep_stage4_session", student)
    assert client.post("/admin-action", headers={"X-CSRF-Token": student_csrf}).status_code == 403
    admin, csrf = seed_session(app, role="admin")
    client.set_cookie("smartprep_stage4_session", admin)
    assert client.post("/admin-action").status_code == 403
    assert client.post("/admin-action", headers={"X-CSRF-Token": "x" * 43}).status_code == 403
    assert client.post("/admin-action", headers={"X-CSRF-Token": csrf}).status_code == 200


def test_unconfigured_auth_storage_fails_closed(app, client):
    app.extensions.pop("db_sessions")
    client.set_cookie("smartprep_stage4_session", secrets.token_urlsafe(32))
    assert client.get("/api/v1/auth/me").status_code == 503
