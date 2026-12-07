"""Student-owned editor drafts for original exercises. This API stores text."""

from flask import Blueprint, abort, g, jsonify

from .accounts import data
from .auth import check_origin, require_session
from .baseline import LANGUAGES
from .models import StudentOnboarding, WorkspaceDraft, now

workspace = Blueprint("workspace", __name__)
workspace.before_request(check_origin)
MAX_CODE_BYTES = 8192

EXERCISES = {
    "warming-steps": {
        "title": "Count warming steps",
        "prompt": "Given a sequence of temperature readings, count how many readings are "
        "strictly warmer than the reading immediately before them.",
        "constraints": "The sequence can be empty. Readings are integers between -100 and 100.",
        "samples": [
            {
                "input": "[4, 7, 7, 2, 5]",
                "output": "2",
                "explanation": "4 → 7 and 2 → 5 are increases. Equal readings do not count.",
            },
            {"input": "[]", "output": "0", "explanation": "There are no adjacent readings."},
        ],
        "starters": {
            "python": "def count_warming_steps(readings: list[int]) -> int:\n    # Your code\n"
            "    return 0\n",
            "cpp": "#include <vector>\n\n"
            "int count_warming_steps(const std::vector<int>& readings) {\n"
            "    // Your code\n    return 0;\n}\n",
            "java": "class Solution {\n    int countWarmingSteps(int[] readings) {\n"
            "        // Your code\n        return 0;\n    }\n}\n",
        },
    },
    "first-repeat": {
        "title": "First repeated reading",
        "prompt": "Scan the readings from left to right. Return the index of the first reading "
        "whose value already appeared, or -1 if every reading is distinct.",
        "constraints": "Use zero-based indices. The sequence can be empty.",
        "samples": [
            {
                "input": "[9, 2, 8, 2, 9]",
                "output": "3",
                "explanation": "At index 3, the value 2 is the first reading encountered twice.",
            },
            {
                "input": "[3, 1, 0]",
                "output": "-1",
                "explanation": "All three readings are distinct.",
            },
        ],
        "starters": {
            "python": "def first_repeat(readings: list[int]) -> int:\n    # Your code\n"
            "    return -1\n",
            "cpp": "#include <vector>\n\nint first_repeat(const std::vector<int>& readings) {\n"
            "    // Your code\n    return -1;\n}\n",
            "java": "class Solution {\n    int firstRepeat(int[] readings) {\n"
            "        // Your code\n        return -1;\n    }\n}\n",
        },
    },
}


@workspace.get("")
@require_session(role="student")
def overview():
    setup = g.db.get(StudentOnboarding, g.user_id)
    return jsonify(
        owner=g.user_id,
        csrf_token=g.csrf,
        preferred_language=setup.language if setup else "python",
        languages=list(LANGUAGES.items()),
        exercises=[{"id": key, "title": value["title"]} for key, value in EXERCISES.items()],
        max_code_bytes=MAX_CODE_BYTES,
    )


def exercise_for(exercise, language):
    if exercise not in EXERCISES or language not in LANGUAGES:
        abort(404, description="Workspace exercise or language not found")
    return EXERCISES[exercise]


def draft_state(exercise, language, task):
    record = g.db.get(WorkspaceDraft, (g.user_id, exercise, language))
    starter = task["starters"][language]
    return record, {
        "title": task["title"],
        "prompt": task["prompt"],
        "constraints": task["constraints"],
        "samples": task["samples"],
        "starter": starter,
        "code": record.code if record else starter,
        "revision": record.revision if record else 0,
    }


@workspace.get("/<exercise>/<language>")
@require_session(role="student")
def read_draft(exercise, language):
    _, state = draft_state(exercise, language, exercise_for(exercise, language))
    return jsonify(state)


@workspace.put("/<exercise>/<language>")
@require_session(role="student")
def save_draft(exercise, language):
    task = exercise_for(exercise, language)
    body = data("code", "revision")
    code, requested_revision = body.get("code"), body.get("revision")
    if not isinstance(code, str) or type(requested_revision) is not int or requested_revision < 0:
        abort(400, description="Code and a nonnegative revision are required")
    try:
        size = len(code.encode("utf-8"))
    except UnicodeError:
        abort(400, description="Draft must be valid UTF-8")
    if size > MAX_CODE_BYTES or "\0" in code:
        abort(400, description="Draft must be UTF-8 text of at most 8 KiB without NUL characters")
    record, state = draft_state(exercise, language, task)
    revision = state["revision"]
    if code == state["code"]:
        return jsonify(revision=revision)
    if requested_revision != revision:
        abort(409, description="A newer draft exists. Review it before replacing either version.")
    if record is None:
        g.db.add(
            WorkspaceDraft(
                user_id=g.user_id,
                exercise=exercise,
                language=language,
                code=code,
                revision=1,
            )
        )
    else:
        record.code = code
        record.revision = revision + 1
        record.updated_at = now()
    return jsonify(revision=revision + 1)
