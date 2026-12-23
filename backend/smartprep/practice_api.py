"""Student-owned, validated AI practice using the existing judge contracts."""

from uuid import UUID

from flask import Blueprint, abort, current_app, g, jsonify, request
from redis.exceptions import LockError, RedisError
from sqlalchemy import func, select

from .accounts import data
from .auth import check_origin, database, lock_account, require_session
from .baseline import LANGUAGES
from .integrations.ollama import ProviderUnavailable
from .judge_api import available
from .judge_queue import enqueue
from .learning_intelligence import enabled, rebuild
from .models import (
    JudgeJob,
    LearningConsent,
    PracticeAttempt,
    PracticeExercise,
    SkillEstimate,
    Submission,
)
from .practice_content import (
    draft_schema,
    fallback,
    fingerprint,
    judge_version,
    parse_candidate,
    prompt_for,
    public_content,
    validate,
)

practice = Blueprint("practice", __name__)
practice.before_request(check_origin)
FOCUS = {"control": "warming-steps", "sequences": "first-repeat"}


def choose_focus(db, user_id, requested):
    if requested in FOCUS:
        return FOCUS[requested], f"You selected {requested} practice."
    if enabled(db, user_id):
        rebuild(db, user_id)
        scores = {
            row.skill_key: row.score
            for row in db.scalars(select(SkillEstimate).where(SkillEstimate.user_id == user_id))
        }
        if scores:
            focus = min(FOCUS, key=lambda key: (scores.get(key, 101), key))
            if focus in scores:
                return FOCUS[
                    focus
                ], f"Your {focus} estimate is {scores[focus]}%, the lowest supported focus."
    return FOCUS["control"], "General practice with adjacent comparisons."


def owned(practice_id):
    row = g.db.get(PracticeExercise, practice_id)
    if row is None or row.user_id != g.user_id:
        abort(404, description="Practice exercise not found")
    if fingerprint(row.content) != row.content_hash:
        abort(409, description="Practice content needs to be regenerated")
    return row


def summary(row):
    return {
        "id": row.id,
        "title": row.content["title"],
        "family": row.content["family"],
        "origin": row.origin,
        "created_at": row.created_at,
    }


def detail(row, language):
    attempts = g.db.execute(
        select(Submission, JudgeJob)
        .join(PracticeAttempt, PracticeAttempt.submission_id == Submission.id)
        .join(JudgeJob, JudgeJob.submission_id == Submission.id)
        .where(PracticeAttempt.practice_id == row.id, Submission.user_id == g.user_id)
        .order_by(Submission.created_at.desc(), Submission.id.desc())
        .limit(20)
    )
    return {
        **summary(row),
        **public_content(row.content, language),
        "selection_reason": row.selection_reason,
        "fallback_reason": row.fallback_reason,
        "attempts": [
            {"id": sub.id, "state": sub.state, "outcome": job.outcome, "created_at": sub.created_at}
            for sub, job in attempts
        ],
    }


@practice.get("")
@require_session(role="student")
def list_practice():
    rows = g.db.scalars(
        select(PracticeExercise)
        .where(PracticeExercise.user_id == g.user_id)
        .order_by(PracticeExercise.created_at.desc(), PracticeExercise.id.desc())
        .limit(30)
    )
    return jsonify(
        exercises=[summary(row) for row in rows],
        judge_available=available(),
        languages=list(LANGUAGES.items()),
        csrf_token=g.csrf,
    )


