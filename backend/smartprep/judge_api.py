"""Student judge routes and a separate authenticated loopback broker interface."""

import hmac
import re
from dataclasses import asdict

from flask import Blueprint, abort, current_app, g, jsonify, request
from redis.exceptions import RedisError
from sqlalchemy import select

from .accounts import data
from .auth import check_origin, database, require_session
from .judge_catalog import JUDGE_VERSIONS
from .judge_queue import cancel, claim, enqueue, finish, lease_is_active
from .models import JudgeJob, PracticeAttempt, Submission

judge = Blueprint("judge", __name__)
broker = Blueprint("judge_broker", __name__)
judge.before_request(check_origin)
DIGEST = re.compile(r"[a-f0-9]{64}")
TOKEN = re.compile(r"[A-Za-z0-9_-]{43}")
PRESENCE_KEY = "smartprep:judge:verified-worker"


def config():
    token = current_app.config["JUDGE_WORKER_TOKEN"]
    bundle = current_app.config["JUDGE_BUNDLE_DIGEST"]
    return token, bundle


def available():
    token, bundle = config()
    if not TOKEN.fullmatch(token) or not DIGEST.fullmatch(bundle):
        return False
    try:
        return current_app.extensions["redis"].get(PRESENCE_KEY) == bundle.encode()
    except RedisError:
        return False


def job_summary(submission, job):
    return {
        "id": submission.id,
        "exercise": reverse_version(submission.problem_version_id),
        "language": submission.language,
        "samples_only": job.samples_only,
        "state": submission.state,
        "outcome": job.outcome,
        "result": job.result,
        "created_at": submission.created_at,
    }


def reverse_version(version_id):
    return next((key for key, version in JUDGE_VERSIONS.items() if version == version_id), None)


@judge.get("")
@require_session(role="student")
def history():
    rows = g.db.execute(
        select(Submission, JudgeJob)
        .join(JudgeJob, JudgeJob.submission_id == Submission.id)
        .where(
            Submission.user_id == g.user_id,
            Submission.id.not_in(select(PracticeAttempt.submission_id)),
        )
        .order_by(Submission.created_at.desc(), Submission.id.desc())
        .limit(30)
    )
    return jsonify(available=available(), submissions=[job_summary(row, job) for row, job in rows])


@judge.post("")
@require_session(role="student")
def submit():
    body = data("exercise", "language", "source", "samples_only", "key")
    exercise = body.get("exercise")
    if not isinstance(exercise, str) or exercise not in JUDGE_VERSIONS:
        abort(400, description="Choose a supported original exercise")
    if not available():
        abort(503, description="The isolated judge is offline")
    try:
        identifier = enqueue(
            g.db,
            user_id=g.user_id,
            version_id=JUDGE_VERSIONS[exercise],
            language=body.get("language"),
            source=body.get("source"),
            samples_only=body.get("samples_only"),
            key=body.get("key"),
            bundle_digest=config()[1],
            active_limit=2,
        )
    except (TypeError, ValueError, AttributeError) as issue:
        abort(400, description=str(issue))
    return jsonify(id=identifier), 202


@judge.post("/<submission_id>/cancel")
@require_session(role="student")
def cancel_own(submission_id):
    if not cancel(g.db, user_id=g.user_id, submission_id=submission_id):
        abort(404, description="No matching active submission")
    return jsonify(cancelled=True)


@broker.before_request
def authorize_broker():
    token, bundle = config()
    supplied = request.headers.get("Authorization", "")
    if (
        not TOKEN.fullmatch(token)
        or not DIGEST.fullmatch(bundle)
        or not supplied.isascii()
        or not hmac.compare_digest(supplied, "Bearer " + token)
    ):
        abort(403, description="Judge broker authentication failed")


@broker.post("/heartbeat")
def heartbeat():
    if data("bundle_digest").get("bundle_digest") != config()[1]:
        abort(409, description="Judge bundle does not match the configured version")
    try:
        current_app.extensions["redis"].setex(PRESENCE_KEY, 14, config()[1])
    except RedisError:
        abort(503, description="Judge presence service unavailable")
    return jsonify(ready=True)


@broker.post("/claim")
def take():
    if not available():
        abort(503, description="An isolated runner heartbeat is required")
    with database().begin() as db:
        leased = claim(db, bundle_digest=config()[1])
    return jsonify(lease=asdict(leased) if leased else None)


def identifiers(payload):
    identifier, token = payload.get("submission_id"), payload.get("token")
    if not isinstance(identifier, str) or len(identifier) != 36:
        abort(400, description="Invalid submission ID")
    if not isinstance(token, str) or not TOKEN.fullmatch(token):
        abort(400, description="Invalid lease token")
    return identifier, token


@broker.post("/status")
def status():
    identifier, token = identifiers(data("submission_id", "token"))
    with database().begin() as db:
        active = lease_is_active(db, identifier, token, bundle_digest=config()[1])
    return jsonify(active=active)


@broker.post("/finish")
def finish_lease():
    payload = data("submission_id", "token", "outcome", "result")
    identifier, token = identifiers(payload)
    outcome, result = payload.get("outcome"), payload.get("result")
    if not isinstance(outcome, str) or not valid_summary(result):
        abort(400, description="Invalid judge result")
    try:
        with database().begin() as db:
            applied = finish(
                db,
                identifier,
                token,
                outcome,
                bundle_digest=config()[1],
                result=result,
            )
    except ValueError:
        abort(400, description="Invalid outcome for this submission")
    return jsonify(applied=applied)


def valid_summary(result):
    if not isinstance(result, dict) or set(result) != {"passed", "total", "failed_sample"}:
        return False
    passed, total, sample = result["passed"], result["total"], result["failed_sample"]
    return (
        type(passed) is int
        and type(total) is int
        and 0 <= passed <= total <= 20
        and (sample is None or (type(sample) is int and 1 <= sample <= 2))
    )
