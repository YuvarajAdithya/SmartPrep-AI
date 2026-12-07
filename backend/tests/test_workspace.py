from smartprep.models import WorkspaceDraft

BASE = "/api/v1/workspace"
ORIGIN = {"Origin": "https://127.0.0.1:8086"}
PYTHON = BASE + "/warming-steps/python"


def register(client, email):
    account = client.post(
        "/api/v1/auth/register",
        headers=ORIGIN,
        json={
            "email": email,
            "password": "workspace local test password",
        },
    )
    assert account.status_code == 201
    return client.get(BASE).json["csrf_token"]


def save(client, token, path, code, revision, origin=ORIGIN):
    return client.put(
        path, headers={**origin, "X-CSRF-Token": token}, json={"code": code, "revision": revision}
    )


def test_starter_and_private_revisioned_drafts(app, client):
    assert client.get(BASE).status_code == 401
    token = register(client, "editor@example.test")
    initial = client.get(PYTHON).json
    assert initial["revision"] == 0 and initial["code"] == initial["starter"]
    assert initial["samples"][0]["output"] == "2"
    assert "def count_warming_steps" in initial["starter"]
    assert "std::vector" in client.get(BASE + "/warming-steps/cpp").json["starter"]
    assert "class Solution" in client.get(BASE + "/warming-steps/java").json["starter"]
    assert all("actual" not in case for case in initial["samples"])
    saved_code = "# student text\nreturn 2\n"
    assert save(client, token, PYTHON, saved_code, 0).json["revision"] == 1
    assert save(client, token, PYTHON, saved_code, 0).json["revision"] == 1
    assert save(client, token, PYTHON, "stale", 0).status_code == 409
    assert client.get(PYTHON).json["code"] == saved_code
    assert client.get(BASE + "/first-repeat/python").json["revision"] == 0
    assert client.get(BASE + "/warming-steps/java").json["revision"] == 0
    assert save(client, token, PYTHON, "", 1).json["revision"] == 2
    assert client.get(PYTHON).json["code"] == ""
    second = app.test_client()
    register(second, "other-editor@example.test")
    assert second.get(PYTHON).json["revision"] == 0


def test_draft_validation_origin_csrf_export_reset_and_delete(app, client):
    token = register(client, "private-editor@example.test")
    assert save(client, "bad", PYTHON, "x", 0).status_code == 403
    assert save(client, token, PYTHON, "x", 0, origin={}).status_code == 403
    assert save(client, token, BASE + "/other/python", "x", 0).status_code == 404
    for code, revision in [(5, 0), ("# ok", True), ("x" * 8193, 0), ("\0", 0), ("\ud800", 0)]:
        assert save(client, token, PYTHON, code, revision).status_code == 400
    assert save(client, token, PYTHON, "# saved draft", 0).status_code == 200
    exported = client.get("/api/v1/auth/export").json
    assert exported["workspace_drafts"][0]["code"] == "# saved draft"
    assert exported["submissions"] == []
    headers = {**ORIGIN, "X-CSRF-Token": token}
    assert client.post("/api/v1/auth/reset-learning", headers=headers).status_code == 200
    assert client.get(PYTHON).json["revision"] == 0
    assert save(client, token, PYTHON, "# new draft", 0).status_code == 200
    assert (
        client.delete(
            "/api/v1/auth/profile", headers=headers, json={"confirm": "DELETE"}
        ).status_code
        == 200
    )
    with app.extensions["db_sessions"]() as db:
        assert db.query(WorkspaceDraft).count() == 0
