"""Student-owned, reproducible learning evidence and recommendations."""

from collections import Counter, defaultdict

from sqlalchemy import delete, select

from .baseline import SKILLS
from .curriculum_content import LESSONS, VERSION
from .dsa_release import approved_release, version_id
from .judge_catalog import JUDGE_VERSIONS
from .models import (
    CurriculumProgress,
    ExternalProgress,
    JudgeJob,
    LearningConsent,
    LearningEvent,
    PracticeAttempt,
    PracticeExercise,
    ProblemVersion,
    SkillEstimate,
    StudentOnboarding,
    Submission,
    now,
)

ALGORITHM = "evidence-v1"
STYLES = ("concise", "guided", "detailed")
LESSON_SKILLS = {
    "values": "values",
    "conditions": "control",
    "loops": "control",
    "functions": "control",
    "sequences": "sequences",
    "strings": "sequences",
}
JUDGE_SKILLS = {"warming-steps": "control", "first-repeat": "sequences"}
VERDICTS = {
    "accepted",
    "wrong_answer",
    "compilation_error",
    "runtime_error",
    "time_limit",
    "memory_limit",
    "output_limit",
}


def enabled(db, user_id):
    consent = db.get(LearningConsent, user_id)
    return bool(consent and consent.personalized_analysis)


def clear_intelligence(db, user_id):
    for model in (LearningEvent, SkillEstimate):
        db.execute(delete(model).where(model.user_id == user_id))


def record_hint(db, user_id, exercise, language, level):
    """Call while holding the account lock, after a successful mentor response."""
    if not enabled(db, user_id):
        return
    from .models import new_id

    db.add(
        LearningEvent(
            user_id=user_id,
            dedupe_key="hint:" + new_id(),
            kind="mentor_hint",
            origin="ai",
            payload={"exercise": exercise, "language": language, "level": level},
        )
    )


def rebuild(db, user_id):
    """Reconcile derived events with current records. The caller holds the account lock."""
    if not enabled(db, user_id):
        clear_intelligence(db, user_id)
        return
    previous = {
        event.dedupe_key: event
        for event in db.scalars(
            select(LearningEvent).where(
                LearningEvent.user_id == user_id, LearningEvent.dedupe_key.startswith("stage10:")
            )
        )
    }
    evidence = defaultdict(list)

    def event(key, kind, origin, payload, moment=None, submission_id=None):
        key = "stage10:" + key
        row = previous.pop(key, None)
        if row is None:
            row = LearningEvent(user_id=user_id, dedupe_key=key, occurred_at=moment or now())
            db.add(row)
        elif moment is not None:
            row.occurred_at = moment
        row.kind, row.origin, row.payload, row.submission_id = kind, origin, payload, submission_id

    setup = db.get(StudentOnboarding, user_id)
    if setup and setup.result:
        for item in setup.result.get("skills", []):
            skill, correct, total = item.get("id"), item.get("correct"), item.get("total")
            if (
                skill in SKILLS
                and type(correct) is int
                and type(total) is int
                and 0 <= correct <= total
                and total
            ):
                event(
                    f"baseline:{setup.assessment_id}:{skill}",
                    "baseline",
                    "student",
                    {
                        "skill": skill,
                        "correct": correct,
                        "total": total,
                        "language": setup.language,
                    },
                )
                evidence[skill].append((correct / total, 1))

    totals = {lesson.id: len(lesson.quiz) for lesson in LESSONS}
    for row in db.scalars(select(CurriculumProgress).where(CurriculumProgress.user_id == user_id)):
        skill, total = LESSON_SKILLS.get(row.lesson_id), totals.get(row.lesson_id)
        if row.content_version != VERSION or not skill or not total:
            continue
        correct = min(row.best_correct, total)
        event(
            f"lesson:{row.language}:{row.lesson_id}:{row.content_version}",
            "lesson_quiz",
            "student",
            {"skill": skill, "correct": correct, "total": total, "language": row.language},
            row.completed_at,
        )
        evidence[skill].append((correct / total, 1))

    catalog = {version_id(row): row for row in approved_release()["problems"]}
    approved = set(
        db.scalars(select(ProblemVersion.id).where(ProblemVersion.approval == "approved"))
    )
    for row in db.scalars(select(ExternalProgress).where(ExternalProgress.user_id == user_id)):
        if row.version_id in catalog and row.version_id in approved:
            event(
                f"external:{row.version_id}",
                "external_practice",
                "student",
                {"title": catalog[row.version_id]["title"], "status": row.status},
                row.updated_at,
            )

    exercises = {version: name for name, version in JUDGE_VERSIONS.items()}
    practice_links = {
        submission_id: row
        for submission_id, row in db.execute(
            select(PracticeAttempt.submission_id, PracticeExercise)
            .join(PracticeExercise, PracticeExercise.id == PracticeAttempt.practice_id)
            .where(PracticeExercise.user_id == user_id)
        )
    }
    scored = {}
    query = (
        select(Submission, JudgeJob)
        .join(JudgeJob, JudgeJob.submission_id == Submission.id)
        .where(
            Submission.user_id == user_id,
            Submission.state == "completed",
            JudgeJob.samples_only.is_(False),
        )
        .order_by(Submission.created_at, Submission.id)
    )
    consent = db.get(LearningConsent, user_id)
    if consent.reset_at is not None:
        query = query.where(Submission.created_at > consent.reset_at)
    rows = db.execute(query)
    for submission, job in rows:
        exercise = exercises.get(submission.problem_version_id)
        if (
            exercise not in JUDGE_SKILLS
            or job.outcome not in VERDICTS
            or submission.verdict != job.outcome
        ):
            continue
        skill = JUDGE_SKILLS[exercise]
        practice = practice_links.get(submission.id)
        if practice and practice.content.get("family") != exercise:
            continue
        display_exercise = f"ai-practice:{practice.id}" if practice else exercise
        event(
            f"judge:{submission.id}",
            "judge_result",
            "judge",
            {
                "exercise": display_exercise,
                "family": exercise,
                "language": submission.language,
                "outcome": job.outcome,
                "skill": skill,
            },
            submission.created_at,
            submission.id,
        )
        # One mastery observation per exercise and language. Later results replace earlier ones.
        if job.outcome in ("accepted", "wrong_answer"):
            scored[(exercise, submission.language)] = (skill, float(job.outcome == "accepted"))
    for skill, result in scored.values():
        evidence[skill].append((result, 2))

    for stale in previous.values():
        db.delete(stale)
    estimates = {
        row.skill_key: row
        for row in db.scalars(select(SkillEstimate).where(SkillEstimate.user_id == user_id))
    }
    for skill in SKILLS:
        items = evidence[skill]
        row = estimates.pop(skill, None)
        if not items:
            if row is not None:
                db.delete(row)
            continue
        if row is None:
            row = SkillEstimate(user_id=user_id, skill_key=skill)
            db.add(row)
        row.score = round(
            100 * sum(value * weight for value, weight in items) / sum(w for _, w in items)
        )
        row.evidence_count = len(items)
        row.algorithm_version = ALGORITHM
        row.updated_at = now()
    for row in estimates.values():
        db.delete(row)


