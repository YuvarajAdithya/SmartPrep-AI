"""Compile and run only the repository's authored examples and exercise solutions."""

import json
import runpy
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from judge_feasibility import FIXTURES

ROOT = Path(__file__).resolve().parents[1]
PREPARE = {
    "python": 'python -I "$sample/example.py" > /tmp/actual',
    "cpp": (
        'g++ -std=c++17 -Wall -Wextra -Werror "$sample/example.cpp" -o /tmp/example\n'
        "/tmp/example > /tmp/actual"
    ),
    "java": (
        'mkdir -p /tmp/classes\njavac -Xlint:all -Werror -d /tmp/classes "$sample/Main.java"\n'
        "java -Xmx64m -XX:ReservedCodeCacheSize=32m -XX:CompressedClassSpaceSize=32m "
        "-cp /tmp/classes Main > /tmp/actual"
    ),
}
FILENAMES = {"python": "example.py", "cpp": "example.cpp", "java": "Main.java"}


def main():
    content = runpy.run_path(str(ROOT / "backend/smartprep/curriculum_content.py"))
    records = []
    with TemporaryDirectory(prefix="smartprep-curriculum-") as dirname:
        directory = Path(dirname)
        for language, filename in FILENAMES.items():
            track = directory / language
            directory.chmod(0o755)
            for lesson in content["LESSONS"]:
                for kind in ("example", "solution"):
                    sample = track / f"{lesson.id}-{kind}"
                    sample.mkdir(parents=True)
                    code = content["lesson_code"](language, lesson, solution=kind == "solution")
                    (sample / filename).write_text(code + "\n", encoding="utf-8")
                    (sample / "expected").write_text(
                        getattr(lesson, f"{kind}_output") + "\n", encoding="utf-8"
                    )
            check_script = (
                "set -eu\nfor sample in /fixtures/*; do\n"
                + PREPARE[language]
                + '\ncmp /tmp/actual "$sample/expected"\nprintf "%s\\n" "$sample"\ndone'
            )
            image, _, memory = FIXTURES[language]
            result = subprocess.run(
                [
                    "docker",
                    "run",
                    "--rm",
                    "--pull=never",
                    "--network=none",
                    "--read-only",
                    "--cap-drop=ALL",
                    "--security-opt=no-new-privileges",
                    "--user=65534:65534",
                    f"--memory={memory}",
                    "--cpus=1",
                    "--pids-limit=128",
                    "--tmpfs=/tmp:rw,exec,nosuid,size=64m",
                    "--mount",
                    f"type=bind,src={track},dst=/fixtures,readonly",
                    image,
                    "sh",
                    "-c",
                    check_script,
                ],
                capture_output=True,
                text=True,
                check=True,
                timeout=120,
            )
            names = [Path(line).name for line in result.stdout.splitlines()]
            assert set(names) == {sample.name for sample in track.iterdir()}
            records.extend(
                {"language": language, "fixture": name, "status": "PASS"} for name in names
            )
            print(f"{language}: {len(names)} passed", flush=True)

    evidence = ROOT / "docs/evidence/stage5"
    evidence.mkdir(parents=True, exist_ok=True)
    (evidence / "lesson-examples.json").write_text(json.dumps(records, indent=2) + "\n")
    print(f"PASS: {len(records)} authored examples and worked solutions.")


if __name__ == "__main__":
    main()
