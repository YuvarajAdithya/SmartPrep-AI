"""Verify the local runner with bundled maintainer programs only."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from .catalog import REPEAT, WARMING
from .engine import Job, evaluate
from .sandbox import DockerSandbox, _execute, runtime_available

FIXTURES = {
    WARMING.version_id: {
        "python": "def count_warming_steps(readings):\n"
        "    return sum(a < b for a, b in zip(readings, readings[1:]))\n",
        "cpp": "#include <vector>\nint count_warming_steps(const std::vector<int>& a) {\n"
        "  int total = 0;\n"
        "  for (unsigned i = 1; i < a.size(); ++i) total += a[i - 1] < a[i];\n"
        "  return total;\n}\n",
        "java": "class Solution {\n  int countWarmingSteps(int[] a) {\n"
        "    int total = 0;\n"
        "    for (int i = 1; i < a.length; ++i) if (a[i - 1] < a[i]) total++;\n"
        "    return total;\n  }\n}\n",
    },
    REPEAT.version_id: {
        "python": "def first_repeat(readings):\n    seen = set()\n"
        "    for i, value in enumerate(readings):\n"
        "        if value in seen:\n            return i\n"
        "        seen.add(value)\n    return -1\n",
        "cpp": "#include <unordered_set>\n#include <vector>\n"
        "int first_repeat(const std::vector<int>& a) {\n"
        "  std::unordered_set<int> seen;\n"
        "  for (unsigned i = 0; i < a.size(); ++i) if (!seen.insert(a[i]).second) return i;\n"
        "  return -1;\n}\n",
        "java": "import java.util.HashSet;\nclass Solution {\n"
        "  int firstRepeat(int[] a) {\n    HashSet<Integer> seen = new HashSet<>();\n"
        "    for (int i = 0; i < a.length; ++i) if (!seen.add(a[i])) return i;\n"
        "    return -1;\n  }\n}\n",
    },
}


class TrustedRunc:
    def execute(self, job, problem, stdin, cancelled):
        if FIXTURES.get(job.version_id, {}).get(job.language) != job.source:
            raise ValueError("Only bundled maintainer source can use the runc verification path")
        return _execute(job, problem, stdin, cancelled, "runc")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--trusted-runc",
        action="store_true",
        help="Allow runc solely for the exact bundled reference sources",
    )
    args = parser.parse_args()
    try:
        executor = TrustedRunc() if args.trusted_runc else DockerSandbox()
        if args.trusted_runc and not runtime_available("runc"):
            raise RuntimeError("Docker's runc runtime is unavailable")
    except (OSError, RuntimeError) as issue:
        print(json.dumps({"status": "blocked", "reason": str(issue)}))
        return 2
    rows = []
    for problem in (WARMING, REPEAT):
        for language, source in FIXTURES[problem.version_id].items():
            verdict = evaluate(Job(problem.version_id, language, source, False), executor)
            result = {"exercise": problem.slug, "language": language, **asdict(verdict)}
            rows.append(result)
            print(json.dumps(result), flush=True)
    root = Path(__file__).resolve().parents[2]
    evidence = root / "docs/evidence/stage8"
    evidence.mkdir(parents=True, exist_ok=True)
    path = evidence / ("trusted-runc.json" if args.trusted_runc else "trusted-runsc.json")
    path.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    return int(any(row["status"] != "accepted" for row in rows))


if __name__ == "__main__":
    raise SystemExit(main())
