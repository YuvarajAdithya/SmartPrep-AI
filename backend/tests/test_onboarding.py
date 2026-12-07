import pytest

BASE = "/api/v1/onboarding"
ORIGIN = {"Origin": "https://127.0.0.1:8084"}
SETUP = {"language": "python", "goal": "dsa", "experience": "new"}
ANSWERS = {"assignment": 2, "expression": 0, "boundary": 1, "loop": 1, "index": 1, "last": 0}


def student(client, email="learner@example.test"):
    registered = client.post(
        "/api/v1/auth/register",
        headers=ORIGIN,
        json={
            "email": email,
            "password": "review-only testing password",
        },
    )
    assert registered.status_code == 201
    return registered.json["user"]["id"]


def access(client):
    return client.get(BASE)


def change(client, path, body, *, method="POST", csrf=None, origin=ORIGIN):
    headers = dict(origin)
    headers["X-CSRF-Token"] = csrf if csrf is not None else access(client).json["csrf_token"]
    return client.open(path, method=method, json=body, headers=headers)


def start(client, **choices):
    response = change(client, BASE + "/setup", {**SETUP, **choices}, method="PUT")
    assert response.status_code == 200
    return response.json


def submit(client, state, answers=ANSWERS):
    return change(
        client,
        BASE + "/assessment",
        {
            "assessment_id": state["setup"]["assessment_id"],
            "answers": answers,
        },
    )


@pytest.mark.parametrize(
    ("language", "snippet"),
    [
        ("python", "print(x)"),
        ("cpp", "std::cout << x;"),
        ("java", "System.out.println(x);"),
    ],
)
def test_versioned_questions_and_server_score(client, language, snippet):
    student(client)
    state = start(client, language=language)
    assert state["setup"]["question_version"] == "baseline-v1"
    assert state["questions"][0]["code"].endswith(snippet)
    assert len(state["questions"]) == 6
    assert all(
        set(question) == {"code", "choices", "id", "prompt"} for question in state["questions"]
    )
    result = submit(client, state)
    assert result.status_code == 200
    assert result.json["result"]["correct"] == 4
    assert [skill["correct"] for skill in result.json["result"]["skills"]] == [2, 1, 1]
    assert result.json["recommendation"]["title"] == "Compare two ways to find a maximum"
    assert result.json["recommendation"]["personalized"] is False
    assert access(client).json["result"] == result.json["result"]
    assert submit(client, state).json["result"] == result.json["result"]
    assert submit(client, state, {**ANSWERS, "last": 3}).status_code == 409


def test_assessment_auth_and_validation(app, client):
    assert access(client).status_code == 401
    student(client)
    assert change(client, BASE + "/setup", SETUP, method="PUT", csrf="wrong").status_code == 403
    assert change(client, BASE + "/setup", SETUP, method="PUT", origin={}).status_code == 403
    invalid = change(client, BASE + "/setup", {**SETUP, "language": []}, method="PUT")
    assert invalid.status_code == 400
    state = start(client)
    assert submit(client, state, {"assignment": 2}).status_code == 400
    assert submit(client, state, {**ANSWERS, "last": False}).status_code == 400
    assert submit(client, state, {**ANSWERS, "last": 4}).status_code == 400
    with app.extensions["db_engine"].begin() as db:
        from sqlalchemy import text

        db.execute(text("UPDATE users SET role='admin'"))
    assert access(client).status_code == 403


def test_consent_controls_recommendation_and_privacy_is_scoped(app, client):
    student(client)
    state = start(client)
    assert submit(client, state).status_code == 200
    change(client, "/api/v1/auth/profile", {"personalized_analysis": True}, method="PATCH")
    suggestion = access(client).json["recommendation"]
    assert suggestion["personalized"] is True
    assert suggestion["reason"] == "Conditions and loops: 1 of 2 correct."
    change(client, "/api/v1/auth/profile", {"personalized_analysis": False}, method="PATCH")
    assert access(client).json["recommendation"]["personalized"] is False

    other = app.test_client()
    student(other, email="another@example.test")
    assert access(other).json["setup"] is None
    assert submit(other, state).status_code == 409
    assert client.get("/api/v1/auth/export").json["baseline_assessment"]["result"]["correct"] == 4
    assert other.get("/api/v1/auth/export").json["baseline_assessment"] is None
    start(other, language="java")
    assert change(client, "/api/v1/auth/reset-learning", {}).status_code == 200
    assert access(client).json["result"] is None
    assert access(client).json["setup"] is None
    assert access(other).json["setup"]["language"] == "java"
    assert (
        change(other, "/api/v1/auth/profile", {"confirm": "DELETE"}, method="DELETE").status_code
        == 200
    )

    from smartprep.models import StudentOnboarding

    with app.extensions["db_sessions"]() as db:
        assert db.query(StudentOnboarding).count() == 0


def test_switch_and_retake_invalidate_old_attempt_only_when_needed(client):
    student(client)
    first = start(client)
    assert submit(client, first).status_code == 200
    same = start(client, goal="interviews")
    assert same["setup"]["assessment_id"] == first["setup"]["assessment_id"]
    assert same["recommendation"]["title"] == "Explain a sequence scan aloud"
    second = change(
        client, BASE + "/retake", {"assessment_id": same["setup"]["assessment_id"]}
    ).json
    assert second["result"] is None
    assert second["setup"]["assessment_id"] != same["setup"]["assessment_id"]
    assert submit(client, first).status_code == 409
    third = start(client, language="java")
    assert third["setup"]["assessment_id"] != second["setup"]["assessment_id"]
    assert submit(client, second).status_code == 409
    assert submit(client, third).status_code == 200
