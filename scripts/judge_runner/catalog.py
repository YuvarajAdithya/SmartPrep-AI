"""Versioned maintainer cases for workspace exercises."""

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class Case:
    values: tuple[int, ...]
    expected: int
    sample: bool

    @property
    def stdin(self):
        return (str(len(self.values)) + "\n" + " ".join(map(str, self.values)) + "\n").encode()


@dataclass(frozen=True)
class Problem:
    slug: str
    version_id: UUID
    function: str
    method: str
    cases: tuple[Case, ...]


WARMING = Problem(
    "warming-steps",
    UUID("8ae4ea36-1e5b-5bc5-9d44-a89bd95e96e8"),
    "count_warming_steps",
    "countWarmingSteps",
    (
        Case((4, 7, 7, 2, 5), 2, True),
        Case((), 0, True),
        Case((-4, -3, 0, 8), 3, False),
        Case((5, 5, 4, 4), 0, False),
        Case((1,), 0, False),
    ),
)
REPEAT = Problem(
    "first-repeat",
    UUID("cbeb8314-f45d-5387-a979-335ea0f1f6ad"),
    "first_repeat",
    "firstRepeat",
    (
        Case((9, 2, 8, 2, 9), 3, True),
        Case((3, 1, 0), -1, True),
        Case((), -1, False),
        Case((0, 0), 1, False),
        Case((-4, 9, -4, 9), 2, False),
    ),
)
PROBLEMS = {case.version_id: case for case in (WARMING, REPEAT)}


def harness(problem, language):
    if language == "python":
        return "main.py", (
            "import sys\n"
            "sys.path.insert(0, '/input')\n"
            f"from solution import {problem.function}\n"
            "n = int(input())\n"
            "readings = list(map(int, input().split()))\n"
            f"print({problem.function}(readings[:n]))\n"
        )
    if language == "cpp":
        return "main.cpp", (
            '#include <iostream>\n#include <vector>\n#include "solution.cpp"\n'
            "int main() {\n  int n;\n  std::cin >> n;\n"
            "  std::vector<int> readings(n);\n"
            "  for (int& reading : readings) std::cin >> reading;\n"
            f"  std::cout << {problem.function}(readings) << '\\n';\n" + "}\n"
        )
    return "Main.java", (
        "import java.util.Scanner;\n"
        "public class Main {\n"
        "  public static void main(String[] args) {\n"
        "    Scanner input = new Scanner(System.in);\n"
        "    int[] readings = new int[input.nextInt()];\n"
        "    for (int i = 0; i < readings.length; i++) readings[i] = input.nextInt();\n"
        f"    System.out.println(new Solution().{problem.method}(readings));\n"
        "  }\n}\n"
    )
