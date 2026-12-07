from uuid import uuid4

import pytest

from smartprep.judge_queue import LEASE_DURATION, cancel, claim, enqueue, finish
from smartprep.models import JudgeJob, Problem, ProblemVersion, Submission, User, now


@pytest.fixture
def reviewed(app):
    with app.extensions["db_sessions"].begin() as db:
        user = User(email="judge-queue@example.test")
        problem = Problem(
            title="Local judge fixture",
            mode="verified",
            hosting="internal",
            topic="arrays",
            difficulty="easy",
        )
        db.add_all([user, problem])
        db.flush()
        version = ProblemVersion(
            problem_id=problem.id,
            version=1,
            approval="approved",
            content_hash="0" * 64,
            judge_bundle_ref="fixture",
        )
        db.add(version)
        db.flush()
        return {
            "user_id": user.id,
            "version_id": version.id,
            "language": "python",
            "source": "# student text",
            "samples_only": False,
            "key": str(uuid4()),
        }


def test_idempotent_requests_and_retry_limits(app, reviewed):
    sessions = app.extensions["db_sessions"]
    moment = now()
    with sessions.begin() as db:
        submission_id = enqueue(db, **reviewed)
        assert enqueue(db, **reviewed) == submission_id
        with pytest.raises(ValueError, match="different submission"):
            enqueue(db, **{**reviewed, "source": "# changed"})
    with sessions.begin() as db:
        first = claim(db, moment)
        assert first.submission_id == submission_id
        assert db.get(JudgeJob, submission_id).lease_hash != first.token
        assert claim(db, moment) is None
    with sessions.begin() as db:
        second = claim(db, moment + LEASE_DURATION)
        assert second.token != first.token
        assert not finish(db, submission_id, first.token, "accepted", moment + LEASE_DURATION)
        assert finish(
            db, submission_id, second.token, "infrastructure_error", moment + LEASE_DURATION
        )
        assert db.get(Submission, submission_id).state == "failed"
        assert db.get(Submission, submission_id).verdict is None
        assert claim(db, moment + LEASE_DURATION) is None


def test_cancellation_ownership_and_sample_separation(app, reviewed):
    with app.extensions["db_sessions"].begin() as db:
        reviewed["samples_only"] = True
        moment = now()
        submission_id = enqueue(db, **reviewed)
        first = claim(db, moment)
        assert not cancel(db, user_id="another-user", submission_id=submission_id)
        with pytest.raises(ValueError, match="does not match"):
            finish(db, submission_id, first.token, "accepted", moment)
        assert finish(db, submission_id, first.token, "infrastructure_error", moment)
        retry = claim(db, moment)
        assert finish(db, submission_id, retry.token, "samples_passed", moment)
        assert db.get(Submission, submission_id).state == "completed"
        assert db.get(Submission, submission_id).verdict is None
        assert db.get(JudgeJob, submission_id).outcome == "samples_passed"
        assert not finish(db, submission_id, retry.token, "samples_passed", moment)

        other_id = enqueue(db, **{**reviewed, "key": str(uuid4())})
        running = claim(db, moment)
        assert running.submission_id == other_id
        assert cancel(db, user_id=reviewed["user_id"], submission_id=other_id)
        assert not finish(db, other_id, running.token, "samples_passed", moment)
        assert db.get(Submission, other_id).state == "cancelled"


def test_external_catalog_cannot_enqueue(app, reviewed):
    external = "https://leetcode.com/problems/two-sum/"
    with app.extensions["db_sessions"].begin() as db:
        version = db.get(ProblemVersion, reviewed["version_id"])
        problem = db.get(Problem, version.problem_id)
        problem.hosting = "external"
        problem.original_url = external
        with pytest.raises(ValueError, match="Approved local"):
            enqueue(db, **reviewed)
