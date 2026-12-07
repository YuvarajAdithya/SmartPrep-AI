"""Student-owned setup and versioned baseline assessment."""

from flask import Blueprint, abort, g, jsonify

from .accounts import data
from .auth import check_origin, require_session
from .baseline import EXPERIENCE, GOALS, LANGUAGES, QUESTIONS, VERSION, next_step, score
from .models import LearningConsent, StudentOnboarding, new_id

onboarding = Blueprint("onboarding", __name__)
onboarding.before_request(check_origin)
FIELDS = {"language": LANGUAGES, "goal": GOALS, "experience": EXPERIENCE}


def current_setup():
    return g.db.get(StudentOnboarding, g.user_id)


def state(row):
    consent = g.db.get(LearningConsent, g.user_id)
    payload = {
        "csrf_token": g.csrf,
        "choices": {key: list(values.items()) for key, values in FIELDS.items()},
        "personalized_analysis": bool(consent and consent.personalized_analysis),
        "setup": None,
        "questions": [],
        "result": None,
        "recommendation": None,
    }
    if row is not None:
        payload["setup"] = {name: getattr(row, name) for name in FIELDS}
        payload["setup"]["assessment_id"] = row.assessment_id
        payload["setup"]["question_version"] = row.question_version
        if row.question_version == VERSION:
            payload["questions"] = [question.public(row.language) for question in QUESTIONS]
        if row.result is not None:
            payload["result"] = row.result
            payload["recommendation"] = next_step(
                row.goal, row.result, payload["personalized_analysis"]
            )
    return jsonify(payload)


@onboarding.get("")
@require_session(role="student")
def get_state():
    return state(current_setup())


@onboarding.put("/setup")
@require_session(role="student")
def save_setup():
    body = data(*FIELDS)
    if any(
        not isinstance(body.get(key), str) or body[key] not in options
        for key, options in FIELDS.items()
    ):
        abort(400, description="Select a language, goal and coding experience")
    row = current_setup()
    if row is None:
        row = StudentOnboarding(
            user_id=g.user_id, assessment_id=new_id(), question_version=VERSION, **body
        )
        g.db.add(row)
    else:
        if row.language != body["language"] or row.question_version != VERSION:
            renew(row)
        for key, value in body.items():
            setattr(row, key, value)
    return state(row)


def renew(row):
    row.assessment_id = new_id()
    row.question_version = VERSION
    row.result = None


@onboarding.post("/assessment")
@require_session(role="student")
def submit_assessment():
    body = data("assessment_id", "answers")
    row = current_setup()
    if (
        row is None
        or row.assessment_id != body.get("assessment_id")
        or row.question_version != VERSION
    ):
        abort(409, description="Assessment changed. Reload your current assessment.")
    answers = body.get("answers")
    if (
        not isinstance(answers, dict)
        or answers.keys() != {question.id for question in QUESTIONS}
        or any(
            type(answers[q.id]) is not int or not 0 <= answers[q.id] < len(q.choices)
            for q in QUESTIONS
        )
    ):
        abort(400, description="Choose one answer for each question")
    result = score(answers)
    if row.result is not None and row.result != result:
        abort(409, description="This assessment already has a saved result. Start a new attempt.")
    row.result = result
    return state(row)


@onboarding.post("/retake")
@require_session(role="student")
def retake():
    body = data("assessment_id")
    row = current_setup()
    if row is None or row.assessment_id != body.get("assessment_id"):
        abort(409, description="Assessment changed. Reload your current assessment.")
    if row.result is not None or row.question_version != VERSION:
        renew(row)
    return state(row)
