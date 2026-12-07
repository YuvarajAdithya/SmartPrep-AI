"""Run only bundled, trusted probes. This is NOT a judge for student submissions."""

import argparse
import json
import shutil
import subprocess
import sys
from uuid import uuid4

FIXTURES = {
    "python": (
        "python:3.13-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7",
        ["python", "-c", "print(6 * 7)"],
        "256m",
    ),
    "cpp": (
        "gcc:14@sha256:a6f425a380ee03e682df3b436fc9077c544fb0fea0a9cab943c3b8320db10765",
        [
            "sh",
            "-c",
            "printf '#include <iostream>\\nint main(){std::cout << 42;}' > /tmp/main.cpp "
            "&& g++ /tmp/main.cpp -o /tmp/main && /tmp/main",
        ],
        "512m",
    ),
    "java": (
        "eclipse-temurin:21-jdk@sha256:"
        "8ad118b146aa92da815b576441acd6b42b38236797ad0b6edc8c200b85bb0734",
        [
            "sh",
            "-c",
            "printf 'class Main { public static void main(String[] args) { "
            "System.out.print(42); } }' > /tmp/Main.java && java -Xmx64m "
            "-XX:ReservedCodeCacheSize=32m -XX:CompressedClassSpaceSize=32m /tmp/Main.java",
        ],
        "512m",
    ),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pull", action="store_true", help="Download missing free runtime images")
    args = parser.parse_args()
    if not shutil.which("docker"):
        print(json.dumps({"status": "BLOCKED", "reason": "Docker executable unavailable"}))
        return 2
    probe = subprocess.run(["docker", "info"], capture_output=True, timeout=20)
    if probe.returncode:
        print(json.dumps({"status": "BLOCKED", "reason": "Docker engine unavailable"}))
        return 2
    failed = False
    for language, (image, command, memory) in FIXTURES.items():
        if args.pull:
            subprocess.run(["docker", "pull", image], check=True, timeout=600)
        container = f"smartprep-trusted-probe-{language}-{uuid4().hex[:12]}"
        limits = [
            "--name",
            container,
            "--rm",
            "--network=none",
            "--read-only",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--user=65534:65534",
            "--pids-limit=128",
            "--cpus=1",
            f"--memory={memory}",
            f"--memory-swap={memory}",
            "--ulimit",
            "nofile=128:128",
            "--tmpfs",
            "/tmp:rw,exec,nosuid,size=128m,mode=1777",
        ]
        # /tmp requires exec for the trusted C++ fixture. Never mount host files or daemon sockets.
        try:
            result = subprocess.run(
                ["docker", "run", "--pull=never", *limits, image, *command],
                capture_output=True,
                text=True,
                timeout=45,
            )
            passed = result.returncode == 0 and result.stdout.strip() == "42"
            print(
                json.dumps(
                    {
                        "language": language,
                        "status": "PASS" if passed else "FAIL",
                        "exit_code": result.returncode,
                        "stderr": result.stderr[-1000:],
                    }
                )
            )
            failed |= not passed
        except subprocess.TimeoutExpired:
            print(json.dumps({"language": language, "status": "FAIL", "reason": "wall timeout"}))
            failed = True
        finally:
            subprocess.run(["docker", "rm", "-f", container], capture_output=True, timeout=15)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
