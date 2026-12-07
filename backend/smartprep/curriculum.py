"""Versioned lessons, prerequisites and student-owned quiz progress."""

from flask import Blueprint, abort, g, jsonify
from sqlalchemy import select

from .accounts import data
from .auth import check_origin, require_session
from .baseline import LANGUAGES
from .curriculum_content import LESSONS, VERSION, lesson_code
from .models import CurriculumProgress, StudentOnboarding, now

curriculum = Blueprint("curriculum", __name__)
curriculum.before_request(check_origin)
LESSON_INDEX = {lesson.id: index for index, lesson in enumerate(LESSONS)}


def progress_by_lesson(language):
    if language not in LANGUAGES:
        abort(404, description="Language track not found")
    rows = g.db.scalars(
        select(CurriculumProgress).filter_by(
            user_id=g.user_id,
            language=language,
            content_version=VERSION,
        )
    )
    return {row.lesson_id: row for row in rows}


def lesson_status(index, progress):
    lesson = LESSONS[index]
    row = progress.get(lesson.id)
    prerequisite = LESSONS[index - 1] if index else None
    previous = progress.get(prerequisite.id) if prerequisite else None
    if prerequisite and (previous is None or previous.completed_at is None):
        status = "locked"
    elif row is None:
        status = "available"
    else:
        status = "completed" if row.completed_at is not None else "in_progress"
    return {
        "id": lesson.id,
        "title": lesson.title,
        "objective": lesson.objective,
        "status": status,
        "prerequisite": prerequisite.title if prerequisite else None,
        "best_correct": row.best_correct if row else None,
        "total": len(lesson.quiz),
    }


@curriculum.get("")
@require_session(role="student")
def tracks():
    setup = g.db.get(StudentOnboarding, g.user_id)
    return jsonify(
        tracks=list(LANGUAGES.items()),
        preferred_language=setup.language if setup else "python",
        csrf_token=g.csrf,
    )


@curriculum.get("/<language>")
@require_session(role="student")
def track(language):
    progress = progress_by_lesson(language)
    modules = [lesson_status(index, progress) for index in range(len(LESSONS))]
    return jsonify(
        language=language,
        title=LANGUAGES[language],
        content_version=VERSION,
        lessons=modules,
        completed=sum(module["status"] == "completed" for module in modules),
    )


def available_lesson(language, lesson_id):
    progress = progress_by_lesson(language)
    index = LESSON_INDEX.get(lesson_id)
    if index is None:
        abort(404, description="Lesson not found")
    summary = lesson_status(index, progress)
    if summary["status"] == "locked":
        abort(409, description=f"Complete {summary['prerequisite']} first")
    return LESSONS[index], summary, progress.get(lesson_id)


@curriculum.get("/<language>/<lesson_id>")
@require_session(role="student")
def lesson_detail(language, lesson_id):
    lesson, summary, _ = available_lesson(language, lesson_id)
    return jsonify(
        **summary,
        content_version=VERSION,
        explanation=lesson.explanation,
        example={"code": lesson_code(language, lesson), "output": lesson.example_output},
        exercise={
            "prompt": lesson.exercise,
            "hint": lesson.hint,
            "code": lesson_code(language, lesson, solution=True),
            "output": lesson.solution_output,
        },
        quiz=[{"id": q.id, "prompt": q.prompt, "choices": q.choices} for q in lesson.quiz],
    )


@curriculum.post("/<language>/<lesson_id>/quiz")
@require_session(role="student")
def submit_quiz(language, lesson_id):
    lesson, _, row = available_lesson(language, lesson_id)
    body = data("content_version", "answers")
    if body.get("content_version") != VERSION:
        abort(409, description="Lesson version changed. Reload the lesson.")
    answers = body.get("answers")
    if (
        not isinstance(answers, dict)
        or answers.keys() != {q.id for q in lesson.quiz}
        or any(
            type(answers[q.id]) is not int or not 0 <= answers[q.id] < len(q.choices)
            for q in lesson.quiz
        )
    ):
        abort(400, description="Choose one answer for each quiz question")
    review = [
        {"id": q.id, "correct": answers[q.id] == q.answer, "explanation": q.explanation}
        for q in lesson.quiz
    ]
    correct = sum(item["correct"] for item in review)
    if row is None:
        row = CurriculumProgress(
            user_id=g.user_id,
            language=language,
            lesson_id=lesson_id,
            content_version=VERSION,
            best_correct=correct,
        )
        g.db.add(row)
    else:
        row.best_correct = max(row.best_correct, correct)
    passed = correct == len(review)
    if passed and row.completed_at is None:
        row.completed_at = now()
    return jsonify(
        correct=correct,
        total=len(review),
        passed=passed,
        completed=row.completed_at is not None,
        best_correct=row.best_correct,
        review=review,
    )
