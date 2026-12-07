from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import httpx
from redis.exceptions import ConnectionError

from smartprep.github import exchange
from smartprep.models import AuthSession, LearningEvent, User

ORIGIN = {"Origin": "https://127.0.0.1:8083"}
PASSWORD = "stage-three test password"


def request(client, path, *, method="POST", body=None, csrf=None):
    headers = dict(ORIGIN)
    if csrf:
        headers["X-CSRF-Token"] = csrf
    return client.open("/api/v1/auth/" + path, method=method, json=body, headers=headers)


def test_registration_session_rotation_and_csrf(app, client):
    credentials = {"email": "  Student@Example.test ", "password": PASSWORD}
    assert client.post("/api/v1/auth/register", json=credentials).status_code == 403
    assert request(client, "register", body={**credentials, "role": "admin"}).status_code == 400
    response = request(client, "register", body=credentials)
    assert response.status_code == 201
    assert response.json["user"]["email"] == "student@example.test"
    assert response.json["user"]["role"] == "student"
    cookie = response.headers["Set-Cookie"]
    assert all(value in cookie for value in ("Secure", "HttpOnly", "SameSite=Lax", "Path=/"))
    original = client.get_cookie("smartprep_stage5_session").value
    assert request(client, "register", body=credentials).status_code == 409
    assert request(client, "logout").status_code == 403
    assert request(client, "login", body=credentials).status_code == 200
    assert client.get_cookie("smartprep_stage5_session").value != original
    with app.extensions["db_sessions"]() as db:
        assert all(row.id_hash != original for row in db.query(AuthSession))
        assert db.query(User).one().password_hash.startswith("scrypt:")
    old_client = app.test_client()
    old_client.set_cookie("smartprep_stage5_session", original)
    assert old_client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/auth/admin").status_code == 403


def test_recovery_logout_all_and_admin_operator(app, client):
    body = {"email": "admin@example.test", "password": PASSWORD}
    assert request(client, "register", body=body).status_code == 201
    runner = app.test_cli_runner()
    assert runner.invoke(args=["promote-admin", body["email"]]).exit_code == 0
    assert client.get("/api/v1/auth/me").status_code == 401
    assert request(client, "login", body=body).status_code == 200
    assert client.get("/api/v1/auth/admin").status_code == 200
    other = app.test_client()
    assert request(other, "login", body=body).status_code == 200
    code = runner.invoke(args=["issue-recovery", body["email"]]).output.strip()
    reset = {"token": code, "password": PASSWORD + " updated"}
    assert request(client, "recover", body=reset).status_code == 200
    assert request(client, "recover", body=reset).status_code == 400
    assert other.get("/api/v1/auth/me").status_code == 401
    assert request(client, "login", body=body).status_code == 401
    body["password"] = reset["password"]
    assert request(client, "login", body=body).status_code == 200
    assert request(other, "login", body=body).status_code == 200
    csrf = client.get("/api/v1/auth/profile").json["csrf_token"]
    assert request(client, "logout-all", csrf=csrf).status_code == 200
    assert other.get("/api/v1/auth/me").status_code == 401


def test_profile_privacy_is_scoped_to_account(app, client):
    created = request(
        client, "register", body={"email": "private@example.test", "password": PASSWORD}
    )
    user_id = created.json["user"]["id"]
    with app.extensions["db_sessions"].begin() as db:
        other = User(email="other@example.test")
        db.add(other)
        db.flush()
        for owner in [user_id, other.id]:
            db.add(
                LearningEvent(
                    user_id=owner, dedupe_key="test", kind="practice", origin="student", payload={}
                )
            )
    private = client.get("/api/v1/auth/profile").json
    csrf = private["csrf_token"]
    assert private["personalized_analysis"] is False
    assert (
        request(
            client,
            "profile",
            method="PATCH",
            csrf=csrf,
            body={"display_name": "Learner", "personalized_analysis": True},
        ).status_code
        == 200
    )
    exported = client.get("/api/v1/auth/export").json
    assert exported["user"]["display_name"] == "Learner"
    assert [row["user_id"] for row in exported["learning_events"]] == [user_id]
    assert "password_hash" not in exported["user"]
    assert request(client, "reset-learning", csrf=csrf).status_code == 200
    assert client.get("/api/v1/auth/profile").json["personalized_analysis"] is False
    assert (
        request(
            client, "profile", method="DELETE", body={"confirm": "DELETE"}, csrf=csrf
        ).status_code
        == 200
    )
    assert client.get("/api/v1/auth/me").status_code == 401
    with app.extensions["db_sessions"]() as db:
        assert db.query(LearningEvent).count() == 1
        assert db.query(AuthSession).count() == 0
        assert db.query(User).count() == 1


