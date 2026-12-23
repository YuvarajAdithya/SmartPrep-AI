import json
from unittest.mock import Mock
from uuid import uuid4

import httpx
import pytest
from test_workspace import ORIGIN, register

from smartprep.integrations.ollama import OllamaProvider, ProviderUnavailable
from smartprep.models import (
    JudgeJob,
    LearningConsent,
    LearningEvent,
    PracticeAttempt,
    PracticeExercise,
    StudentOnboarding,
    Submission,
    User,
    now,
)
from smartprep.practice_content import (
    SCENARIOS,
    fallback,
    oracle,
    parse_candidate,
    reference_source,
    validate,
)

BASE = "/api/v1/practice"


def candidate(family):
    content = fallback(family)
    return {
        "family": family,
        "scenario": content["scenario"],
        "reference": content["reference"],
        "tests": content["tests"],
    }


def test_local_provider_requests_structured_drafts():
    from smartprep.practice_content import draft_schema

    schema = draft_schema("first-repeat")

    def respond(request):
        body = json.loads(request.content)
        assert body["format"] == schema
        assert body["stream"] is False
        return httpx.Response(200, json={"done": True, "response": "{}"})

    provider = OllamaProvider("http://127.0.0.1:11434", "local-model", httpx.MockTransport(respond))
    assert provider.generate_json("Draft a practice exercise.", schema) == "{}"


@pytest.mark.parametrize("family", SCENARIOS)
def test_original_templates_and_independent_validation(family):
    draft = candidate(family)
    assert validate(parse_candidate(json.dumps(draft)), family) == fallback(family)
    fenced = "```json\n" + json.dumps(draft) + "\n```"
    assert validate(parse_candidate(fenced), family) == fallback(family)
    for index, scenario in enumerate(SCENARIOS[family]):
        content = fallback(family, index)
        assert content["scenario"] == scenario
        assert content["tests"]
        assert all(oracle(family, case["values"]) == case["expected"] for case in content["tests"])
    for change in (
        {"reference": "def unexpected():\n    return 0"},
        {"scenario": "unknown"},
        {"tests": [{"values": [], "expected": 0}]},
        {"tests": [*draft["tests"][:-1], {"values": [True], "expected": 0}]},
        {"tests": [*draft["tests"][:-1], {"values": [2, 3], "expected": 999}]},
        {"tests": [draft["tests"][0]] * 5},
        {"extra": "unexpected"},
    ):
        with pytest.raises(ValueError):
            validate({**draft, **change}, family)
    with pytest.raises(ValueError):
        parse_candidate("not JSON")


def test_generation_fallback_and_ownership(app, client):
    token = register(client, "practice@example.test")
    headers = {**ORIGIN, "X-CSRF-Token": token}
    provider = app.extensions["mentor_provider"] = Mock()
    provider.generate_json.return_value = json.dumps(candidate("first-repeat"))
    app.extensions["redis"].lock.return_value.acquire.return_value = True
    response = client.post(BASE, headers=headers, json={"focus": "sequences"})
    assert response.status_code == 201
    exercise = response.json["exercise"]
    assert exercise["origin"] == "ai" and exercise["family"] == "first-repeat"
    assert "reference" not in exercise
    assert client.get(BASE + "/" + exercise["id"]).status_code == 200
    assert client.get(BASE + "/" + exercise["id"] + "/reference").status_code == 409
    provider.generate_json.return_value = "invalid draft"
    rejected = client.post(BASE, headers=headers, json={"focus": "control"}).json["exercise"]
    assert rejected["origin"] == "fallback" and rejected["fallback_reason"] == "draft_rejected"
    provider.generate_json.side_effect = ProviderUnavailable()
    unavailable = client.post(BASE, headers=headers, json={"focus": "auto"}).json["exercise"]
    assert unavailable["fallback_reason"] == "model_unavailable"
    assert client.post(BASE, headers=headers, json={"focus": "unknown"}).status_code == 400
    other = app.test_client()
    register(other, "other-practice@example.test")
    assert other.get(BASE + "/" + exercise["id"]).status_code == 404
    assert len(client.get(BASE).json["exercises"]) == 3
    assert reference_source("first-repeat") not in str(client.get(BASE).json)


