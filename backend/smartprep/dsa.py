"""Approved DSA links, pattern guides and student-owned external practice."""

from flask import Blueprint, abort, g, jsonify
from sqlalchemy import select

from .accounts import data
from .auth import check_origin, require_session
from .dsa_release import approved_release, fingerprint, problem_id, version_id
from .models import ExternalProgress, Problem, ProblemVersion, now

dsa = Blueprint("dsa", __name__)
dsa.before_request(check_origin)
STATUSES = ("not_started", "attempted", "self_reported")


def approved_versions(problem_ids):
    rows = g.db.execute(
        select(ProblemVersion, Problem)
        .join(Problem, Problem.id == ProblemVersion.problem_id)
        .where(
            ProblemVersion.id.in_(problem_ids),
            ProblemVersion.approval == "approved",
            ProblemVersion.version == 1,
            ProblemVersion.statement.is_(None),
            ProblemVersion.judge_bundle_ref.is_(None),
            Problem.mode == "verified",
            Problem.hosting == "external",
        )
    )
    return {version.id: (version, problem) for version, problem in rows}


def checked(row, versions):
    pair = versions.get(version_id(row))
    if pair is None:
        return False
    version, problem = pair
    return (
        version.content_hash == fingerprint(row)
        and problem.id == problem_id(row)
        and problem.original_url == row["url"]
        and problem.title == row["title"]
        and problem.difficulty == row["difficulty"]
    )


@dsa.get("")
@require_session(role="student")
def catalog():
    release = approved_release()
    rows = release["problems"]
    ids = [version_id(row) for row in rows]
    versions = approved_versions(ids)
    saved = {
        item.version_id: item.status
        for item in g.db.scalars(
            select(ExternalProgress).where(
                ExternalProgress.user_id == g.user_id, ExternalProgress.version_id.in_(ids)
            )
        )
    }
    problems = []
    for row in rows:
        if not checked(row, versions):
            continue
        key = version_id(row)
        problems.append(
            {
                **row,
                "version_id": key,
                "version": 1,
                "hosting": "external",
                "progress": saved.get(key, "not_started"),
            }
        )
    return jsonify(
        release=release["release"],
        reviewed_on=release["reviewed_on"],
        patterns=release["patterns"],
        sources=release["sources"],
        problems=problems,
        csrf_token=g.csrf,
    )


@dsa.put("/progress/<version>")
@require_session(role="student")
def set_progress(version):
    rows = approved_release()["problems"]
    problem = next((row for row in rows if version_id(row) == version), None)
    if problem is None or not checked(problem, approved_versions([version])):
        abort(404, description="Approved external problem not found")
    status = data("status").get("status")
    if status not in STATUSES:
        abort(400, description="Choose a self-reported practice status")
    record = g.db.get(ExternalProgress, (g.user_id, version))
    if status == "not_started":
        if record is not None:
            g.db.delete(record)
    elif record is None:
        g.db.add(ExternalProgress(user_id=g.user_id, version_id=version, status=status))
    elif record.status != status:
        record.status = status
        record.updated_at = now()
    return jsonify(version_id=version, progress=status)
