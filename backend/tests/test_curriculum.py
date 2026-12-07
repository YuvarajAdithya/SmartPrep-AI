import pytest

from smartprep.curriculum_content import LESSONS, VERSION
from smartprep.models import CurriculumProgress

ROOT = "/api/v1/curriculum"
ORIGIN = {"Origin": "https://127.0.0.1:8083"}


def register(client, email="student@example.test"):
    response = client.post(
        "/api/v1/auth/register",
        headers=ORIGIN,
        json={
            "email": email,
            "password": "curriculum testing password",
        },
    )
    assert response.status_code == 201
    return client.get(ROOT).json["csrf_token"]


def answers(lesson):
    return {q.id: q.answer for q in lesson.quiz}


def send(client, csrf, path, payload, *, origin=ORIGIN):
    return client.post(path, headers={**origin, "X-CSRF-Token": csrf}, json=payload)


@pytest.mark.parametrize(
    ("language", "snippet"),
    [
        ("python", "print(tickets * price)"),
        ("cpp", "std::cout << tickets * price"),
        ("java", "System.out.println(tickets * price)"),
    ],
)
def test_unlock_and_complete_every_lesson(client, language, snippet):
    csrf = register(client)
    route = ROOT + "/" + language
    first = client.get(route).json
    assert first["completed"] == 0
    assert [lesson["status"] for lesson in first["lessons"]] == ["available"] + ["locked"] * 5
    assert client.get(route + "/conditions").status_code == 409
    assert (
        send(
            client,
            csrf,
            route + "/conditions/quiz",
            {
                "content_version": VERSION,
                "answers": answers(LESSONS[1]),
            },
        ).status_code
        == 409
    )
    for index, lesson in enumerate(LESSONS):
        path = route + "/" + lesson.id
        detail = client.get(path)
        assert detail.status_code == 200
        assert all(set(q) == {"id", "prompt", "choices"} for q in detail.json["quiz"])
        if index == 0:
            assert snippet in detail.json["example"]["code"]
        result = send(
            client,
            csrf,
            path + "/quiz",
            {
                "content_version": detail.json["content_version"],
                "answers": answers(lesson),
            },
        )
        assert result.json["passed"]
        assert result.json["correct"] == 2
        assert client.get(route).json["completed"] == index + 1
    other_language = "java" if language != "java" else "python"
    assert client.get(ROOT + "/" + other_language).json["completed"] == 0


def test_validation_low_score_retry_and_monotonic_completion(client):
    csrf = register(client)
    route = ROOT + "/python/values/quiz"
    right = answers(LESSONS[0])
    user_input = {"content_version": VERSION, "answers": right}
    assert send(client, "wrong-token", route, user_input).status_code == 403
    assert send(client, csrf, route, user_input, origin={}).status_code == 403
    assert send(client, csrf, route, {**user_input, "content_version": "old"}).status_code == 409
    assert (
        send(client, csrf, route, {**user_input, "answers": {"expression": 1}}).status_code == 400
    )
    assert (
        send(
            client,
            csrf,
            route,
            {
                **user_input,
                "answers": {**right, "expression": True},
            },
        ).status_code
        == 400
    )
    wrong = {**user_input, "answers": {**right, "expression": 0}}
    assert send(client, csrf, route, wrong).json["completed"] is False
    assert client.get(ROOT + "/python").json["lessons"][0]["status"] == "in_progress"
    assert client.get(ROOT + "/python/conditions").status_code == 409
    passed = send(client, csrf, route, user_input)
    assert passed.json["completed"] is True
    later = send(client, csrf, route, wrong).json
    assert later["passed"] is False and later["completed"] is True
    assert later["best_correct"] == 2
    assert client.get(ROOT + "/python/conditions").status_code == 200


def test_preferred_language_and_student_owned_export_reset_delete(app, client):
    assert client.get(ROOT).status_code == 401
    csrf = register(client)
    assert client.get(ROOT).json["preferred_language"] == "python"
    setup = client.put(
        "/api/v1/onboarding/setup",
        headers={**ORIGIN, "X-CSRF-Token": csrf},
        json={"language": "java", "goal": "dsa", "experience": "some"},
    )
    assert setup.status_code == 200
    assert client.get(ROOT).json["preferred_language"] == "java"
    assert client.get(ROOT + "/unknown").status_code == 404
    assert client.get(ROOT + "/java/unknown").status_code == 404

    other = app.test_client()
    other_csrf = register(other, "other@example.test")
    payload = {"content_version": VERSION, "answers": answers(LESSONS[0])}
    path = ROOT + "/java/values/quiz"
    assert send(client, csrf, path, payload).status_code == 200
    assert other.get(ROOT + "/java").json["completed"] == 0
    assert other.get("/api/v1/auth/export").json["curriculum_progress"] == []
    assert send(other, other_csrf, path, payload).status_code == 200

    records = client.get("/api/v1/auth/export").json["curriculum_progress"]
    assert len(records) == 1 and records[0]["best_correct"] == 2
    assert send(client, csrf, "/api/v1/auth/reset-learning", {}).status_code == 200
    assert client.get(ROOT + "/java").json["completed"] == 0
    assert other.get(ROOT + "/java").json["completed"] == 1
    with app.extensions["db_sessions"]() as db:
        assert db.query(CurriculumProgress).count() == 1
    assert (
        other.delete(
            "/api/v1/auth/profile",
            headers={**ORIGIN, "X-CSRF-Token": other_csrf},
            json={"confirm": "DELETE"},
        ).status_code
        == 200
    )
    with app.extensions["db_sessions"]() as db:
        assert db.query(CurriculumProgress).count() == 0
