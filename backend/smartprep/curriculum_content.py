"""Original fundamentals course. Quiz choices use zero-based answer indexes."""

from dataclasses import dataclass
from textwrap import indent

VERSION = "fundamentals-v1"


@dataclass(frozen=True)
class QuizQuestion:
    id: str
    prompt: str
    choices: tuple[str, ...]
    answer: int
    explanation: str


@dataclass(frozen=True)
class Lesson:
    id: str
    title: str
    objective: str
    explanation: str
    example: tuple[str, str, str]
    example_output: str
    exercise: str
    hint: str
    solution: tuple[str, str, str]
    solution_output: str
    quiz: tuple[QuizQuestion, QuizQuestion]


def program(language, snippets):
    python, cpp, java = snippets
    if language == "python":
        return python
    if language == "cpp":
        return (
            "#include <iostream>\n#include <string>\n#include <vector>\n\n"
            "int main() {\n" + indent(cpp, "    ") + "\n}"
        )
    return (
        "public class Main {\n    public static void main(String[] args) {\n"
        + indent(java, "        ")
        + "\n    }\n}"
    )


LESSONS = (
    Lesson(
        id="values",
        title="Values, variables and output",
        objective="Store values, evaluate expressions and display results.",
        explanation="A variable names a value. Evaluate the expression on the right before "
        "assigning it to the variable on the left. Multiplication comes before addition unless "
        "parentheses change the order. Use integer values to count items.",
        example=(
            "tickets = 3\nprice = 4\nprint(tickets * price)",
            "int tickets = 3;\nint price = 4;\nstd::cout << tickets * price << '\\n';",
            "int tickets = 3;\nint price = 4;\nSystem.out.println(tickets * price);",
        ),
        example_output="12",
        exercise="Store the side length 5 in a variable and print the perimeter of a square.",
        hint="A square has four sides of equal length.",
        solution=(
            "side = 5\nprint(4 * side)",
            "int side = 5;\nstd::cout << 4 * side << '\\n';",
            "int side = 5;\nSystem.out.println(4 * side);",
        ),
        solution_output="20",
        quiz=(
            QuizQuestion(
                "expression",
                "What is the value of 3 + 2 * 4?",
                ("20", "11", "14"),
                1,
                "Multiply 2 by 4 first, then add 3.",
            ),
            QuizQuestion(
                "assignment",
                "A variable points to 10. You add 2 and store the result "
                "back in the variable. What is its new value?",
                ("12", "2", "10"),
                0,
                "Assignment replaces the stored value with 12.",
            ),
        ),
    ),
    Lesson(
        id="conditions",
        title="Conditions and branches",
        objective="Choose between actions and handle boundary values.",
        explanation="A condition evaluates to true or false. An if branch runs when its condition "
        "is true. An else branch handles the remaining values. Check whether the boundary belongs "
        "to the first branch before deciding between > and >=.",
        example=(
            'temperature = 30\nif temperature >= 30:\n    print("hot")\nelse:\n    print("mild")',
            "int temperature = 30;\nif (temperature >= 30) {\n"
            '    std::cout << "hot\\n";\n} else {\n    std::cout << "mild\\n";\n}',
            "int temperature = 30;\nif (temperature >= 30) {\n"
            '    System.out.println("hot");\n} else {\n    System.out.println("mild");\n}',
        ),
        example_output="hot",
        exercise='For a score of 49, print "pass" for scores of 50 or more and "retry" otherwise.',
        hint="Use a comparison that includes exactly 50.",
        solution=(
            'score = 49\nif score >= 50:\n    print("pass")\nelse:\n    print("retry")',
            'int score = 49;\nif (score >= 50) {\n    std::cout << "pass\\n";\n}'
            ' else {\n    std::cout << "retry\\n";\n}',
            'int score = 49;\nif (score >= 50) {\n    System.out.println("pass");\n}'
            ' else {\n    System.out.println("retry");\n}',
        ),
        solution_output="retry",
        quiz=(
            QuizQuestion(
                "boundary",
                "Which condition includes a minimum score of exactly 50?",
                ("score > 50", "score < 50", "score >= 50"),
                2,
                ">= includes equality.",
            ),
            QuizQuestion(
                "else",
                "If the only if condition is false, where does control go?",
                ("To the else branch", "To both branches", "Back to the condition"),
                0,
                "The else branch runs when the if condition is false.",
            ),
        ),
    ),
    Lesson(
        id="loops",
        title="Loops and running totals",
        objective="Trace repeated steps and avoid skipping the last value.",
        explanation="A loop repeats a block over a range of values. A running total starts at zero "
        "and changes once per iteration. When the upper bound is exclusive, the last value is "
        "one less than that bound for a step of one.",
        example=(
            "total = 0\nfor n in range(1, 4):\n    total += n\nprint(total)",
            "int total = 0;\nfor (int n = 1; n < 4; ++n) {\n    total += n;\n}\n"
            "std::cout << total << '\\n';",
            "int total = 0;\nfor (int n = 1; n < 4; ++n) {\n    total += n;\n}\n"
            "System.out.println(total);",
        ),
        example_output="6",
        exercise="Use a loop to add 2, 3, 4 and 5, then print the total once.",
        hint="Start at 2, and use 6 as the exclusive upper bound.",
        solution=(
            "total = 0\nfor n in range(2, 6):\n    total += n\nprint(total)",
            "int total = 0;\nfor (int n = 2; n < 6; ++n) {\n    total += n;\n}\n"
            "std::cout << total << '\\n';",
            "int total = 0;\nfor (int n = 2; n < 6; ++n) {\n    total += n;\n}\n"
            "System.out.println(total);",
        ),
        solution_output="14",
        quiz=(
            QuizQuestion(
                "count",
                "A loop starts at 2 and stops before 6. How many times does it run?",
                ("3", "4", "5"),
                1,
                "It visits 2, 3, 4 and 5.",
            ),
            QuizQuestion(
                "accumulator",
                "Where do you initialize the running total if each loop "
                "iteration should add to it?",
                ("Inside the loop before each addition", "After the loop", "Before the loop"),
                2,
                "Initializing once preserves earlier additions.",
            ),
        ),
    ),
    Lesson(
        id="functions",
        title="Functions and return values",
        objective="Use parameters and return a reusable result.",
        explanation="A function gives a calculation a name. A parameter receives an argument at "
        "each call. Returning a value hands it back to the caller, which can store, print or "
        "combine it with another value.",
        example=(
            "def double(number):\n    return number * 2\n\nprint(double(6))",
            "auto twice = [](int number) { return number * 2; };\nstd::cout << twice(6) << '\\n';",
            "System.out.println(twice(6));",
        ),
        example_output="12",
        exercise="Write a function that returns the area of a rectangle. Print the result for "
        "a width of 3 and height of 7.",
        hint="Use two parameters and return their product.",
        solution=(
            "def area(width, height):\n    return width * height\n\nprint(area(3, 7))",
            "auto area = [](int width, int height) { return width * height; };\n"
            "std::cout << area(3, 7) << '\\n';",
            "System.out.println(area(3, 7));",
        ),
        solution_output="21",
        quiz=(
            QuizQuestion(
                "return",
                "What lets a caller use a calculated value later?",
                ("A print statement", "A return value", "The parameter name"),
                1,
                "The return value goes back to the caller.",
            ),
            QuizQuestion(
                "argument",
                "What is the argument in a call such as twice(6)?",
                ("twice", "The return type", "6"),
                2,
                "The caller passes 6 to the parameter.",
            ),
        ),
    ),
    Lesson(
        id="sequences",
        title="Lists, vectors and arrays",
        objective="Read by index and scan a sequence once.",
        explanation="An ordered sequence has a first element at index zero. The final index is "
        "length minus one for a nonempty sequence. Use a traversal when you need all values "
        "and an index when you need a particular position.",
        example=(
            "values = [2, 4, 6]\nprint(values[0])",
            "std::vector<int> values{2, 4, 6};\nstd::cout << values[0] << '\\n';",
            "int[] values = {2, 4, 6};\nSystem.out.println(values[0]);",
        ),
        example_output="2",
        exercise="Start with the nonempty sequence 5, 2, 9, 1. Use a loop to find its maximum.",
        hint="Start with the first element. Replace the best value when you find a larger one.",
        solution=(
            "values = [5, 2, 9, 1]\nbest = values[0]\nfor value in values:\n"
            "    if value > best:\n        best = value\nprint(best)",
            "std::vector<int> values{5, 2, 9, 1};\nint best = values[0];\n"
            "for (int value : values) {\n    if (value > best) { best = value; }\n}\n"
            "std::cout << best << '\\n';",
            "int[] values = {5, 2, 9, 1};\nint best = values[0];\n"
            "for (int value : values) {\n    if (value > best) { best = value; }\n}\n"
            "System.out.println(best);",
        ),
        solution_output="9",
        quiz=(
            QuizQuestion(
                "last",
                "What is the last zero-based index of a sequence of length 4?",
                ("4", "3", "1"),
                1,
                "The indexes are 0, 1, 2 and 3.",
            ),
            QuizQuestion(
                "negative",
                "Why start a maximum scan with the first element instead of 0?",
                (
                    "It will compare fewer than zero elements",
                    "Index zero cannot be read",
                    "Every element could be negative",
                ),
                2,
                "If every element is negative, zero is not a valid maximum.",
            ),
        ),
    ),
    Lesson(
        id="strings",
        title="Strings and character counts",
        objective="Traverse text and count matching characters.",
        explanation="A string stores text. In these ASCII examples each position holds one "
        "character. Starting from zero, increment a counter for each character matching your "
        "target. Uppercase and lowercase letters compare differently.",
        example=(
            'word = "banana"\ncount = 0\nfor letter in word:\n'
            '    if letter == "a":\n        count += 1\nprint(count)',
            'std::string word = "banana";\nint count = 0;\nfor (char letter : word) {\n'
            "    if (letter == 'a') { ++count; }\n}\nstd::cout << count << '\\n';",
            'String word = "banana";\nint count = 0;\nfor (char letter : word.toCharArray()) {\n'
            "    if (letter == 'a') { ++count; }\n}\nSystem.out.println(count);",
        ),
        example_output="3",
        exercise='Count the occurrences of lowercase "s" in "Swiss".',
        hint="Compare each character to lowercase s. Uppercase S is a different character.",
        solution=(
            'word = "Swiss"\ncount = 0\nfor letter in word:\n'
            '    if letter == "s":\n        count += 1\nprint(count)',
            'std::string word = "Swiss";\nint count = 0;\nfor (char letter : word) {\n'
            "    if (letter == 's') { ++count; }\n}\nstd::cout << count << '\\n';",
            'String word = "Swiss";\nint count = 0;\nfor (char letter : word.toCharArray()) {\n'
            "    if (letter == 's') { ++count; }\n}\nSystem.out.println(count);",
        ),
        solution_output="2",
        quiz=(
            QuizQuestion(
                "case",
                'How many lowercase "a" characters are in "AaA"?',
                ("3", "2", "1"),
                2,
                "Only the middle character is lowercase.",
            ),
            QuizQuestion(
                "empty",
                "What count should a loop report for an empty string?",
                ("0", "1", "The target character"),
                0,
                "The loop never increments zero.",
            ),
        ),
    ),
)


def lesson_code(language, lesson, solution=False):
    code = program(language, lesson.solution if solution else lesson.example)
    if language == "java" and lesson.id == "functions":
        method = (
            "    static int area(int width, int height) { return width * height; }\n"
            if solution
            else "    static int twice(int number) { return number * 2; }\n"
        )
        code = code.replace("public class Main {\n", "public class Main {\n" + method, 1)
    return code
