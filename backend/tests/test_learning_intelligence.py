from datetime import datetime, timedelta
from unittest.mock import Mock

from test_workspace import ORIGIN, register

from smartprep.dsa_release import approved_release, version_id
from smartprep.judge_catalog import JUDGE_VERSIONS
from smartprep.models import (
    CurriculumProgress,
    ExternalProgress,
    JudgeJob,
    LearningEvent,
    SkillEstimate,
    StudentOnboarding,
    Submission,
    User,
)

BASE = "/api/v1/learning"


def headers(token):
    return {**ORIGIN, "X-CSRF-Token": token}


def enable(client, token, **options):
    return client.put(
        BASE + "/preferences",
        headers=headers(token),
        json={"personalized_analysis": True, **options},
    )


def seed(app, email):
    catalog = approved_release()["problems"][0]
    with app.extensions["db_sessions"].begin() as db:
        user = db.query(User).filter_by(email=email).one()
        db.add(
            StudentOnboarding(
                user_id=user.id,
                language="python",
                goal="dsa",
                experience="some",
                question_version="baseline-v1",
                result={"skills": [{"id": "values", "correct": 1, "total": 2}]},
            )
        )
        db.add(
            CurriculumProgress(
                user_id=user.id,
                language="python",
                lesson_id="values",
                content_version="fundamentals-v1",
                best_correct=2,
            )
        )
        vid = version_id(catalog)
        db.add(ExternalProgress(user_id=user.id, version_id=vid, status="self_reported"))
        for i, (outcome, sample) in enumerate(
            [
                ("wrong_answer", False),
                ("accepted", False),
                ("compilation_error", False),
                ("samples_passed", True),
            ]
        ):
            sub = Submission(
                user_id=user.id,
                problem_version_id=JUDGE_VERSIONS["first-repeat"],
                idempotency_key=f"test-{i}",
                language="python",
                state="completed",
                verdict=None if sample else outcome,
                created_at=datetime(2026, 1, 1) + timedelta(minutes=i),
            )
            db.add(sub)
            db.flush()
            db.add(
                JudgeJob(
                    submission_id=sub.id,
                    source="private source",
                    samples_only=sample,
                    outcome=outcome,
                )
            )


def test_evidence_reconciliation_and_student_isolation(app, client):
    token = register(client, "learning@example.test")
    seed(app, "learning@example.test")
    initial = client.get(BASE).json
    assert not initial["personalized_analysis"] and initial["skills"] == []
    result = enable(client, token, teaching_style="detailed")
    assert result.status_code == 200
    data = result.json
    skills = {s["id"]: s for s in data["skills"]}
    assert skills["values"]["score"] == 75 and skills["values"]["evidence_count"] == 2
    assert skills["sequences"]["score"] == 100 and skills["sequences"]["evidence_count"] == 1
    assert data["patterns"] == [
        {"outcome": "compilation_error", "count": 1},
        {"outcome": "wrong_answer", "count": 1},
    ]
    assert len(data["recent"]) == 6
    assert data["recommendations"][0]["skill"] == "values"
    assert data["teaching_style"] == "detailed"
    again = client.post(BASE + "/refresh", headers=headers(token))
    assert again.json["skills"] == data["skills"]
    assert len(again.json["recent"]) == 6
    assert "private source" not in str(again.json)
    other = app.test_client()
    other_token = register(other, "other-learning@example.test")
    assert enable(other, other_token).json["skills"] == []
    assert client.get(BASE).json["skills"] == data["skills"]


def test_consent_reset_and_stale_evidence(app, client):
    token = register(client, "reset-learning@example.test")
    seed(app, "reset-learning@example.test")
    assert enable(client, token).status_code == 200
    with app.extensions["db_sessions"].begin() as db:
        db.query(CurriculumProgress).delete()
    refreshed = client.post(BASE + "/refresh", headers=headers(token)).json
    assert next(s for s in refreshed["skills"] if s["id"] == "values")["score"] == 50
    assert not any(e["kind"] == "lesson_quiz" for e in refreshed["recent"])
    assert (
        client.patch(
            "/api/v1/auth/profile", headers=headers(token), json={"personalized_analysis": False}
        ).status_code
        == 200
    )
    assert client.get(BASE).json["recent"] == []
    with app.extensions["db_sessions"]() as db:
        assert db.query(LearningEvent).count() == db.query(SkillEstimate).count() == 0
    assert enable(client, token).json["skills"]
    assert client.post("/api/v1/auth/reset-learning", headers=headers(token)).status_code == 200
    assert client.get(BASE).json["personalized_analysis"] is False
    assert enable(client, token).json["skills"] == []


def test_hint_observations_and_teaching_style(app, client):
    token = register(client, "hints@example.test")
    provider = app.extensions["mentor_provider"] = Mock()
    provider.generate.return_value = "Try a small example."
    app.extensions["redis"].lock.return_value.acquire.return_value = True
    payload = {
        "exercise": "first-repeat",
        "language": "python",
        "mode": "hint",
        "source": "private source",
        "hint_level": 2,
    }
    assert client.post("/api/v1/mentor", headers=headers(token), json=payload).status_code == 200
    assert enable(client, token, teaching_style="concise").status_code == 200
    assert client.post("/api/v1/mentor", headers=headers(token), json=payload).status_code == 200
    assert provider.generate.call_args.args[0].startswith("Keep the response brief.")
    data = client.post(BASE + "/refresh", headers=headers(token)).json
    assert data["hints"]["requests"] == 1
    assert data["hints"]["exercises"] == [
        {"exercise": "first-repeat", "requests": 1, "full_attempts": 0}
    ]
    assert "private source" not in str(data)
    assert client.post("/api/v1/mentor", headers=headers(token), json=payload).status_code == 200
    repeated = client.post(BASE + "/refresh", headers=headers(token)).json
    assert repeated["hints"]["requests"] == 2
    assert repeated["recommendations"][-1]["href"] == "#workspace"
    assert (
        client.put(
            BASE + "/preferences", headers=headers(token), json={"teaching_style": "x"}
        ).status_code
        == 400
    )