def test_practice_judging_and_learning_provenance(app, client, monkeypatch):
    import smartprep.practice_api as practice_api

    token = register(client, "practice-judge@example.test")
    headers = {**ORIGIN, "X-CSRF-Token": token}
    app.extensions["mentor_provider"] = Mock()
    app.extensions["mentor_provider"].generate_json.side_effect = ProviderUnavailable()
    app.extensions["redis"].lock.return_value.acquire.return_value = True
    exercise = client.post(BASE, headers=headers, json={"focus": "sequences"}).json["exercise"]
    path = BASE + "/" + exercise["id"]
    payload = {
        "language": "python",
        "source": "def first_repeat(a):\n    return -1\n",
        "key": str(uuid4()),
    }
    monkeypatch.setattr(practice_api, "available", lambda: False)
    assert client.post(path + "/submit", headers=headers, json=payload).status_code == 503
    monkeypatch.setattr(practice_api, "available", lambda: True)
    response = client.post(path + "/submit", headers=headers, json=payload)
    assert response.status_code == 202
    identifier = response.json["id"]
    assert client.post(path + "/submit", headers=headers, json=payload).json["id"] == identifier
    with app.extensions["db_sessions"].begin() as db:
        assert db.get(PracticeAttempt, identifier).practice_id == exercise["id"]
        submission = db.get(Submission, identifier)
        submission.state, submission.verdict = "completed", "accepted"
        db.get(JudgeJob, identifier).outcome = "accepted"
    assert client.get(path + "/reference").json["reference"] == reference_source("first-repeat")
    assert client.get("/api/v1/judge").json["submissions"] == []
    learning = client.put(
        "/api/v1/learning/preferences", headers=headers, json={"personalized_analysis": True}
    ).json
    assert learning["skills"][0]["id"] == "sequences"
    with app.extensions["db_sessions"]() as db:
        event = db.query(LearningEvent).filter_by(submission_id=identifier).one()
        assert event.payload["exercise"] == "ai-practice:" + exercise["id"]
    export = client.get("/api/v1/auth/export").json
    assert len(export["practice_exercises"]) == len(export["practice_attempts"]) == 1
    assert "reference" not in export["practice_exercises"][0]["content"]
    assert client.post("/api/v1/auth/reset-learning", headers=headers).status_code == 200
    with app.extensions["db_sessions"]() as db:
        assert db.query(PracticeExercise).count() == db.query(Submission).count() == 0


def test_suggested_focus_respects_consent_and_busy_fallback(app, client):
    token = register(client, "focus-practice@example.test")
    headers = {**ORIGIN, "X-CSRF-Token": token}
    with app.extensions["db_sessions"].begin() as db:
        user = db.query(User).filter_by(email="focus-practice@example.test").one()
        db.add(
            StudentOnboarding(
                user_id=user.id,
                language="python",
                goal="dsa",
                experience="some",
                question_version="baseline-v1",
                result={
                    "skills": [
                        {"id": "control", "correct": 2, "total": 2},
                        {"id": "sequences", "correct": 0, "total": 2},
                    ]
                },
            )
        )
    app.extensions["redis"].lock.return_value.acquire.return_value = False
    general = client.post(BASE, headers=headers, json={"focus": "auto"}).json["exercise"]
    assert general["family"] == "warming-steps" and general["fallback_reason"] == "model_busy"
    client.put(
        "/api/v1/learning/preferences", headers=headers, json={"personalized_analysis": True}
    )
    suggested = client.post(BASE, headers=headers, json={"focus": "auto"}).json["exercise"]
    assert suggested["family"] == "first-repeat"
    assert "sequences" in suggested["selection_reason"]


def test_reset_during_generation_does_not_restore_practice(app, client):
    token = register(client, "reset-during-practice@example.test")
    headers = {**ORIGIN, "X-CSRF-Token": token}
    provider = app.extensions["mentor_provider"] = Mock()
    app.extensions["redis"].lock.return_value.acquire.return_value = True

    def reset_during_request(*_):
        with app.extensions["db_sessions"].begin() as db:
            user = db.query(User).filter_by(email="reset-during-practice@example.test").one()
            db.get(LearningConsent, user.id).reset_at = now()
        return json.dumps(candidate("warming-steps"))

    provider.generate_json.side_effect = reset_during_request
    response = client.post(BASE, headers=headers, json={"focus": "control"})
    assert response.status_code == 409
    assert client.get(BASE).json["exercises"] == []