def test_rate_limit_fails_closed(app, client):
    redis = app.extensions["redis"]
    redis.eval.return_value = 51
    redis.ttl.return_value = 43
    login = {"email": "student@example.test", "password": PASSWORD}
    response = request(client, "login", body=login)
    assert response.status_code == 429
    assert response.headers["Retry-After"] == "43"
    redis.eval.side_effect = ConnectionError("offline")
    assert request(client, "login", body=login).status_code == 503


def test_github_bound_state_replay_and_email_collision(app, client):
    app.config.update(GITHUB_CLIENT_ID="id", GITHUB_CLIENT_SECRET="secret")
    redis = app.extensions["redis"]

    def begin():
        start = client.get("/api/v1/auth/github/start")
        params = parse_qs(urlsplit(start.location).query)
        assert params["code_challenge_method"] == ["S256"]
        redis.getdel.return_value = b"verifier"
        return "/api/v1/auth/github/callback?code=fixture&state=" + params["state"][0]

    assert (
        request(
            client, "register", body={"email": "existing@example.test", "password": PASSWORD}
        ).status_code
        == 201
    )
    with patch("smartprep.github.exchange", return_value=("100", "existing@example.test")):
        assert "github-failed" in client.get(begin()).location
    with patch("smartprep.github.exchange", return_value=("200", "new@example.test")) as provider:
        callback = begin()
        assert client.get(callback.replace("state=", "state=x")).location.endswith(
            "github-failed#account"
        )
        provider.assert_not_called()
        callback = begin()
        assert client.get(callback).location == "/#account"
        assert client.get("/api/v1/auth/profile").json["user"]["github_connected"]
        assert "github-failed" in client.get(callback).location
        assert provider.call_count == 1


def test_provider_exchange_requests_only_identity_and_verified_email(app):
    app.config.update(GITHUB_CLIENT_ID="id", GITHUB_CLIENT_SECRET="secret")
    paths = []

    def provider(request):
        paths.append((request.url.host, request.url.path))
        if request.url.host == "github.com":
            posted = parse_qs(request.content.decode())
            assert posted["code_verifier"] == ["fixture-verifier"]
            assert posted["redirect_uri"] == ["https://127.0.0.1:8083/api/v1/auth/github/callback"]
            return httpx.Response(200, json={"access_token": "fixture-access-token"})
        assert request.headers["Authorization"] == "Bearer fixture-access-token"
        if request.url.path == "/user":
            return httpx.Response(200, json={"id": 42})
        return httpx.Response(
            200,
            json=[
                {"email": "bad@example.test", "primary": True, "verified": False},
                {"email": " Verified@Example.test ", "primary": True, "verified": True},
            ],
        )

    transport = httpx.MockTransport(provider)
    transport_client = httpx.Client(transport=transport)
    with app.app_context(), patch("smartprep.github.httpx.Client") as client_class:
        client_class.return_value = transport_client
        assert exchange("fixture-code", b"fixture-verifier") == ("42", "verified@example.test")
    assert paths == [
        ("github.com", "/login/oauth/access_token"),
        ("api.github.com", "/user"),
        ("api.github.com", "/user/emails"),
    ]