@practice.post("")
@require_session(role="student")
def generate():
    focus = data("focus").get("focus")
    if not isinstance(focus, str) or focus not in (*FOCUS, "auto"):
        abort(400, description="Choose a supported practice focus")
    user_id, csrf = g.user_id, g.csrf
    consent = g.db.get(LearningConsent, user_id)
    reset_at = consent.reset_at if consent else None
    personalized = bool(consent and consent.personalized_analysis)
    family, reason = choose_focus(g.db, user_id, focus)
    count = g.db.scalar(
        select(func.count())
        .select_from(PracticeExercise)
        .where(PracticeExercise.user_id == user_id)
    )
    provider = current_app.extensions["mentor_provider"]
    lock = current_app.extensions["redis"].lock("smartprep:mentor:inference", timeout=90)
    g.db.commit()
    content, origin, fallback_reason = None, "fallback", "model_unavailable"
    try:
        if lock.acquire(blocking=False):
            try:
                raw = provider.generate_json(prompt_for(family, count), draft_schema(family))
            finally:
                lock.release()
            try:
                content = validate(parse_candidate(raw), family)
                origin, fallback_reason = "ai", None
            except ValueError:
                fallback_reason = "draft_rejected"
        else:
            fallback_reason = "model_busy"
    except (ProviderUnavailable, RedisError, LockError):
        fallback_reason = "model_unavailable"
    if content is None:
        content = fallback(family, count)
    with database().begin() as db:
        account = lock_account(db, id=user_id)
        if account is None or not account.active or account.role != "student":
            abort(401, description="Account is no longer available")
        current_consent = db.get(LearningConsent, user_id)
        if (current_consent.reset_at if current_consent else None) != reset_at or (
            focus == "auto"
            and personalized
            and not (current_consent and current_consent.personalized_analysis)
        ):
            abort(409, description="Learning preferences changed. Generate practice again.")
        model = getattr(provider, "model", None) if origin == "ai" else None
        row = PracticeExercise(
            user_id=user_id,
            origin=origin,
            fallback_reason=fallback_reason,
            model=model[:128] if isinstance(model, str) else None,
            content=content,
            content_hash=fingerprint(content),
            selection_reason=reason,
        )
        db.add(row)
        db.flush()
        result = {
            **summary(row),
            **public_content(content, "python"),
            "selection_reason": reason,
            "fallback_reason": fallback_reason,
            "attempts": [],
        }
    return jsonify(csrf_token=csrf, exercise=result), 201


@practice.get("/<practice_id>")
@require_session(role="student")
def read_practice(practice_id):
    language = request.args.get("language", "python")
    if language not in LANGUAGES:
        abort(400, description="Choose a supported language")
    return jsonify(exercise=detail(owned(practice_id), language))


@practice.post("/<practice_id>/submit")
@require_session(role="student")
def submit(practice_id):
    row = owned(practice_id)
    body = data("language", "source", "key")
    try:
        key = str(UUID(body.get("key")))
    except (ValueError, TypeError, AttributeError):
        abort(400, description="A valid request key is required")
    if not available():
        abort(503, description="The isolated judge is offline")
    existing = g.db.scalar(
        select(Submission).where(Submission.user_id == g.user_id, Submission.idempotency_key == key)
    )
    if existing:
        link = g.db.get(PracticeAttempt, existing.id)
        if link is None or link.practice_id != row.id:
            abort(409, description="Request key belongs to another exercise")
    try:
        identifier = enqueue(
            g.db,
            user_id=g.user_id,
            version_id=judge_version(row.content),
            language=body.get("language"),
            source=body.get("source"),
            samples_only=False,
            key=key,
            bundle_digest=current_app.config["JUDGE_BUNDLE_DIGEST"],
            active_limit=2,
        )
    except (ValueError, TypeError, UnicodeError) as error:
        abort(400, description=str(error))
    if not existing:
        g.db.add(PracticeAttempt(submission_id=identifier, practice_id=row.id))
    return jsonify(id=identifier), 202


@practice.get("/<practice_id>/reference")
@require_session(role="student")
def reference(practice_id):
    row = owned(practice_id)
    accepted = g.db.scalar(
        select(Submission.id)
        .join(PracticeAttempt, PracticeAttempt.submission_id == Submission.id)
        .join(JudgeJob, JudgeJob.submission_id == Submission.id)
        .where(
            PracticeAttempt.practice_id == row.id,
            Submission.user_id == g.user_id,
            Submission.verdict == "accepted",
            JudgeJob.samples_only.is_(False),
        )
        .limit(1)
    )
    if not accepted:
        abort(409, description="Accept a full judged attempt before viewing the reference")
    return jsonify(language="python", reference=row.content["reference"])
