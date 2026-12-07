"""Original, versioned code reading and completion questions. No code evaluation."""

from dataclasses import dataclass

VERSION = "baseline-v1"
LANGUAGES = {"python": "Python", "cpp": "C++", "java": "Java"}
GOALS = {
    "fundamentals": "Programming fundamentals",
    "dsa": "DSA practice",
    "interviews": "Interview preparation",
}
EXPERIENCE = {"new": "New to coding", "some": "Written a few programs", "regular": "Code regularly"}
SKILLS = {
    "values": "Values and expressions",
    "control": "Conditions and loops",
    "sequences": "Indexing and sequences",
}


@dataclass(frozen=True)
class Question:
    id: str
    skill: str
    prompt: str
    examples: tuple[str, str, str]
    choices: tuple[str, ...]
    correct: int
    explanation: str

    def public(self, language):
        return {
            "id": self.id,
            "prompt": self.prompt,
            "choices": self.choices,
            "code": self.examples[tuple(LANGUAGES).index(language)],
        }


QUESTIONS = (
    Question(
        "assignment",
        "values",
        "What value does this code print?",
        (
            "x = 4\nx = x + 3\nprint(x)",
            "int x = 4;\nx = x + 3;\nstd::cout << x;",
            "int x = 4;\nx = x + 3;\nSystem.out.println(x);",
        ),
        ("4", "3", "7", "12"),
        2,
        "Adding 3 to 4 stores 7 back in x.",
    ),
    Question(
        "expression",
        "values",
        "What value does this code print?",
        (
            "print(2 + 3 * 4)",
            "std::cout << (2 + 3 * 4);",
            "System.out.println(2 + 3 * 4);",
        ),
        ("14", "20", "24", "9"),
        0,
        "Multiplication runs first: 3 × 4 is 12, then 2 is added.",
    ),
    Question(
        "boundary",
        "control",
        "Choose the condition that includes 18 and every higher age.",
        (
            "if _____:\n    print('Allowed')",
            'if (_____) {\n    std::cout << "Allowed";\n}',
            'if (_____) {\n    System.out.println("Allowed");\n}',
        ),
        ("age > 18", "age < 18", "age == 18", "age >= 18"),
        3,
        "The >= operator includes the boundary value 18.",
    ),
    Question(
        "loop",
        "control",
        "Trace the loop. What total does it print?",
        (
            "total = 0\nfor i in range(1, 4):\n    total += i\nprint(total)",
            "int total = 0;\nfor (int i = 1; i < 4; ++i) {\n    total += i;\n}\n"
            "std::cout << total;",
            "int total = 0;\nfor (int i = 1; i < 4; ++i) {\n    total += i;\n}\n"
            "System.out.println(total);",
        ),
        ("3", "6", "10", "4"),
        1,
        "The iterations add 1, 2 and 3. The upper bound excludes 4.",
    ),
    Question(
        "index",
        "sequences",
        "What value is stored in first?",
        (
            "items = [8, 5, 2]\nfirst = items[0]",
            "int items[] = {8, 5, 2};\nint first = items[0];",
            "int[] items = {8, 5, 2};\nint first = items[0];",
        ),
        ("2", "0", "8", "5"),
        2,
        "Index 0 refers to the first element.",
    ),
    Question(
        "last",
        "sequences",
        "Complete the expression to read the last of these three values.",
        (
            "items = [8, 5, 2]\nprint(_____)",
            "int items[] = {8, 5, 2};\nstd::cout << _____;",
            "int[] items = {8, 5, 2};\nSystem.out.println(_____);",
        ),
        ("items[2]", "items[1]", "items[0]", "items[3]"),
        0,
        "Three elements have indexes 0, 1 and 2, so the final index is 2.",
    ),
)

PRACTICE = {
    "values": (
        "Trace expressions on paper",
        "Write down each intermediate value before checking the output.",
    ),
    "control": (
        "Practice conditions and loop bounds",
        "Trace a loop by hand and check its first and last iterations.",
    ),
    "sequences": (
        "Practice indexing a short sequence",
        "Write each position above a three-element sequence and identify both ends.",
    ),
}
GOAL_NEXT = {
    "fundamentals": ("Build a small running total", "Trace how each new value changes the total."),
    "dsa": (
        "Compare two ways to find a maximum",
        "Start with a small sequence and trace a single scan.",
    ),
    "interviews": (
        "Explain a sequence scan aloud",
        "State how you handle one element and duplicate values.",
    ),
}


def score(answers):
    items = [
        {
            "id": question.id,
            "selected": answers[question.id],
            "correct": question.correct,
            "explanation": question.explanation,
        }
        for question in QUESTIONS
    ]
    skills = [
        {
            "id": skill,
            "label": label,
            "correct": sum(answers[q.id] == q.correct for q in QUESTIONS if q.skill == skill),
            "total": sum(q.skill == skill for q in QUESTIONS),
        }
        for skill, label in SKILLS.items()
    ]
    return {
        "correct": sum(item["selected"] == item["correct"] for item in items),
        "total": len(items),
        "skills": skills,
        "items": items,
    }


def next_step(goal, result, consent):
    if consent:
        lowest = min(result["skills"], key=lambda item: item["correct"] / item["total"])
        if lowest["correct"] < lowest["total"]:
            title, activity = PRACTICE[lowest["id"]]
            return {
                "title": title,
                "activity": activity,
                "personalized": True,
                "reason": f"{lowest['label']}: {lowest['correct']} of {lowest['total']} correct.",
            }
    title, activity = GOAL_NEXT[goal]
    return {
        "title": title,
        "activity": activity,
        "personalized": False,
        "reason": f"Based on your selected goal: {GOALS[goal]}.",
    }
