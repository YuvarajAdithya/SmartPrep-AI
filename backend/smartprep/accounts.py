"""Local registration, account settings and operator-assisted recovery."""

import re

from flask import abort, current_app, g, jsonify, request
from redis.exceptions import RedisError
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from .auth import (
    TOKEN,
    auth,
    clear_cookie,
    database,
    digest,
    issue_session,
    lock_account,
    require_session,
    revoke_sessions,
)
from .learning_intelligence import clear_intelligence
from .models import (
    CurriculumProgress,
    ExternalProgress,
    JudgeJob,
    LearningConsent,
    LearningEvent,
    PracticeAttempt,
    PracticeExercise,
    SkillEstimate,
    StudentOnboarding,
    Submission,
    User,
    WorkspaceDraft,
    now,
)

EMAIL = re.compile(r"[a-z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-z0-9-]+(?:\.[a-z0-9-]+)+")
PASSWORD_METHOD = "scrypt:32768:8:1"
DUMMY = PASSWORD_METHOD + "$smartprep-invalid$" + "0" * 128
RATE_SCRIPT = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end
return count
"""


def normalize_email(value):
    if not isinstance(value, str):
        return None
    email = value.strip().lower()
    if len(email) <= 254 and EMAIL.fullmatch(email):
        return email
    return None


def data(*allowed):
    body = request.get_json()
    if not isinstance(body, dict) or body.keys() - set(allowed):
        abort(400, description="Invalid account fields")
    return body


def password_value(body, minimum=12):
    value = body.get("password")
    if not isinstance(value, str) or not minimum <= len(value) <= 128:
        abort(400, description=f"Password must contain {minimum} to 128 characters")
    try:
        value.encode("utf-8")
    except UnicodeError:
        abort(400, description="Invalid password encoding")
    return value


def throttle(action, account=None):
    keys = [("network", request.remote_addr or "unknown", 50)]
    if account:
        keys.append(("account", account, 10))
    try:
        for scope, value, limit in keys:
            key = f"smartprep:auth:{action}:{scope}:{digest(value)}"
            redis = current_app.extensions["redis"]
            if redis.eval(RATE_SCRIPT, 1, key, 900) > limit:
                from werkzeug.exceptions import TooManyRequests

                raise TooManyRequests(retry_after=max(1, redis.ttl(key)))
    except RedisError:
        abort(503, description="Account service temporarily unavailable")


def profile(user):
    return {
        "id": user.id,
        "email": user.email,
        "role": user.role,
        "display_name": user.display_name,
        "created_at": user.created_at,
        "github_connected": user.github_id is not None,
    }


@auth.post("/register")
def register():
    body = data("email", "password")
    email = normalize_email(body.get("email"))
    if email is None:
        abort(400, description="Enter a valid email address")
    password = password_value(body)
    throttle("register", email)
    hashed = generate_password_hash(password, method=PASSWORD_METHOD)
    try:
        with database().begin() as db:
            user = User(email=email, password_hash=hashed, role="student")
            db.add(user)
            db.flush()
            db.add(LearningConsent(user_id=user.id))
            return issue_session(db, user, jsonify(user=profile(user))), 201
    except IntegrityError:
        abort(409, description="Could not register with that address")


@auth.post("/login")
def login():
    body = data("email", "password")
    email = normalize_email(body.get("email"))
    password = password_value(body, minimum=1)
    throttle("login", email)
    with database()() as db:
        account = db.scalar(select(User).where(User.email == email))
        hashed = account.password_hash if account and account.password_hash else DUMMY
    verified = check_password_hash(hashed, password)
    if not verified or hashed == DUMMY:
        abort(401, description="Invalid email or password")
    with database().begin() as db:
        user = lock_account(db, email=email)
        if user is None or not user.active or user.password_hash != hashed:
            abort(401, description="Invalid email or password")
        return issue_session(db, user, jsonify(user=profile(user)))


@auth.post("/logout")
@require_session()
def logout():
    g.auth_record.revoked_at = now()
    return clear_cookie(jsonify(ok=True))


@auth.post("/logout-all")
@require_session()
def logout_all():
    revoke_sessions(g.db, g.account.id)
    return clear_cookie(jsonify(ok=True))


@auth.post("/recover")
def recover():
    body = data("token", "password")
    token = body.get("token")
    throttle("recover")
    if not isinstance(token, str) or not TOKEN.fullmatch(token):
        abort(400, description="Recovery code is invalid or expired")
    password = password_value(body)
    hashed = generate_password_hash(password, method=PASSWORD_METHOD)
    with database().begin() as db:
        user = lock_account(db, recovery_hash=digest(token))
        if (
            user is None
            or not user.active
            or user.recovery_expires_at is None
            or user.recovery_expires_at <= now()
        ):
            abort(400, description="Recovery code is invalid or expired")
        user.password_hash = hashed
        user.recovery_hash = user.recovery_expires_at = None
        revoke_sessions(db, user.id)
    return clear_cookie(jsonify(ok=True))


@auth.get("/profile")
@require_session()
def get_profile():
    consent = g.db.get(LearningConsent, g.account.id)
    return jsonify(
        user=profile(g.account),
        csrf_token=g.csrf,
        personalized_analysis=bool(consent and consent.personalized_analysis),
    )


@auth.patch("/profile")
@require_session()
def update_profile():
    body = data("display_name", "personalized_analysis")
    if "display_name" in body:
        name = body["display_name"]
        if not isinstance(name, str) or len(name) > 80 or not name.isprintable() and name != "":
            abort(400, description="Display name must contain up to 80 printable characters")
        g.account.display_name = name.strip() or None
    if "personalized_analysis" in body:
        choice = body["personalized_analysis"]
        if not isinstance(choice, bool):
            abort(400, description="Personalization preference must be true or false")
        consent = g.db.get(LearningConsent, g.account.id)
        if consent is None:
            consent = LearningConsent(user_id=g.account.id)
            g.db.add(consent)
        consent.personalized_analysis = choice
        consent.updated_at = now()
        if not choice:
            clear_intelligence(g.db, g.account.id)
    return jsonify(ok=True)


@auth.get("/export")
@require_session()
def export_data():
    consent = g.db.get(LearningConsent, g.account.id)
    jobs = g.db.execute(
        select(JudgeJob.submission_id, JudgeJob.source, JudgeJob.samples_only, JudgeJob.outcome)
        .join(Submission, Submission.id == JudgeJob.submission_id)
        .where(Submission.user_id == g.account.id)
    )
    response = jsonify(
        user=profile(g.account),
        consent={
            "personalized_analysis": consent.personalized_analysis,
            "teaching_style": consent.teaching_style,
            "reset_at": consent.reset_at,
            "updated_at": consent.updated_at,
        }
        if consent
        else None,
        learning_events=owned_rows(LearningEvent),
        skill_estimates=owned_rows(SkillEstimate),
        baseline_assessment=next(iter(owned_rows(StudentOnboarding)), None),
        curriculum_progress=owned_rows(CurriculumProgress),
        external_dsa_progress=owned_rows(ExternalProgress),
        workspace_drafts=owned_rows(WorkspaceDraft),
        submissions=owned_rows(Submission),
        judge_runs=[dict(row._mapping) for row in jobs],
        practice_exercises=[
            {
                **row,
                "content": {
                    key: value for key, value in row["content"].items() if key != "reference"
                },
            }
            for row in owned_rows(PracticeExercise)
        ],
        practice_attempts=[
            dict(row._mapping)
            for row in g.db.execute(
                select(PracticeAttempt.submission_id, PracticeAttempt.practice_id)
                .join(PracticeExercise, PracticeExercise.id == PracticeAttempt.practice_id)
                .where(PracticeExercise.user_id == g.account.id)
            )
        ],
    )
    response.headers["Content-Disposition"] = 'attachment; filename="smartprep-account.json"'
    return response


def owned_rows(model):
    rows = g.db.scalars(select(model).where(model.user_id == g.account.id))
    return [
        {column.name: getattr(row, column.name) for column in model.__table__.columns}
        for row in rows
    ]


@auth.post("/reset-learning")
@require_session()
def reset_learning():
    generated_submissions = (
        select(PracticeAttempt.submission_id)
        .join(PracticeExercise, PracticeExercise.id == PracticeAttempt.practice_id)
        .where(PracticeExercise.user_id == g.account.id)
    )
    g.db.execute(delete(Submission).where(Submission.id.in_(generated_submissions)))
    g.db.execute(delete(PracticeExercise).where(PracticeExercise.user_id == g.account.id))
    for model in (
        LearningEvent,
        SkillEstimate,
        StudentOnboarding,
        CurriculumProgress,
        ExternalProgress,
        WorkspaceDraft,
    ):
        g.db.execute(delete(model).where(model.user_id == g.account.id))
    consent = g.db.get(LearningConsent, g.account.id)
    if consent is None:
        consent = LearningConsent(user_id=g.account.id, teaching_style="guided")
        g.db.add(consent)
    consent.personalized_analysis = False
    consent.reset_at = consent.updated_at = now()
    return jsonify(ok=True)


@auth.delete("/profile")
@require_session()
def delete_account():
    if data("confirm").get("confirm") != "DELETE":
        abort(400, description="Type DELETE to confirm account removal")
    g.db.delete(g.account)
    return clear_cookie(jsonify(ok=True))