def profile(db, user_id):
    consent = db.get(LearningConsent, user_id)
    active = bool(consent and consent.personalized_analysis)
    result = {
        "personalized_analysis": active,
        "teaching_style": consent.teaching_style if consent else "guided",
        "styles": list(STYLES),
        "skills": [],
        "patterns": [],
        "hints": {"requests": 0, "levels": {}, "exercises": []},
        "recommendations": [],
        "recent": [],
    }
    if not active:
        return result
    estimates = list(db.scalars(select(SkillEstimate).where(SkillEstimate.user_id == user_id)))
    result["skills"] = [
        {
            "id": row.skill_key,
            "label": SKILLS[row.skill_key],
            "score": row.score,
            "evidence_count": row.evidence_count,
            "algorithm_version": row.algorithm_version,
        }
        for row in sorted(estimates, key=lambda row: (row.score, row.skill_key))
        if row.skill_key in SKILLS
    ]
    events = list(
        db.scalars(
            select(LearningEvent)
            .where(LearningEvent.user_id == user_id)
            .order_by(LearningEvent.occurred_at.desc(), LearningEvent.id.desc())
        )
    )
    errors = Counter(
        row.payload["outcome"]
        for row in events
        if row.kind == "judge_result" and row.payload.get("outcome") != "accepted"
    )
    result["patterns"] = [{"outcome": key, "count": count} for key, count in sorted(errors.items())]
    levels = Counter(str(row.payload["level"]) for row in events if row.kind == "mentor_hint")
    hint_counts = Counter(row.payload["exercise"] for row in events if row.kind == "mentor_hint")
    attempts = Counter(row.payload["exercise"] for row in events if row.kind == "judge_result")
    result["hints"] = {
        "requests": sum(levels.values()),
        "levels": dict(levels),
        "exercises": [
            {"exercise": key, "requests": count, "full_attempts": attempts[key]}
            for key, count in sorted(hint_counts.items())
        ],
    }
    result["recent"] = [
        {
            "kind": row.kind,
            "origin": row.origin,
            "occurred_at": row.occurred_at.isoformat(),
            "payload": row.payload,
        }
        for row in events[:30]
    ]
    for skill in result["skills"]:
        target = {"values": "values", "control": "conditions", "sequences": "sequences"}[
            skill["id"]
        ]
        result["recommendations"].append(
            {
                "title": f"Review {skill['label']}",
                "reason": (
                    f"Your recorded score is {skill['score']}% across "
                    f"{skill['evidence_count']} observations."
                ),
                "href": f"#fundamentals?lesson={target}",
                "skill": skill["id"],
            }
        )
    if not result["recommendations"]:
        result["recommendations"].append(
            {
                "title": "Complete the baseline assessment",
                "reason": "A baseline provides the first skill observations.",
                "href": "#onboarding",
                "skill": None,
            }
        )
    for outcome, count in sorted(errors.items()):
        if count >= 2:
            result["recommendations"].append(
                {
                    "title": f"Review {outcome.replace('_', ' ')} results",
                    "reason": (
                        f"This result occurred in {count} full attempts. Review a public example."
                    ),
                    "href": "#workspace",
                    "skill": None,
                }
            )
    for item in result["hints"]["exercises"]:
        if item["requests"] >= 2:
            result["recommendations"].append(
                {
                    "title": f"Try {item['exercise'].replace('-', ' ')} independently",
                    "reason": (
                        "You requested multiple hints for this exercise. Try a small example first."
                    ),
                    "href": "#workspace",
                    "skill": None,
                }
            )
    return result
