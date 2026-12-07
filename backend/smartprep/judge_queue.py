"""MySQL judge state machine for authenticated students and the loopback broker."""

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID

from sqlalchemy import and_, or_, select

from .models import JudgeJob, Problem, ProblemVersion, Submission, User, now

MAX_ATTEMPTS = 2
LEASE_DURATION = timedelta(minutes=4)
LANGUAGES = frozenset({"python", "cpp", "java"})
FAILURES = frozenset(
    {
        "wrong_answer",
        "compilation_error",
        "runtime_error",
        "time_limit",
        "memory_limit",
        "output_limit",
    }
)


@dataclass(frozen=True)
class Lease:
    submission_id: str
    version_id: str
    language: str
    source: str
    samples_only: bool
    token: str
    bundle_digest: str | None


def _digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def enqueue(
    db,
    *,
    user_id,
    version_id,
    language,
    source,
    samples_only,
    key,
    bundle_digest=None,
    active_limit=None,
):
    """Queue only reviewed local bundles. One user lock serializes request retries."""
    if (
        not isinstance(language, str)
        or language not in LANGUAGES
        or not isinstance(source, str)
        or not 0 < len(source.encode("utf-8")) <= 8192
        or "\0" in source
        or type(samples_only) is not bool
    ):
        raise ValueError("Invalid judge payload")
    request_key = str(UUID(key))
    user = db.get(User, user_id, with_for_update=True)
    if user is None or not user.active or user.role != "student":
        raise ValueError("Active student account required")
    existing = db.scalar(
        select(Submission).filter_by(user_id=user_id, idempotency_key=request_key).with_for_update()
    )
    if existing is not None:
        job = db.get(JudgeJob, existing.id)
        if (
            job is None
            or existing.problem_version_id != version_id
            or existing.language != language
            or job.source != source
            or job.samples_only != samples_only
        ):
            raise ValueError("Request key was reused for a different submission")
        return existing.id
    if active_limit is not None:
        active = db.scalars(
            select(Submission.id)
            .join(JudgeJob, JudgeJob.submission_id == Submission.id)
            .where(Submission.user_id == user_id, Submission.state.in_(("queued", "running")))
            .limit(active_limit)
            .with_for_update()
        ).all()
        if len(active) >= active_limit:
            raise ValueError("Wait for an active submission to finish or cancel it")
    version = db.get(ProblemVersion, version_id)
    problem = db.get(Problem, version.problem_id) if version else None
    if (
        version is None
        or version.approval != "approved"
        or not version.judge_bundle_ref
        or problem is None
        or problem.hosting != "internal"
        or problem.mode != "verified"
    ):
        raise ValueError("Approved local judge bundle required")
    submission = Submission(
        user_id=user_id,
        problem_version_id=version_id,
        idempotency_key=request_key,
        language=language,
    )
    db.add(submission)
    db.flush()
    db.add(
        JudgeJob(
            submission_id=submission.id,
            source=source,
            samples_only=samples_only,
            bundle_digest=bundle_digest,
        )
    )
    return submission.id


def claim(db, timestamp=None, *, bundle_digest=None):
    """Lease one job using row locks. Expired leases can be taken at most once again."""
    timestamp = timestamp or now()
    candidates = db.execute(
        select(Submission, JudgeJob)
        .join(JudgeJob, JudgeJob.submission_id == Submission.id)
        .where(
            JudgeJob.bundle_digest == bundle_digest,
            or_(
                Submission.state == "queued",
                and_(Submission.state == "running", JudgeJob.lease_until <= timestamp),
            ),
        )
        .order_by(Submission.created_at, Submission.id)
        .limit(16)
        .with_for_update(skip_locked=True)
    ).all()
    for submission, job in candidates:
        if job.attempts >= MAX_ATTEMPTS:
            _clear_lease(job)
            submission.state = "failed"
            job.outcome = "infrastructure_error"
            continue
        token = secrets.token_urlsafe(32)
        job.attempts += 1
        job.lease_hash, job.lease_until = _digest(token), timestamp + LEASE_DURATION
        submission.state = "running"
        return Lease(
            submission.id,
            submission.problem_version_id,
            submission.language,
            job.source,
            job.samples_only,
            token,
            job.bundle_digest,
        )
    return None


def _active_job(submission, job, token, timestamp, bundle_digest):
    return (
        submission is not None
        and submission.state == "running"
        and job is not None
        and job.lease_until is not None
        and job.bundle_digest == bundle_digest
        and job.lease_until > timestamp
        and hmac.compare_digest(job.lease_hash, _digest(token))
    )


def lease_is_active(db, submission_id, token, *, bundle_digest=None):
    submission = db.get(Submission, submission_id)
    job = db.get(JudgeJob, submission_id)
    return _active_job(submission, job, token, now(), bundle_digest)


def finish(db, submission_id, token, outcome, timestamp=None, *, bundle_digest=None, result=None):
    """Refuse expired or cancelled leases, and keep sample runs out of accepted history."""
    submission = db.get(Submission, submission_id, with_for_update=True)
    if submission is None or submission.state != "running":
        return False
    job = db.get(JudgeJob, submission_id, with_for_update=True)
    if not _active_job(submission, job, token, timestamp or now(), bundle_digest):
        return False
    success = "samples_passed" if job.samples_only else "accepted"
    if outcome not in FAILURES | {success, "infrastructure_error"}:
        raise ValueError("Outcome does not match the job")
    _clear_lease(job)
    if outcome == "infrastructure_error":
        if job.attempts < MAX_ATTEMPTS:
            submission.state = "queued"
        else:
            submission.state = "failed"
            job.outcome = outcome
    else:
        job.outcome = outcome
        job.result = result
        submission.state = "completed"
        if not job.samples_only:
            submission.verdict = outcome
    return True


def cancel(db, *, user_id, submission_id):
    submission = db.scalar(
        select(Submission).filter_by(id=submission_id, user_id=user_id).with_for_update()
    )
    if submission is None or submission.state not in {"queued", "running"}:
        return False
    job = db.get(JudgeJob, submission_id, with_for_update=True)
    if job is None:
        return False
    submission.state = "cancelled"
    job.outcome = "cancelled"
    _clear_lease(job)
    return True


def _clear_lease(job):
    job.lease_hash = job.lease_until = None
