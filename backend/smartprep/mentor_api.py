"""Workspace teaching actions backed by the configured local model."""

from flask import Blueprint, abort, current_app, g, jsonify
from redis.exceptions import LockError, RedisError

from .accounts import data
from .auth import check_origin, database, lock_account, require_session
from .integrations.ollama import ProviderUnavailable
from .learning_intelligence import record_hint
from .mentor import build_prompt, inspect_source, known_complexity, trace_sample
from .models import LearningConsent

mentor = Blueprint("mentor", __name__)
mentor.before_request(check_origin)


@mentor.post("")
@require_session(role="student")
def respond():
    body = data("exercise", "language", "mode", "source", "hint_level")
    try:
        prompt = build_prompt(
            body.get("exercise"),
            body.get("language"),
            body.get("mode"),
            body.get("source"),
            hint_level=body.get("hint_level"),
        )
        if body["mode"] == "inspect":
            return jsonify(analysis=inspect_source(body["language"], body["source"]))
        if body["mode"] == "trace":
            return jsonify(trace=trace_sample(body["exercise"]))
        if body["mode"] == "complexity":
            estimate = known_complexity(body["language"], body["source"])
            if estimate:
                return jsonify(answer=estimate)
    except (ValueError, UnicodeError) as error:
        abort(400, description=str(error))

    provider = current_app.extensions["mentor_provider"]
    consent = g.db.get(LearningConsent, g.user_id)
    if consent:
        guidance = {
            "concise": "Keep the response brief.",
            "guided": "Guide the student with a small next step.",
            "detailed": "Explain the reasoning step by step.",
        }
        prompt = guidance.get(consent.teaching_style, guidance["guided"]) + "\n" + prompt
    user_id = g.user_id
    lock = current_app.extensions["redis"].lock("smartprep:mentor:inference", timeout=90)
    # Release the account transaction before waiting for local inference.
    g.db.commit()
    try:
        if not lock.acquire(blocking=False):
            abort(429, description="The local mentor is busy. Try again shortly.")
        try:
            answer = provider.generate(prompt)
        finally:
            lock.release()
    except (ProviderUnavailable, RedisError, LockError):
        abort(503, description="The local mentor is unavailable. Check the model and try again.")
    if body["mode"] == "hint":
        with database().begin() as db:
            if lock_account(db, id=user_id):
                record_hint(db, user_id, body["exercise"], body["language"], body["hint_level"])
    return jsonify(answer=answer)
