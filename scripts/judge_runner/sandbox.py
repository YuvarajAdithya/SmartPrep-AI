"""Dedicated Linux Docker runner. No source text is passed to a host shell."""

import json
import os
import selectors
import subprocess
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from .catalog import harness
from .engine import Execution, Job, ResultCode

OUTPUT_LIMIT = 32 * 1024
DOCKER = ("docker", "--host", "unix:///var/run/docker.sock")
ENVIRONMENT = {key: value for key, value in os.environ.items() if not key.startswith("DOCKER_")}


@dataclass(frozen=True)
class Language:
    image: str
    filename: str
    build: tuple[str, ...]
    run: tuple[str, ...]
    memory: str


LANGUAGES = {
    "python": Language(
        "python:3.13-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7",
        "solution.py",
        (
            "python",
            "-I",
            "-c",
            "compile(open('/input/solution.py','rb').read(),'/input/solution.py','exec')",
        ),
        ("python", "-I", "-B", "/input/main.py"),
        "128m",
    ),
    "cpp": Language(
        "gcc:14@sha256:a6f425a380ee03e682df3b436fc9077c544fb0fea0a9cab943c3b8320db10765",
        "solution.cpp",
        ("g++", "-std=c++17", "-O1", "/input/main.cpp", "-o", "/tmp/main"),
        ("/tmp/main",),
        "512m",
    ),
    "java": Language(
        "eclipse-temurin:21-jdk@sha256:"
        "8ad118b146aa92da815b576441acd6b42b38236797ad0b6edc8c200b85bb0734",
        "Solution.java",
        ("javac", "-J-Xmx128m", "-d", "/tmp", "/input/Main.java", "/input/Solution.java"),
        (
            "java",
            "-Xmx64m",
            "-XX:ReservedCodeCacheSize=32m",
            "-XX:CompressedClassSpaceSize=32m",
            "-cp",
            "/tmp",
            "Main",
        ),
        "512m",
    ),
}


def docker(*args):
    return subprocess.run(
        [*DOCKER, *args],
        capture_output=True,
        env=ENVIRONMENT,
        timeout=15,
        check=False,
    )


def runtime_available(runtime):
    result = docker("info", "--format", "{{json .Runtimes}}")
    return result.returncode == 0 and runtime in json.loads(result.stdout)


def limited_process(
    command, stdin, deadline_seconds: float, cancelled: Callable[[], bool]
) -> tuple[ResultCode, int | None, bytes, bytes]:
    """Drain both pipes without retaining more than OUTPUT_LIMIT bytes."""
    output = [bytearray(), bytearray()]
    with tempfile.TemporaryFile() as supplied:
        supplied.write(stdin)
        supplied.seek(0)
        proc = subprocess.Popen(
            command,
            stdin=supplied,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=ENVIRONMENT,
        )
        deadline = time.monotonic() + deadline_seconds
        try:
            with selectors.DefaultSelector() as poll:
                poll.register(proc.stdout, selectors.EVENT_READ, 0)
                poll.register(proc.stderr, selectors.EVENT_READ, 1)
                while poll.get_map() or proc.poll() is None:
                    if cancelled():
                        return "cancelled", None, b"", b""
                    time_left = deadline - time.monotonic()
                    if time_left <= 0:
                        return "time_limit", None, b"", b""
                    for key, _ in poll.select(min(time_left, 0.1)):
                        room = OUTPUT_LIMIT - sum(map(len, output))
                        chunk = os.read(key.fd, min(4096, room + 1))
                        if not chunk:
                            poll.unregister(key.fd)
                        elif len(chunk) > room:
                            return "output_limit", None, b"", b""
                        else:
                            output[key.data].extend(chunk)
            return "ok", proc.returncode, bytes(output[0]), bytes(output[1])
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=3)
            proc.stdout.close()
            proc.stderr.close()


class DockerSandbox:
    """The student runner may use only runsc. Stock runc is for fixed fixtures only."""

    def __init__(self):
        if not runtime_available("runsc"):
            raise RuntimeError("The isolated runsc runtime is unavailable")
        self.runtime = "runsc"

    def execute(self, job, problem, stdin, cancelled):
        return _execute(job, problem, stdin, cancelled, self.runtime)


def _execute(job: Job, problem, stdin, cancelled, runtime):
    sandbox = LANGUAGES[job.language]
    name = "smartprep-judge-" + uuid4().hex
    try:
        with tempfile.TemporaryDirectory(prefix="smartprep-judge-") as directory:
            root = Path(directory)
            root.chmod(0o755)
            filename, launcher = harness(problem, job.language)
            (root / sandbox.filename).write_text(job.source, encoding="utf-8")
            (root / filename).write_text(launcher, encoding="utf-8")
            started = docker(
                "run",
                "-d",
                "--name",
                name,
                "--label",
                "smartprep.role=judge-case",
                "--pull=never",
                f"--runtime={runtime}",
                "--network=none",
                "--read-only",
                "--cap-drop=ALL",
                "--security-opt=no-new-privileges",
                "--user=65534:65534",
                "--cpus=1",
                "--pids-limit=96",
                f"--memory={sandbox.memory}",
                f"--memory-swap={sandbox.memory}",
                "--log-driver=none",
                "--ulimit=nofile=256:256",
                "--ulimit=fsize=33554432:33554432",
                "--tmpfs=/tmp:rw,exec,nosuid,nodev,size=32m",
                "--mount",
                f"type=bind,src={root},dst=/input,readonly",
                "--entrypoint=/bin/sleep",
                sandbox.image,
                "90",
            )
            if started.returncode:
                return Execution("infrastructure_error")
            for phase, command, timeout in (
                ("compile", sandbox.build, 20),
                ("run", sandbox.run, 5),
            ):
                status, exit_code, stdout, stderr = limited_process(
                    [*DOCKER, "exec", "-i", name, *command],
                    stdin if phase == "run" else b"",
                    timeout,
                    cancelled,
                )
                if status != "ok":
                    return Execution(status)
                if exit_code != 0:
                    state = docker("inspect", "--format", "{{json .State}}", name)
                    if state.returncode:
                        return Execution("infrastructure_error")
                    details = json.loads(state.stdout)
                    if details["OOMKilled"]:
                        return Execution("memory_limit")
                    if not details["Running"] or exit_code in {125, 126, 127}:
                        return Execution("infrastructure_error")
                    return Execution(
                        "compilation_error" if phase == "compile" else "runtime_error",
                        stderr=stderr,
                    )
            return Execution("ok", stdout, stderr)
    except (OSError, subprocess.SubprocessError, ValueError, KeyError):
        return Execution("infrastructure_error")
    finally:
        try:
            docker("rm", "-f", name)
        except (OSError, subprocess.SubprocessError):
            pass
